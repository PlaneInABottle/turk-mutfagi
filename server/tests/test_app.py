"""ont-sync sunucu testleri (TestClient, tmp_path fixture'ları)."""

from __future__ import annotations

import hashlib
import json
import logging
import re
import os
import stat
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from conftest import (
    FAKE_APK,
    PHOTO_MEAL_BYTES,
    PHOTO_RECIPE_BYTES,
    SECRET_APK,
    SECRET_PHOTO,
    TEST_TOKEN,
    make_client,
    ont_sync_app,
    write_favourites,
    write_photo_files,
    write_photos_index,
    write_templates,
)


def sha256_hex(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --- healthz ----------------------------------------------------------------- #
def test_healthz_no_auth(client: TestClient) -> None:
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# --- auth -------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer wrong-token"},
        {"Authorization": f"Bearer {TEST_TOKEN}-extra"},
        {"Authorization": TEST_TOKEN},
        {"Authorization": "Token abc"},
        {"Authorization": "Bearer"},
    ],
)
def test_manifest_unauthorized(client: TestClient, headers: dict) -> None:
    response = client.get("/v1/library/manifest", headers=headers)
    assert response.status_code == 401
    assert response.json() == {"error": "unauthorized"}
    assert response.headers.get("www-authenticate") == "Bearer"


@pytest.mark.parametrize(
    "url",
    [
        "/v1/library/manifest",
        "/v1/library/meals.csv",
        "/v1/library/recipes.csv",
        "/v1/library/photos/recipe_images/x.webp",
    ],
)
def test_v1_endpoints_require_token(client: TestClient, url: str) -> None:
    assert client.get(url).status_code == 401
    assert client.get(url, headers={"Authorization": "Bearer nope"}).status_code == 401


def test_401_includes_www_authenticate(client: TestClient) -> None:
    for url in [
        "/v1/library/manifest",
        "/v1/library/meals.csv",
        "/v1/library/recipes.csv",
    ]:
        response = client.get(url)
        assert response.status_code == 401, url
        assert response.headers.get("www-authenticate") == "Bearer", url


def test_v1_success_responses_have_no_store_cache_control(
    client: TestClient, auth_headers: dict
) -> None:
    for url in [
        "/v1/library/manifest",
        "/v1/library/meals.csv",
        "/v1/library/recipes.csv",
    ]:
        response = client.get(url, headers=auth_headers)
        assert response.status_code == 200, url
        assert response.headers.get("cache-control") == "private, no-store", url


def test_csv_304_has_no_store_cache_control(
    client: TestClient, library_dir: Path, auth_headers: dict
) -> None:
    etag = f'"{sha256_hex(library_dir / "oltt-meals.csv")}"'
    response = client.get(
        "/v1/library/meals.csv",
        headers={**auth_headers, "If-None-Match": etag},
    )
    assert response.status_code == 304
    assert response.headers.get("cache-control") == "private, no-store"


