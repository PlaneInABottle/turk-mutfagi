#!/usr/bin/env python3
"""Kanonik liste kurallarını denetler.

- Aynı isim iki kez geçmesin.
- Kesim/çeşit bazlı kayıt olmasın (bel, sırt, kol, but, bonfile, kontrfile, pirzola...).
- Toplam kayıt sayısı makul kalsın (<= 150).
- Tarif malzemeleri data/reference/ingredients.csv içinde olsun.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUSTOM = ROOT / "data" / "curated" / "custom-foods.csv"
RECIPES = ROOT / "data" / "curated" / "recipes.csv"
INGREDIENTS = ROOT / "data" / "reference" / "ingredients.csv"

FORBIDDEN = [
    "bel", "sırt", "kol", "but", "bonfile", "kontrfile", "pirzola",
    "osmancık", "tuzsuz", "çeşidi", "tip 550", "tip 650",
]


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    with CUSTOM.open(encoding="utf-8", newline="") as fh:
        custom = list(csv.DictReader(fh))
    with RECIPES.open(encoding="utf-8", newline="") as fh:
        recipe_rows = list(csv.DictReader(fh))
    with INGREDIENTS.open(encoding="utf-8", newline="") as fh:
        ingredients = {row["ingredient_code"] for row in csv.DictReader(fh)}

    names = [row["name"].strip() for row in custom]
    if len(names) != len(set(names)):
        errors.append("custom-foods.csv: aynı isim birden fazla kez var")

    barcodes = [(row.get("barcode") or "").strip() for row in custom]
    barcodes = [b for b in barcodes if b]
    if len(barcodes) != len(set(barcodes)):
        errors.append("custom-foods.csv: aynı barkod birden fazla kez var")

    recipe_names = []
    for row in recipe_rows:
        name = (row.get("recipe_name") or "").strip()
        if name and name not in recipe_names:
            recipe_names.append(name)
        code = (row.get("ingredient_code") or "").strip()
        if code not in ingredients:
            errors.append(f"{name}: malzeme kodu ingredients.csv'de yok: {code}")

    if len(set(recipe_names)) != len(recipe_names):
        errors.append("recipes.csv: aynı tarif adı birden fazla kez var")

    total = len(custom) + len(recipe_names)
    if total > 150:
        warnings.append(f"Toplam kayıt {total}; 150'yi geçmiş. Yeni kayıt eklemeden önce gerçekten farklı mı kontrol et.")

    for name in names + recipe_names:
        lowered = name.lower()
        for word in FORBIDDEN:
            if re.search(rf"(?<!\w){re.escape(word)}(?!\w)", lowered):
                errors.append(f"Yasaklı varyant ifadesi: '{name}' içinde '{word}'")

    print(f"Custom food: {len(custom)}")
    print(f"Tarif: {len(recipe_names)}")
    print(f"Toplam: {total}")
    if errors:
        print("\nHATALAR:")
        for error in errors:
            print(" -", error)
        return 1
    if warnings:
        print("\nUYARILAR:")
        for warning in warnings:
            print(" -", warning)
    print("Kanonik kurallar: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())