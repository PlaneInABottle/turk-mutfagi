#!/usr/bin/env python3
"""Türk mutfağı tariflerini OpenNutriTracker içe aktarma CSV'lerine çevirir.

Girdi:
  data/reference/ingredients.csv   (63 jenerik malzeme, 100 g başına değerler)
  data/curated/recipes.csv         (tarif tanımları; bir satır = bir malzeme)
  data/curated/custom-foods.csv    (tek başına yenilen temel besinler)

Çıktı:
  dist/oltt-meals.csv              (OLT "Örnek yemekler" / custom food CSV'si)
  dist/oltt-recipes.csv            (OLT "Tarifler" CSV'si)
  dist/recipe-summary.csv          (kontrol için 100 g ve porsiyon özeti)

Kullanım:
  python3 scripts/build.py
  python3 scripts/build.py --strict   # uyarıları da hata say
"""
from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
INGREDIENTS = ROOT / "data" / "reference" / "ingredients.csv"
RECIPES = ROOT / "data" / "curated" / "recipes.csv"
CUSTOM = ROOT / "data" / "curated" / "custom-foods.csv"
DIST = ROOT / "dist"

MICRO_COLUMNS = [
    "monounsaturated_fat_per_100g", "polyunsaturated_fat_per_100g",
    "trans_fat_per_100g", "cholesterol_per_100g", "sodium_per_100g",
    "potassium_per_100g", "magnesium_per_100g", "calcium_per_100g",
    "iron_per_100g", "zinc_per_100g", "phosphorus_per_100g",
    "vitamin_a_per_100g", "vitamin_c_per_100g", "vitamin_d_per_100g",
    "vitamin_b6_per_100g", "vitamin_b12_per_100g", "niacin_per_100g",
]

MEAL_COLUMNS = [
    "name", "brands", "barcode", "kcal_per_100g", "carbs_per_100g",
    "fat_per_100g", "protein_per_100g", "sugars_per_100g",
    "saturated_fat_per_100g", "fiber_per_100g", "serving_size",
] + MICRO_COLUMNS

RECIPE_COLUMNS = [
    "recipe_name", "recipe_description", "recipe_servings",
    "recipe_total_weight_g", "recipe_tags", "ingredient_name",
    "ingredient_brands", "ingredient_amount", "ingredient_unit",
    "ingredient_kcal_100", "ingredient_carbs_100", "ingredient_fat_100",
    "ingredient_protein_100", "ingredient_sugars_100",
    "ingredient_sat_fat_100", "ingredient_fiber_100",
]

NUTRIENTS = [
    ("kcal", "kcal_per_100g"),
    ("carbs", "carbs_per_100g"),
    ("fat", "fat_per_100g"),
    ("protein", "protein_per_100g"),
    ("sugars", "sugars_per_100g"),
    ("satfat", "saturated_fat_per_100g"),
    ("fiber", "fiber_per_100g"),
]


def num(value: Optional[str]) -> Optional[float]:
    if value is None:
        return None
    value = str(value).strip().replace(",", ".")
    if value == "":
        return None
    return float(value)


def fmt(value: Optional[float]) -> str:
    if value is None:
        return ""
    return f"{value:.2f}".rstrip("0").rstrip(".")


def load_ingredients() -> dict[str, dict]:
    foods: dict[str, dict] = {}
    with INGREDIENTS.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            code = (row.get("ingredient_code") or "").strip()
            if not code:
                raise ValueError("ingredients.csv: ingredient_code boş satır var")
            foods[code] = row
    return foods


@dataclass
class Ingredient:
    code: str
    name: str
    amount_g: float


