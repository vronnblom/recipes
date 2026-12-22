"""Tests of tools/recipe_check.py.

Each case builds a small valid collection, plants one fault and expects the
check's message. The collection has two site languages, not the site's own
list, so a check that hard-codes the languages fails here. The repository's
own recipes must pass too.
"""
from __future__ import annotations

import contextlib
import io
import re
import tomllib
import unittest
from unittest import mock

from support import ROOT, Tree

import recipe_check

CONTRACT = "docs/reference/recipe-format.md"
RECIPE = "recipes/pannkakor/recipe.toml"
PHOTO = "recipes/pannkakor/pannkakor.jpg"
INGREDIENTS = "catalogue/ingredients.toml"
UNITS = "catalogue/units.toml"
ADDRESS_FORM = "address must be one https:// address that ends in /, with no query, fragment or space"

FILES = {
    "site.toml": """\
languages = ["sv", "en"]
address = "https://example.test/recipes/"

[photos]
max_kb = 1
""",
    "catalogue/sections.toml": """\
[dairy]
name = { sv = "Mejeri", en = "Dairy" }

[pantry]
name = { sv = "Skafferi", en = "Pantry" }
""",
    "catalogue/tags.toml": """\
[dessert]
name = { sv = "Efterrätt", en = "Dessert" }
""",
    UNITS: """\
[ml]
dimension = "volume"
factor = 1
label = { sv = "ml", en = "ml" }

[dl]
dimension = "volume"
factor = 100
label = { sv = "dl", en = "dl" }
show_as = { en = "ml" }

[g]
dimension = "mass"
factor = 1
label = { sv = "g", en = "g" }

[pcs]
dimension = "count"
factor = 1
label = { sv = "st", en = "pcs" }
""",
    INGREDIENTS: """\
[milk]
section = "dairy"
name = { sv = "mjölk", en = "milk" }

[wheat-flour]
section = "pantry"
name = { sv = "vetemjöl", en = "wheat flour" }

[salt]
section = "pantry"
staple = true
name = { sv = "salt", en = "salt" }
""",
    RECIPE: """\
original_language = "sv"
servings = 4
active_minutes = 30
total_minutes = 45
tags = ["dessert"]
photos = ["pannkakor.jpg"]

[source]
kind = "own"

[title]
sv = "Pannkakor"
en = "Pancakes"

[description]
sv = "Tunna pannkakor."
en = "Thin pancakes."

[[ingredients]]
id = "wheat-flour"
quantity = 2.5
unit = "dl"

[[ingredients]]
id = "milk"
quantity = 6
unit = "dl"

[[ingredients]]
id = "salt"

[ingredients.note]
sv = "en nypa"
en = "a pinch"

[[steps]]
sv = "Vispa ihop."
en = "Whisk together."

[[steps]]
sv = "Stek."
en = "Fry."

[[notes]]
sv = "Servera med sylt."
en = "Serve with jam."
""",
}


class Collection(Tree):
    """A small collection that passes the check."""

    def __init__(self) -> None:
        super().__init__()
        for rel, text in FILES.items():
            self.write(rel, text)
        self.path(PHOTO).write_bytes(b"x" * 512)

    def check(self) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = recipe_check.main(["--root", str(self.root)])
        return code, out.getvalue()


def source(text: str) -> callable:
    return lambda c: c.replace(RECIPE, '[source]\nkind = "own"\n', text)


GROUPS = """\
[groups.batter]
heading = { sv = "Smet", en = "Batter" }

[groups.seasoning]
heading = { sv = "Smaksättning", en = "Seasoning" }

"""


def grouped(c: Tree) -> None:
    """Give the recipe two groups (RF-23): the flour and the milk in one, the salt in the other."""
    c.replace(RECIPE, "[[ingredients]]", GROUPS + "[[ingredients]]")
    for name, group in (("wheat-flour", "batter"), ("milk", "batter"), ("salt", "seasoning")):
        c.replace(RECIPE, f'id = "{name}"', f'id = "{name}"\ngroup = "{group}"')


def in_groups(*changes: tuple[str, str]) -> callable:
    """A fault planted in the recipe once it has its two groups."""
    return lambda c: (grouped(c), *(c.replace(RECIPE, old, new) for old, new in changes))


CHOICE = """\
[groups.batter]
heading = { sv = "Smet", en = "Batter" }

[groups.sweet]
heading = { sv = "Söt", en = "Sweet" }
one_of = "finish"

[groups.salty]
heading = { sv = "Salt", en = "Salty" }
one_of = "finish"

"""


