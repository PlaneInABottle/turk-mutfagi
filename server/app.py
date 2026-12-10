"""OpenNutriTracker fork'u için yemek/tarif senkron sunucusu (tek modül).

Sözleşme özeti (donmuş şema):
  GET /healthz                       -> 200 {"status":"ok"} (auth yok)
  GET /v1/library/manifest           -> 200 manifest JSON (Bearer auth)
  GET /v1/library/meals.csv          -> 200 text/csv; charset=utf-8 (auth, ETag/304)
  GET /v1/library/recipes.csv        -> 200 text/csv; charset=utf-8 (auth, ETag/304)
  GET /files/<name>.apk              -> 200 application/vnd.android.package-archive (auth yok)
  GET /v1/library/photos/<path>      -> 200 görsel (auth, ETag/304)
  POST /v1/backup                    -> 200 {"stored","bytes"} (auth; günlük yedeği)

Veri dosyaları her istekte taze okunur; kopya/state/DB yoktur.
Kütüphane dizinindeki gerçek dosyalar ``oltt-meals.csv`` / ``oltt-recipes.csv``
(scripts/build.py çıktısı); ``meals.csv`` / ``recipes.csv`` adları da kabul edilir.
"""

from __future__ import annotations

import codecs
import csv
import hashlib
import json
import logging
import math
import os
import secrets
import stat
import tempfile
import threading
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse

logger = logging.getLogger(__name__)

_REPO_ROOT = Path(__file__).resolve().parent.parent
_DEFAULT_LIBRARY_DIR = _REPO_ROOT / "dist"
_DEFAULT_PHOTOS_DIR = _REPO_ROOT / "photos"
_DEFAULT_FAVOURITES_FILE = _REPO_ROOT / "data" / "favourites.json"
_DEFAULT_TEMPLATES_FILE = _REPO_ROOT / "data" / "activity-templates.json"
_DEFAULT_BACKUP_DIR = _REPO_ROOT / "backups"
_BACKUP_MAX_BYTES = 10 * 1024 * 1024
_FAVOURITE_KINDS = ("meal", "recipe")
_DEFAULT_TOKEN_FILE = Path("/etc/ont-sync/token")
_FALLBACK_TOKEN_FILE = Path.home() / ".config" / "ont-sync" / "token"
_CHUNK_SIZE = 64 * 1024

# kind -> kütüphane dizininde aranacak dosya adları (sırayla)
_LIBRARY_CANDIDATES = {
    "meals": ("oltt-meals.csv", "meals.csv"),
    "recipes": ("oltt-recipes.csv", "recipes.csv"),
}


class ApiError(Exception):
    """HTTP durum kodu + {"error": ...} gövdesi üreten hata."""

    def __init__(
        self,
        status_code: int,
        error: str,
        headers: Optional[dict] = None,
    ) -> None:
        super().__init__(error)
        self.status_code = status_code
        self.error = error
        self.headers = dict(headers) if headers else {}


# --------------------------------------------------------------------------- #
# Token yönetimi
# --------------------------------------------------------------------------- #
def _chmod_warn(path: Path, mode: int) -> None:
    """chmod'u dener; başarısızsa uyarı loglar ama akışı durdurmaz.

    Uyarı yalnızca yolu ve hata bilgisini içerir; token değeri asla loglanmaz.
    """
    try:
        os.chmod(path, mode)
    except OSError as exc:
        logger.warning(
            "Token yolu %s icin chmod %o basarisiz: %s (token yine de kullanilacak)",
            path,
            mode,
            exc.strerror or str(exc),
        )


def _read_token_if_present(path: Path) -> Optional[str]:
    """Regular file ise token'ı döner; yoksa/boşsa None. Dizin/FIFO vb. reddedilir."""
    try:
        st = path.stat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(st.st_mode):
        raise ValueError(f"Token yolu regular file degil: {path}")
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return None
    _chmod_warn(path, 0o600)
    return text.split()[0]