@dataclass
class Recipe:
    name: str
    cooked_weight_g: float
    servings: int
    tags: str
    description: str
    ingredients: list[Ingredient] = field(default_factory=list)
    totals: dict[str, float] = field(default_factory=dict)
    has: dict[str, bool] = field(default_factory=dict)

    def per_100(self, key: str) -> Optional[float]:
        if not self.has.get(key):
            return None
        return self.totals[key] * 100.0 / self.cooked_weight_g

    @property
    def serving_g(self) -> float:
        return self.cooked_weight_g / self.servings


def load_recipes() -> list[Recipe]:
    recipes: dict[str, Recipe] = {}
    order: list[str] = []
    current_name = ""
    with RECIPES.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            name = (row.get("recipe_name") or "").strip() or current_name
            if not name:
                raise ValueError("recipes.csv: recipe_name boş satır var")
            current_name = name
            if name not in recipes:
                cooked = num(row.get("cooked_weight_g"))
                servings = num(row.get("servings"))
                if cooked is None or cooked <= 0:
                    raise ValueError(f"{name}: cooked_weight_g zorunlu ve pozitif olmalı")
                if servings is None or servings <= 0:
                    raise ValueError(f"{name}: servings zorunlu ve pozitif olmalı")
                recipes[name] = Recipe(
                    name=name,
                    cooked_weight_g=cooked,
                    servings=int(servings),
                    tags=(row.get("tags") or "").strip(),
                    description=(row.get("description") or "").strip(),
                )
                order.append(name)
            recipe = recipes[name]
            code = (row.get("ingredient_code") or "").strip()
            amount = num(row.get("ingredient_amount_g"))
            if not code:
                raise ValueError(f"{name}: ingredient_code boş")
            if amount is None or amount <= 0:
                raise ValueError(f"{name}/{code}: ingredient_amount_g pozitif olmalı")
            recipe.ingredients.append(
                Ingredient(
                    code=code,
                    name=(row.get("ingredient_name") or code).strip(),
                    amount_g=amount,
                )
            )
    return [recipes[name] for name in order]


def compute(recipe: Recipe, foods: dict[str, dict]) -> list[str]:
    warnings: list[str] = []
    totals = {key: 0.0 for key, _ in NUTRIENTS}
    has = {key: False for key, _ in NUTRIENTS}

    seen: set[str] = set()
    for ing in recipe.ingredients:
        if ing.code in seen:
            warnings.append(f"{recipe.name}: {ing.code} iki kez geçiyor; miktarları birleştirmeyi düşün.")
        seen.add(ing.code)
        row = foods.get(ing.code)
        if row is None:
            raise ValueError(f"{recipe.name}: TürKomp kodu bulunamadı: {ing.code}")
        ratio = ing.amount_g / 100.0
        for key, column in NUTRIENTS:
            value = num(row.get(column))
            if value is not None:
                totals[key] += value * ratio
                has[key] = True

    recipe.totals = totals
    recipe.has = has

    amount_sum = sum(i.amount_g for i in recipe.ingredients)
    if amount_sum > recipe.cooked_weight_g * 1.5:
        warnings.append(
            f"{recipe.name}: malzeme toplamı {amount_sum:.0f} g, pişmiş ağırlık "
            f"{recipe.cooked_weight_g:.0f} g; su/pişme kaybı için fazla yüksek olabilir."
        )

    for key in ("carbs", "fat", "protein"):
        value = recipe.per_100(key)
        if value is not None and value > 100.0:
            raise ValueError(f"{recipe.name}: 100 g başına {key} {value:.1f} g > 100 g")

    kcal = recipe.per_100("kcal")
    if kcal and kcal > 0:
        calc = (
            (recipe.per_100("carbs") or 0) * 4
            + (recipe.per_100("fat") or 0) * 9
            + (recipe.per_100("protein") or 0) * 4
        )
        diff = (calc - kcal) / kcal * 100.0
        if abs(diff) > 30.0:
            warnings.append(
                f"{recipe.name}: 4/9/4 ile hesaplanan enerji {calc:.0f} kcal, "
                f"etikette {kcal:.0f} kcal (%{diff:+.0f}); lif/alkol/şeker alkolü olabilir."
            )
    return warnings