def chosen(c: Tree) -> None:
    """Give the recipe a choice (RF-26) and an ingredient the cook may leave out (RF-25).

    The flour is in a group every cook needs. The milk and the salt are in two
    groups the cook chooses one of, and the salt is optional besides.
    """
    c.replace(RECIPE, "[[ingredients]]", CHOICE + "[[ingredients]]")
    for name, more in (("wheat-flour", 'group = "batter"'), ("milk", 'group = "sweet"'), ("salt", 'group = "salty"\noptional = true')):
        c.replace(RECIPE, f'id = "{name}"', f'id = "{name}"\n{more}')


def in_choice(*changes: tuple[str, str]) -> callable:
    """A fault planted in the recipe once it has its choice and its optional ingredient."""
    return lambda c: (chosen(c), *(c.replace(RECIPE, old, new) for old, new in changes))


# (name, mutation, expected message fragment)
CASES = [
    # A translation, an ingredient id, a unit and the slug.
    ("missing translation", lambda c: c.replace(RECIPE, 'en = "Whisk together."\n', ""),
     f"{RECIPE}:36: step 1: no text for 'en' (RF-3)"),
    ("unknown ingredient id", lambda c: c.replace(RECIPE, 'id = "milk"', 'id = "oat-milk"'),
     "ingredient 2: 'oat-milk' is not in catalogue/ingredients.toml (RF-14)"),
    ("unknown unit", lambda c: c.replace(RECIPE, 'unit = "dl"', 'unit = "cup"'),
     f"{RECIPE}:19: ingredient 1: unit 'cup' is not in catalogue/units.toml (RF-15)"),
    ("slug in upper case", lambda c: c.rename("recipes/pannkakor", "recipes/Pannkakor"),
     "recipes/Pannkakor:1: the slug must be lower-case ASCII"),
    ("slug outside ASCII", lambda c: c.rename("recipes/pannkakor", "recipes/plättar"),
     "recipes/plättar:1: the slug must be lower-case ASCII"),
    ("slug with an underscore", lambda c: c.rename("recipes/pannkakor", "recipes/tunna_pannkakor"),
     "the slug must be lower-case ASCII"),
    # Texts.
    ("empty text", lambda c: c.replace(RECIPE, 'en = "Pancakes"', 'en = "  "'), "title: the text for 'en' is empty (RF-3)"),
    ("text in a language the site lacks", lambda c: c.replace(RECIPE, 'en = "Pancakes"', 'en = "Pancakes"\nfi = "Letut"'),
     "title: 'fi' is not a site language (RF-3)"),
    ("text that is not a table", lambda c: c.replace(RECIPE, '[title]\nsv = "Pannkakor"\nen = "Pancakes"\n', "")
     or c.replace(RECIPE, "servings = 4", 'servings = 4\ntitle = "Pannkakor"'), "title: must hold one text per site language (RF-3)"),
    ("no title", lambda c: c.replace(RECIPE, '[title]\nsv = "Pannkakor"\nen = "Pancakes"\n', ""), "no title (RF-13)"),
    ("note without a language", lambda c: c.replace(RECIPE, 'en = "a pinch"\n', ""), "ingredient 3: note: no text for 'en' (RF-3)"),
    ("no steps", lambda c: c.write(RECIPE, c.read(RECIPE).split("[[steps]]")[0]), "no steps (RF-13)"),
    ("notes that are not a list", lambda c: c.replace(RECIPE, '[[notes]]\nsv = "Servera med sylt."\nen = "Serve with jam."\n', "")
     or c.replace(RECIPE, "servings = 4", 'servings = 4\nnotes = "Servera med sylt."'), "notes must be a list of texts (RF-13)"),
    # Facts.
    ("original language", lambda c: c.replace(RECIPE, 'original_language = "sv"', 'original_language = "fi"'),
     "original_language 'fi' is not a site language (RF-10)"),
    ("servings", lambda c: c.replace(RECIPE, "servings = 4", "servings = 0"), "servings must be a whole number above zero (RF-10)"),
    ("servings left out", lambda c: c.replace(RECIPE, "servings = 4\n", ""), "servings must be a whole number above zero (RF-10)"),
    ("servings beyond any number a page can show", lambda c: c.replace(RECIPE, "servings = 4", "servings = " + "9" * 400),
     "servings must be a whole number above zero (RF-10)"),
    ("servings too long for TOML to read", lambda c: c.replace(RECIPE, "servings = 4", "servings = " + "9" * 5000), f"{RECIPE}:1: not valid TOML"),
    ("time", lambda c: c.replace(RECIPE, "total_minutes = 45", "total_minutes = 45.5"), "total_minutes must be a whole number above zero (RF-10)"),
    ("active time over the total", lambda c: c.replace(RECIPE, "active_minutes = 30", "active_minutes = 50"),
     "active_minutes is more than total_minutes (RF-10)"),
    ("unknown tag", lambda c: c.replace(RECIPE, 'tags = ["dessert"]', 'tags = ["dessert", "quick"]'), "tag 'quick' is not in catalogue/tags.toml (RF-11)"),
    ("tag twice", lambda c: c.replace(RECIPE, 'tags = ["dessert"]', 'tags = ["dessert", "dessert"]'), "tag 'dessert' is listed twice (RF-11)"),
    # The source.
    ("no source", source(""), f"{RECIPE}:1: no source: a recipe of your own says kind = \"own\" (RF-12)"),
    ("unknown kind of source", source('[source]\nkind = "magazine"\n'), "source: kind must be one of own, person, book, web (RF-12)"),
    ("book without its author", source('[source]\nkind = "book"\ntitle = "Vår kokbok"\n'), "source: a book needs an author (RF-12)"),
    ("web without a link", source('[source]\nkind = "web"\n'), "source: a web recipe needs a url (RF-12)"),
    ("link that is not a web address", source('[source]\nkind = "web"\nurl = "example.com/pannkakor"\n'), "source: url must be one web address that starts with http:// or https:// (RF-12)"),
    ("field the kind does not have", source('[source]\nkind = "own"\nurl = "https://example.com/"\n'), "source: unknown key 'url' (RF-12)"),
    ("link that no browser can read", source('[source]\nkind = "web"\nurl = "http://[::1"\n'), "source: url must be one web address"),
    ("link that ends in a new line", source('[source]\nkind = "web"\nurl = "https://example.com/\\n"\n'), "source: url must be one web address"),
    ("link with a space in it", source('[source]\nkind = "web"\nurl = "https://example.com/tunna pannkakor"\n'), "source: url must be one web address"),
    # The title of a source must not draw the line number of the recipe's own title.
    ("title missing a language, beside a source with a title",
     lambda c: (source('[source]\nkind = "web"\nurl = "https://example.com/"\ntitle = "Example"\n')(c), c.replace(RECIPE, 'en = "Pancakes"\n', "")),
     f"{RECIPE}:13: title: no text for 'en' (RF-3)"),
    # Ingredients.
    ("no ingredients", lambda c: c.write(RECIPE, c.read(RECIPE).split("[[ingredients]]")[0] + "[[steps]]" + c.read(RECIPE).split("[[steps]]", 1)[1]),
     "no ingredients (RF-14)"),
    ("ingredient without an id", lambda c: c.replace(RECIPE, 'id = "salt"\n', ""), "ingredient 3: no id (RF-14)"),
    ("ingredient id that is not a text", lambda c: c.replace(RECIPE, 'id = "milk"', 'id = ["milk"]'), "is not in catalogue/ingredients.toml (RF-14)"),
    ("ingredient named in free text", lambda c: c.replace(RECIPE, 'id = "salt"', 'id = "salt"\nname = "havssalt"'), "ingredient 3: unknown key 'name' (RF-17)"),
    ("quantity that is not a number", lambda c: c.replace(RECIPE, "quantity = 6", 'quantity = "six"'), "ingredient 2: quantity must be a number above zero (RF-15)"),
    ("quantity of zero", lambda c: c.replace(RECIPE, "quantity = 6", "quantity = 0"), "ingredient 2: quantity must be a number above zero (RF-15)"),
    ("quantity that is true", lambda c: c.replace(RECIPE, "quantity = 6", "quantity = true"), "ingredient 2: quantity must be a number above zero (RF-15)"),
    ("quantity without end", lambda c: c.replace(RECIPE, "quantity = 6", "quantity = inf"), "ingredient 2: quantity must be a number above zero (RF-15)"),
    ("quantity beyond any number a page can show", lambda c: c.replace(RECIPE, "quantity = 6", "quantity = " + "9" * 400),
     "ingredient 2: quantity must be a number above zero (RF-15)"),
    # Two decimals hold nothing under 0.005 (RF-21), in the unit as written and in the one a language shows.
    ("quantity a page would show as 0", lambda c: c.replace(RECIPE, "quantity = 6", "quantity = 0.004"),
     f"{RECIPE}:24: ingredient 2: quantity 0.004 dl is too small: a page would show it as 0 (RF-15)"),
    ("quantity a language would show as 0 in its own unit",
     lambda c: (c.replace(UNITS, 'label = { sv = "ml", en = "ml" }', 'label = { sv = "ml", en = "ml" }\nshow_as = { en = "dl" }'),
                c.replace(RECIPE, 'quantity = 6\nunit = "dl"', 'quantity = 0.4\nunit = "ml"')),
     f"{RECIPE}:24: ingredient 2: quantity 0.4 ml is too small: a page in 'en' would show it as 0 dl (RF-15)"),
    ("quantity without a unit", lambda c: c.replace(RECIPE, 'quantity = 6\nunit = "dl"', "quantity = 6"), "ingredient 2: quantity and unit go together (RF-15)"),
    ("unit without a quantity", lambda c: c.replace(RECIPE, 'quantity = 6\nunit = "dl"', 'unit = "dl"'), "ingredient 2: quantity and unit go together (RF-15)"),
    # Groups of ingredients.
    ("group heading without a language", in_groups(('{ sv = "Smet", en = "Batter" }', '{ sv = "Smet" }')),
     f"{RECIPE}:19: group 'batter': heading: no text for 'en' (RF-3)"),
    ("group without a heading", in_groups(('heading = { sv = "Smet", en = "Batter" }\n', "")), f"{RECIPE}:19: group 'batter': no heading (RF-23)"),
    ("group key in upper case", in_groups(("[groups.batter]", "[groups.Batter]"), ('group = "batter"', 'group = "Batter"'),
                                          ('group = "batter"', 'group = "Batter"')),
     f"{RECIPE}:19: group 'Batter': the key must be lower-case ASCII: letters, digits and single hyphens (RF-23)"),
    ("group with a key of its own", in_groups(('{ sv = "Smet", en = "Batter" }', '{ sv = "Smet", en = "Batter" }\noptional = true')),
     "group 'batter': unknown key 'optional' (RF-17)"),
    ("group that is not a table", lambda c: c.replace(RECIPE, "servings = 4", 'servings = 4\ngroups = { batter = "Smet" }'),
     f"{RECIPE}:3: group 'batter': must be a table (RF-23)"),
    ("groups that are not a table", lambda c: c.replace(RECIPE, "servings = 4", 'servings = 4\ngroups = ["batter"]'),
     f"{RECIPE}:3: groups must be a table with one entry for each group (RF-23)"),
    ("ingredient in a group the recipe lacks", in_groups(('group = "seasoning"', 'group = "topping"')),
     f"{RECIPE}:37: ingredient 3: group 'topping' is not one of the recipe's groups (RF-23)"),
    ("group without an ingredient", in_groups(('group = "seasoning"', 'group = "batter"')),
     f"{RECIPE}:22: group 'seasoning': no ingredient is in it (RF-23)"),
    ("group whose ingredients stand apart", in_groups(('id = "milk"\ngroup = "batter"', 'id = "milk"\ngroup = "seasoning"'),
                                                      ('id = "salt"\ngroup = "seasoning"', 'id = "salt"\ngroup = "batter"')),
     "ingredient 3: group 'batter' has ingredients further up: a group's ingredients must stand together (RF-23)"),
    ("ingredient without a group below one that has a group", in_groups(('id = "salt"\ngroup = "seasoning"', 'id = "salt"'),
                                                                        ("[groups.seasoning]\n", ""), ('heading = { sv = "Smaksättning", en = "Seasoning" }\n', "")),
     "ingredient 3: no group, below an ingredient that has one: those with no group must come first (RF-23)"),
    ("group on a note, not on its ingredient", in_groups(('id = "salt"\ngroup = "seasoning"', 'id = "salt"'),
                                                         ('en = "a pinch"', 'en = "a pinch"\ngroup = "seasoning"')),
     "ingredient 3: note: 'group' is not a site language (RF-3)"),
    # An ingredient the cook may leave out, and groups the cook chooses one of.
    ("optional that is not true or false", in_choice(("optional = true", 'optional = "yes"')),
     f"{RECIPE}:42: ingredient 3: optional must be true or false (RF-25)"),
    ("optional on a note, not on its ingredient", lambda c: c.replace(RECIPE, 'en = "a pinch"', 'en = "a pinch"\noptional = true'),
     "ingredient 3: note: 'optional' is not a site language (RF-3)"),
    ("choice that only one group has", in_choice(('[groups.salty]\nheading = { sv = "Salt", en = "Salty" }\none_of = "finish"',
                                                  '[groups.salty]\nheading = { sv = "Salt", en = "Salty" }')),
     f"{RECIPE}:22: group 'sweet': one_of 'finish' is on no other group: the cook chooses between at least two (RF-26)"),
    ("choice whose name is not in the form of an id", in_choice(('one_of = "finish"', 'one_of = "Finish"'), ('one_of = "finish"', 'one_of = "Finish"')),
     f"{RECIPE}:22: group 'sweet': one_of 'Finish' must be lower-case ASCII: letters, digits and single hyphens (RF-26)"),
    ("choice whose name is not a text", in_choice(('one_of = "finish"', "one_of = true")),
     f"{RECIPE}:22: group 'sweet': one_of True must be lower-case ASCII: letters, digits and single hyphens (RF-26)"),
    ("choice whose groups stand apart", in_choice(('id = "wheat-flour"\ngroup = "batter"', 'id = "wheat-flour"\ngroup = "sweet"'),
                                                  ('id = "milk"\ngroup = "sweet"', 'id = "milk"\ngroup = "batter"')),
     f"{RECIPE}:42: ingredient 3: group 'salty' is one of 'finish', which has a group further up: "
     "the groups of a choice must stand together (RF-26)"),
    # Photos and the folder.
    ("photo that is missing", lambda c: c.delete(PHOTO), "photo 'pannkakor.jpg' is not in the recipe's folder (RF-16)"),
    ("photo over the limit", lambda c: c.path(PHOTO).write_bytes(b"x" * 2048), f"{PHOTO}:1: the photo is 2 kB; the limit in site.toml is 1 kB (RF-16)"),
    ("photo of another type", lambda c: (c.rename(PHOTO, "recipes/pannkakor/pannkakor.pdf"), c.replace(RECIPE, "pannkakor.jpg", "pannkakor.pdf")),
     "photo 'pannkakor.pdf' must be a .jpg, .jpeg, .png or .webp file (RF-16)"),
    ("photo with a space in its name", lambda c: (c.rename(PHOTO, "recipes/pannkakor/Pannkakor med sylt.jpg"), c.replace(RECIPE, "pannkakor.jpg", "Pannkakor med sylt.jpg")),
     "photo 'Pannkakor med sylt.jpg': the name must be lower-case ASCII"),
    ("photo outside the folder", lambda c: c.replace(RECIPE, '"pannkakor.jpg"', '"../pannkakor.jpg"'), "must be the name of a file in the recipe's folder (RF-16)"),
    ("photo listed twice", lambda c: c.replace(RECIPE, '["pannkakor.jpg"]', '["pannkakor.jpg", "pannkakor.jpg"]'), "photo 'pannkakor.jpg' is listed twice (RF-16)"),
    ("file that is neither recipe nor photo", lambda c: c.path("recipes/pannkakor/scan.jpg").write_bytes(b"x"),
     "recipes/pannkakor/scan.jpg:1: neither the recipe file nor one of its photos: source material is never committed (RF-9)"),
    ("folder inside a recipe's folder", lambda c: c.write("recipes/pannkakor/original/note.txt", "x"),
     "recipes/pannkakor/original:1: neither the recipe file nor one of its photos"),
    ("file beside the recipe folders", lambda c: c.write("recipes/notes.txt", "x"), "recipes/notes.txt:1: only recipe folders belong in recipes/ (RF-9)"),
    ("folder without a recipe file", lambda c: c.write("recipes/vafflor/vafflor.md", "x"), "recipes/vafflor:1: no recipe.toml (RF-9)"),
    # The files themselves.
    ("unknown key", lambda c: c.replace(RECIPE, "servings = 4", "servings = 4\ndifficulty = 2"), f"{RECIPE}:3: unknown key 'difficulty' (RF-17)"),
    ("recipe that is not TOML", lambda c: c.replace(RECIPE, "servings = 4", "servings = "), f"{RECIPE}:2: not valid TOML"),
    # The catalogue.
    ("unknown store section", lambda c: c.replace(INGREDIENTS, 'section = "dairy"', 'section = "cheese-counter"'),
     f"{INGREDIENTS}:1: milk: section 'cheese-counter' is not in catalogue/sections.toml (RF-5)"),
    ("ingredient without a section", lambda c: c.replace(INGREDIENTS, 'section = "dairy"\n', ""), "milk: no section (RF-5)"),
    ("catalogue name without a language", lambda c: c.replace(INGREDIENTS, ', en = "milk"', ""), "milk: name: no text for 'en' (RF-3)"),
    ("staple that is not true or false", lambda c: c.replace(INGREDIENTS, "staple = true", 'staple = "yes"'),
     f"{INGREDIENTS}:9: salt: staple must be true or false (RF-5)"),
    ("catalogue id in upper case", lambda c: c.replace(INGREDIENTS, "[milk]", "[Milk]"), "the id 'Milk' must be lower-case ASCII"),
    ("catalogue id that ends in a new line", lambda c: c.replace("catalogue/tags.toml", "[dessert]", '["dessert\\n"]'),
     "catalogue/tags.toml:1: the id 'dessert\\n' must be lower-case ASCII"),
    ("unknown key in the catalogue", lambda c: c.replace(INGREDIENTS, "staple = true", "staple = true\nbrand = 1"), "salt: unknown key 'brand' (RF-17)"),
    ("section without a name", lambda c: c.replace("catalogue/sections.toml", ', en = "Dairy"', ""), "dairy: name: no text for 'en' (RF-3)"),
    ("tag without a name", lambda c: c.replace("catalogue/tags.toml", 'name = { sv = "Efterrätt", en = "Dessert" }', ""), "dessert: no name (RF-4)"),
    ("unit with an unknown dimension", lambda c: c.replace(UNITS, 'dimension = "mass"', 'dimension = "weight"'),
     "g: dimension must be one of volume, mass, count (RF-6)"),
    ("unit without a factor", lambda c: c.replace(UNITS, "factor = 100", "factor = 0"), "dl: factor must be a number above zero (RF-6)"),
    ("unit without a label", lambda c: c.replace(UNITS, 'label = { sv = "g", en = "g" }\n', ""), "g: no label (RF-6)"),
    ("shown as an unknown unit", lambda c: c.replace(UNITS, 'show_as = { en = "ml" }', 'show_as = { en = "cl" }'), "dl: show_as: 'cl' is not a unit (RF-7)"),
    ("shown as a unit of another dimension", lambda c: c.replace(UNITS, 'show_as = { en = "ml" }', 'show_as = { en = "g" }'),
     "dl: show_as: 'g' is not a unit of volume (RF-7)"),
    ("shown as, for a language the site lacks", lambda c: c.replace(UNITS, 'show_as = { en = "ml" }', 'show_as = { ru = "ml" }'),
     "dl: show_as: 'ru' is not a site language (RF-7)"),
    ("catalogue file that is missing", lambda c: c.delete("catalogue/tags.toml"), "catalogue/tags.toml:1: the file is missing"),
    # The settings.
    ("no languages", lambda c: c.replace("site.toml", 'languages = ["sv", "en"]', "languages = []"), "site.toml:1: languages must list at least one language code (RF-1)"),
    ("language that is not a code", lambda c: c.replace("site.toml", '"en"', '"English"'), "languages: 'English' is not a code of two or three lower-case letters (RF-1)"),
    ("language code that ends in a new line", lambda c: c.replace("site.toml", '"en"', '"en\\n"'),
     "is not a code of two or three lower-case letters (RF-1)"),
    ("language listed twice", lambda c: c.replace("site.toml", '"en"', '"sv"'), "languages: 'sv' is listed twice (RF-1)"),
    ("photo limit", lambda c: c.replace("site.toml", "max_kb = 1", "max_kb = -1"), "site.toml:5: photos.max_kb must be a whole number above zero (RF-16)"),
    ("unknown setting", lambda c: c.append("site.toml", "\n[theme]\ncolour = 1\n"), "site.toml:7: unknown key 'theme' (RF-17)"),
    ("address that is not https", lambda c: c.replace("site.toml", "https://example.test", "http://example.test"), f"site.toml:2: {ADDRESS_FORM} (RF-22)"),
    ("address without a host", lambda c: c.replace("site.toml", "https://example.test/recipes/", "/recipes/"), f"site.toml:2: {ADDRESS_FORM} (RF-22)"),
    ("address that does not end in a slash", lambda c: c.replace("site.toml", "/recipes/", "/recipes"), f"site.toml:2: {ADDRESS_FORM} (RF-22)"),
    ("address with a query", lambda c: c.replace("site.toml", "/recipes/", "/recipes/?a=1"), f"site.toml:2: {ADDRESS_FORM} (RF-22)"),
    ("address with a fragment", lambda c: c.replace("site.toml", "/recipes/", "/recipes/#top/"), f"site.toml:2: {ADDRESS_FORM} (RF-22)"),
    ("address with a space", lambda c: c.replace("site.toml", "/recipes/", "/my recipes/"), f"site.toml:2: {ADDRESS_FORM} (RF-22)"),
    ("address that is not a text", lambda c: c.replace("site.toml", '"https://example.test/recipes/"', "true"), f"site.toml:2: {ADDRESS_FORM} (RF-22)"),
    ("settings file that is missing", lambda c: c.delete("site.toml"), "site.toml:1: the file is missing"),
]


