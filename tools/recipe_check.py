#!/usr/bin/env python3
"""Check the recipe files, the catalogue and the site settings.

Usage:
    python3 tools/recipe_check.py [--root DIR]

The rules are the contract docs/reference/recipe-format.md, and each message
ends with the id of the rule it enforces. The tool itself is described in
docs/components/recipe-checker.md.

Standard library only (Python 3.11+), like the docs checker: the build, CI
and the Claude Code hooks all run it without installing anything (ADR 0006).
"""
from __future__ import annotations

import argparse
import datetime
import math
import re
import sys
import tomllib
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from urllib.parse import urlsplit

SETTINGS = "site.toml"
CATALOGUE = "catalogue"
FOOD_TABLES = "food-tables"  # the catalogue file of the food tables
STORES = "stores"  # the catalogue file of the stores and their shelves
RECIPES = "recipes"
RECIPE_FILE = "recipe.toml"

# \Z, not $: $ also matches before a new line at the end, and "soup\n" is no id.
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\Z")
ID_FORM = "must be lower-case ASCII: letters, digits and single hyphens"
LANGUAGE_RE = re.compile(r"^[a-z]{2,3}\Z")
DIMENSIONS = ("volume", "mass", "count")
PHOTO_TYPES = (".jpg", ".jpeg", ".png", ".webp")
RECIPE_KEYS = {"original_language", "servings", "active_minutes", "total_minutes", "tags", "photos",
               "source", "title", "description", "groups", "ingredients", "steps", "notes"}
# The key of a step's times (RF-39). A language code has two or three letters, so it can never be one.
STEP_TIMES = "minutes"
# The figures an ingredient has for 100 g of its food, each with its unit. The list is closed
# (RF-30): no other figure of a food table is committed (ADR 0017).
FIGURES = {
    "energy_kj": "kJ", "energy_kcal": "kcal",
    "fat": "g", "saturated_fat": "g", "carbohydrate": "g", "sugars": "g", "fibre": "g", "protein": "g", "salt": "g",
    "vitamin_a": "µg RAE", "vitamin_d": "µg", "vitamin_b12": "µg", "vitamin_c": "mg", "folate": "µg",
    "calcium": "mg", "iron": "mg", "potassium": "mg",
}
# What a gram gives in kJ, by the factors of a food label: the two Nordic tables work their energy out so.
ENERGY = {"fat": 37, "carbohydrate": 17, "protein": 17, "fibre": 8}
KJ_PER_KCAL = 4.184
# How far figures may stray and still be one food's (RF-31). Each table works its energy out in its
# own way, and rounds: the tolerances were set so that nearly all of the three tables' own foods pass. They catch
# a decimal mark in the wrong place, not a wrong last digit.
ENERGIES_AGREE = (0.05, 10)  # kJ against kcal: a twentieth of the kJ, or 10 kJ where that is more
ENERGY_FITS = (0.25, 100)  # kJ against what the grams give: a quarter of the larger, or 100 kJ where that is more
SATURATED_OVER_FAT = 0.5  # grams: a trace of saturated fat stands beside a fat rounded to 0
SUGARS_OVER_CARBOHYDRATE = 2  # grams: a table may measure the two apart
# The measures an ingredient may have a weight for. A spoon has none of its own: every volume
# follows from the decilitre by the unit's factor (ADR 0017).
WEIGHTS = ("dl", "pcs")
WEIGHED_BY = ("table", "scale")
TABLE_FIELDS = ("name", "address", "licence", "licence_address", "licence_read", "credit", "edition")
PIECES = ("eaten", "whole")
# Where a store's shelves come from, and the fields that go with each: those it needs, and those
# it may have. A chain's application is no source, and neither is a map or a photo (ADR 0020).
SHELVES_FROM = {
    "walk": ((), ()),
    "site": (("address", "terms_read"), ("credit",)),
}
SITE_FIELDS = SHELVES_FROM["site"][0] + SHELVES_FROM["site"][1]
STORE_KEYS = ("name", "checked", "from", *SITE_FIELDS, "walk", "shelves")
# A shelf is a label on a sign or on the store's site, such as 12 or B4. ADR 0020 has the list show it in front of each
# line, so it stays short (RF-37).
MAX_SHELF = 12
ONE_LINE = "on one line, with no space at either end and no character that a page does not show"
SHELF_FORM = f"must be 1 to {MAX_SHELF} characters {ONE_LINE}"
A_DATE = "must be a date, such as 2026-12-22"
# Each kind of source: the fields it needs, the fields it may have, and what the message calls it.
SOURCES = {
    "own": ((), (), "a recipe of your own"),
    "person": ((), ("name",), "a recipe from a person"),
    "book": (("title", "author"), (), "a book"),
    "web": (("url",), ("title",), "a web recipe"),
}


@dataclass(order=True)
class Problem:
    path: str
    line: int
    message: str

    def render(self) -> str:
        return f"{self.path}:{self.line}: {self.message}"


@dataclass
class Collection:
    """What the files hold, as parsed. Only a collection without problems is fit to build from."""
    languages: list[str] = field(default_factory=list)
    address: str | None = None  # where the site is published, when the settings say
    application: str | None = None  # where the Android application is, when the settings say (ADR 0022)
    max_photo_kb: int | None = None
    sections: dict[str, dict] = field(default_factory=dict)
    tags: dict[str, dict] = field(default_factory=dict)
    units: dict[str, dict] = field(default_factory=dict)
    food_tables: dict[str, dict] = field(default_factory=dict)  # where the figures come from (ADR 0017)
    ingredients: dict[str, dict] = field(default_factory=dict)
    stores: dict[str, dict] = field(default_factory=dict)  # each with its walk and its shelves (ADR 0020)
    recipes: dict[str, dict] = field(default_factory=dict)  # by slug


