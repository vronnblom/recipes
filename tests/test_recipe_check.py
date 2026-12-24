"""Tests of tools/recipe_check.py.

Each case builds a small valid collection, plants one fault and expects the
check's message. The collection has two site languages, not the site's own
list, so a check that hard-codes the languages fails here. The repository's
own recipes must pass too.
"""
from __future__ import annotations

import contextlib
import datetime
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
TABLES = "catalogue/food-tables.toml"
STORES = "catalogue/stores.toml"
ADDRESS_FORM = "address must be one https:// address that ends in /, with no query, fragment or space"
# Where the small collection's settings say the Android application is (RF-40), on another host than the site.
APPLICATION = "https://example.org/recipes/releases/latest"
APPLICATION_FORM = "application must be one https:// address, with no space"

FILES = {
    "site.toml": """\
languages = ["sv", "en"]
address = "https://example.test/recipes/"
application = "https://example.org/recipes/releases/latest"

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
    # Two food tables: one whose weight of a piece is of what is eaten, and one that does not say.
    TABLES: """\
[nordic]
name = "Nordic table"
address = "https://example.test/nordic/"
licence = "CC BY 4.0"
licence_address = "https://example.test/by/"
licence_read = 2026-12-22
credit = "Nordic table 2026. Example Food Agency."
edition = "2026"
pieces = "eaten"

[western]
name = "Western table"
address = "https://example.test/western/"
licence = "CC0 1.0"
licence_address = "https://example.test/zero/"
licence_read = 2026-12-22
credit = "Example Department of Agriculture. Western table."
edition = "2018-04"
""",
    # Two stores (ADR 0020). The first has its shelves from the owner's walk. Its walk is neither the order
    # of its labels nor that of the sections: the flour is passed before the milk. One of its shelves holds
    # no ingredient, and the salt has no shelf there. The second has its shelves from its own site.
    STORES: """\
[corner-shop]
name = "Corner Shop"
checked = 2026-12-20
from = "walk"
walk = ["B4", "12", "3"]

[corner-shop.shelves]
wheat-flour = "B4"
milk = "3"

[big-market]
name = "Big Market"
checked = 2026-11-02
from = "site"
address = "https://example.test/big-market/"
terms_read = 2026-11-01
credit = "Shelves: Big Market."
walk = ["1", "2"]

[big-market.shelves]
milk = "1"
salt = "2"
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


def timed(c: Tree, first: str = "[5]", second: str = "[2, 10]") -> None:
    """Give the recipe's two steps their times (RF-39), as the recipe file writes them."""
    c.replace(RECIPE, 'sv = "Vispa ihop."', f'minutes = {first}\nsv = "Vispa ihop."')
    c.replace(RECIPE, 'sv = "Stek."', f'minutes = {second}\nsv = "Stek."')


def in_times(second: str) -> callable:
    """A fault planted in the times of the second step, beside a first step whose times are right."""
    return lambda c: timed(c, second=second)


MILK = """\
food = { table = "nordic", id = "01.001" }
per_100g = { energy_kj = 264, energy_kcal = 63, fat = 3.5, saturated_fat = 2.3, carbohydrate = 4.5, sugars = 4.5, fibre = 0, protein = 3.4, salt = 0.1, vitamin_a = 31, vitamin_d = 0, vitamin_b12 = 0.4, vitamin_c = 0, folate = 5, calcium = 115, iron = 0, potassium = 157 }
weights = { dl = { g = 103, from = "table" } }
"""

# An egg weighed whole on the scale, with the part of it that its food table says is eaten.
EGG = """
[egg]
section = "dairy"
name = { sv = "ägg", en = "eggs" }
food = { table = "nordic", id = "02.001" }
per_100g = { energy_kj = 620, energy_kcal = 149, fat = 10.7, saturated_fat = 3, carbohydrate = 0.3, sugars = 0.3, fibre = 0, protein = 13, salt = 0.4, vitamin_a = 175, vitamin_d = 2.5, vitamin_b12 = 1.3, vitamin_c = 0, folate = 68, calcium = 55, iron = 2, potassium = 140 }
weights = { pcs = { g = 63, from = "scale", eaten = 88 } }
"""


def in_stores(*changes: tuple[str, str]) -> callable:
    """A fault planted in the stores of the small collection."""
    return lambda c: [c.replace(STORES, old, new) for old, new in changes]


TIMES_FORM = "minutes must be a list of whole numbers above zero, at least one (RF-39)"
ONE_LINE = "on one line, with no space at either end and no character that a page does not show"
SHELF_FORM = f"must be 1 to 12 characters {ONE_LINE}"


def figured(c: Tree) -> None:
    """Give the catalogue figures (RF-29 to RF-33): the milk gets them, and an egg joins with its own.

    The flour and the salt keep none, as an ingredient may. The files of the
    small collection stay as they are, so the line numbers of the other cases hold.
    """
    c.replace(INGREDIENTS, 'name = { sv = "mjölk", en = "milk" }\n', 'name = { sv = "mjölk", en = "milk" }\n' + MILK)
    c.append(INGREDIENTS, EGG)


def in_figures(*changes: tuple[str, str], rel: str = INGREDIENTS) -> callable:
    """A fault planted in the catalogue once it has its figures."""
    return lambda c: (figured(c), *(c.replace(rel, old, new) for old, new in changes))


def in_tables(*changes: tuple[str, str]) -> callable:
    """A fault planted in the food tables, beside a catalogue with figures."""
    return in_figures(*changes, rel=TABLES)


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
    # A step's times.
    ("time of zero", in_times("[2, 0]"), f"{RECIPE}:41: step 2: {TIMES_FORM}"),
    ("time below zero", in_times("[-5]"), f"step 2: {TIMES_FORM}"),
    ("time that is a fraction", in_times("[1.5]"), f"step 2: {TIMES_FORM}"),
    ("time that is a text", in_times('["10"]'), f"step 2: {TIMES_FORM}"),
    ("time that is true", in_times("[true]"), f"step 2: {TIMES_FORM}"),
    ("time that is a range", in_times("[[25, 30]]"), f"step 2: {TIMES_FORM}"),
    ("time beyond any clock", in_times("[" + "9" * 400 + "]"), f"step 2: {TIMES_FORM}"),
    ("time outside a list", in_times("10"), f"step 2: {TIMES_FORM}"),
    ("list of no time", in_times("[]"), f"step 2: {TIMES_FORM}"),
    ("times on a note", lambda c: c.replace(RECIPE, 'sv = "Servera med sylt."', 'minutes = [5]\nsv = "Servera med sylt."'),
     "note 1: 'minutes' is not a site language (RF-3)"),
    ("times on the title", lambda c: c.replace(RECIPE, 'sv = "Pannkakor"', 'minutes = [5]\nsv = "Pannkakor"'),
     "title: 'minutes' is not a site language (RF-3)"),
    ("times on the recipe", lambda c: c.replace(RECIPE, "servings = 4", "servings = 4\nminutes = [5]"), f"{RECIPE}:3: unknown key 'minutes' (RF-17)"),
    ("another key on a step", lambda c: c.replace(RECIPE, 'sv = "Stek."', 'timer = [5]\nsv = "Stek."'), "step 2: 'timer' is not a site language (RF-3)"),
    ("step with times and a missing translation", lambda c: (timed(c), c.replace(RECIPE, 'en = "Fry."\n', "")), "step 2: no text for 'en' (RF-3)"),
    ("step with times and no text", lambda c: c.replace(RECIPE, 'sv = "Stek."\nen = "Fry."\n', "minutes = [5]\n"), "step 2: no text for 'sv' (RF-3)"),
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
    # The food tables (RF-28).
    ("food table with no licence", in_tables(('licence = "CC BY 4.0"\n', "")), f"{TABLES}:1: nordic: no licence (RF-28)"),
    ("food table with no way to be named", in_tables(('credit = "Nordic table 2026. Example Food Agency."\n', "")), f"{TABLES}:1: nordic: no credit (RF-28)"),
    ("food table with an empty name", in_tables(('name = "Western table"', 'name = " "')), f"{TABLES}:11: western: name is empty (RF-28)"),
    ("food table with no edition", in_tables(('edition = "2026"\n', "")), "nordic: no edition (RF-28)"),
    ("food table whose edition is a number", in_tables(('edition = "2026"', "edition = 2026")), "nordic: edition is empty (RF-28)"),
    ("food table whose address is no web address", in_tables(('address = "https://example.test/nordic/"', 'address = "example.test"')),
     "nordic: address must be one web address that starts with http:// or https:// (RF-28)"),
    ("food table with no address of its licence", in_tables(('licence_address = "https://example.test/by/"\n', "")), "nordic: no licence_address (RF-28)"),
    ("food table whose licence was read on no date", in_tables(("licence_read = 2026-12-22\n", "")), "nordic: no licence_read (RF-28)"),
    ("food table whose licence was read at a time that is no date", in_tables(("licence_read = 2026-12-22", 'licence_read = "last week"')),
     "nordic: licence_read must be a date, such as 2026-12-22 (RF-28)"),
    ("food table that weighs a piece in a way the format does not name", in_tables(('pieces = "eaten"', 'pieces = "peeled"')),
     'nordic: pieces must be "eaten" or "whole" (RF-28)'),
    ("food table with a key of its own", in_tables(('edition = "2026"', 'edition = "2026"\ncountry = "NO"')), "nordic: unknown key 'country' (RF-17)"),
    ("food table id in upper case", in_tables(("[western]", "[Western]")), f"{TABLES}:11: the id 'Western' must be lower-case ASCII"),
    ("food tables file that is missing", lambda c: c.delete(TABLES), f"{TABLES}:1: the file is missing (RF-17)"),
    # An ingredient's food (RF-29).
    ("figures with no food", in_figures(('food = { table = "nordic", id = "01.001" }\n', "")), f"{INGREDIENTS}:1: milk: food and per_100g go together (RF-29)"),
    ("food with no figures", in_figures((EGG.splitlines()[5] + "\n", "")), "egg: food and per_100g go together (RF-29)"),
    ("food that is not a table", in_figures(('food = { table = "nordic", id = "01.001" }', 'food = "nordic 01.001"')),
     "milk: food must name a food table and the food's id in it (RF-29)"),
    ("food with no table", in_figures(('food = { table = "nordic", id = "01.001" }', 'food = { id = "01.001" }')), "milk: food: no table (RF-29)"),
    ("food from a table the catalogue lacks", in_figures(('table = "nordic", id = "01.001"', 'table = "fineli", id = "01.001"')),
     f"milk: food: table 'fineli' is not in {TABLES} (RF-29)"),
    ("food with no id", in_figures(('food = { table = "nordic", id = "01.001" }', 'food = { table = "nordic" }')), "milk: food: no id (RF-29)"),
    ("food whose id is a number", in_figures(('id = "01.001"', "id = 1001")), "milk: food: id must be a text that is not empty (RF-29)"),
    ("food with a key of its own", in_figures(('id = "01.001" }', 'id = "01.001", name = "Milk, whole" }')), "milk: food: unknown key 'name' (RF-17)"),
    # The figures (RF-30).
    ("figures that lack one", in_figures((", iron = 0, potassium = 157", ", potassium = 157")), "milk: per_100g: no iron (RF-30)"),
    ("figure the format does not name", in_figures(("potassium = 157 }", "potassium = 157, zinc = 0.4 }")), "milk: per_100g: 'zinc' is not a figure (RF-30)"),
    ("figures that are not a table", in_figures((MILK.splitlines()[1], "per_100g = 264")), "milk: per_100g must hold the figures (RF-30)"),
    ("figure that is not a number", in_figures(("protein = 3.4", 'protein = "3,4"')), "milk: per_100g: protein must be a number, zero or above (RF-30)"),
    ("figure below zero", in_figures(("vitamin_b12 = 0.4", "vitamin_b12 = -0.4")), "milk: per_100g: vitamin_b12 must be a number, zero or above (RF-30)"),
    ("figure that is true", in_figures(("calcium = 115", "calcium = true")), "milk: per_100g: calcium must be a number, zero or above (RF-30)"),
    ("figure without end", in_figures(("folate = 5", "folate = inf")), "milk: per_100g: folate must be a number, zero or above (RF-30)"),
    ("figure beyond any number a food can hold", in_figures(("folate = 5", "folate = " + "9" * 400)),
     "milk: per_100g: folate must be a number, zero or above (RF-30)"),
    ("more than 100 g of salt in 100 g", in_figures(("salt = 0.1", "salt = 101")), "milk: per_100g: salt 101 is more than 100 g in 100 g (RF-30)"),
    # Figures that can't be true together (RF-31).
    ("energy in kJ and in kcal that disagree", in_figures(("energy_kcal = 63", "energy_kcal = 36")),
     "milk: per_100g: energy_kj 264 and energy_kcal 36 disagree: 1 kcal is 4.184 kJ (RF-31)"),
    ("energy far above what the figures give", in_figures(("fat = 10.7", "fat = 1.07")),
     "egg: per_100g: energy_kj 620 is far from the 266 kJ that its fat, carbohydrate, fibre and protein give (RF-31)"),
    ("energy far below what the figures give", in_figures(("carbohydrate = 4.5, sugars = 4.5", "carbohydrate = 45, sugars = 4.5")),
     "milk: per_100g: energy_kj 264 is far from the 952 kJ that its fat, carbohydrate, fibre and protein give (RF-31)"),
    ("saturated fat above fat", in_figures(("saturated_fat = 2.3", "saturated_fat = 23")), "milk: per_100g: saturated_fat 23 is above fat 3.5 (RF-31)"),
    ("sugars above carbohydrate", in_figures(("sugars = 4.5", "sugars = 45")), "milk: per_100g: sugars 45 is above carbohydrate 4.5 (RF-31)"),
    # The weight of a decilitre and of a piece (RF-32).
    ("weight that is not above zero", in_figures(("g = 103", "g = 0")), "milk: weights: dl: g must be a number above zero (RF-32)"),
    ("weight that is not a number", in_figures(("g = 63", 'g = "63"')), f"{INGREDIENTS}:17: egg: weights: pcs: g must be a number above zero (RF-32)"),
    ("weight for a unit that has none", in_figures(('weights = { dl = { g = 103, from = "table" } }', 'weights = { tbsp = { g = 15, from = "table" } }')),
     "milk: weights: 'tbsp' has no weight of its own: a weight is for dl or pcs (RF-32)"),
    ("weight that does not say where it came from", in_figures(('{ g = 103, from = "table" }', "{ g = 103 }")), "milk: weights: dl: no from (RF-32)"),
    ("weight from somewhere the format does not name", in_figures(('{ g = 103, from = "table" }', '{ g = 103, from = "memory" }')),
     'milk: weights: dl: from must be "table" or "scale" (RF-32)'),
    ("weight that is only a number", in_figures(('dl = { g = 103, from = "table" }', "dl = 103")), "milk: weights: dl must hold g and from (RF-32)"),
    ("weights that are not a table", in_figures(('weights = { dl = { g = 103, from = "table" } }', "weights = 103")),
     "milk: weights must hold the weight of dl or of pcs (RF-32)"),
    ("weight from the table of an ingredient that names no food",
     lambda c: c.replace(INGREDIENTS, 'name = { sv = "vetemjöl", en = "wheat flour" }', 'name = { sv = "vetemjöl", en = "wheat flour" }\nweights = { dl = { g = 60, from = "table" } }'),
     f'{INGREDIENTS}:5: wheat-flour: weights: dl: from is "table", and the ingredient names no food (RF-32)'),
    ("weight with a key of its own", in_figures(('{ g = 103, from = "table" }', '{ g = 103, from = "table", note = "full" }')),
     "milk: weights: dl: unknown key 'note' (RF-17)"),
    # The part of a piece that is eaten (RF-33).
    ("eaten above the whole piece", in_figures(("eaten = 88", "eaten = 188")),
     "egg: weights: pcs: eaten must be a number above zero and at most 100 (RF-33)"),
    ("eaten of zero", in_figures(("eaten = 88", "eaten = 0")), "egg: weights: pcs: eaten must be a number above zero and at most 100 (RF-33)"),
    ("eaten on the weight of a decilitre", in_figures(('{ g = 103, from = "table" }', '{ g = 103, from = "table", eaten = 90 }')),
     "milk: weights: dl: eaten goes with the weight of a piece only (RF-33)"),
    ("eaten in an ingredient that names no food",
     lambda c: c.replace(INGREDIENTS, 'name = { sv = "vetemjöl", en = "wheat flour" }',
                         'name = { sv = "vetemjöl", en = "wheat flour" }\nweights = { pcs = { g = 60, from = "scale", eaten = 90 } }'),
     "wheat-flour: weights: pcs: eaten is a food table's figure, and the ingredient names no food (RF-33)"),
    ("eaten beside a table's weight that is already of what is eaten", in_figures(('from = "scale", eaten = 88', 'from = "table", eaten = 88')),
     "egg: weights: pcs: eaten must be left out: the weight of a piece in 'nordic' is of what is eaten (RF-33)"),
    ("no eaten beside a table's weight of the whole piece",
     lambda c: (figured(c), c.replace(TABLES, 'pieces = "eaten"', 'pieces = "whole"'), c.replace(INGREDIENTS, 'from = "scale", eaten = 88', 'from = "table"')),
     "egg: weights: pcs: no eaten: the weight of a piece in 'nordic' is of the whole piece (RF-33)"),
    # The stores (RF-34 to RF-38).
    ("store that names an ingredient the catalogue lacks", in_stores(('milk = "3"', 'oat-milk = "3"')),
     f"{STORES}:9: corner-shop: shelves: 'oat-milk' is not in catalogue/ingredients.toml (RF-38)"),
    ("shelf that is not in the store's walk", in_stores(('milk = "3"', 'milk = "7"')),
     f"{STORES}:9: corner-shop: shelves: milk: shelf '7' is not in the store's walk (RF-38)"),
    ("shelf that is in another store's walk only", in_stores(('salt = "2"', 'salt = "12"')),
     f"{STORES}:22: big-market: shelves: salt: shelf '12' is not in the store's walk (RF-38)"),
    ("walk that names a shelf twice", in_stores(('walk = ["B4", "12", "3"]', 'walk = ["B4", "12", "3", "12"]')),
     f"{STORES}:5: corner-shop: walk: shelf '12' is listed twice (RF-37)"),
    ("shelf that is a number", in_stores(('milk = "3"', "milk = 3")),
     f'{STORES}:9: corner-shop: shelves: milk: a shelf must be a text in quotes, such as "12" (RF-37)'),
    ("shelf of the walk that is a number", in_stores(('walk = ["1", "2"]', 'walk = ["1", 2]')),
     f'{STORES}:18: big-market: walk: shelf 2 must be a text in quotes, such as "12" (RF-37)'),
    ("shelf that is empty", in_stores(('walk = ["1", "2"]', 'walk = ["1", "2", ""]')), f"big-market: walk: shelf '' {SHELF_FORM} (RF-37)"),
    ("shelf that is too long", in_stores(('"B4"', '"Baking, row 4"'), ('"B4"', '"Baking, row 4"')),
     f"{STORES}:5: corner-shop: walk: shelf 'Baking, row 4' {SHELF_FORM} (RF-37)"),
    ("shelf of an ingredient that is too long", in_stores(('wheat-flour = "B4"', 'wheat-flour = "Baking, row 4"')),
     f"{STORES}:8: corner-shop: shelves: wheat-flour: shelf 'Baking, row 4' {SHELF_FORM} (RF-37)"),
    ("shelf with a space at its end", in_stores(('milk = "3"', 'milk = "3 "')), f"corner-shop: shelves: milk: shelf '3 ' {SHELF_FORM} (RF-37)"),
    ("shelf on two lines", in_stores(('milk = "3"', 'milk = "3\\n4"')), f"corner-shop: shelves: milk: shelf '3\\n4' {SHELF_FORM} (RF-37)"),
    ("shelf with a character no page shows", in_stores(('milk = "3"', 'milk = "3\\u200b"')), f"{SHELF_FORM} (RF-37)"),
    ("ingredient with a list of two shelves", in_stores(('milk = "3"', 'milk = ["3", "12"]')),
     f"{STORES}:9: corner-shop: shelves: milk: an ingredient has one shelf in a store, the one it is taken from (RF-38)"),
    ("shelves that are not a table", in_stores(('[corner-shop.shelves]\nwheat-flour = "B4"\nmilk = "3"\n', ""), ('from = "walk"', 'from = "walk"\nshelves = ["B4"]')),
     f"{STORES}:5: corner-shop: shelves must hold the shelf of each ingredient that has one, under the ingredient's id (RF-38)"),
    ("store with no shelves", in_stores(('[corner-shop.shelves]\nwheat-flour = "B4"\nmilk = "3"\n', "")), f"{STORES}:1: corner-shop: no shelves (RF-38)"),
    ("store with no walk", in_stores(('walk = ["1", "2"]\n', "")), f"{STORES}:11: big-market: no walk (RF-37)"),
    ("walk that is not a list", in_stores(('walk = ["1", "2"]', 'walk = "1, 2"')), f"{STORES}:18: big-market: walk must list the store's shelves, at least one (RF-37)"),
    ("walk with no shelf", in_stores(('walk = ["B4", "12", "3"]', "walk = []"), ('wheat-flour = "B4"\nmilk = "3"\n', "")),
     "corner-shop: walk must list the store's shelves, at least one (RF-37)"),
    ("store with no name", in_stores(('name = "Corner Shop"\n', "")), f"{STORES}:1: corner-shop: no name (RF-34)"),
    ("store whose name is a table of languages", in_stores(('name = "Corner Shop"', 'name = { sv = "Hörnbutiken", en = "Corner Shop" }')),
     f"{STORES}:2: corner-shop: name must be one text: a store's name is not translated (RF-34)"),
    ("store with an empty name", in_stores(('name = "Big Market"', 'name = ""')), f"{STORES}:12: big-market: name must not be empty, and must be {ONE_LINE} (RF-34)"),
    ("store whose name is only a space", in_stores(('name = "Big Market"', 'name = " "')), f"big-market: name must not be empty, and must be {ONE_LINE} (RF-34)"),
    ("store whose name is on two lines", in_stores(('name = "Big Market"', 'name = "Big\\nMarket"')), f"big-market: name must not be empty, and must be {ONE_LINE} (RF-34)"),
    ("store whose name holds a space no page shows as one", in_stores(('name = "Big Market"', 'name = "Big\\u00a0Market"')),
     f"big-market: name must not be empty, and must be {ONE_LINE} (RF-34)"),
    ("two stores with one name", in_stores(('name = "Big Market"', 'name = "Corner Shop"')),
     f"{STORES}:12: big-market: name 'Corner Shop' is the name of 'corner-shop' too (RF-34)"),
    ("store with no date", in_stores(("checked = 2026-12-20\n", "")), f"{STORES}:1: corner-shop: no checked (RF-35)"),
    ("store whose date is not one", in_stores(("checked = 2026-12-20", 'checked = "last week"')),
     f"{STORES}:3: corner-shop: checked must be a date, such as 2026-12-22 (RF-35)"),
    ("store whose date has a time", in_stores(("checked = 2026-11-02", "checked = 2026-11-02T10:00:00")),
     f"{STORES}:13: big-market: checked must be a date, such as 2026-12-22 (RF-35)"),
    ("store that does not say where its shelves come from", in_stores(('from = "walk"\n', "")), f"{STORES}:1: corner-shop: no from (RF-36)"),
    ("shelves from somewhere the format does not name", in_stores(('from = "walk"', 'from = "app"')),
     f'{STORES}:4: corner-shop: from must be "walk" or "site" (RF-36)'),
    ("shelves from a site with no address", in_stores(('address = "https://example.test/big-market/"\n', "")),
     f"{STORES}:11: big-market: a store whose shelves are from its site needs an address (RF-36)"),
    ("shelves from a site with no day its terms were read", in_stores(("terms_read = 2026-11-01\n", "")),
     f"{STORES}:11: big-market: a store whose shelves are from its site needs a terms_read (RF-36)"),
    ("store's site that is no web address", in_stores(('address = "https://example.test/big-market/"', 'address = "example.test"')),
     f"{STORES}:15: big-market: address must be one web address that starts with http:// or https:// (RF-36)"),
    ("store whose terms were read on no date", in_stores(("terms_read = 2026-11-01", 'terms_read = "in November"')),
     f"{STORES}:16: big-market: terms_read must be a date, such as 2026-12-22 (RF-36)"),
    ("store with empty words to be named by", in_stores(('credit = "Shelves: Big Market."', 'credit = ""')), f"{STORES}:17: big-market: credit is empty (RF-36)"),
    ("walked store that names a site", in_stores(('from = "walk"', 'from = "walk"\naddress = "https://example.test/corner-shop/"')),
     f"{STORES}:5: corner-shop: address goes with shelves from the store's site only (RF-36)"),
    ("walked store with words to be named by", in_stores(('from = "site"', 'from = "walk"')),
     f"{STORES}:17: big-market: credit goes with shelves from the store's site only (RF-36)"),
    ("store id in upper case", in_stores(("[corner-shop]", "[Corner-Shop]"), ("[corner-shop.shelves]", "[Corner-Shop.shelves]")),
     f"{STORES}:1: the id 'Corner-Shop' must be lower-case ASCII: letters, digits and single hyphens (RF-2)"),
    ("store with a key of its own", in_stores(('from = "walk"', 'from = "walk"\ncity = "Example"')), f"{STORES}:1: corner-shop: unknown key 'city' (RF-17)"),
    ("store that is not a table", lambda c: c.write(STORES, 'corner-shop = "Corner Shop"\n'), f"{STORES}:1: corner-shop: must be a table (RF-17)"),
    ("stores file that is missing", lambda c: c.delete(STORES), f"{STORES}:1: the file is missing (RF-17)"),
    # The settings.
    ("no languages", lambda c: c.replace("site.toml", 'languages = ["sv", "en"]', "languages = []"), "site.toml:1: languages must list at least one language code (RF-1)"),
    ("language that is not a code", lambda c: c.replace("site.toml", '"en"', '"English"'), "languages: 'English' is not a code of two or three lower-case letters (RF-1)"),
    ("language code that ends in a new line", lambda c: c.replace("site.toml", '"en"', '"en\\n"'),
     "is not a code of two or three lower-case letters (RF-1)"),
    ("language listed twice", lambda c: c.replace("site.toml", '"en"', '"sv"'), "languages: 'sv' is listed twice (RF-1)"),
    ("photo limit", lambda c: c.replace("site.toml", "max_kb = 1", "max_kb = -1"), "site.toml:6: photos.max_kb must be a whole number above zero (RF-16)"),
    ("unknown setting", lambda c: c.append("site.toml", "\n[theme]\ncolour = 1\n"), "site.toml:8: unknown key 'theme' (RF-17)"),
    ("address that is not https", lambda c: c.replace("site.toml", "https://example.test", "http://example.test"), f"site.toml:2: {ADDRESS_FORM} (RF-22)"),
    ("address without a host", lambda c: c.replace("site.toml", "https://example.test/recipes/", "/recipes/"), f"site.toml:2: {ADDRESS_FORM} (RF-22)"),
    ("address that does not end in a slash", lambda c: c.replace("site.toml", "/recipes/", "/recipes"), f"site.toml:2: {ADDRESS_FORM} (RF-22)"),
    ("address with a query", lambda c: c.replace("site.toml", "/recipes/", "/recipes/?a=1"), f"site.toml:2: {ADDRESS_FORM} (RF-22)"),
    ("address with a fragment", lambda c: c.replace("site.toml", "/recipes/", "/recipes/#top/"), f"site.toml:2: {ADDRESS_FORM} (RF-22)"),
    ("address with a space", lambda c: c.replace("site.toml", "/recipes/", "/my recipes/"), f"site.toml:2: {ADDRESS_FORM} (RF-22)"),
    ("address that is not a text", lambda c: c.replace("site.toml", '"https://example.test/recipes/"', "true"), f"site.toml:2: {ADDRESS_FORM} (RF-22)"),
    ("application's address that is not https", lambda c: c.replace("site.toml", "https://example.org", "http://example.org"), f"site.toml:3: {APPLICATION_FORM} (RF-40)"),
    ("application's address without a host", lambda c: c.replace("site.toml", APPLICATION, "/recipes/releases/latest"), f"site.toml:3: {APPLICATION_FORM} (RF-40)"),
    ("application's address with a space", lambda c: c.replace("site.toml", "/releases/latest", "/releases/the latest"), f"site.toml:3: {APPLICATION_FORM} (RF-40)"),
    ("application's address that ends in a new line", lambda c: c.replace("site.toml", '/latest"', '/latest\\n"'), f"site.toml:3: {APPLICATION_FORM} (RF-40)"),
    ("application's address that is not a text", lambda c: c.replace("site.toml", f'"{APPLICATION}"', "true"), f"site.toml:3: {APPLICATION_FORM} (RF-40)"),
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

    def test_a_catalogue_with_figures_passes(self):
        c = Collection()
        try:
            figured(c)
            code, out = c.check()
            self.assertEqual((code, out), (0, "recipe_check: OK (1 recipe(s), 4 ingredient(s))\n"))
            collection = recipe_check.load(c.root)[0]
            self.assertEqual(list(collection.food_tables), ["nordic", "western"])
            self.assertEqual(collection.food_tables["nordic"]["credit"], "Nordic table 2026. Example Food Agency.")
            milk, egg = collection.ingredients["milk"], collection.ingredients["egg"]
            self.assertEqual(milk["food"], {"table": "nordic", "id": "01.001"})
            self.assertEqual(list(milk["per_100g"]), list(recipe_check.FIGURES))
            self.assertEqual(milk["weights"], {"dl": {"g": 103, "from": "table"}})
            self.assertEqual(egg["weights"], {"pcs": {"g": 63, "from": "scale", "eaten": 88}})
            # An ingredient may have no figures (RF-29).
            self.assertNotIn("per_100g", collection.ingredients["wheat-flour"])
        finally:
            c.close()

    def test_the_stores_of_the_small_collection_are_read(self):
        c = Collection()
        try:
            collection, problems = recipe_check.load(c.root)
            self.assertEqual(problems, [])
            # In the order of the file, which is the order a page offers them in.
            self.assertEqual(list(collection.stores), ["corner-shop", "big-market"])
            corner, big = collection.stores["corner-shop"], collection.stores["big-market"]
            self.assertEqual(corner, {"name": "Corner Shop", "checked": datetime.date(2026, 12, 20), "from": "walk",
                                      "walk": ["B4", "12", "3"], "shelves": {"wheat-flour": "B4", "milk": "3"}})
            self.assertEqual((big["from"], big["address"], big["terms_read"], big["credit"]),
                             ("site", "https://example.test/big-market/", datetime.date(2026, 11, 1), "Shelves: Big Market."))
            # A shelf is never needed (ADR 0020): the salt has none in the first store, and the flour none in the second.
            self.assertNotIn("salt", corner["shelves"])
            self.assertNotIn("wheat-flour", big["shelves"])
            # The walk is the store's own order, not that of its labels.
            self.assertNotEqual(corner["walk"], sorted(corner["walk"]))
        finally:
            c.close()

    def test_a_catalogue_with_no_store_passes(self):
        # The file must exist (RF-17), and may hold no store: the site then offers none.
        for text in ("", "# The stores.\n"):
            with self.subTest(text):
                c = Collection()
                try:
                    c.write(STORES, text)
                    code, out = c.check()
                    self.assertEqual((code, out), (0, "recipe_check: OK (1 recipe(s), 3 ingredient(s))\n"))
                    self.assertEqual(recipe_check.load(c.root)[0].stores, {})
                finally:
                    c.close()

    def test_stores_at_the_edge_of_the_rules_pass(self):
        for name, changes in (
                # 12 characters, with spaces inside and a letter outside ASCII.
                ("the longest shelf", (('"B4"', '"Hylla 12 öst"'), ('"B4"', '"Hylla 12 öst"'))),
                ("a store with no shelf yet", (('wheat-flour = "B4"\nmilk = "3"\n', ""),)),
                ("shelves from a site whose terms ask for no words", (('credit = "Shelves: Big Market."\n', ""),)),
                ("two ingredients on one shelf", (('milk = "3"', 'milk = "B4"'),)),
                ("a walk of one shelf", (('walk = ["1", "2"]', 'walk = ["1"]'), ('salt = "2"\n', ""))),
                ("a shelf table written inline", (('[corner-shop.shelves]\nwheat-flour = "B4"\nmilk = "3"\n', ""),
                                                  ('from = "walk"', 'from = "walk"\nshelves = { milk = "3" }')))):
            with self.subTest(name):
                c = Collection()
                try:
                    in_stores(*changes)(c)
                    code, out = c.check()
                    self.assertEqual(code, 0, out)
                finally:
                    c.close()

    def test_a_weight_from_the_scale_needs_no_food(self):
        # The owner may weigh a decilitre before any table has the food (RF-32).
        c = Collection()
        try:
            c.replace(INGREDIENTS, 'name = { sv = "vetemjöl", en = "wheat flour" }',
                      'name = { sv = "vetemjöl", en = "wheat flour" }\nweights = { dl = { g = 60, from = "scale" } }')
            code, out = c.check()
            self.assertEqual(code, 0, out)
        finally:
            c.close()

    def test_a_table_may_weigh_the_whole_piece_or_not_say(self):
        # 'nordic' weighs what is eaten, so its weight stands alone. 'western' does not say, so an
        # entry may go either way. A table that weighs the whole piece needs the part that is eaten (RF-33).
        for table, pieces, weight in (("nordic", "eaten", '{ g = 55, from = "table" }'),
                                      ("western", None, '{ g = 50, from = "table" }'),
                                      ("western", None, '{ g = 57, from = "table", eaten = 88 }'),
                                      ("nordic", "whole", '{ g = 63, from = "table", eaten = 88 }'),
                                      ("nordic", "whole", '{ g = 63, from = "table", eaten = 100 }')):
            with self.subTest(table=table, pieces=pieces, weight=weight):
                c = Collection()
                try:
                    figured(c)
                    c.replace(INGREDIENTS, 'food = { table = "nordic", id = "02.001" }', f'food = {{ table = "{table}", id = "02.001" }}')
                    c.replace(INGREDIENTS, '{ g = 63, from = "scale", eaten = 88 }', weight)
                    if pieces == "whole":
                        c.replace(TABLES, 'pieces = "eaten"', 'pieces = "whole"')
                    code, out = c.check()
                    self.assertEqual(code, 0, out)
                finally:
                    c.close()

    def test_the_tables_own_figures_pass(self):
        # The tolerances of RF-31 were set from the three tables' foods: each table works its energy
        # out in its own way, and rounds. These are the shapes that stray furthest and are still right:
        # an oil, whose kcal are 9 for a gram where its kJ are 37; a spice whose table counts fibre as
        # carbohydrate; a food with a trace of saturated fat beside a fat rounded to 0; and one whose
        # sugars were measured apart from its carbohydrate.
        for name, figures in (
                ("oil", "energy_kj = 3700, energy_kcal = 900, fat = 100, saturated_fat = 7, carbohydrate = 0, sugars = 0, fibre = 0, protein = 0"),
                ("spice", "energy_kj = 1100, energy_kcal = 263, fat = 8.7, saturated_fat = 2.6, carbohydrate = 50.5, sugars = 0, fibre = 21.6, protein = 6.1"),
                ("fruit", "energy_kj = 1250, energy_kcal = 295, fat = 0, saturated_fat = 0.3, carbohydrate = 66, sugars = 66, fibre = 9, protein = 3"),
                ("sausage", "energy_kj = 1000, energy_kcal = 241, fat = 20, saturated_fat = 8, carbohydrate = 0.5, sugars = 2.3, fibre = 0, protein = 14"),
                ("water", "energy_kj = 0, energy_kcal = 0, fat = 0, saturated_fat = 0, carbohydrate = 0, sugars = 0, fibre = 0, protein = 0"),
                ("vinegar", "energy_kj = 76, energy_kcal = 18, fat = 0, saturated_fat = 0, carbohydrate = 0.04, sugars = 0.04, fibre = 0, protein = 0")):
            with self.subTest(name):
                c = Collection()
                try:
                    figured(c)
                    c.replace(INGREDIENTS, MILK.splitlines()[1].split(", salt")[0], "per_100g = { " + figures)
                    code, out = c.check()
                    self.assertEqual(code, 0, out)
                finally:
                    c.close()

    def test_the_figures_on_the_contract_page_are_the_checkers(self):
        # The list is closed, and stands twice: in the check and on the page (RF-30).
        page = (ROOT / CONTRACT).read_text(encoding="utf-8")
        section = page.split("### Figures\n", 1)[1].split("\n## ", 1)[0].split("\n### ", 1)[0]
        rows = re.findall(r"^\| `(\w+)` \| ([^|]+?) \|", section, re.M)
        self.assertEqual(dict(rows), recipe_check.FIGURES)
        self.assertEqual([key for key, _ in rows], list(recipe_check.FIGURES))
        self.assertEqual(len(recipe_check.FIGURES), 17)

    def test_the_repository_says_whose_the_figures_are(self):
        # The LICENSE reserves the owner's rights, and the figures are the tables' (ADR 0017).
        licence = " ".join((ROOT / "LICENSE").read_text(encoding="utf-8").split())
        tables = recipe_check.load(ROOT)[0].food_tables
        self.assertTrue(tables)
        for key, table in tables.items():
            with self.subTest(key):
                self.assertIn(table["name"], licence)
                self.assertIn(table["licence"], licence)
                self.assertIn(table["address"], licence)

    def test_the_repository_says_whose_the_shelves_from_a_site_are(self):
        # Shelves taken from a store's own site are the store's, not the owner's (ADR 0020).
        licence = " ".join((ROOT / "LICENSE").read_text(encoding="utf-8").split())
        for key, store in recipe_check.load(ROOT)[0].stores.items():
            if store["from"] == "site":
                with self.subTest(key):
                    self.assertIn(store["name"], licence)
                    self.assertIn(store["address"], licence)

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

    def test_a_step_may_have_one_time_or_several_or_none(self):
        c = Collection()
        try:
            self.assertEqual([step.get("minutes") for step in recipe_check.load(c.root)[0].recipes["pannkakor"]["steps"]], [None, None])
            timed(c)
            code, out = c.check()
            self.assertEqual(code, 0, out)
            steps = recipe_check.load(c.root)[0].recipes["pannkakor"]["steps"]
            self.assertEqual([step["minutes"] for step in steps], [[5], [2, 10]])
        finally:
            c.close()

    def test_the_times_of_a_step_keep_their_order_and_may_repeat(self):
        # They come as the words name them: fry one side for 10 minutes and the other for 10 more, then 720 to rest.
        # No time is held to total_minutes, which is 45 here: a step may name a wait the source does not count.
        c = Collection()
        try:
            timed(c, second="[10, 10, 720, 2]")
            code, out = c.check()
            self.assertEqual(code, 0, out)
            self.assertEqual(recipe_check.load(c.root)[0].recipes["pannkakor"]["steps"][1]["minutes"], [10, 10, 720, 2])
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

    def test_the_settings_say_where_the_application_is(self):
        # The site's link to the Android application leads there (RF-40, ADR 0022).
        c = Collection()
        try:
            collection, problems = recipe_check.load(c.root)
            self.assertEqual((collection.application, problems), (APPLICATION, []))
        finally:
            c.close()

    def test_settings_without_the_application_pass(self):
        # A collection may have no application, and its site then has no link to one (RF-40).
        c = Collection()
        try:
            c.replace("site.toml", f'application = "{APPLICATION}"\n', "")
            self.assertEqual(c.check()[0], 0)
            collection, problems = recipe_check.load(c.root)
            self.assertEqual((collection.application, problems), (None, []))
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
            self.assertEqual(collection.food_tables["western"]["licence"], "CC0 1.0")
            self.assertEqual(collection.stores["corner-shop"]["shelves"]["milk"], "3")
            self.assertEqual(collection.units["dl"]["factor"], 100)
            self.assertTrue(collection.ingredients["salt"]["staple"])
            self.assertEqual(collection.recipes["pannkakor"]["title"]["en"], "Pancakes")
        finally:
            c.close()

    def test_the_examples_on_the_contract_page_are_true(self):
        examples = re.findall(r"^```toml\n(.*?)^```", (ROOT / CONTRACT).read_text(encoding="utf-8"), re.S | re.M)
        recipe, groups, choice, *entries, stores = examples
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
            # The complete example has a step whose words name a time, and one whose words name none (RF-39).
            self.assertEqual([step.get("minutes") for step in tomllib.loads(recipe)["steps"]], [[20], None])
            # The stores shown are made up, so they stand in for the catalogue's own.
            t.write(STORES, stores)
            collection, problems = recipe_check.load(t.root)
            self.assertEqual([p.render() for p in problems], [])
            self.assertEqual([store["from"] for store in collection.stores.values()], ["walk", "site"])
            walked = next(iter(collection.stores.values()))
            self.assertTrue(set(walked["shelves"].values()) < set(walked["walk"]))
            self.assertNotIn(walked["walk"], (sorted(walked["walk"]), sorted(walked["walk"], key=lambda shelf: (len(shelf), shelf))))
            self.assertEqual({item["group"] for item in collection.recipes["paj"]["ingredients"]}, set(collection.recipes["paj"]["groups"]))
            alternatives = [key for key, group in collection.recipes["brod"]["groups"].items() if "one_of" in group]
            self.assertEqual(len(alternatives), 2)
            self.assertEqual([item["id"] for item in collection.recipes["brod"]["ingredients"] if item.get("optional")], ["sea-salt-flakes"])
            # The catalogue entries shown are the catalogue's own: an ingredient, one with
            # its figures and its weights, a unit and a food table.
            catalogue = collection.ingredients | collection.units | collection.food_tables
            self.assertEqual(len(entries), 4)
            shown = {}
            for entry in entries:
                for key, value in tomllib.loads(entry).items():
                    self.assertEqual(value, catalogue[key], key)
                    shown[key] = value
            with_figures = [key for key, value in shown.items() if "per_100g" in value]
            self.assertEqual(len(with_figures), 1)
            self.assertEqual(set(shown[with_figures[0]]["weights"]), {"dl", "pcs"})
            self.assertIn(shown[with_figures[0]]["food"]["table"], shown)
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