class RecipeCheckTest(unittest.TestCase):
    def test_repository_passes(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = recipe_check.main(["--root", str(ROOT)])
        self.assertEqual(code, 0, out.getvalue())

    def test_valid_collection_passes(self):
        c = Collection()
        try:
            code, out = c.check()
            self.assertEqual((code, out), (0, "recipe_check: OK (1 recipe(s), 3 ingredient(s))\n"))
        finally:
            c.close()

    def test_planted_faults(self):
        for name, mutate, expected in CASES:
            with self.subTest(name):
                c = Collection()
                try:
                    mutate(c)
                    code, out = c.check()
                    self.assertEqual(code, 1, out)
                    self.assertIn(expected, out)
                finally:
                    c.close()

    def test_a_quantity_just_large_enough_to_show_passes(self):
        # 0.005 is the smallest that two decimals do not round to 0 (RF-21): a page writes it as 0.01.
        for unit, quantity in (("dl", "0.005"), ("g", "0.005"), ("pcs", "0.01")):
            with self.subTest(unit):
                c = Collection()
                try:
                    c.replace(RECIPE, 'quantity = 6\nunit = "dl"', f'quantity = {quantity}\nunit = "{unit}"')
                    code, out = c.check()
                    self.assertEqual(code, 0, out)
                finally:
                    c.close()
        # Shown in a larger unit, the quantity must be large enough there too.
        c = Collection()
        try:
            c.replace(UNITS, 'label = { sv = "ml", en = "ml" }', 'label = { sv = "ml", en = "ml" }\nshow_as = { en = "dl" }')
            c.replace(RECIPE, 'quantity = 6\nunit = "dl"', 'quantity = 0.5\nunit = "ml"')
            code, out = c.check()
            self.assertEqual(code, 0, out)
        finally:
            c.close()

    def test_a_recipe_with_two_groups_passes(self):
        c = Collection()
        try:
            grouped(c)
            code, out = c.check()
            self.assertEqual(code, 0, out)
            recipe = recipe_check.load(c.root)[0].recipes["pannkakor"]
            self.assertEqual(recipe["groups"]["batter"], {"heading": {"sv": "Smet", "en": "Batter"}})
            self.assertEqual([item["group"] for item in recipe["ingredients"]], ["batter", "batter", "seasoning"])
        finally:
            c.close()

    def test_ingredients_without_a_group_may_come_before_the_first_group(self):
        # What comes first is shown under no group's heading (RF-23).
        c = Collection()
        try:
            in_groups(('id = "wheat-flour"\ngroup = "batter"', 'id = "wheat-flour"'))(c)
            code, out = c.check()
            self.assertEqual(code, 0, out)
        finally:
            c.close()

    def test_a_recipe_with_an_optional_ingredient_and_two_alternative_groups_passes(self):
        c = Collection()
        try:
            chosen(c)
            code, out = c.check()
            self.assertEqual(code, 0, out)
            recipe = recipe_check.load(c.root)[0].recipes["pannkakor"]
            self.assertEqual({key: group.get("one_of") for key, group in recipe["groups"].items()},
                             {"batter": None, "sweet": "finish", "salty": "finish"})
            self.assertEqual([item.get("optional") for item in recipe["ingredients"]], [None, None, True])
        finally:
            c.close()

    def test_an_ingredient_may_say_that_it_is_needed(self):
        # Like staple (RF-5): true or false, and without it the ingredient is needed (RF-25).
        c = Collection()
        try:
            c.replace(RECIPE, 'id = "milk"', 'id = "milk"\noptional = false')
            code, out = c.check()
            self.assertEqual(code, 0, out)
        finally:
            c.close()

    def test_a_recipe_may_have_two_choices_and_a_group_after_them(self):
        # Each choice's groups stand together (RF-26). A group that is no alternative may follow.
        c = Collection()
        try:
            chosen(c)
            c.replace(RECIPE, "[[steps]]", '[groups.serving]\nheading = { sv = "Servering", en = "To serve" }\n\n'
                      + "".join(f'[groups.{key}]\nheading = {{ sv = "{key}", en = "{key}" }}\none_of = "side"\n\n' for key in ("jam", "cream"))
                      + "".join(f'[[ingredients]]\nid = "milk"\ngroup = "{key}"\n\n' for key in ("jam", "cream", "serving")) + "[[steps]]")
            code, out = c.check()
            self.assertEqual(code, 0, out)
        finally:
            c.close()

    def test_settings_without_an_address_pass(self):
        # The address is for what needs a full address, and a collection may lack it (RF-22).
        c = Collection()
        try:
            c.replace("site.toml", 'address = "https://example.test/recipes/"\n', "")
            self.assertEqual(c.check()[0], 0)
            collection, problems = recipe_check.load(c.root)
            self.assertEqual((collection.address, problems), (None, []))
        finally:
            c.close()

    def test_a_recipe_without_the_optional_fields_passes(self):
        c = Collection()
        try:
            c.delete(PHOTO)
            text = c.read(RECIPE)
            for line in ("active_minutes = 30\n", "total_minutes = 45\n", 'tags = ["dessert"]\n', 'photos = ["pannkakor.jpg"]\n',
                         '[description]\nsv = "Tunna pannkakor."\nen = "Thin pancakes."\n', '[[notes]]\nsv = "Servera med sylt."\nen = "Serve with jam."\n'):
                self.assertIn(line, text)
                text = text.replace(line, "")
            c.write(RECIPE, text)
            code, out = c.check()
            self.assertEqual(code, 0, out)
        finally:
            c.close()

    def test_every_kind_of_source_passes(self):
        for text in ('kind = "person"\n', 'kind = "person"\nname = "Mormor"\n', 'kind = "book"\ntitle = "Vår kokbok"\nauthor = "KF"\n',
                     'kind = "web"\nurl = "https://example.com/pannkakor"\n', 'kind = "web"\nurl = "https://example.com/"\ntitle = "Example"\n'):
            with self.subTest(text):
                c = Collection()
                try:
                    source("[source]\n" + text)(c)
                    code, out = c.check()
                    self.assertEqual(code, 0, out)
                finally:
                    c.close()

    def test_no_recipes_is_not_an_error(self):
        c = Collection()
        try:
            c.delete(PHOTO)
            c.delete(RECIPE)
            c.path("recipes/pannkakor").rmdir()
            c.path("recipes").rmdir()
            code, out = c.check()
            self.assertEqual((code, out), (0, "recipe_check: OK (0 recipe(s), 3 ingredient(s))\n"))
        finally:
            c.close()

    def test_output_is_sorted_and_summarised(self):
        c = Collection()
        try:
            c.replace(RECIPE, 'unit = "dl"', 'unit = "cup"')
            c.replace(INGREDIENTS, 'section = "dairy"', 'section = "cheese-counter"')
            c.write("recipes/notes.txt", "x")
            code, out = c.check()
            lines = out.strip().splitlines()
            self.assertEqual(code, 1, out)
            self.assertEqual(lines[:-1], sorted(lines[:-1]))
            self.assertEqual(lines[-1], "recipe_check: 3 error(s)")
        finally:
            c.close()

    def test_load_returns_what_the_files_hold(self):
        # The build script reads the collection through load(), so that it
        # builds only from what the check has seen.
        c = Collection()
        try:
            collection, problems = recipe_check.load(c.root)
            self.assertEqual(problems, [])
            self.assertEqual(collection.languages, ["sv", "en"])
            self.assertEqual(collection.address, "https://example.test/recipes/")
            self.assertEqual(list(collection.sections), ["dairy", "pantry"])
            self.assertEqual(collection.units["dl"]["factor"], 100)
            self.assertTrue(collection.ingredients["salt"]["staple"])
            self.assertEqual(collection.recipes["pannkakor"]["title"]["en"], "Pancakes")
        finally:
            c.close()

    def test_the_examples_on_the_contract_page_are_true(self):
        examples = re.findall(r"^```toml\n(.*?)^```", (ROOT / CONTRACT).read_text(encoding="utf-8"), re.S | re.M)
        recipe, groups, choice, *entries = examples
        t = Tree()
        try:
            for path in [ROOT / "site.toml", *sorted((ROOT / "catalogue").iterdir())]:
                t.write(path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf-8"))
            t.write("recipes/dillpotatis/recipe.toml", recipe)
            t.path("recipes/dillpotatis/dillpotatis.jpg").write_bytes(b"x")
            # The example of groups is the ingredients of a recipe, so it stands in for the complete one's.
            self.assertTrue(groups.startswith("[groups."), groups)
            before, rest = recipe.split("[[ingredients]]", 1)
            t.write("recipes/paj/recipe.toml", before.replace('photos = ["dillpotatis.jpg"]\n', "") + groups + "\n[[steps]]" + rest.split("[[steps]]", 1)[1])
            # So does the example of a choice, with its optional ingredient.
            self.assertIn('one_of = "', choice)
            self.assertIn("optional = true", choice)
            t.write("recipes/brod/recipe.toml", before.replace('photos = ["dillpotatis.jpg"]\n', "") + choice + "\n[[steps]]" + rest.split("[[steps]]", 1)[1])
            collection, problems = recipe_check.load(t.root)
            self.assertEqual([p.render() for p in problems], [])
            self.assertEqual({item["group"] for item in collection.recipes["paj"]["ingredients"]}, set(collection.recipes["paj"]["groups"]))
            alternatives = [key for key, group in collection.recipes["brod"]["groups"].items() if "one_of" in group]
            self.assertEqual(len(alternatives), 2)
            self.assertEqual([item["id"] for item in collection.recipes["brod"]["ingredients"] if item.get("optional")], ["sea-salt-flakes"])
            # The catalogue entries shown are the catalogue's own.
            catalogue = collection.ingredients | collection.units
            self.assertEqual(len(entries), 2)
            for entry in entries:
                for key, value in tomllib.loads(entry).items():
                    self.assertEqual(value, catalogue[key], key)
        finally:
            t.close()

    def test_internal_error_exits_2(self):
        err = io.StringIO()
        with mock.patch.object(recipe_check, "load", side_effect=RuntimeError("boom")), contextlib.redirect_stderr(err):
            code = recipe_check.main(["--root", str(ROOT)])
        self.assertEqual(code, 2)
        self.assertIn("internal error", err.getvalue())


if __name__ == "__main__":
    unittest.main()