def test_auth_precedes_missing_library(tmp_path: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    unauthenticated = TestClient(
        ont_sync_app.create_app(
            library_dir=empty, apk_dir=tmp_path / "apk", token=TEST_TOKEN
        )
    )
    response = unauthenticated.get("/v1/library/manifest")
    assert response.status_code == 401
    assert response.json() == {"error": "unauthorized"}


# --- manifest ---------------------------------------------------------------- #
def test_manifest_schema_and_hashes(
    client: TestClient, library_dir: Path, auth_headers: dict
) -> None:
    response = client.get("/v1/library/manifest", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()

    assert list(body.keys()) == [
        "schema",
        "library_version",
        "generated_at",
        "counts",
        "files",
        "photos",
        "favourites",
        "activity_templates",
    ]
    # client fixture'ının foto dizini boştur (index yok) -> photos []
    assert body["photos"] == []
    assert body["favourites"] == []
    assert body["activity_templates"] == []
    assert body["schema"] == 1

    meals_path = library_dir / "oltt-meals.csv"
    recipes_path = library_dir / "oltt-recipes.csv"
    meals_sha = sha256_hex(meals_path)
    recipes_sha = sha256_hex(recipes_path)

    empty_digest = hashlib.sha256("".encode("utf-8")).hexdigest()
    expected_version = hashlib.sha256(
        f"{meals_sha}:{recipes_sha}:{empty_digest}:{empty_digest}:{empty_digest}".encode("utf-8")
    ).hexdigest()[:12]
    assert body["library_version"] == expected_version

    assert body["files"] == {
        "meals": {
            "url": "/v1/library/meals.csv",
            "sha256": meals_sha,
            "bytes": meals_path.stat().st_size,
        },
        "recipes": {
            "url": "/v1/library/recipes.csv",
            "sha256": recipes_sha,
            "bytes": recipes_path.stat().st_size,
        },
    }

    parsed = datetime.fromisoformat(body["generated_at"].replace("Z", "+00:00"))
    assert parsed.tzinfo is not None


def test_manifest_counts(
    client: TestClient, auth_headers: dict
) -> None:
    body = client.get("/v1/library/manifest", headers=auth_headers).json()
    # meals: header hariç 2 veri satırı; recipes: tekil recipe_name = 2
    assert body["counts"] == {"meals": 2, "recipes": 2}


def test_manifest_is_read_fresh_each_request(
    client: TestClient, library_dir: Path, auth_headers: dict
) -> None:
    before = client.get("/v1/library/manifest", headers=auth_headers).json()
    meals_path = library_dir / "oltt-meals.csv"
    with meals_path.open("a", encoding="utf-8") as fh:
        fh.write("Yeni Yemek,,,100,10,1,5,,,,50\n")
    after = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert after["counts"]["meals"] == 3
    assert after["files"]["meals"]["sha256"] != before["files"]["meals"]["sha256"]
    assert after["library_version"] != before["library_version"]


# --- CSV + ETag -------------------------------------------------------------- #
@pytest.mark.parametrize(
    "url,filename",
    [
        ("/v1/library/meals.csv", "oltt-meals.csv"),
        ("/v1/library/recipes.csv", "oltt-recipes.csv"),
    ],
)
def test_csv_body_content_type_etag(
    client: TestClient, library_dir: Path, auth_headers: dict, url: str, filename: str
) -> None:
    path = library_dir / filename
    response = client.get(url, headers=auth_headers)
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert response.content == path.read_bytes()
    assert response.headers["etag"] == f'"{sha256_hex(path)}"'


@pytest.mark.parametrize(
    "url,filename",
    [
        ("/v1/library/meals.csv", "oltt-meals.csv"),
        ("/v1/library/recipes.csv", "oltt-recipes.csv"),
    ],
)
def test_csv_if_none_match_returns_304(
    client: TestClient, library_dir: Path, auth_headers: dict, url: str, filename: str
) -> None:
    etag = f'"{sha256_hex(library_dir / filename)}"'
    response = client.get(
        url, headers={**auth_headers, "If-None-Match": etag}
    )
    assert response.status_code == 304
    assert response.content == b""
    assert response.headers["etag"] == etag


def test_csv_wrong_etag_returns_200(
    client: TestClient, auth_headers: dict
) -> None:
    response = client.get(
        "/v1/library/meals.csv",
        headers={**auth_headers, "If-None-Match": '"deadbeef"'},
    )
    assert response.status_code == 200


# --- APK --------------------------------------------------------------------- #
def test_apk_served_without_auth(client: TestClient) -> None:
    response = client.get("/files/app.apk")
    assert response.status_code == 200
    assert (
        response.headers["content-type"]
        == "application/vnd.android.package-archive"
    )
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.content == FAKE_APK


@pytest.mark.parametrize(
    "url",
    ["/files/nope.apk", "/files/notes.txt", "/files/app.apk/extra", "/files/"],
)
def test_apk_missing_or_invalid_name_404(client: TestClient, url: str) -> None:
    assert client.get(url).status_code == 404


@pytest.mark.parametrize(
    "url",
    [
        "/files/../app.py",  # belirtildiği gibi traversal denemesi
        "/files/../secret.apk",
        "/files/%2e%2e%2fsecret.apk",
        "/files/..%2fsecret.apk",
        "/files/%2e%2e/secret.apk",
        "/files/sub/inner.apk",  # dizin içi ama basename değil
        "/files/sub%2finner.apk",
    ],
)
def test_apk_traversal_blocked(client: TestClient, url: str) -> None:
    response = client.get(url)
    assert response.status_code == 404
    assert SECRET_APK not in response.content
    assert b"secret source" not in response.content
    assert b"INNER-APK" not in response.content


# --- eksik / bozuk kütüphane ------------------------------------------------- #
def test_missing_library(tmp_path: Path) -> None:
    empty = tmp_path / "empty-dist"
    empty.mkdir()
    client = make_client(empty, tmp_path / "apk")
    headers = {"Authorization": f"Bearer {TEST_TOKEN}"}
    for url in [
        "/v1/library/manifest",
        "/v1/library/meals.csv",
        "/v1/library/recipes.csv",
    ]:
        response = client.get(url, headers=headers)
        assert response.status_code == 404, url
        assert response.json() == {"error": "library_missing"}, url


def test_invalid_utf8_library_unreadable(
    client: TestClient, library_dir: Path, auth_headers: dict
) -> None:
    (library_dir / "oltt-meals.csv").write_bytes(b"\xff\xfe\x00bozuk utf8")
    for url in ["/v1/library/manifest", "/v1/library/meals.csv"]:
        response = client.get(url, headers=auth_headers)
        assert response.status_code == 503, url
        assert response.json() == {"error": "library_unreadable"}, url


# --- token dosyası üretimi --------------------------------------------------- #
def test_token_file_generated_with_safe_permissions(
    tmp_path: Path, library_dir: Path, apk_dir: Path, photos_dir: Path
) -> None:
    token_file = tmp_path / "deep" / "ont-sync" / "token"
    application = ont_sync_app.create_app(
        library_dir=library_dir,
        apk_dir=apk_dir,
        photos_dir=photos_dir,
        token_file=token_file,
    )
    with TestClient(application) as client:
        assert token_file.is_file()
        assert stat.S_IMODE(token_file.stat().st_mode) == 0o600
        assert stat.S_IMODE(token_file.parent.stat().st_mode) == 0o700

        assert client.get("/v1/library/manifest").status_code == 401
        generated = token_file.read_text(encoding="utf-8").strip()
        assert generated
        response = client.get(
            "/v1/library/manifest",
            headers={"Authorization": f"Bearer {generated}"},
        )
        assert response.status_code == 200


# --- port doğrulaması (F8) --------------------------------------------------- #
def test_parse_port_valid_values() -> None:
    assert ont_sync_app._parse_port("1") == 1
    assert ont_sync_app._parse_port("8082") == 8082
    assert ont_sync_app._parse_port("65535") == 65535


@pytest.mark.parametrize("value", ["abc", "", "80.5", "0", "-1", "65536", "99999"])
def test_parse_port_invalid_values(value: str) -> None:
    with pytest.raises(SystemExit) as excinfo:
        ont_sync_app._parse_port(value)
    assert "ONT_SYNC_PORT" in str(excinfo.value)
    assert "1-65535" in str(excinfo.value)


def test_main_invalid_port_exits_cleanly(monkeypatch) -> None:
    monkeypatch.setenv("ONT_SYNC_PORT", "70000")
    with pytest.raises(SystemExit) as excinfo:
        ont_sync_app.main()
    assert "ONT_SYNC_PORT" in str(excinfo.value)
    assert "1-65535" in str(excinfo.value)


# --- token dosyası: regular-file / yarat-veya-oku / chmod uyarısı (F2+F3) ---- #
def test_token_path_directory_rejected(tmp_path: Path) -> None:
    token_dir = tmp_path / "token-is-a-directory"
    token_dir.mkdir()
    with pytest.raises(ValueError, match="regular file"):
        ont_sync_app._read_or_create_token_file(token_dir)


def test_token_path_fifo_rejected(tmp_path: Path) -> None:
    fifo = tmp_path / "token-fifo"
    os.mkfifo(fifo)
    with pytest.raises(ValueError, match="regular file"):
        ont_sync_app._read_or_create_token_file(fifo)


def test_existing_token_file_preserved(tmp_path: Path) -> None:
    token_file = tmp_path / "token"
    token_file.write_text("preset-token-for-test\n", encoding="utf-8")
    os.chmod(token_file, 0o644)
    result = ont_sync_app._read_or_create_token_file(token_file)
    assert result == "preset-token-for-test"
    assert stat.S_IMODE(token_file.stat().st_mode) == 0o600


def test_empty_token_file_regenerated(tmp_path: Path) -> None:
    token_file = tmp_path / "token"
    token_file.touch()
    generated = ont_sync_app._read_or_create_token_file(token_file)
    assert generated
    assert token_file.read_text(encoding="utf-8").strip() == generated


def test_second_read_returns_same_token_not_regenerated(tmp_path: Path) -> None:
    token_file = tmp_path / "nested" / "token"
    first = ont_sync_app._read_or_create_token_file(token_file)
    second = ont_sync_app._read_or_create_token_file(token_file)
    assert first == second
    assert token_file.read_text(encoding="utf-8").strip() == first


def test_chmod_failure_warns_but_token_still_returned(tmp_path: Path, monkeypatch, caplog) -> None:
    token_file = tmp_path / "token"
    token_file.write_text("preset-token-for-test\n", encoding="utf-8")

    def _deny_chmod(*args, **kwargs):
        raise OSError(13, "Permission denied (test)")

    monkeypatch.setattr(ont_sync_app.os, "chmod", _deny_chmod)
    with caplog.at_level(logging.WARNING):
        result = ont_sync_app._read_or_create_token_file(token_file)
    assert result == "preset-token-for-test"
    assert "chmod" in caplog.text
    assert "preset-token-for-test" not in caplog.text


# --- fotoğraflar -------------------------------------------------------------- #
def test_manifest_includes_photos_with_sha(
    client: TestClient, photos_dir: Path, auth_headers: dict
) -> None:
    write_photo_files(photos_dir)
    write_photos_index(
        photos_dir,
        [
            {"kind": "recipe", "name": "Mercimek Çorbası", "path": "recipe_images/corba.webp"},
            {"kind": "meal", "name": "Balkabaklı Kek", "path": "meal_images/kek.jpg"},
        ],
    )
    body = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert body["photos"] == [
        {
            "kind": "recipe",
            "name": "Mercimek Çorbası",
            "path": "recipe_images/corba.webp",
            "sha256": sha256_hex(photos_dir / "recipe_images" / "corba.webp"),
            "bytes": len(PHOTO_RECIPE_BYTES),
        },
        {
            "kind": "meal",
            "name": "Balkabaklı Kek",
            "path": "meal_images/kek.jpg",
            "sha256": sha256_hex(photos_dir / "meal_images" / "kek.jpg"),
            "bytes": len(PHOTO_MEAL_BYTES),
        },
    ]


def test_manifest_skips_invalid_photo_entries(
    client: TestClient, photos_dir: Path, auth_headers: dict
) -> None:
    write_photo_files(photos_dir)
    (photos_dir / "recipe_images" / "sub").mkdir()
    (photos_dir / "recipe_images" / "sub" / "inner.webp").write_bytes(b"inner")
    (photos_dir / "recipe_images" / "anim.gif").write_bytes(b"gif")
    (photos_dir.parent / "secret.webp").write_bytes(SECRET_PHOTO)
    write_photos_index(
        photos_dir,
        [
            {"kind": "recipe", "name": "Mercimek Çorbası", "path": "recipe_images/corba.webp"},
            {"kind": "chef", "name": "Yanlış Tür", "path": "recipe_images/corba.webp"},
            {"kind": "recipe", "name": "Yanlış Önek", "path": "meal_images/kek.jpg"},
            {"kind": "recipe", "name": "Alt Dizin", "path": "recipe_images/sub/inner.webp"},
            {"kind": "recipe", "name": "GIF", "path": "recipe_images/anim.gif"},
            {"kind": "recipe", "name": "Yok", "path": "recipe_images/yok.webp"},
            {"kind": "recipe", "name": "Traversal", "path": "../secret.webp"},
            {"kind": "meal", "name": "Backslash", "path": "meal_images\\kek.jpg"},
            {"kind": "meal", "path": "meal_images/kek.jpg"},
            "bogus-entry",
            {"kind": "meal", "name": "Balkabaklı Kek", "path": "meal_images/kek.jpg"},
        ],
    )
    body = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert [p["path"] for p in body["photos"]] == [
        "recipe_images/corba.webp",
        "meal_images/kek.jpg",
    ]


def test_manifest_without_index_photos_empty(
    client: TestClient, auth_headers: dict
) -> None:
    response = client.get("/v1/library/manifest", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["photos"] == []


def test_manifest_with_invalid_index_photos_empty(
    client: TestClient, photos_dir: Path, auth_headers: dict
) -> None:
    (photos_dir / "index.json").write_text("{bozuk json", encoding="utf-8")
    response = client.get("/v1/library/manifest", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["photos"] == []
    (photos_dir / "index.json").write_text(
        '{"photos": {"liste": "degil"}}', encoding="utf-8"
    )
    response = client.get("/v1/library/manifest", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["photos"] == []


def test_photo_endpoint_auth_and_download(
    client: TestClient, photos_dir: Path, auth_headers: dict
) -> None:
    write_photo_files(photos_dir)
    cases = [
        ("/v1/library/photos/recipe_images/corba.webp", PHOTO_RECIPE_BYTES, "image/webp", photos_dir / "recipe_images" / "corba.webp"),
        ("/v1/library/photos/meal_images/kek.jpg", PHOTO_MEAL_BYTES, "image/jpeg", photos_dir / "meal_images" / "kek.jpg"),
    ]
    for url, expected_bytes, content_type, path in cases:
        unauthenticated = client.get(url)
        assert unauthenticated.status_code == 401, url
        assert unauthenticated.headers.get("www-authenticate") == "Bearer", url
        assert unauthenticated.json() == {"error": "unauthorized"}, url
        wrong = client.get(url, headers={"Authorization": "Bearer nope"})
        assert wrong.status_code == 401, url

        response = client.get(url, headers=auth_headers)
        assert response.status_code == 200, url
        assert response.headers["content-type"] == content_type, url
        assert response.content == expected_bytes, url
        assert response.headers["etag"] == f'"{sha256_hex(path)}"', url
        assert response.headers.get("cache-control") == "private, no-store", url
        assert response.headers.get("x-content-type-options") == "nosniff", url


def test_photo_etag_304(
    client: TestClient, photos_dir: Path, auth_headers: dict
) -> None:
    write_photo_files(photos_dir)
    etag = f'"{sha256_hex(photos_dir / "recipe_images" / "corba.webp")}"'
    response = client.get(
        "/v1/library/photos/recipe_images/corba.webp",
        headers={**auth_headers, "If-None-Match": etag},
    )
    assert response.status_code == 304
    assert response.content == b""
    assert response.headers["etag"] == etag
    assert response.headers.get("cache-control") == "private, no-store"
    assert response.headers.get("x-content-type-options") == "nosniff"


@pytest.mark.parametrize(
    "url",
    [
        "/v1/library/photos/%2e%2e%2fsecret.webp",
        "/v1/library/photos/..%2fsecret.webp",
        "/v1/library/photos/recipe_images/%2e%2e%2fsecret.webp",
        "/v1/library/photos/recipe_images\\secret.webp",
        "/v1/library/photos/recipe_images/sub/inner.webp",
        "/v1/library/photos/other/x.webp",
        "/v1/library/photos/recipe_images/x.gif",
    ],
)
def test_photo_traversal_blocked(
    client: TestClient, photos_dir: Path, auth_headers: dict, url: str
) -> None:
    write_photo_files(photos_dir)
    (photos_dir / "recipe_images" / "sub").mkdir(exist_ok=True)
    (photos_dir / "recipe_images" / "sub" / "inner.webp").write_bytes(SECRET_PHOTO)
    (photos_dir / "other").mkdir(exist_ok=True)
    (photos_dir / "other" / "x.webp").write_bytes(SECRET_PHOTO)
    (photos_dir / "recipe_images" / "x.gif").write_bytes(SECRET_PHOTO)
    (photos_dir.parent / "secret.webp").write_bytes(SECRET_PHOTO)
    response = client.get(url, headers=auth_headers)
    assert response.status_code == 404, url
    assert SECRET_PHOTO not in response.content, url


def test_photo_symlink_escape_blocked(
    client: TestClient, photos_dir: Path, auth_headers: dict
) -> None:
    outside = photos_dir.parent / "disari.webp"
    outside.write_bytes(SECRET_PHOTO)
    os.symlink(outside, photos_dir / "recipe_images" / "link.webp")
    write_photos_index(
        photos_dir,
        [{"kind": "recipe", "name": "Symlink", "path": "recipe_images/link.webp"}],
    )
    body = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert body["photos"] == []
    response = client.get(
        "/v1/library/photos/recipe_images/link.webp", headers=auth_headers
    )
    assert response.status_code == 404
    assert SECRET_PHOTO not in response.content


def test_library_version_includes_photos_and_stable_without_them(
    client: TestClient, library_dir: Path, photos_dir: Path, auth_headers: dict
) -> None:
    meals_sha = sha256_hex(library_dir / "oltt-meals.csv")
    recipes_sha = sha256_hex(library_dir / "oltt-recipes.csv")

    first = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert first["photos"] == []
    empty_digest = hashlib.sha256(b"").hexdigest()
    expected_first = hashlib.sha256(
        f"{meals_sha}:{recipes_sha}:{empty_digest}:{empty_digest}:{empty_digest}".encode("utf-8")
    ).hexdigest()[:12]
    assert first["library_version"] == expected_first

    write_photo_files(photos_dir)
    write_photos_index(
        photos_dir,
        [{"kind": "recipe", "name": "Mercimek Çorbası", "path": "recipe_images/corba.webp"}],
    )
    second = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert len(second["photos"]) == 1
    assert second["library_version"] != first["library_version"]
    joined = "\n".join(
        sorted(
            f"{p['kind']}:{p['name']}:{p['path']}:{p['sha256']}"
            for p in second["photos"]
        )
    )
    photos_digest = hashlib.sha256(joined.encode("utf-8")).hexdigest()
    expected_second = hashlib.sha256(
        f"{meals_sha}:{recipes_sha}:{photos_digest}:{empty_digest}:{empty_digest}".encode("utf-8")
    ).hexdigest()[:12]
    assert second["library_version"] == expected_second

    third = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert third["library_version"] == second["library_version"]


def test_docs_openapi_redoc_closed(client: TestClient) -> None:
    for url in ["/docs", "/openapi.json", "/redoc"]:
        assert client.get(url).status_code == 404, url


def test_unauthorized_logged_without_token_value(client: TestClient, caplog) -> None:
    with caplog.at_level(logging.WARNING):
        response = client.get(
            "/v1/library/manifest",
            headers={"Authorization": "Bearer yanlis-sunulan-deger"},
        )
    assert response.status_code == 401
    assert "/v1/library/manifest" in caplog.text
    assert "yanlis-sunulan-deger" not in caplog.text


def test_library_version_changes_when_only_photo_name_changes(
    client: TestClient, photos_dir: Path, auth_headers: dict
) -> None:
    # K1: dosya aynı, yalnız index'teki name düzeltiliyor -> version değişmeli.
    write_photo_files(photos_dir)
    write_photos_index(
        photos_dir,
        [{"kind": "recipe", "name": "Mercimek Çorbası", "path": "recipe_images/corba.webp"}],
    )
    first = client.get("/v1/library/manifest", headers=auth_headers).json()

    write_photos_index(
        photos_dir,
        [
            {
                "kind": "recipe",
                "name": "Mercimek Çorbası (Düzeltilmiş İsim)",
                "path": "recipe_images/corba.webp",
            }
        ],
    )
    second = client.get("/v1/library/manifest", headers=auth_headers).json()

    assert second["photos"][0]["name"] == "Mercimek Çorbası (Düzeltilmiş İsim)"
    # Foto dosyasının kendisi değişmedi: sha aynı, yalnız name değişti.
    assert second["photos"][0]["sha256"] == first["photos"][0]["sha256"]
    assert second["photos"][0]["path"] == first["photos"][0]["path"]
    assert second["library_version"] != first["library_version"]

    third = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert third["library_version"] == second["library_version"]


# --- favoriler + aktivite şablonları ------------------------------------------- #
def _canonical_digest(entries) -> str:
    if not entries:
        return hashlib.sha256(b"").hexdigest()
    payload = json.dumps(
        entries, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def test_manifest_favourites_valid_and_invalid_skipped(
    client: TestClient, favourites_file: Path, auth_headers: dict
) -> None:
    write_favourites(
        favourites_file,
        [
            {"kind": "meal", "name": "Balkabaklı Kek"},
            {"kind": "other", "name": "Yanlış Tür"},
            {"kind": "recipe", "name": "Mercimek Çorbası"},
            {"kind": "meal", "name": ""},
            {"kind": "meal"},
            {"name": "Türsüz"},
            {"kind": "recipe", "name": 123},
            "bogus-entry",
        ],
    )
    body = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert body["favourites"] == [
        {"kind": "meal", "name": "Balkabaklı Kek"},
        {"kind": "recipe", "name": "Mercimek Çorbası"},
    ]


def test_manifest_activity_templates_valid_and_invalid_skipped(
    client: TestClient, templates_file: Path, auth_headers: dict
) -> None:
    write_templates(
        templates_file,
        [
            {"name": "Yürüyüş", "typical_kcal": 450, "notes": "30 dk"},
            {"name": "Koşu", "typical_kcal": 612.5},
            {"name": "", "typical_kcal": 100, "notes": "isim yok"},
            {"name": "Metin Kcal", "typical_kcal": "450", "notes": ""},
            {"name": "Negatif", "typical_kcal": -5, "notes": ""},
            {"name": "Bool Kcal", "typical_kcal": True, "notes": ""},
            {"name": "Kcal Yok", "notes": ""},
            {"name": "Bozuk Not", "typical_kcal": 100, "notes": 123},
            "bogus-entry",
        ],
    )
    body = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert body["activity_templates"] == [
        {"name": "Yürüyüş", "typical_kcal": 450, "notes": "30 dk"},
        {"name": "Koşu", "typical_kcal": 612.5, "notes": ""},
    ]


def test_manifest_favourites_templates_missing_or_invalid_files_empty(
    client: TestClient,
    favourites_file: Path,
    templates_file: Path,
    auth_headers: dict,
) -> None:
    favourites_file.unlink()
    templates_file.unlink()
    body = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert body["favourites"] == []
    assert body["activity_templates"] == []

    favourites_file.write_text("{bozuk", encoding="utf-8")
    templates_file.write_text('{"templates": {"liste": "degil"}}', encoding="utf-8")
    response = client.get("/v1/library/manifest", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["favourites"] == []
    assert response.json()["activity_templates"] == []


def test_library_version_changes_when_only_favourites_change(
    client: TestClient,
    library_dir: Path,
    favourites_file: Path,
    auth_headers: dict,
) -> None:
    first = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert first["favourites"] == []

    write_favourites(
        favourites_file, [{"kind": "recipe", "name": "Mercimek Çorbası"}]
    )
    second = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert second["favourites"] == [
        {"kind": "recipe", "name": "Mercimek Çorbası"}
    ]
    assert second["library_version"] != first["library_version"]

    empty = _canonical_digest([])
    expected = hashlib.sha256(
        (
            f"{sha256_hex(library_dir / 'oltt-meals.csv')}:"
            f"{sha256_hex(library_dir / 'oltt-recipes.csv')}:{empty}:"
            f"{_canonical_digest(second['favourites'])}:{empty}"
        ).encode("utf-8")
    ).hexdigest()[:12]
    assert second["library_version"] == expected

    third = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert third["library_version"] == second["library_version"]


def test_library_version_changes_when_only_templates_change(
    client: TestClient,
    library_dir: Path,
    templates_file: Path,
    auth_headers: dict,
) -> None:
    first = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert first["activity_templates"] == []

    write_templates(
        templates_file,
        [{"name": "Yürüyüş", "typical_kcal": 450, "notes": "30 dk"}],
    )
    second = client.get("/v1/library/manifest", headers=auth_headers).json()
    assert second["activity_templates"] == [
        {"name": "Yürüyüş", "typical_kcal": 450, "notes": "30 dk"}
    ]
    assert second["library_version"] != first["library_version"]

    empty = _canonical_digest([])
    expected = hashlib.sha256(
        (
            f"{sha256_hex(library_dir / 'oltt-meals.csv')}:"
            f"{sha256_hex(library_dir / 'oltt-recipes.csv')}:{empty}:{empty}:"
            f"{_canonical_digest(second['activity_templates'])}"
        ).encode("utf-8")
    ).hexdigest()[:12]
    assert second["library_version"] == expected


# --- backup --------------------------------------------------------------------- #
def _stored_backup_files(backup_dir: Path) -> list[Path]:
    if not backup_dir.exists():
        return []
    return sorted(backup_dir.iterdir())


def test_backup_requires_auth(
    client: TestClient, backup_dir: Path, auth_headers: dict
) -> None:
    content = json.dumps({"exported_at": "2026-12-10T00:00:00Z"}).encode()
    response = client.post("/v1/backup", content=content)
    assert response.status_code == 401
    assert response.json() == {"error": "unauthorized"}
    assert response.headers.get("www-authenticate") == "Bearer"

    wrong = client.post(
        "/v1/backup",
        content=content,
        headers={"Authorization": "Bearer nope"},
    )
    assert wrong.status_code == 401
    assert _stored_backup_files(backup_dir) == []


@pytest.mark.parametrize(
    "content",
    [
        b"{bozuk-json",
        b"",
        b"[]",
        json.dumps({}).encode(),
        json.dumps({"exported_at": 123}).encode(),
        json.dumps({"exported_at": None}).encode(),
        json.dumps({"other": "2026-12-10"}).encode(),
    ],
)
def test_backup_bad_payload_400(
    client: TestClient, backup_dir: Path, auth_headers: dict, content: bytes
) -> None:
    response = client.post("/v1/backup", content=content, headers=auth_headers)
    assert response.status_code == 400
    assert response.json() == {"error": "bad_payload"}
    assert _stored_backup_files(backup_dir) == []


def test_backup_too_large_by_content_length_413(
    client: TestClient, backup_dir: Path, auth_headers: dict
) -> None:
    limit = ont_sync_app._BACKUP_MAX_BYTES
    content = json.dumps(
        {"exported_at": "2026-12-10T00:00:00Z", "data": "x" * limit}
    ).encode()
    assert len(content) > limit
    response = client.post("/v1/backup", content=content, headers=auth_headers)
    assert response.status_code == 413
    assert response.json() == {"error": "too_large"}
    assert _stored_backup_files(backup_dir) == []


def test_backup_too_large_while_streaming_413(
    client: TestClient, backup_dir: Path, auth_headers: dict
) -> None:
    limit = ont_sync_app._BACKUP_MAX_BYTES
    chunk = b"x" * (limit // 2 + 1024)

    def gen():
        yield b'{"exported_at":"2026-12-10T00:00:00Z","data":"' + chunk
        yield chunk + b'"}'

    response = client.post("/v1/backup", content=gen(), headers=auth_headers)
    assert response.status_code == 413
    assert response.json() == {"error": "too_large"}
    assert _stored_backup_files(backup_dir) == []


def test_backup_success_stores_exact_bytes(
    client: TestClient, backup_dir: Path, auth_headers: dict
) -> None:
    payload = {
        "exported_at": "2026-12-10T21:00:00Z",
        "days": {"2026-12-10": {"note": "gunluk kaydi"}},
    }
    content = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    response = client.post("/v1/backup", content=content, headers=auth_headers)
    assert response.status_code == 200
    assert response.headers.get("cache-control") == "private, no-store"
    body = response.json()
    assert set(body.keys()) == {"stored", "bytes"}
    assert re.fullmatch(r"backup-\d{14}Z\.json", body["stored"])
    assert body["bytes"] == len(content)

    stored_path = backup_dir / body["stored"]
    assert stored_path.read_bytes() == content
    assert stat.S_IMODE(backup_dir.stat().st_mode) == 0o700


def test_backup_log_contains_no_body_or_token(
    client: TestClient, backup_dir: Path, auth_headers: dict, caplog
) -> None:
    marker = "gunluk-hassas-isaret-xyz-123"
    content = json.dumps(
        {"exported_at": "2026-12-10T21:00:00Z", "note": marker}
    ).encode()

    with caplog.at_level(logging.INFO):
        response = client.post(
            "/v1/backup", content=content, headers=auth_headers
        )
    assert response.status_code == 200
    assert "/v1/backup" in caplog.text
    assert "200" in caplog.text
    assert marker not in caplog.text
    assert TEST_TOKEN not in caplog.text


def test_backup_get_method_not_allowed(
    client: TestClient, auth_headers: dict
) -> None:
    assert client.get("/v1/backup", headers=auth_headers).status_code == 405