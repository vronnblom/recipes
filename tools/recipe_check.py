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
    max_photo_kb: int | None = None
    sections: dict[str, dict] = field(default_factory=dict)
    tags: dict[str, dict] = field(default_factory=dict)
    units: dict[str, dict] = field(default_factory=dict)
    ingredients: dict[str, dict] = field(default_factory=dict)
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


def known(value: object, table: dict | tuple) -> bool:
    """Whether a value names an entry. A list or a table where an id belongs names none."""
    return isinstance(value, str) and value in table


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
        self.unknown_keys(f, None, "", f.data, ("languages", "address", "photos"))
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

        f, self.c.ingredients = self.entries("ingredients", ("name", "section", "staple"))
        for key, ingredient in self.c.ingredients.items():
            line = f.key_line(key)
            self.named(f, key, ingredient, "name", "RF-5")
            if "section" not in ingredient:
                self.error(f.rel, line, f"{key}: no section (RF-5)")
            elif not known(ingredient["section"], self.c.sections):
                self.error(f.rel, line, f"{key}: section '{ingredient['section']}' is not in {CATALOGUE}/sections.toml (RF-5)")
            if not isinstance(ingredient.get("staple", False), bool):
                self.error(f.rel, line, f"{key}: staple must be true or false (RF-5)")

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
                self.texts(f, f.item_line(key, i), f"{one} {i}", item)
        return self.photos(f, folder)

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