def _read_or_create_token_file(path: Path) -> str:
    """Token dosyasını oku; yoksa/boşsa O_EXCL ile yarat (dizin 0700, dosya 0600).

    Yarışta (başka süreç dosyayı önce yarattıysa) FileExists alınır ve dosya
    yeniden okunur; kaybeden süreç kendi ürettiği token'ı yazmaz.
    """
    existing = _read_token_if_present(path)
    if existing is not None:
        return existing

    path.parent.mkdir(parents=True, exist_ok=True)
    _chmod_warn(path.parent, 0o700)

    token = secrets.token_urlsafe(32)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        # Yarış: kazanan dosyayı yarattı, yazıyor olabilir. Önce oku.
        for _ in range(5):
            existing = _read_token_if_present(path)
            if existing is not None:
                return existing
            time.sleep(0.01)
        # Hâlâ boş: kaybedilecek token yok, boş dosyaya yaz.
        fd = os.open(path, os.O_WRONLY | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(token + "\n")
    _chmod_warn(path, 0o600)
    return token


class TokenProvider:
    """Bearer token'ı sağlar ve sabit zamanlı karşılaştırma yapar.

    Token değeri asla loglanmaz; yalnızca dosya yolları loglanabilir.
    """

    def __init__(
        self,
        token: Optional[str] = None,
        token_file: Optional[Path] = None,
    ) -> None:
        self._explicit_token = token.strip() if token and token.strip() else None
        self._configured_token_file = (
            Path(token_file).expanduser() if token_file else None
        )
        self._cached: Optional[str] = self._explicit_token
        self._lock = threading.Lock()
        # Çözümlenen (fallback dahil) token dosyası yolu; yalnızca yol tutulur.
        self.effective_token_file: Optional[Path] = None

    def _configured_path(self) -> Path:
        if self._configured_token_file is not None:
            return self._configured_token_file
        env = os.environ.get("ONT_SYNC_TOKEN_FILE")
        if env:
            return Path(env).expanduser()
        return _DEFAULT_TOKEN_FILE

    def get_token(self) -> str:
        with self._lock:
            if self._cached is not None:
                return self._cached
            configured = self._configured_path()
            try:
                token = _read_or_create_token_file(configured)
                self.effective_token_file = configured
            except OSError:
                # /etc yazılamıyor (ör. user birimi, sudo yok): ~/.config fallback.
                fallback = _FALLBACK_TOKEN_FILE
                if Path(configured).absolute() == Path(fallback).absolute():
                    raise
                logger.warning(
                    "Token dosyasi %s kullanilamadi; fallback kullaniliyor: %s",
                    configured,
                    fallback,
                )
                token = _read_or_create_token_file(fallback)
                self.effective_token_file = fallback
            self._cached = token
            return token

    def verify(self, authorization_header: Optional[str]) -> bool:
        if not authorization_header:
            return False
        scheme, sep, presented = authorization_header.partition(" ")
        if not sep or scheme.lower() != "bearer":
            return False
        presented = presented.strip()
        if not presented:
            return False
        expected = self.get_token()
        return secrets.compare_digest(
            expected.encode("utf-8"), presented.encode("utf-8")
        )


# --------------------------------------------------------------------------- #
# Kütüphane dosyaları
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class LibraryFile:
    path: Path
    sha256: str
    size: int
    count: int


def _resolve_library_path(library_dir: Path, kind: str) -> Path:
    for name in _LIBRARY_CANDIDATES[kind]:
        candidate = library_dir / name
        if candidate.exists():
            return candidate
    raise ApiError(404, "library_missing")


def _load_library_file(library_dir: Path, kind: str) -> LibraryFile:
    """Dosyayı taze oku: chunk'lı sha256 + utf-8 doğrulama + satır/tarif sayısı."""
    path = _resolve_library_path(library_dir, kind)

    hasher = hashlib.sha256()
    size = 0
    decoder = codecs.getincrementaldecoder("utf-8")()
    try:
        with path.open("rb") as fh:
            while True:
                chunk = fh.read(_CHUNK_SIZE)
                if not chunk:
                    break
                hasher.update(chunk)
                size += len(chunk)
                # Geçersiz utf-8 -> UnicodeDecodeError (olursa 503)
                decoder.decode(chunk)
            decoder.decode(b"", final=True)
    except FileNotFoundError:
        raise ApiError(404, "library_missing") from None
    except UnicodeDecodeError:
        raise ApiError(503, "library_unreadable") from None
    except OSError:
        raise ApiError(503, "library_unreadable") from None

    # İkinci geçiş: csv modülüyle düzgün parse ederek sayım.
    try:
        with path.open("r", encoding="utf-8", newline="") as fh:
            if kind == "meals":
                reader = csv.DictReader(fh)
                count = sum(1 for _ in reader)
            else:
                reader = csv.DictReader(fh)
                names = set()
                for row in reader:
                    name = (row.get("recipe_name") or "").strip()
                    if name:
                        names.add(name)
                count = len(names)
    except FileNotFoundError:
        raise ApiError(404, "library_missing") from None
    except (UnicodeDecodeError, csv.Error):
        raise ApiError(503, "library_unreadable") from None
    except OSError:
        raise ApiError(503, "library_unreadable") from None

    return LibraryFile(path=path, sha256=hasher.hexdigest(), size=size, count=count)


def _iter_file(path: Path) -> Iterator[bytes]:
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(_CHUNK_SIZE)
            if not chunk:
                break
            yield chunk


def _etag_matches(header_value: Optional[str], sha256: str) -> bool:
    if not header_value:
        return False
    expected = f'"{sha256}"'
    for part in header_value.split(","):
        candidate = part.strip()
        if candidate.startswith("W/"):
            candidate = candidate[2:].strip()
        if candidate == expected or candidate == sha256:
            return True
    return False



# --------------------------------------------------------------------------- #
# Fotoğraflar
# --------------------------------------------------------------------------- #
_PHOTO_KIND_DIRS = {
    "recipe": "recipe_images",
    "meal": "meal_images",
}
_PHOTO_CONTENT_TYPES = {
    ".webp": "image/webp",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}


@dataclass(frozen=True)
class PhotoFile:
    kind: str
    name: str
    path: str  # manifest'teki göreli yol: "<recipe_images|meal_images>/<dosya>"
    resolved_path: Path
    sha256: str
    size: int

    def manifest_entry(self) -> dict:
        return {
            "kind": self.kind,
            "name": self.name,
            "path": self.path,
            "sha256": self.sha256,
            "bytes": self.size,
        }


def _hash_file(path: Path) -> tuple[str, int]:
    """Chunk'lı sha256 + boyut. OSError çağırana ait."""
    hasher = hashlib.sha256()
    size = 0
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(_CHUNK_SIZE)
            if not chunk:
                break
            hasher.update(chunk)
            size += len(chunk)
    return hasher.hexdigest(), size


def _validate_photo_relpath(
    kind: str, rel_path: str
) -> Optional[tuple[str, str]]:
    """(subdir, filename) döner; uymazsa None. Tek segment + uzantı allowlist."""
    subdir = _PHOTO_KIND_DIRS[kind]
    prefix = f"{subdir}/"
    if "\\" in rel_path or "\x00" in rel_path or not rel_path.startswith(prefix):
        return None
    filename = rel_path[len(prefix):]
    if (
        not filename
        or "/" in filename
        or "\\" in filename
        or Path(filename).name != filename
        or Path(filename).suffix.lower() not in _PHOTO_CONTENT_TYPES
    ):
        return None
    return subdir, filename


def _resolve_photo_path(
    photos_dir: Path, subdir: str, filename: str
) -> Optional[Path]:
    """Çözümlenen yol hedef dizinin altında ve regular file ise yolu döner."""
    candidate = photos_dir / subdir / filename
    try:
        resolved = candidate.resolve()
        base = (photos_dir / subdir).resolve()
    except OSError:
        return None
    # Symlink kaçışı dahil: çözümlenen dosya tam ilgili dizinin altında olmalı.
    if resolved.parent != base or not resolved.is_file():
        return None
    return resolved


def _load_photos_index(photos_dir: Path) -> list:
    """photos/index.json'u oku. Yok/geçersizse uyarıyla boş liste dön (manifest 200 kalır)."""
    index_path = photos_dir / "index.json"
    try:
        raw = index_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        logger.warning("Foto index'i yok, photos bos: %s", index_path)
        return []
    except (OSError, UnicodeDecodeError) as exc:
        logger.warning(
            "Foto index'i okunamadi, photos bos: %s (%s)",
            index_path,
            exc.strerror if isinstance(exc, OSError) else "gecersiz utf-8",
        )
        return []
    try:
        data = json.loads(raw)
    except ValueError:
        logger.warning("Foto index'i gecersiz JSON, photos bos: %s", index_path)
        return []
    if not isinstance(data, dict) or not isinstance(data.get("photos"), list):
        logger.warning("Foto index'i gecersiz sema, photos bos: %s", index_path)
        return []
    return data["photos"]


def _load_photos(photos_dir: Path) -> list[PhotoFile]:
    """index.json girişlerini doğrula; uymayan giriş atlanır ve uyarı loglanır."""
    photos: list[PhotoFile] = []
    for entry in _load_photos_index(photos_dir):
        if not isinstance(entry, dict):
            logger.warning("Foto girisi atlandi (dict degil): %r", entry)
            continue
        kind = entry.get("kind")
        name = entry.get("name")
        rel_path = entry.get("path")
        if (
            kind not in _PHOTO_KIND_DIRS
            or not isinstance(name, str)
            or not name.strip()
            or not isinstance(rel_path, str)
        ):
            logger.warning("Foto girisi atlandi (gecersiz kind/name/path): %r", entry)
            continue
        validated = _validate_photo_relpath(kind, rel_path)
        if validated is None:
            logger.warning("Foto girisi atlandi (gecersiz path): %r", entry)
            continue
        subdir, filename = validated
        resolved = _resolve_photo_path(photos_dir, subdir, filename)
        if resolved is None:
            logger.warning("Foto girisi atlandi (dosya yok/izin disi): %r", entry)
            continue
        try:
            sha256, size = _hash_file(resolved)
        except OSError:
            logger.warning("Foto girisi atlandi (okunamadi): %r", entry)
            continue
        photos.append(
            PhotoFile(
                kind=kind,
                name=name,
                path=rel_path,
                resolved_path=resolved,
                sha256=sha256,
                size=size,
            )
        )
    return photos


def _photos_digest(photos: list[PhotoFile]) -> str:
    # kind+name+path+sha256: yalnız name/kind düzeltmesi de version'ı değiştirir (K1).
    joined = "\n".join(
        sorted(f"{p.kind}:{p.name}:{p.path}:{p.sha256}" for p in photos)
    )
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------- #
# Favoriler + aktivite şablonları
# --------------------------------------------------------------------------- #
def _load_json_list_file(path: Path, key: str, label: str) -> list:
    """JSON dosyasındaki listeyi okur; yok/geçersizse uyarıyla boş liste döner.

    Uyarılar yalnızca dosya yolu ve sebep içerir; dosya içeriği loglanmaz.
    """
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        logger.warning("%s dosyasi yok, bos liste: %s", label, path)
        return []
    except (OSError, UnicodeDecodeError) as exc:
        logger.warning(
            "%s dosyasi okunamadi, bos liste: %s (%s)",
            label,
            path,
            exc.strerror if isinstance(exc, OSError) else "gecersiz utf-8",
        )
        return []
    try:
        data = json.loads(raw)
    except ValueError:
        logger.warning("%s dosyasi gecersiz JSON, bos liste: %s", label, path)
        return []
    if not isinstance(data, dict) or not isinstance(data.get(key), list):
        logger.warning("%s dosyasi gecersiz sema, bos liste: %s", label, path)
        return []
    return data[key]


def _load_favourites(path: Path) -> list[dict]:
    favourites: list[dict] = []
    for entry in _load_json_list_file(path, "favourites", "Favourites"):
        if not isinstance(entry, dict):
            logger.warning("Favourites girisi atlandi (dict degil): %s", path)
            continue
        kind = entry.get("kind")
        name = entry.get("name")
        if kind not in _FAVOURITE_KINDS:
            logger.warning("Favourites girisi atlandi (gecersiz kind): %s", path)
            continue
        if not isinstance(name, str) or not name.strip():
            logger.warning("Favourites girisi atlandi (gecersiz name): %s", path)
            continue
        favourites.append({"kind": kind, "name": name})
    return favourites


def _load_activity_templates(path: Path) -> list[dict]:
    templates: list[dict] = []
    for entry in _load_json_list_file(path, "templates", "Activity templates"):
        if not isinstance(entry, dict):
            logger.warning("Activity template girisi atlandi (dict degil): %s", path)
            continue
        name = entry.get("name")
        kcal = entry.get("typical_kcal")
        notes = entry.get("notes", "")
        if not isinstance(name, str) or not name.strip():
            logger.warning("Activity template girisi atlandi (gecersiz name): %s", path)
            continue
        if (
            isinstance(kcal, bool)
            or not isinstance(kcal, (int, float))
            or (isinstance(kcal, float) and not math.isfinite(kcal))
            or kcal < 0
        ):
            logger.warning(
                "Activity template girisi atlandi (gecersiz typical_kcal): %s", path
            )
            continue
        if notes is None:
            notes = ""
        if not isinstance(notes, str):
            logger.warning("Activity template girisi atlandi (gecersiz notes): %s", path)
            continue
        templates.append({"name": name, "typical_kcal": kcal, "notes": notes})
    return templates


def _canonical_digest(entries: list[dict]) -> str:
    """Geçerli girişlerin kanonik JSON sha256'sı; boş listede sha256(\"\")."""
    if not entries:
        return hashlib.sha256(b"").hexdigest()
    payload = json.dumps(
        entries, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _store_backup(body: bytes, backup_dir: Path) -> str:
    """Gövdeyi atomik olarak yazar (aynı dizinde tmp + os.replace); dosya adını döner."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    _chmod_warn(backup_dir, 0o700)
    filename = (
        f"backup-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%SZ')}.json"
    )
    final_path = backup_dir / filename
    tmp_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=backup_dir,
            prefix=".backup-",
            suffix=".tmp",
            delete=False,
        ) as fh:
            tmp_path = Path(fh.name)
            fh.write(body)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, final_path)
        tmp_path = None
    except OSError:
        if tmp_path is not None:
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise
    return filename

def _env_path(name: str, default: Path) -> Path:
    value = os.environ.get(name)
    if value:
        return Path(value).expanduser()
    return default


# --------------------------------------------------------------------------- #
# Uygulama fabrikası
# --------------------------------------------------------------------------- #
def create_app(
    library_dir: Optional[Path] = None,
    apk_dir: Optional[Path] = None,
    photos_dir: Optional[Path] = None,
    favourites_file: Optional[Path] = None,
    templates_file: Optional[Path] = None,
    backup_dir: Optional[Path] = None,
    token: Optional[str] = None,
    token_file: Optional[Path] = None,
) -> FastAPI:
    resolved_library_dir = (
        Path(library_dir).expanduser()
        if library_dir
        else _env_path("ONT_SYNC_LIBRARY_DIR", _DEFAULT_LIBRARY_DIR)
    )
    resolved_apk_dir = (
        Path(apk_dir).expanduser()
        if apk_dir
        else _env_path("ONT_SYNC_APK_DIR", resolved_library_dir / "apk")
    )
    resolved_photos_dir = (
        Path(photos_dir).expanduser()
        if photos_dir
        else _env_path("ONT_SYNC_PHOTOS_DIR", _DEFAULT_PHOTOS_DIR)
    )
    resolved_favourites_file = (
        Path(favourites_file).expanduser()
        if favourites_file
        else _env_path("ONT_SYNC_FAVOURITES_FILE", _DEFAULT_FAVOURITES_FILE)
    )
    resolved_templates_file = (
        Path(templates_file).expanduser()
        if templates_file
        else _env_path("ONT_SYNC_TEMPLATES_FILE", _DEFAULT_TEMPLATES_FILE)
    )
    resolved_backup_dir = (
        Path(backup_dir).expanduser()
        if backup_dir
        else _env_path("ONT_SYNC_BACKUP_DIR", _DEFAULT_BACKUP_DIR)
    )
    provider = TokenProvider(token=token, token_file=token_file)

    @asynccontextmanager
    async def lifespan(_application: FastAPI):
        # Token dosyasını başlangıçta üret (import anında yan etki yok).
        provider.get_token()
        yield

    application = FastAPI(
        title="ont-sync",
        version="1",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    application.state.library_dir = resolved_library_dir
    application.state.apk_dir = resolved_apk_dir
    application.state.photos_dir = resolved_photos_dir
    application.state.favourites_file = resolved_favourites_file
    application.state.templates_file = resolved_templates_file
    application.state.backup_dir = resolved_backup_dir
    application.state.token_provider = provider

    @application.exception_handler(ApiError)
    async def api_error_handler(_request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.error},
            headers=exc.headers,
        )

    def require_auth(request: Request) -> None:
        if not provider.verify(request.headers.get("authorization")):
            # Yalnızca endpoint yolu ve durum loglanır; token/başlık asla loglanmaz.
            logger.warning("auth basarisiz: %s -> 401", request.url.path)
            raise ApiError(
                401, "unauthorized", headers={"WWW-Authenticate": "Bearer"}
            )

    @application.get("/healthz")
    async def healthz() -> dict:
        return {"status": "ok"}

    @application.get("/v1/library/manifest")
    async def manifest(request: Request) -> JSONResponse:
        require_auth(request)
        meals = _load_library_file(resolved_library_dir, "meals")
        recipes = _load_library_file(resolved_library_dir, "recipes")
        photos = _load_photos(resolved_photos_dir)
        favourites = _load_favourites(resolved_favourites_file)
        templates = _load_activity_templates(resolved_templates_file)
        library_version = hashlib.sha256(
            (
                f"{meals.sha256}:{recipes.sha256}:{_photos_digest(photos)}"
                f":{_canonical_digest(favourites)}"
                f":{_canonical_digest(templates)}"
            ).encode("utf-8")
        ).hexdigest()[:12]
        generated_at = (
            datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        )
        payload = {
            "schema": 1,
            "library_version": library_version,
            "generated_at": generated_at,
            "counts": {"meals": meals.count, "recipes": recipes.count},
            "files": {
                "meals": {
                    "url": "/v1/library/meals.csv",
                    "sha256": meals.sha256,
                    "bytes": meals.size,
                },
                "recipes": {
                    "url": "/v1/library/recipes.csv",
                    "sha256": recipes.sha256,
                    "bytes": recipes.size,
                },
            },
            "photos": [photo.manifest_entry() for photo in photos],
            "favourites": favourites,
            "activity_templates": templates,
        }
        return JSONResponse(
            content=payload, headers={"Cache-Control": "private, no-store"}
        )

    def csv_response(request: Request, kind: str) -> Response:
        require_auth(request)
        info = _load_library_file(resolved_library_dir, kind)
        etag = f'"{info.sha256}"'
        if _etag_matches(request.headers.get("if-none-match"), info.sha256):
            return Response(
                status_code=304,
                headers={"ETag": etag, "Cache-Control": "private, no-store"},
            )
        response = StreamingResponse(
            _iter_file(info.path), media_type="text/csv; charset=utf-8"
        )
        response.headers["Content-Type"] = "text/csv; charset=utf-8"
        response.headers["Content-Length"] = str(info.size)
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "private, no-store"
        return response

    @application.get("/v1/library/meals.csv")
    async def meals_csv(request: Request) -> Response:
        return csv_response(request, "meals")

    @application.get("/v1/library/recipes.csv")
    async def recipes_csv(request: Request) -> Response:
        return csv_response(request, "recipes")
    @application.get("/v1/library/photos/{photo_path:path}")
    async def photo_file(request: Request, photo_path: str) -> Response:
        # Önce auth (dosya sistemine hiç dokunmadan), sonra üç katmanlı path güvenliği:
        # önek + tek segment + uzantı allowlist + resolve().parent == hedef dizin.
        require_auth(request)
        if "\\" in photo_path or "\x00" in photo_path:
            raise ApiError(404, "not_found")
        segments = photo_path.split("/")
        if len(segments) != 2:
            raise ApiError(404, "not_found")
        subdir, filename = segments
        if (
            subdir not in _PHOTO_KIND_DIRS.values()
            or not filename
            or Path(filename).name != filename
        ):
            raise ApiError(404, "not_found")
        content_type = _PHOTO_CONTENT_TYPES.get(Path(filename).suffix.lower())
        if content_type is None:
            raise ApiError(404, "not_found")
        resolved = _resolve_photo_path(resolved_photos_dir, subdir, filename)
        if resolved is None:
            raise ApiError(404, "not_found")
        try:
            sha256, size = _hash_file(resolved)
        except OSError:
            raise ApiError(404, "not_found") from None
        etag = f'"{sha256}"'
        base_headers = {
            "ETag": etag,
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        }
        if _etag_matches(request.headers.get("if-none-match"), sha256):
            return Response(status_code=304, headers=base_headers)
        response = StreamingResponse(_iter_file(resolved), media_type=content_type)
        response.headers["Content-Type"] = content_type
        response.headers["Content-Length"] = str(size)
        for key, value in base_headers.items():
            response.headers[key] = value
        return response


    @application.post("/v1/backup")
    async def backup(request: Request) -> JSONResponse:
        # Önce auth; gövde (günlük verisi) asla loglanmaz.
        require_auth(request)

        declared = request.headers.get("content-length")
        if declared is not None:
            try:
                declared_len = int(declared)
            except ValueError:
                raise ApiError(400, "bad_payload") from None
            if declared_len > _BACKUP_MAX_BYTES:
                # Gövde okunmadan reddet.
                raise ApiError(413, "too_large")

        chunks: list[bytes] = []
        total = 0
        async for chunk in request.stream():
            total += len(chunk)
            if total > _BACKUP_MAX_BYTES:
                raise ApiError(413, "too_large")
            chunks.append(chunk)
        body = b"".join(chunks)

        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise ApiError(400, "bad_payload") from None
        if not isinstance(payload, dict) or not isinstance(
            payload.get("exported_at"), str
        ):
            raise ApiError(400, "bad_payload")

        try:
            filename = _store_backup(body, resolved_backup_dir)
        except OSError as exc:
            logger.warning(
                "backup kaydedilemedi: /v1/backup -> 503 (%s)",
                exc.strerror or str(exc),
            )
            raise ApiError(503, "backup_unavailable") from None

        # Log: yalnız endpoint + durum + bayt (içerik ve dosya adı loglanmaz).
        logger.info("backup: /v1/backup -> 200 (%d bayt)", len(body))
        return JSONResponse(
            content={"stored": filename, "bytes": len(body)},
            headers={"Cache-Control": "private, no-store"},
        )

    @application.get("/files/{file_path:path}")
    async def apk_file(file_path: str) -> Response:
        # Yalnızca APK dizinindeki düz basename'li .apk dosyaları; traversal yasak.
        if (
            not file_path
            or "/" in file_path
            or "\\" in file_path
            or "\x00" in file_path
            or Path(file_path).name != file_path
            or not file_path.lower().endswith(".apk")
        ):
            raise ApiError(404, "not_found")
        candidate = resolved_apk_dir / file_path
        try:
            resolved = candidate.resolve()
            base = resolved_apk_dir.resolve()
        except OSError:
            raise ApiError(404, "not_found") from None
        if resolved.parent != base or not resolved.is_file():
            raise ApiError(404, "not_found")
        try:
            size = resolved.stat().st_size
        except OSError:
            raise ApiError(404, "not_found") from None
        response = StreamingResponse(
            _iter_file(resolved),
            media_type="application/vnd.android.package-archive",
        )
        response.headers["Content-Type"] = "application/vnd.android.package-archive"
        response.headers["Content-Length"] = str(size)
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    return application


# uvicorn app:app ile çalıştırma için (token ilk istekte lazy yüklenir).
app = create_app()


def _parse_port(value: str) -> int:
    """ONT_SYNC_PORT değerini 1-65535 aralığında doğrula; değilse net hatayla çık."""
    try:
        port = int(value)
    except (TypeError, ValueError):
        raise SystemExit(
            f"ONT_SYNC_PORT gecersiz deger: {value!r} "
            "(1-65535 araliginda tam sayi olmali)"
        ) from None
    if not 1 <= port <= 65535:
        raise SystemExit(
            f"ONT_SYNC_PORT aralik disi deger: {value!r} "
            "(1-65535 araliginda tam sayi olmali)"
        )
    return port


def main() -> None:
    port = _parse_port(os.environ.get("ONT_SYNC_PORT", "8082"))
    import uvicorn

    uvicorn.run(create_app(), host="127.0.0.1", port=port)


if __name__ == "__main__":
    main()