@dataclass
class TomlFile:
    rel: str
    text: str
    data: dict

    def find(self, pattern: str, nth: int = 1, before: int | None = None) -> int | None:
        """The number of the nth line that matches, looking only above the line `before`."""
        seen = 0
        for number, line in enumerate(self.text.splitlines()[:None if before is None else before - 1], start=1):
            if re.match(pattern, line):
                seen += 1
                if seen == nth:
                    return number
        return None

    def key_line(self, key: str) -> int:
        """Where a key is set, or 1: tomllib keeps no positions, so the text is searched.

        A table's header comes first, then `key =` above the first table, then
        `key =` anywhere. That order keeps a recipe's `[title]` apart from the
        `title =` of its source.
        """
        k = re.escape(key)
        header = self.find(rf"\s*\[\[?{k}\]\]?\s*(?:#.*)?$")
        first_table = self.find(r"\s*\[\[?[\w.\"'-]+\]\]?\s*(?:#.*)?$")
        return header or self.find(rf"\s*{k}\s*=", before=first_table) or self.find(rf"\s*{k}\s*=") or 1

    def within(self, key: str, inner: str) -> int:
        """Where `inner =` is set under the entry `key`, in its table or in one below it. The entry's line otherwise.

        Two stores each have a `walk`, and a shelf for the same ingredient, so
        the first `inner =` of the file may be another entry's.
        """
        start = self.key_line(key)
        own = re.compile(rf"\s*\[\[?\s*[\"']?{re.escape(key)}[\"']?\s*[.\]]")
        for number, line in enumerate(self.text.splitlines()[start:], start=start + 1):
            if re.match(r"\s*\[", line) and not own.match(line):
                break  # the next entry's header
            if re.match(rf"\s*[\"']?{re.escape(inner)}[\"']?\s*=", line):
                return number
        return start

    def item_line(self, key: str, index: int) -> int:
        """Where the index-th `[[key]]` table starts, or where an inline list is set."""
        return self.find(rf"\s*\[\[{re.escape(key)}\]\]", index) or self.key_line(key)


def is_number(value: object, whole: bool = False) -> bool:
    """A number above zero. TOML also has true, inf and nan, which are none."""
    if isinstance(value, bool) or not isinstance(value, int if whole else (int, float)):
        return False
    try:
        return math.isfinite(value) and value > 0
    except OverflowError:  # a whole number too large for any page to show
        return False


def is_figure(value: object) -> bool:
    """A number, zero or above: a food may hold none of a nutrient."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value) and value >= 0
    except OverflowError:  # a whole number too large for any food to hold, as in is_number()
        return False


def plain(value: float) -> str:
    """A figure as a message names it: 266, not 266.0000001."""
    return f"{round(value, 2):g}"


# How a page writes a quantity. The build script shows a quantity with these,
# and the check refuses one they would show as 0, so the rounding stands once.
def hundredths(value: float) -> int:
    """A quantity in hundredths, rounded as a page rounds it: an exact tie goes up (RF-21)."""
    return math.floor(Fraction(value) * 100 + Fraction(1, 2))


def number(value: float, mark: str) -> str:
    """A quantity as a page shows it: at most two decimals, no trailing zeros (RF-21).

    number() in site/static/shopping-list.js writes the same, and a recipe
    page shows both. So an exact tie goes up, 0.625 to 0.63, where Python's
    own rounding would write 0.62. An amount above zero is never written as
    0: a recipe scaled far down still needs a little of it, so it is written
    as the smallest amount two decimals hold. tests/numbers.json holds the
    two functions together.
    """
    shown = hundredths(value)
    if value > 0 and not shown:
        shown = 1
    return f"{shown // 100}.{shown % 100:02d}".rstrip("0").rstrip(".").replace(".", mark)


def shown_as(units: dict, quantity: float, unit: str, language: str) -> tuple[float, str]:
    """The quantity in the unit the language shows it in, and that unit's id (RF-20)."""
    other = units[unit].get("show_as", {}).get(language)
    if not other:
        return quantity, unit
    return quantity * units[unit]["factor"] / units[other]["factor"], other


def is_link(value: str) -> bool:
    """The address of a web recipe (RF-12), which the build reads the host's name from."""
    if not re.match(r"^https?://\S+\Z", value):
        return False
    try:
        return bool(urlsplit(value).hostname)
    except ValueError:  # such as an IPv6 address cut short
        return False


def is_secure_link(value: object) -> bool:
    """An address that a page may send a reader to for a file to install (RF-40): https, and one address."""
    return isinstance(value, str) and value.startswith("https://") and is_link(value)


def is_address(value: object) -> bool:
    """The address a site is published at (RF-22): a page's own address is this and a relative path."""
    if not isinstance(value, str) or any(c.isspace() for c in value):
        return False
    try:
        url = urlsplit(value)
        host = url.hostname
    except ValueError:  # such as an IPv6 address cut short
        return False
    return url.scheme == "https" and bool(host) and url.path.endswith("/") and not url.query and not url.fragment \
        and "?" not in value and "#" not in value


def is_date(value: object) -> bool:
    """A day, not a moment: TOML reads a date with a time as another type."""
    return isinstance(value, datetime.date) and not isinstance(value, datetime.datetime)


def one_line(value: object) -> bool:
    """A text that a page can write on one line: not empty, with no space at either end.

    isprintable() refuses a new line, a tab and a character that shows nothing, such as a
    zero-width space, which would make two labels look the same.
    """
    return isinstance(value, str) and bool(value) and value.isprintable() and value == value.strip()


def is_shelf(value: object) -> bool:
    """A shelf's label, in the form the list has room for (RF-37)."""
    return one_line(value) and len(value) <= MAX_SHELF


def known(value: object, table: dict | tuple) -> bool:
    """Whether a value names an entry. A list or a table where an id belongs names none."""
    return isinstance(value, str) and value in table


def quoted(values: tuple[str, ...]) -> list[str]:
    """Values as a file writes them, for a message that lists what a key may be."""
    return [f'"{value}"' for value in values]


