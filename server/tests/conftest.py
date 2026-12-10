"""ont-sync testleri: gerçek dist/ dizinine bağımlı olmayan tmp_path fixture'ları."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

SERVER_DIR = Path(__file__).resolve().parents[1]
APP_PY = SERVER_DIR / "app.py"

_spec = importlib.util.spec_from_file_location("ont_sync_app", APP_PY)
assert _spec is not None and _spec.loader is not None
ont_sync_app = importlib.util.module_from_spec(_spec)
sys.modules["ont_sync_app"] = ont_sync_app  # dataclass çözümü için gerekli
_spec.loader.exec_module(ont_sync_app)

TEST_TOKEN = "test-token-for-unit-tests-only-0001"

MEALS_HEADER = (
    "name,brands,barcode,kcal_per_100g,carbs_per_100g,fat_per_100g,"
    "protein_per_100g,sugars_per_100g,saturated_fat_per_100g,fiber_per_100g,"
    "serving_size"
)
MEALS_ROWS = [
    "Ekmek (beyaz),,,276,50.13,3.22,9.41,,,4.32,25",
    "Pirinç,,,341,75.67,0.44,6.84,0,,3.46,60",
]

RECIPES_HEADER = (
    "recipe_name,recipe_description,recipe_servings,recipe_total_weight_g,"
    "recipe_tags,ingredient_name,ingredient_brands,ingredient_amount,"
    "ingredient_unit,ingredient_kcal_100,ingredient_carbs_100,"
    "ingredient_fat_100,ingredient_protein_100,ingredient_sugars_100,"
    "ingredient_sat_fat_100,ingredient_fiber_100"
)
# Pilav: 2 malzeme satırı, Çorba: 1 malzeme satırı -> tekil recipe_name = 2
RECIPES_ROWS = [
    'Pirinç Pilavı,Tereyağlı pilav,2,190,"pilav,tereyağlı",Pirinç,,60,g,341,75.67,0.44,6.84,0,,3.46',
    "Pirinç Pilavı,,,,,Tereyağı,,10,g,753,0.85,83.22,0.19,0.36,54.08,",
    "Mercimek Çorbası,Süzme çorba,4,800,,Mercimek,,100,g,352,60,1.5,25,0,,11",
]

FAKE_APK = b"PK\x03\x04fake-apk-content"
SECRET_APK = b"SECRET-APK-OUTSIDE-APK-DIR"

PHOTO_RECIPE_BYTES = b"RIFFfake-recipe-photo-bytes"
PHOTO_MEAL_BYTES = b"fake-jpeg-meal-photo-bytes"
SECRET_PHOTO = b"SECRET-PHOTO-OUTSIDE-PHOTOS-DIR"


def _write_library(library_dir: Path) -> None:
    library_dir.mkdir(parents=True, exist_ok=True)
    (library_dir / "oltt-meals.csv").write_text(
        "\n".join([MEALS_HEADER, *MEALS_ROWS]) + "\n", encoding="utf-8"
    )
    (library_dir / "oltt-recipes.csv").write_text(
        "\n".join([RECIPES_HEADER, *RECIPES_ROWS]) + "\n", encoding="utf-8"
    )


def make_client(
    library_dir: Path,
    apk_dir: Path,
    photos_dir: Path = None,
    favourites_file: Path = None,
    templates_file: Path = None,
    backup_dir: Path = None,
    **kwargs,
) -> TestClient:
    if photos_dir is None:
        photos_dir = library_dir.parent / "photos"
    if favourites_file is None:
        favourites_file = library_dir.parent / "data" / "favourites.json"
    if templates_file is None:
        templates_file = library_dir.parent / "data" / "activity-templates.json"
    if backup_dir is None:
        backup_dir = library_dir.parent / "backups"
    application = ont_sync_app.create_app(
        library_dir=library_dir,
        apk_dir=apk_dir,
        photos_dir=photos_dir,
        favourites_file=favourites_file,
        templates_file=templates_file,
        backup_dir=backup_dir,
        token=TEST_TOKEN,
        **kwargs,
    )
    return TestClient(application)

def write_json_list(path: Path, key: str, entries) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({key: entries}, ensure_ascii=False), encoding="utf-8"
    )


def write_favourites(favourites_file: Path, entries) -> None:
    write_json_list(favourites_file, "favourites", entries)


def write_templates(templates_file: Path, entries) -> None:
    write_json_list(templates_file, "templates", entries)


def write_photos_index(photos_dir: Path, entries) -> None:
    (photos_dir / "index.json").write_text(
        json.dumps({"photos": entries}, ensure_ascii=False), encoding="utf-8"
    )


def write_photo_files(photos_dir: Path) -> None:
    (photos_dir / "recipe_images").mkdir(parents=True, exist_ok=True)
    (photos_dir / "meal_images").mkdir(parents=True, exist_ok=True)
    (photos_dir / "recipe_images" / "corba.webp").write_bytes(PHOTO_RECIPE_BYTES)
    (photos_dir / "meal_images" / "kek.jpg").write_bytes(PHOTO_MEAL_BYTES)


@pytest.fixture()
def library_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "dist"
    _write_library(directory)
    return directory


@pytest.fixture()
def apk_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "apk"
    (directory / "sub").mkdir(parents=True)
    (directory / "app.apk").write_bytes(FAKE_APK)
    (directory / "sub" / "inner.apk").write_bytes(b"INNER-APK")
    (directory / "notes.txt").write_bytes(b"not an apk")
    # APK dizini dışında, traversal ile ulaşılmaya çalışılacak gizli dosya
    (tmp_path / "secret.apk").write_bytes(SECRET_APK)
    (tmp_path / "app.py").write_text("# secret source\n", encoding="utf-8")
    return directory


@pytest.fixture()
def photos_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "photos"
    (directory / "recipe_images").mkdir(parents=True)
    (directory / "meal_images").mkdir()
    return directory


@pytest.fixture()
def favourites_file(tmp_path: Path) -> Path:
    path = tmp_path / "data" / "favourites.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"favourites": []}), encoding="utf-8")
    return path


@pytest.fixture()
def templates_file(tmp_path: Path) -> Path:
    path = tmp_path / "data" / "activity-templates.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"templates": []}), encoding="utf-8")
    return path


@pytest.fixture()
def backup_dir(tmp_path: Path) -> Path:
    # Kasten yaratılmaz; endpoint'in dizini yaratması (0700) testle doğrulanır.
    return tmp_path / "backups"


@pytest.fixture()
def client(
    library_dir: Path,
    apk_dir: Path,
    photos_dir: Path,
    favourites_file: Path,
    templates_file: Path,
    backup_dir: Path,
) -> TestClient:
    return make_client(
        library_dir,
        apk_dir,
        photos_dir=photos_dir,
        favourites_file=favourites_file,
        templates_file=templates_file,
        backup_dir=backup_dir,
    )


@pytest.fixture()
def auth_headers() -> dict:
    return {"Authorization": f"Bearer {TEST_TOKEN}"}