def write_meals(custom_foods: list[dict]) -> None:
    DIST.mkdir(exist_ok=True)
    path = DIST / "oltt-meals.csv"
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(MEAL_COLUMNS)
        for row in custom_foods:
            writer.writerow([
                row["name"], row.get("brands", ""), row.get("barcode", ""), row["kcal_per_100g"], row["carbs_per_100g"],
                row["fat_per_100g"], row["protein_per_100g"],
                row.get("sugars_per_100g", ""), row.get("saturated_fat_per_100g", ""),
                row.get("fiber_per_100g", ""), row.get("serving_size_g", ""),
            ] + [row.get(col, "") for col in MICRO_COLUMNS])


def write_recipes(recipes: list[Recipe], foods: dict[str, dict]) -> None:
    DIST.mkdir(exist_ok=True)
    path = DIST / "oltt-recipes.csv"
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(RECIPE_COLUMNS)
        for recipe in recipes:
            for index, ing in enumerate(recipe.ingredients):
                first = index == 0
                source = foods[ing.code]
                writer.writerow([
                    recipe.name,
                    recipe.description if first else "",
                    recipe.servings if first else "",
                    fmt(recipe.cooked_weight_g) if first else "",
                    recipe.tags if first else "",
                    ing.name,
                    "",
                    fmt(ing.amount_g),
                    "g",
                    fmt(num(source.get("kcal_per_100g"))),
                    fmt(num(source.get("carbs_per_100g"))),
                    fmt(num(source.get("fat_per_100g"))),
                    fmt(num(source.get("protein_per_100g"))),
                    fmt(num(source.get("sugars_per_100g"))),
                    fmt(num(source.get("saturated_fat_per_100g"))),
                    fmt(num(source.get("fiber_per_100g"))),
                ])


def write_summary(recipes: list[Recipe]) -> None:
    path = DIST / "recipe-summary.csv"
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow([
            "recipe_name", "servings", "serving_g", "cooked_weight_g",
            "kcal_100g", "carbs_100g", "fat_100g", "protein_100g", "fiber_100g",
            "kcal_per_serving",
        ])
        for recipe in recipes:
            writer.writerow([
                recipe.name, recipe.servings, fmt(recipe.serving_g),
                fmt(recipe.cooked_weight_g), fmt(recipe.per_100("kcal")),
                fmt(recipe.per_100("carbs")), fmt(recipe.per_100("fat")),
                fmt(recipe.per_100("protein")), fmt(recipe.per_100("fiber")),
                fmt((recipe.per_100("kcal") or 0) * recipe.serving_g / 100.0),
            ])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true", help="uyarıları da hata say")
    args = parser.parse_args()

    foods = load_ingredients()
    recipes = load_recipes()
    all_warnings: list[str] = []
    for recipe in recipes:
        all_warnings.extend(compute(recipe, foods))

    with CUSTOM.open(encoding="utf-8", newline="") as fh:
        custom_foods = list(csv.DictReader(fh))
    names = [row["name"].strip() for row in custom_foods]
    if len(names) != len(set(names)):
        raise ValueError("custom-foods.csv: tekrarlanan isim var")

    write_meals(custom_foods)
    write_recipes(recipes, foods)
    write_summary(recipes)

    print(f"Genel malzeme: {len(foods)}")
    print(f"Custom food: {len(custom_foods)} -> dist/oltt-meals.csv")
    print(f"Tarif: {len(recipes)} -> dist/oltt-recipes.csv")
    print("Özet: dist/recipe-summary.csv")
    if all_warnings:
        print(f"\nUyarılar ({len(all_warnings)}):")
        for warning in all_warnings:
            print(" -", warning)
        if args.strict:
            return 1
    else:
        print("Uyarı yok.")
    return 0


if __name__ == "__main__":
    sys.exit(main())