class Checker:
    def __init__(self, root: Path):
        self.root = root
        self.problems: list[Problem] = []
        self.c = Collection()

    def error(self, path: str, line: int, message: str) -> None:
        self.problems.append(Problem(path, line, message))

    def read(self, rel: str) -> TomlFile | None:
        path = self.root / rel
        if not path.is_file():
            self.error(rel, 1, "the file is missing (RF-17)")
            return None
        try:
            text = path.read_text(encoding="utf-8")
            return TomlFile(rel, text, tomllib.loads(text))
        except UnicodeDecodeError:
            self.error(rel, 1, "not UTF-8 text (RF-17)")
        except tomllib.TOMLDecodeError as exc:
            where = re.search(r"\s*\(at line (\d+), column \d+\)", str(exc))
            line = int(where.group(1)) if where else 1
            reason = str(exc)[:where.start()] if where else str(exc)
            self.error(rel, line, f"not valid TOML: {reason} (RF-17)")
        except ValueError as exc:  # a number of more digits than Python reads
            self.error(rel, 1, f"not valid TOML: {str(exc).split(':')[0]} (RF-17)")
        return None

    def unknown_keys(self, f: TomlFile, line: int | None, what: str, table: dict, known: set[str] | tuple[str, ...],
                     rule: str = "RF-17") -> None:
        for key in table:
            if key not in known:
                self.error(f.rel, f.key_line(key) if line is None else line, f"{what}unknown key '{key}' ({rule})")

    def texts(self, f: TomlFile, line: int, what: str, value: object) -> None:
        """A text has one entry for each site language, and for no other."""
        if not isinstance(value, dict):
            self.error(f.rel, line, f"{what}: must hold one text per site language (RF-3)")
            return
        for language in self.c.languages:
            if language not in value:
                self.error(f.rel, line, f"{what}: no text for '{language}' (RF-3)")
            elif not isinstance(value[language], str) or not value[language].strip():
                self.error(f.rel, line, f"{what}: the text for '{language}' is empty (RF-3)")
        for key in value:
            if key not in self.c.languages:
                self.error(f.rel, line, f"{what}: '{key}' is not a site language (RF-3)")

    # Settings ---------------------------------------------------------------
    def settings(self) -> bool:
        """Read site.toml. False when the languages are unknown, so nothing else can be checked."""
        f = self.read(SETTINGS)
        if f is None:
            return False
        self.unknown_keys(f, None, "", f.data, ("languages", "address", "application", "photos"))
        line = f.key_line("languages")
        languages = f.data.get("languages")
        ok = isinstance(languages, list) and bool(languages)
        if not ok:
            self.error(f.rel, line, "languages must list at least one language code (RF-1)")
        for i, code in enumerate(languages if ok else []):
            if not isinstance(code, str) or not LANGUAGE_RE.match(code):
                self.error(f.rel, line, f"languages: {code!r} is not a code of two or three lower-case letters (RF-1)")
                ok = False
            elif code in languages[:i]:
                self.error(f.rel, line, f"languages: '{code}' is listed twice (RF-1)")
                ok = False
        if "address" in f.data:
            if is_address(f.data["address"]):
                self.c.address = f.data["address"]
            else:
                self.error(f.rel, f.key_line("address"),
                           "address must be one https:// address that ends in /, with no query, fragment or space (RF-22)")
        if "application" in f.data:
            if is_secure_link(f.data["application"]):
                self.c.application = f.data["application"]
            else:
                self.error(f.rel, f.key_line("application"), "application must be one https:// address, with no space (RF-40)")
        photos = f.data.get("photos")
        photos = photos if isinstance(photos, dict) else {}
        self.unknown_keys(f, None, "photos: ", photos, ("max_kb",))
        if is_number(photos.get("max_kb"), whole=True):
            self.c.max_photo_kb = photos["max_kb"]
        else:
            self.error(f.rel, f.key_line("max_kb"), "photos.max_kb must be a whole number above zero (RF-16)")
        if ok:
            self.c.languages = list(languages)
        return ok

    # Catalogue --------------------------------------------------------------
    def entries(self, name: str, known: tuple[str, ...]) -> tuple[TomlFile | None, dict[str, dict]]:
        """A catalogue file's entries: each a table under its id."""
        f = self.read(f"{CATALOGUE}/{name}.toml")
        found = {}
        for key, entry in (f.data if f else {}).items():
            line = f.key_line(key)
            if not ID_RE.match(key):
                self.error(f.rel, line, f"the id {key!r} {ID_FORM} (RF-2)")
            if not isinstance(entry, dict):
                self.error(f.rel, line, f"{key}: must be a table (RF-17)")
                continue
            self.unknown_keys(f, line, f"{key}: ", entry, known)
            found[key] = entry
        return f, found

    def named(self, f: TomlFile, key: str, entry: dict, field_name: str, rule: str) -> None:
        if field_name not in entry:
            self.error(f.rel, f.key_line(key), f"{key}: no {field_name} ({rule})")
        else:
            self.texts(f, f.key_line(key), f"{key}: {field_name}", entry[field_name])

    def catalogue(self) -> None:
        for name in ("sections", "tags"):
            f, found = self.entries(name, ("name",))
            for key, entry in found.items():
                self.named(f, key, entry, "name", "RF-4")
            setattr(self.c, name, found)

        f, self.c.units = self.entries("units", ("dimension", "factor", "label", "show_as"))
        for key, unit in self.c.units.items():
            line = f.key_line(key)
            if not known(unit.get("dimension"), DIMENSIONS):
                self.error(f.rel, line, f"{key}: dimension must be one of {', '.join(DIMENSIONS)} (RF-6)")
            if not is_number(unit.get("factor")):
                self.error(f.rel, line, f"{key}: factor must be a number above zero (RF-6)")
            self.named(f, key, unit, "label", "RF-6")
        for key, unit in self.c.units.items():
            self.show_as(f, key, unit)

        self.food_tables()

        f, self.c.ingredients = self.entries("ingredients", ("name", "section", "staple", "food", "per_100g", "weights"))
        for key, ingredient in self.c.ingredients.items():
            line = f.key_line(key)
            self.named(f, key, ingredient, "name", "RF-5")
            if "section" not in ingredient:
                self.error(f.rel, line, f"{key}: no section (RF-5)")
            elif not known(ingredient["section"], self.c.sections):
                self.error(f.rel, line, f"{key}: section '{ingredient['section']}' is not in {CATALOGUE}/sections.toml (RF-5)")
            if not isinstance(ingredient.get("staple", False), bool):
                self.error(f.rel, line, f"{key}: staple must be true or false (RF-5)")
            self.figures(f, line, key, ingredient)
            self.weights(f, line, key, ingredient)

        self.stores()  # after the ingredients, which a store's shelves name

    def food_tables(self) -> None:
        """The food tables the figures come from: each says how it is named and under which licence (ADR 0017)."""
        f, self.c.food_tables = self.entries(FOOD_TABLES, (*TABLE_FIELDS, "pieces"))
        for key, table in self.c.food_tables.items():
            line = f.key_line(key)
            for name in TABLE_FIELDS:
                value = table.get(name)
                if name not in table:
                    self.error(f.rel, line, f"{key}: no {name} (RF-28)")
                elif name == "licence_read":
                    if not is_date(value):
                        self.error(f.rel, line, f"{key}: licence_read {A_DATE} (RF-28)")
                elif not isinstance(value, str) or not value.strip():
                    self.error(f.rel, line, f"{key}: {name} is empty (RF-28)")
                elif name.endswith("address") and not is_link(value):
                    self.error(f.rel, line, f"{key}: {name} must be one web address that starts with http:// or https:// (RF-28)")
            if "pieces" in table and not known(table["pieces"], PIECES):
                self.error(f.rel, line, f"{key}: pieces must be {' or '.join(quoted(PIECES))} (RF-28)")

    def figures(self, f: TomlFile, line: int, key: str, ingredient: dict) -> None:
        """An ingredient's food and its figures for 100 g: all of them or none (RF-29 to RF-31)."""
        if ("food" in ingredient) != ("per_100g" in ingredient):
            self.error(f.rel, line, f"{key}: food and per_100g go together (RF-29)")
        if "food" in ingredient:
            food = ingredient["food"]
            if not isinstance(food, dict):
                self.error(f.rel, line, f"{key}: food must name a food table and the food's id in it (RF-29)")
            else:
                self.unknown_keys(f, line, f"{key}: food: ", food, ("table", "id"))
                if "table" not in food:
                    self.error(f.rel, line, f"{key}: food: no table (RF-29)")
                elif not known(food["table"], self.c.food_tables):
                    self.error(f.rel, line, f"{key}: food: table '{food['table']}' is not in {CATALOGUE}/{FOOD_TABLES}.toml (RF-29)")
                # A text, also where the table numbers its foods: 01.010 is no number, and a food's id is not counted with.
                if "id" not in food:
                    self.error(f.rel, line, f"{key}: food: no id (RF-29)")
                elif not isinstance(food["id"], str) or not food["id"].strip():
                    self.error(f.rel, line, f"{key}: food: id must be a text that is not empty (RF-29)")
        if "per_100g" not in ingredient:
            return
        figures = ingredient["per_100g"]
        what = f"{key}: per_100g"
        if not isinstance(figures, dict):
            self.error(f.rel, line, f"{what} must hold the figures (RF-30)")
            return
        for name in figures:
            if name not in FIGURES:
                self.error(f.rel, line, f"{what}: '{name}' is not a figure (RF-30)")
        sound = True
        for name, unit in FIGURES.items():
            if name not in figures:
                self.error(f.rel, line, f"{what}: no {name} (RF-30)")
            elif not is_figure(figures[name]):
                self.error(f.rel, line, f"{what}: {name} must be a number, zero or above (RF-30)")
            elif unit == "g" and figures[name] > 100:
                self.error(f.rel, line, f"{what}: {name} {plain(figures[name])} is more than 100 g in 100 g (RF-30)")
            else:
                continue
            sound = False
        if sound:  # figures that are each wrong have their own messages, and are not judged together
            self.together(f, line, what, figures)

    def together(self, f: TomlFile, line: int, what: str, figures: dict) -> None:
        """Figures that can't be true of one food: this is what catches a mistyped one (RF-31)."""
        kj, kcal = figures["energy_kj"], figures["energy_kcal"]
        share, least = ENERGIES_AGREE
        if abs(kj - KJ_PER_KCAL * kcal) > max(share * kj, least):
            self.error(f.rel, line, f"{what}: energy_kj {plain(kj)} and energy_kcal {plain(kcal)} disagree: 1 kcal is {KJ_PER_KCAL} kJ (RF-31)")
        given = sum(figures[name] * factor for name, factor in ENERGY.items())
        share, least = ENERGY_FITS
        if abs(kj - given) > max(share * max(kj, given), least):
            self.error(f.rel, line, f"{what}: energy_kj {plain(kj)} is far from the {plain(round(given))} kJ that its "
                                    "fat, carbohydrate, fibre and protein give (RF-31)")
        for part, whole, over in (("saturated_fat", "fat", SATURATED_OVER_FAT), ("sugars", "carbohydrate", SUGARS_OVER_CARBOHYDRATE)):
            if figures[part] > figures[whole] + over:
                self.error(f.rel, line, f"{what}: {part} {plain(figures[part])} is above {whole} {plain(figures[whole])} (RF-31)")

    def weights(self, f: TomlFile, line: int, key: str, ingredient: dict) -> None:
        """What a decilitre and a piece of an ingredient weigh, for the estimate of the nutrients only (RF-32, RF-33)."""
        if "weights" not in ingredient:
            return
        weights = ingredient["weights"]
        if not isinstance(weights, dict):
            self.error(f.rel, line, f"{key}: weights must hold the weight of {' or of '.join(WEIGHTS)} (RF-32)")
            return
        food = ingredient.get("food")
        table = food.get("table") if isinstance(food, dict) else None
        for measure, weight in weights.items():
            what = f"{key}: weights: {measure}"
            if measure not in WEIGHTS:
                self.error(f.rel, line, f"{key}: weights: '{measure}' has no weight of its own: a weight is for {' or '.join(WEIGHTS)} (RF-32)")
                continue
            if not isinstance(weight, dict):
                self.error(f.rel, line, f"{what} must hold g and from (RF-32)")
                continue
            self.unknown_keys(f, line, f"{what}: ", weight, ("g", "from", "eaten"))
            if not is_number(weight.get("g")):
                self.error(f.rel, line, f"{what}: g must be a number above zero (RF-32)")
            if "from" not in weight:
                self.error(f.rel, line, f"{what}: no from (RF-32)")
            elif not known(weight["from"], WEIGHED_BY):
                self.error(f.rel, line, f"{what}: from must be {' or '.join(quoted(WEIGHED_BY))} (RF-32)")
            elif weight["from"] == "table" and "food" not in ingredient:
                self.error(f.rel, line, f'{what}: from is "table", and the ingredient names no food (RF-32)')
            self.eaten(f, line, what, measure, weight, "food" in ingredient, table)

    def eaten(self, f: TomlFile, line: int, what: str, measure: str, weight: dict, has_food: bool, table: object) -> None:
        """The weight of a piece is of what is eaten of it: a weight that includes more says how much is eaten (RF-33)."""
        # What a food table's own weight of a piece is of, where the table says: the catalogue
        # must not take the shell off an egg twice, nor leave it on.
        pieces = self.c.food_tables[table].get("pieces") if known(table, self.c.food_tables) and weight.get("from") == "table" else None
        if "eaten" not in weight:
            if measure == "pcs" and pieces == "whole":
                self.error(f.rel, line, f"{what}: no eaten: the weight of a piece in '{table}' is of the whole piece (RF-33)")
            return
        eaten = weight["eaten"]
        if measure != "pcs":
            self.error(f.rel, line, f"{what}: eaten goes with the weight of a piece only (RF-33)")
        elif not is_number(eaten) or eaten > 100:
            self.error(f.rel, line, f"{what}: eaten must be a number above zero and at most 100 (RF-33)")
        elif not has_food:
            self.error(f.rel, line, f"{what}: eaten is a food table's figure, and the ingredient names no food (RF-33)")
        elif pieces == "eaten":
            self.error(f.rel, line, f"{what}: eaten must be left out: the weight of a piece in '{table}' is of what is eaten (RF-33)")

    def stores(self) -> None:
        """The stores, each with its walk and its shelves: ADR 0020 has a reader choose one on the shopping list."""
        f, self.c.stores = self.entries(STORES, STORE_KEYS)
        names: dict[str, str] = {}
        for key, store in self.c.stores.items():
            line = f.key_line(key)
            # One name, written once: a store's name is a fact, as a food table's is, and no text (RF-3).
            if "name" not in store:
                self.error(f.rel, line, f"{key}: no name (RF-34)")
            elif not isinstance(store["name"], str):
                self.error(f.rel, f.within(key, "name"), f"{key}: name must be one text: a store's name is not translated (RF-34)")
            elif not one_line(store["name"]):
                self.error(f.rel, f.within(key, "name"), f"{key}: name must not be empty, and must be {ONE_LINE} (RF-34)")
            elif store["name"] in names:
                # A store is chosen by its name, and nobody can tell two of one name apart.
                self.error(f.rel, f.within(key, "name"), f"{key}: name '{store['name']}' is the name of '{names[store['name']]}' too (RF-34)")
            else:
                names[store["name"]] = key
            if "checked" not in store:
                self.error(f.rel, line, f"{key}: no checked (RF-35)")
            elif not is_date(store["checked"]):
                self.error(f.rel, f.within(key, "checked"), f"{key}: checked {A_DATE} (RF-35)")
            self.shelves_from(f, line, key, store)
            self.shelves(f, line, key, store, self.walk(f, line, key, store))

    def shelves_from(self, f: TomlFile, line: int, key: str, store: dict) -> None:
        """Where a store's shelves come from. Shelves from its site say which site, and when its terms were read (RF-36)."""
        if "from" not in store:
            self.error(f.rel, line, f"{key}: no from (RF-36)")
            return
        if not known(store["from"], SHELVES_FROM):
            self.error(f.rel, f.within(key, "from"), f"{key}: from must be {' or '.join(quoted(tuple(SHELVES_FROM)))} (RF-36)")
            return
        required, optional = SHELVES_FROM[store["from"]]
        for name in SITE_FIELDS:
            value = store.get(name)
            where = f.within(key, name)
            if name not in store:
                if name in required:
                    self.error(f.rel, line, f"{key}: a store whose shelves are from its site needs a{'n' if name[0] in 'aeiou' else ''} {name} (RF-36)")
            elif name not in required + optional:
                # Words to name a store by that no terms asked for, or a site that was never a source.
                self.error(f.rel, where, f"{key}: {name} goes with shelves from the store's site only (RF-36)")
            elif name == "terms_read":
                if not is_date(value):
                    self.error(f.rel, where, f"{key}: terms_read {A_DATE} (RF-36)")
            elif not isinstance(value, str) or not value.strip():
                self.error(f.rel, where, f"{key}: {name} is empty (RF-36)")
            elif name == "address" and not is_link(value):
                self.error(f.rel, where, f"{key}: address must be one web address that starts with http:// or https:// (RF-36)")

    def shelf(self, f: TomlFile, line: int, what: str, value: object) -> bool:
        """Whether a value has the form of a shelf (RF-37). TOML reads 12 as a number, and a shelf is a label."""
        if not isinstance(value, str):
            self.error(f.rel, line, f'{what} must be a text in quotes, such as "12" (RF-37)')
        elif not is_shelf(value):
            self.error(f.rel, line, f"{what} {SHELF_FORM} (RF-37)")
        else:
            return True
        return False

    def walk(self, f: TomlFile, line: int, key: str, store: dict) -> list | None:
        """Check a store's walk: its shelves in the order a shopper passes them. Returns them, or None where it is not sound (RF-37)."""
        if "walk" not in store:
            self.error(f.rel, line, f"{key}: no walk (RF-37)")
            return None
        walk = store["walk"]
        line = f.within(key, "walk")
        if not isinstance(walk, list) or not walk:
            self.error(f.rel, line, f"{key}: walk must list the store's shelves, at least one (RF-37)")
            return None
        sound = True
        for i, shelf in enumerate(walk):
            # A shelf that is no text has no label to name it by, so the message counts to it.
            if not self.shelf(f, line, f"{key}: walk: shelf {shelf!r}" if isinstance(shelf, str) else f"{key}: walk: shelf {i + 1}", shelf):
                sound = False
            elif shelf in walk[:i]:
                # A shelf passed twice has no one place in the order of the list.
                self.error(f.rel, line, f"{key}: walk: shelf '{shelf}' is listed twice (RF-37)")
        # A walk with a fault of its own has its message, and no ingredient's shelf is held to it.
        return walk if sound else None

    def shelves(self, f: TomlFile, line: int, key: str, store: dict, walk: list | None) -> None:
        """The shelf of each ingredient that has one in the store. No ingredient needs one (RF-38)."""
        if "shelves" not in store:
            self.error(f.rel, line, f"{key}: no shelves (RF-38)")
            return
        shelves = store["shelves"]
        if not isinstance(shelves, dict):
            self.error(f.rel, f.within(key, "shelves"),
                       f"{key}: shelves must hold the shelf of each ingredient that has one, under the ingredient's id (RF-38)")
            return
        for ingredient, shelf in shelves.items():
            where = f.within(key, ingredient)
            what = f"{key}: shelves: {ingredient}"
            if ingredient not in self.c.ingredients:
                self.error(f.rel, where, f"{key}: shelves: '{ingredient}' is not in {CATALOGUE}/ingredients.toml (RF-38)")
            if isinstance(shelf, list):
                self.error(f.rel, where, f"{what}: an ingredient has one shelf in a store, the one it is taken from (RF-38)")
            elif not isinstance(shelf, str):
                self.shelf(f, where, f"{what}: a shelf", shelf)
            elif self.shelf(f, where, f"{what}: shelf {shelf!r}", shelf) and walk is not None and shelf not in walk:
                self.error(f.rel, where, f"{what}: shelf '{shelf}' is not in the store's walk (RF-38)")

    def show_as(self, f: TomlFile, key: str, unit: dict) -> None:
        """A language may show a unit as another one, but only within its dimension (ADR 0007)."""
        if "show_as" not in unit:
            return
        line = f.key_line(key)
        if not isinstance(unit["show_as"], dict):
            self.error(f.rel, line, f"{key}: show_as must give a unit for a site language (RF-7)")
            return
        for language, other in unit["show_as"].items():
            if language not in self.c.languages:
                self.error(f.rel, line, f"{key}: show_as: '{language}' is not a site language (RF-7)")
            if not known(other, self.c.units):
                self.error(f.rel, line, f"{key}: show_as: '{other}' is not a unit (RF-7)")
            elif self.c.units[other].get("dimension") != unit.get("dimension"):
                self.error(f.rel, line, f"{key}: show_as: '{other}' is not a unit of {unit.get('dimension')} (RF-7)")

    # Recipes ----------------------------------------------------------------
    def recipes(self) -> None:
        folder = self.root / RECIPES
        if not folder.is_dir():
            return
        for entry in sorted(folder.iterdir()):
            rel = f"{RECIPES}/{entry.name}"
            if not entry.is_dir():
                self.error(rel, 1, f"only recipe folders belong in {RECIPES}/ (RF-9)")
                continue
            if not ID_RE.match(entry.name):
                self.error(rel, 1, f"the slug {ID_FORM} (RF-8)")
            if not (entry / RECIPE_FILE).is_file():
                self.error(rel, 1, f"no {RECIPE_FILE} (RF-9)")
                continue
            f = self.read(f"{rel}/{RECIPE_FILE}")
            if f is None:
                continue
            photos = self.recipe(f, entry)
            # The walk is over the disk, not over git's files: an ignored file
            # is one `git add -f` away from being published (ADR 0010).
            for child in sorted(entry.iterdir()):
                if child.name != RECIPE_FILE and not (child.name in photos and child.is_file()):
                    self.error(f"{rel}/{child.name}", 1,
                               "neither the recipe file nor one of its photos: source material is never committed (RF-9)")
            self.c.recipes[entry.name] = f.data

    def recipe(self, f: TomlFile, folder: Path) -> set[str]:
        """Check one recipe file. Returns the photos it lists."""
        data = f.data
        self.unknown_keys(f, None, "", data, RECIPE_KEYS)
        self.facts(f)
        self.source(f)
        for key, required in (("title", True), ("description", False)):
            if key in data:
                self.texts(f, f.key_line(key), key, data[key])
            elif required:
                self.error(f.rel, 1, f"no {key} (RF-13)")
        self.ingredients(f, self.groups(f))
        for key, one, required in (("steps", "step", True), ("notes", "note", False)):
            items = data.get(key, [] if required else None)
            if items is None:
                continue
            if not isinstance(items, list):
                self.error(f.rel, f.key_line(key), f"{key} must be a list of texts (RF-13)")
                continue
            if required and not items:
                self.error(f.rel, f.key_line(key), f"no {key} (RF-13)")
            for i, item in enumerate(items, start=1):
                line = f.item_line(key, i)
                if key == "steps" and isinstance(item, dict) and STEP_TIMES in item:
                    self.times(f, line, f"{one} {i}", item[STEP_TIMES])
                    item = {language: text for language, text in item.items() if language != STEP_TIMES}
                self.texts(f, line, f"{one} {i}", item)
        return self.photos(f, folder)

    def times(self, f: TomlFile, line: int, what: str, value: object) -> None:
        """A step's times stand beside its texts, and are written once for every site language."""
        if not isinstance(value, list) or not value or not all(is_number(time, whole=True) for time in value):
            self.error(f.rel, line, f"{what}: {STEP_TIMES} must be a list of whole numbers above zero, at least one (RF-39)")

    def facts(self, f: TomlFile) -> None:
        data = f.data
        original = data.get("original_language")
        if not known(original, tuple(self.c.languages)):
            self.error(f.rel, f.key_line("original_language"), f"original_language '{original}' is not a site language (RF-10)")
        for key in ("servings", "active_minutes", "total_minutes"):
            if (key == "servings" or key in data) and not is_number(data.get(key), whole=True):
                self.error(f.rel, f.key_line(key), f"{key} must be a whole number above zero (RF-10)")
        active, total = data.get("active_minutes"), data.get("total_minutes")
        if is_number(active, whole=True) and is_number(total, whole=True) and active > total:
            self.error(f.rel, f.key_line("active_minutes"), "active_minutes is more than total_minutes (RF-10)")
        tags = data.get("tags", [])
        line = f.key_line("tags")
        if not isinstance(tags, list):
            self.error(f.rel, line, "tags must be a list of tag ids (RF-11)")
            return
        for i, tag in enumerate(tags):
            if not known(tag, self.c.tags):
                self.error(f.rel, line, f"tag '{tag}' is not in {CATALOGUE}/tags.toml (RF-11)")
            elif tag in tags[:i]:
                self.error(f.rel, line, f"tag '{tag}' is listed twice (RF-11)")

    def source(self, f: TomlFile) -> None:
        source = f.data.get("source")
        line = f.key_line("source")
        if not isinstance(source, dict):
            self.error(f.rel, line, 'no source: a recipe of your own says kind = "own" (RF-12)')
            return
        kind = source.get("kind")
        if not known(kind, SOURCES):
            self.error(f.rel, line, f"source: kind must be one of {', '.join(SOURCES)} (RF-12)")
            return
        required, optional, name = SOURCES[kind]
        self.unknown_keys(f, line, "source: ", source, ("kind", *required, *optional), rule="RF-12")
        for key in (*required, *optional):
            value = source.get(key)
            if key not in source:
                if key in required:
                    self.error(f.rel, line, f"source: {name} needs {'an author' if key == 'author' else 'a ' + key} (RF-12)")
            elif not isinstance(value, str) or not value.strip():
                self.error(f.rel, line, f"source: {key} is empty (RF-12)")
            elif key == "url" and not is_link(value):
                self.error(f.rel, line, "source: url must be one web address that starts with http:// or https:// (RF-12)")

    def groups(self, f: TomlFile) -> dict[str, int]:
        """Check the groups a recipe lists its ingredients under. Returns each one's key and line."""
        groups = f.data.get("groups", {})
        if not isinstance(groups, dict):
            self.error(f.rel, f.key_line("groups"), "groups must be a table with one entry for each group (RF-23)")
            return {}
        found = {}
        for key, group in groups.items():
            line = found[key] = f.find(rf"\s*\[groups\.{re.escape(key)}[\].]") or f.key_line("groups")
            what = f"group '{key}'"
            if not ID_RE.match(key):
                self.error(f.rel, line, f"{what}: the key {ID_FORM} (RF-23)")
            if not isinstance(group, dict):
                self.error(f.rel, line, f"{what}: must be a table (RF-23)")
                continue
            self.unknown_keys(f, line, f"{what}: ", group, ("heading", "one_of"))
            if "heading" not in group:
                self.error(f.rel, line, f"{what}: no heading (RF-23)")
            else:
                self.texts(f, line, f"{what}: heading", group["heading"])
            if "one_of" in group and not self.choice(groups, key):
                self.error(f.rel, line, f"{what}: one_of {group['one_of']!r} {ID_FORM} (RF-26)")
        # One alternative is no choice: a page would ask the cook to choose one of one.
        names = [self.choice(groups, key) for key in groups]
        for key, name in zip(groups, names):
            if name and names.count(name) == 1:
                self.error(f.rel, found[key], f"group '{key}': one_of '{name}' is on no other group: "
                                              "the cook chooses between at least two (RF-26)")
        return found

    @staticmethod
    def choice(groups: dict, key: str) -> str | None:
        """The name of the choice a group is an alternative of, where it has one in the form of an id (RF-26)."""
        group = groups.get(key)
        name = group.get("one_of") if isinstance(group, dict) else None
        return name if isinstance(name, str) and ID_RE.match(name) else None

    def large_enough(self, f: TomlFile, line: int, what: str, quantity: float, unit: str) -> None:
        """A quantity must not be shown as 0, in its own unit or in one a language shows it in (RF-15)."""
        if not hundredths(quantity):
            self.error(f.rel, line, f"{what}: quantity {quantity} {unit} is too small: a page would show it as 0 (RF-15)")
            return
        for language in self.c.languages:
            other = self.shows(unit, language)
            if not other:
                continue
            shown = shown_as(self.c.units, quantity, unit, language)[0]
            # A quantity too large for a number is not too small, and has no hundredths.
            if math.isfinite(shown) and not hundredths(shown):
                self.error(f.rel, line, f"{what}: quantity {quantity} {unit} is too small: "
                                        f"a page in '{language}' would show it as 0 {other} (RF-15)")

    def shows(self, unit: str, language: str) -> str | None:
        """The other unit a language shows this one in, where the catalogue gives the two their sizes.

        A fault in the catalogue has its own message (RF-6, RF-7), and no quantity is judged by it.
        """
        show_as = self.c.units[unit].get("show_as")
        other = show_as.get(language) if isinstance(show_as, dict) else None
        if not known(other, self.c.units) or other == unit:
            return None
        return other if is_number(self.c.units[unit].get("factor")) and is_number(self.c.units[other].get("factor")) else None

    def ingredients(self, f: TomlFile, groups: dict[str, int]) -> None:
        items = f.data.get("ingredients")
        if not isinstance(items, list) or not items:
            self.error(f.rel, f.key_line("ingredients"), "no ingredients (RF-14)")
            return
        # A page starts a new list under a heading wherever the group changes, so
        # a group met twice, or a line with no group below a heading, would be
        # shown under a heading that is not its own. In the same way it starts a
        # choice wherever the choice changes, so the groups of one stand together.
        used: list[str] = []
        last = None
        tables = f.data.get("groups")
        choices: list[str | None] = []  # the choice of each group in `used`, in the order of the list
        for i, item in enumerate(items, start=1):
            line = f.item_line("ingredients", i)
            what = f"ingredient {i}"
            if not isinstance(item, dict):
                self.error(f.rel, line, f"{what}: must be a table (RF-14)")
                continue
            # No other key: a name written here would be the free-text ingredient ADR 0007 rules out.
            self.unknown_keys(f, line, f"{what}: ", item, ("id", "quantity", "unit", "note", "group", "optional"))
            if "id" not in item:
                self.error(f.rel, line, f"{what}: no id (RF-14)")
            elif not known(item["id"], self.c.ingredients):
                self.error(f.rel, line, f"{what}: '{item['id']}' is not in {CATALOGUE}/ingredients.toml (RF-14)")
            if ("quantity" in item) != ("unit" in item):
                self.error(f.rel, line, f"{what}: quantity and unit go together (RF-15)")
            if "quantity" in item and not is_number(item["quantity"]):
                self.error(f.rel, line, f"{what}: quantity must be a number above zero (RF-15)")
            if "unit" in item and not known(item["unit"], self.c.units):
                self.error(f.rel, line, f"{what}: unit '{item['unit']}' is not in {CATALOGUE}/units.toml (RF-15)")
            elif "unit" in item and is_number(item.get("quantity")):
                self.large_enough(f, line, what, item["quantity"], item["unit"])
            if "note" in item:
                self.texts(f, line, f"{what}: note", item["note"])
            if not isinstance(item.get("optional", False), bool):
                self.error(f.rel, line, f"{what}: optional must be true or false (RF-25)")
            group = item.get("group")
            if "group" not in item:
                if used:
                    self.error(f.rel, line, f"{what}: no group, below an ingredient that has one: "
                                            "those with no group must come first (RF-23)")
            elif not known(group, groups):
                self.error(f.rel, line, f"{what}: group '{group}' is not one of the recipe's groups (RF-23)")
            elif group != last and group in used:
                self.error(f.rel, line, f"{what}: group '{group}' has ingredients further up: "
                                        "a group's ingredients must stand together (RF-23)")
            elif group not in used:
                choice = self.choice(tables, group)
                if choice and choice in choices and choices[-1] != choice:
                    self.error(f.rel, line, f"{what}: group '{group}' is one of '{choice}', which has a group further up: "
                                            "the groups of a choice must stand together (RF-26)")
                choices.append(choice)
            if "group" in item:
                last = group
                used.append(group)
        for key, line in groups.items():
            if key not in used:
                self.error(f.rel, line, f"group '{key}': no ingredient is in it (RF-23)")

    def photos(self, f: TomlFile, folder: Path) -> set[str]:
        photos = f.data.get("photos", [])
        line = f.key_line("photos")
        if not isinstance(photos, list) or not all(isinstance(p, str) for p in photos):
            self.error(f.rel, line, "photos must be a list of file names (RF-16)")
            return set()
        for i, name in enumerate(photos):
            path = folder / name
            if Path(name).name != name or name == RECIPE_FILE:
                self.error(f.rel, line, f"photo '{name}' must be the name of a file in the recipe's folder (RF-16)")
            elif name in photos[:i]:
                self.error(f.rel, line, f"photo '{name}' is listed twice (RF-16)")
            elif path.suffix not in PHOTO_TYPES:
                self.error(f.rel, line, f"photo '{name}' must be a {', '.join(PHOTO_TYPES[:-1])} or {PHOTO_TYPES[-1]} file (RF-16)")
            elif not ID_RE.match(path.stem):
                self.error(f.rel, line, f"photo '{name}': the name {ID_FORM} (RF-16)")
            elif not path.is_file():
                self.error(f.rel, line, f"photo '{name}' is not in the recipe's folder (RF-16)")
            elif self.c.max_photo_kb and path.stat().st_size > self.c.max_photo_kb * 1024:
                size = math.ceil(path.stat().st_size / 1024)
                self.error(f"{f.rel.rsplit('/', 1)[0]}/{name}", 1,
                           f"the photo is {size} kB; the limit in {SETTINGS} is {self.c.max_photo_kb} kB (RF-16)")
        return set(photos)


def load(root: Path) -> tuple[Collection, list[Problem]]:
    """Read and check everything under root. The problems come sorted."""
    checker = Checker(root)
    # Without the site languages no text can be judged, so one fix comes first.
    if checker.settings():
        checker.catalogue()
        checker.recipes()
    return checker.c, sorted(checker.problems)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=None, help="repository root (default: this script's repository)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent.parent
    try:
        collection, problems = load(root)
    except Exception as exc:  # an internal error must not look like a problem in a recipe
        print(f"recipe_check: internal error: {exc!r}", file=sys.stderr)
        return 2
    for problem in problems:
        print(problem.render())
    if problems:
        print(f"recipe_check: {len(problems)} error(s)")
        return 1
    print(f"recipe_check: OK ({len(collection.recipes)} recipe(s), {len(collection.ingredients)} ingredient(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
