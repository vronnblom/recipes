#!/usr/bin/env python3
"""Build the recipe site from the recipe files.

Usage:
    python3 tools/build_site.py [--root DIR] [--out DIR] [--app [DIR]]

Writes a start page and, for each site language, an index, a page per recipe
with the estimate of what a serving and the whole recipe hold, the shopping list's page with its
data file and the page of the ingredients' figures. It writes the notice a reader gets without a connection for a page
their browser does not keep and, where the settings hold the site's address,
the page for an address that does not exist. It copies the photos and the
static files, and writes the service worker that keeps the site in a reader's
browser. It stops, and writes nothing, on a recipe that fails
tools/recipe_check.py, on a site text that lacks a language and on a link
that would break when the site is served under a path. With --app it also
writes the application's data, which the Android application packs, into a
folder of its own (ADR 0021). The tool is described in
docs/components/build-script.md, and the form of the application's data in
docs/reference/application-data.md.

Standard library only (Python 3.11+): no step of the build installs a
package (ADR 0006).
"""
from __future__ import annotations

import argparse
import hashlib
import html
import itertools
import json
import math
import posixpath
import re
import shutil
import string
import sys
import tempfile
import tomllib
from fractions import Fraction
from html.parser import HTMLParser
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlsplit

import recipe_check

OUT = "_site"
TEXTS = "site/texts.toml"
TEMPLATES = "site/templates"
STATIC = "site/static"
# The build leaves this file in a folder it wrote, and empties no folder without it.
MARKER = ".build_site"

PAGE_TEMPLATES = ("page", "start", "not-found", "not-kept", "index", "search", "card", "recipe", "pick", "stepper", "list",
                  "nutrition", "food", "estimate")
# The service worker, which keeps the site for use without a connection
# (ADR 0014). The build fills it in like a page and writes it at the top of
# the site: a worker answers only for the folder it is in.
WORKER = "sw.js"
PHOTOS = "photos"
# GitHub Pages answers with this file, at the top of the site, for every
# address that leads nowhere.
NOT_FOUND = "404.html"
# The service worker answers with this file, at the top of the site, when there
# is no connection and the reader's browser does not keep the page (ADR 0014).
NOT_KEPT = "not-kept.html"
# The shopping list's page and its data file, in each language's folder. A slug
# holds no dot (RF-8), so neither name can be a recipe's address.
LIST_PAGE = "shopping-list.html"
LIST_DATA = "shopping-list.json"
# The page of the ingredients' figures, beside them, with a dot in its name for the same reason.
NUTRITION_PAGE = "nutrition.html"
# The figures of a food label, in its order, which a page shows first. The others
# are the vitamins and the minerals. The list of figures itself is the recipe
# format's (RF-30): recipe_check.FIGURES.
LABEL_FIGURES = ("energy_kj", "energy_kcal", "fat", "saturated_fat", "carbohydrate", "sugars", "fibre", "protein", "salt")
# The energy stands on one line of a page, in both of its units, each a whole number.
ENERGY = ("energy_kj", "energy_kcal")
# A figure that is part of another one, which a page shows above it, as a food label does.
PART_OF = {"saturated_fat": "fat", "sugars": "carbohydrate"}
# The measure an ingredient has a weight for, in each dimension that is not a mass, and its size in
# the dimension's base: a decilitre is 100 ml, and a piece is one (RF-32). A line in any unit of the
# dimension gets its weight from it, by the unit's factor.
MEASURES = {"volume": ("dl", 100), "count": ("pcs", 1)}
# The site text for each unit a figure is given in.
UNIT_TEXTS = {"kJ": "unit_kj", "kcal": "unit_kcal", "g": "unit_g", "mg": "unit_mg", "µg": "unit_ug", "µg RAE": "unit_ug_rae"}


def figure_text(name: str) -> str:
    """The site text that names a figure. The two energies share one."""
    return "figure_energy" if name in ENERGY else f"figure_{name}"


# The site's own texts, each with the placeholders it must hold.
TEXT_KEYS: dict[str, tuple[str, ...]] = {
    "language_name": (), "site_title": (), "language_switcher": (), "skip_to_content": (), "no_recipes": (),
    "application_link": (),
    "not_found": (), "not_kept": (),
    "servings": (), "servings_notice": ("servings",), "active_time": (), "total_time": (), "hours_short": (), "minutes_short": (), "decimal_mark": (),
    "ingredients": (), "optional": (), "one_of": (), "method": (), "notes": (),
    "source": (), "source_own": (), "source_person": ("name",), "source_person_unnamed": (),
    "source_book": ("title", "author"),
    "list_title": (), "list_add": (), "list_drop": (), "list_fewer": (), "list_more": (), "list_unavailable": (),
    "list_recipes": (), "list_empty": (), "list_browse": (), "list_to_buy": (), "list_remove": (),
    "list_store": (), "list_store_none": (), "list_store_checked": ("date",), "list_store_rest": (), "list_shelf": (),
    # One text for each place a store's shelves come from, as for a weight below.
    **{f"list_store_from_{source}": () for source in recipe_check.SHELVES_FROM},
    "list_off": (), "list_off_hint": (), "list_put_on": (),
    "list_copy_link": (), "list_copy_text": (), "list_copied": (), "list_copy_manual": (),
    "list_clear": (), "list_clear_confirm": (),
    "list_link_found": (), "list_link_use": (), "list_link_keep": (), "list_link_unreadable": (), "list_link_empty": (),
    "list_load_failed": (),
    # The texts of the application alone, which no page of the site shows (ADR 0021).
    "app_back": (), "app_licences": (), "app_licences_text": (),
    "app_list_read_hint": (), "app_list_read": (), "app_list_no_link": (), "app_list_link_empty": (), "app_cancel": (),
    "app_widget_done": (),
    "app_timer_start": ("time",), "app_timer_left": ("left",), "app_timer_stop": (), "app_timer_step": ("step", "time"),
    "app_timer_up": ("step", "time"), "app_timers": (), "app_timers_ring": (), "app_timer_silent": (),
    "search_label": (), "search_tags": (), "search_shown": (), "search_reset": (), "search_none": (),
    "nutrition_title": (), "nutrition_intro": (),
    "nutrition_how": (), "nutrition_how_sum": (), "nutrition_how_left_out": (), "nutrition_how_estimate": (),
    "nutrition_sources": (), "nutrition_sources_text": (), "nutrition_edition": (), "nutrition_licence": (),
    "nutrition_per_100g": (), "nutrition_none": (), "nutrition_source": ("table", "id"),
    "estimate_title": (), "estimate_per_serving": (), "estimate_whole_recipe": (), "estimate_more": (),
    "estimate_notice": (), "estimate_not_counted": ("names",), "estimate_do_without": (), "estimate_no_advice": (),
    "estimate_how": (),
    # One text for each measure that has a weight, for each place a weight comes from, for each
    # figure and for each unit: what the recipe format gains must have its words before a page shows it.
    **{f"nutrition_weight_{measure}": () for measure in recipe_check.WEIGHTS},
    **{f"nutrition_from_{origin}": () for origin in recipe_check.WEIGHED_BY},
    **{figure_text(name): () for name in recipe_check.FIGURES},
    **{UNIT_TEXTS[unit]: () for unit in recipe_check.FIGURES.values()},
}
# The site texts the shopping list's page shows, which its template names as they are.
LIST_TEXTS = tuple(key for key in TEXT_KEYS if key.startswith("list_"))
# The same for the search on an index. Its label for the tags is not in the template.
SEARCH_TEXTS = ("search_label", "search_shown", "search_reset", "search_none")
# The application's data (ADR 0021): what the Android application packs when it is built. It is
# written only when the build is asked for it, into a folder of its own, because it is no part of
# the published site. Its form is a contract, whose rules have the ids this script cites as AD-n.
APP_OUT = "_app"
# The file that says what the folder holds. A language's file is named by its code, which is
# two or three letters (RF-1), so no language can take this name.
APP_DATA = "data.json"
# The version of the form. It rises with every change that breaks what reads the data (AD-3).
APP_VERSION = 1
# The site texts that the application's data holds where they are shown, each filled in or beside
# what it belongs to, and so not among its `texts` (AD-7). A text of an estimate's notice is one of
# them: it stands in the estimate, so that no screen has a recipe's figures without it (ADR 0023).
APP_WRITTEN = (
    "language_name", "decimal_mark", "servings_notice",
    "source_own", "source_person", "source_person_unnamed", "source_book",
    "nutrition_source", *(key for key in TEXT_KEYS if key.startswith(("nutrition_weight_", "nutrition_from_"))),
    "estimate_notice", "estimate_not_counted", "estimate_do_without", "estimate_no_advice", "estimate_how",
    *(key for key in TEXT_KEYS if key.startswith(("figure_", "unit_"))),
)
# The site texts of a page in a browser, which the application has no place for: the link that
# jumps over a page's header, the two pages of no language, a list with no script or no data file,
# and the link to where the application is, which a reader of the application has no use for.
SITE_ONLY = ("skip_to_content", "not_found", "not_kept", "list_unavailable", "list_load_failed", "application_link")
# The <link>s that name a page of the site by its full address. They load nothing.
NAMES_A_PAGE = ("canonical", "alternate")
DECIMAL_MARKS = (",", ".")
PLACEHOLDER_RE = re.compile(r"\{(\w+)\}")


class BuildError(Exception):
    """Problems in what the site is built from. Each is one line for the person who fixes it."""

    def __init__(self, problems: list[str]):
        super().__init__(f"{len(problems)} problem(s)")
        self.problems = problems


# HTML -------------------------------------------------------------------------
class Html(str):
    """Text that is HTML already. Any other string is escaped where it meets a page."""


def esc(value: object) -> Html:
    return value if isinstance(value, Html) else Html(html.escape(str(value), quote=True))


def render(template: str, **values: object) -> Html:
    """Fill a template's $names. Every value is escaped unless it is Html, so a
    text from a recipe file can't add markup to a page."""
    return Html(string.Template(template).substitute({name: esc(value) for name, value in values.items()}))


def join(parts: list[Html]) -> Html:
    return Html("\n".join(parts))


def fill(text: str, **parts: object) -> Html:
    """A site text with its {placeholders} filled in. The text and the parts are escaped."""
    # One pass, so that a part which itself reads "{author}" is left as it is.
    return Html(PLACEHOLDER_RE.sub(lambda m: esc(parts[m.group(1)]) if m.group(1) in parts else m.group(0), esc(text)))


def filled(text: str, **parts: object) -> str:
    """A site text with its {placeholders} filled in, as plain text: what fill() writes, before a page escapes it."""
    return PLACEHOLDER_RE.sub(lambda m: str(parts[m.group(1)]) if m.group(1) in parts else m.group(0), text)


def structured(data: dict) -> Html:
    """Data for a search engine, as a script that a browser does not run."""
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    # JSON's own escapes for the three characters that mean something to HTML,
    # so that no text of a recipe can end the script.
    for char in "<>&":
        text = text.replace(char, f"\\u{ord(char):04x}")
    return Html(f'<script type="application/ld+json">{text}</script>')


def link(target: str, folder: str) -> str:
    """The relative address of a path in the site, seen from a page in `folder`.

    Every address inside the site is relative, so the site works under any
    path it is served at (ADR 0005). Two pages are served at any depth and can't
    use this: `Site.not_found` and `Site.not_kept`. A folder's address ends in /.
    """
    rel = posixpath.relpath(target.rstrip("/") or ".", folder or ".")
    return rel + "/" if target.endswith("/") or not target else rel


# Times --------------------------------------------------------------------------
def iso_duration(minutes: int) -> str:
    """A time as structured data writes it: 90 minutes is PT1H30M."""
    hours, rest = divmod(minutes, 60)
    return "PT" + (f"{hours}H" if hours else "") + (f"{rest}M" if rest or not hours else "")


def duration(minutes: int, hours_label: str, minutes_label: str) -> str:
    hours, rest = divmod(minutes, 60)
    parts = [f"{hours}\u00a0{hours_label}"] if hours else []
    if rest or not hours:
        parts.append(f"{rest}\u00a0{minutes_label}")
    return " ".join(parts)


# Figures ------------------------------------------------------------------------
def figure(value: float, mark: str, whole: bool = False) -> str:
    """A figure of energy or of a nutrient as a page shows it.

    Energy is a whole number. Any other figure is a whole number from 10 up,
    and has one decimal below 10, with no trailing zero. An exact tie goes
    up, as in number(), where Python's own rounding goes to the even digit.
    figure() in site/static/shopping-list.js writes the same for the figures
    a recipe page scales, and tests/figures.json holds the two together. A
    figure is not an amount a cook measures out, so a trace of a nutrient is
    written as 0, where number() writes the smallest amount it can.

    A float is rounded as the number it holds, which is seldom the number
    it was written as: 1.45 holds a little less, and is written 1.4.
    """
    tenths = math.floor(Fraction(value) * 10 + Fraction(1, 2))
    # 9.96 is 10 with one decimal, and from 10 up a figure has none.
    if whole or tenths >= 100:
        return str(math.floor(Fraction(value) + Fraction(1, 2)))
    return f"{tenths // 10}.{tenths % 10}".removesuffix(".0").replace(".", mark)


def exact(value: float) -> Fraction:
    """A number as a recipe file or the catalogue writes it: 10.7 there is 107 tenths, which no float is.

    A sum of such numbers is then the sum a person works out on paper, and
    one that ends exactly between two figures is rounded as figure() says,
    not as the floats happen to fall.
    """
    return Fraction(str(value))


def scales_from(value: Fraction, whole: bool) -> float:
    """The float that a script scales a figure of the whole recipe from: the sum, as a float that is
    written as the sum is.

    The nearest float is seldom the sum itself. Where the sum ends exactly
    on a tie, the float may lie on the other side of it: 1.45 g is written
    1.5, and the float nearest to it holds less and is written 1.4. The
    next float on the sum's side is then taken, so that the script writes
    for the recipe's own servings what the build wrote. It differs from the
    sum by less than any figure shows.
    """
    near = float(value)
    for found in (near, math.nextafter(near, math.inf), math.nextafter(near, -math.inf)):
        if figure(found, ".", whole) == figure(value, ".", whole):
            return found
    raise ValueError(f"no float beside {near} is written as {value} is")  # No sum gets here: a float beside a tie lies on its side.


def weight_of(weight: dict) -> Fraction:
    """What a measure of an ingredient weighs, in grams. A piece weighs what is eaten of it (RF-33)."""
    return exact(weight["g"]) * exact(weight["eaten"]) / 100 if "eaten" in weight else exact(weight["g"])


class Sum(NamedTuple):
    """What a recipe's ingredients hold together, and what of the recipe that leaves out (ADR 0023)."""
    figures: dict[str, Fraction] | None  # of the whole recipe, at its own servings. None when no line is counted.
    left_out: list[str]  # the ingredients of the lines that nothing counts, each once, in the recipe's order
    do_without: bool  # whether the recipe has a line that a cook may do without, which is not counted either


class Number(NamedTuple):
    """One number of a figure as a page writes it, with what stands beside it."""
    text: str  # the figure as written, with the language's decimal mark
    unit: str  # its unit in the language, with no place for a line to break in it
    whole: bool  # written as a whole number whatever its size: an energy
    scaled: str | None = None  # a second figure as written, which a script writes again for other servings
    scales: float | None = None  # what the script scales the second from: scales_from()


class Row(NamedTuple):
    """One line of figures: the energy in both of its units, or one nutrient."""
    name: str  # the figure's name in the language
    part: bool  # whether it is part of the figure above it, as saturated fat is of fat
    numbers: list[Number]


# What the site is built from ------------------------------------------------------
def load_texts(root: Path, languages: list[str]) -> dict[str, dict[str, str]]:
    """The site's own texts, checked: every key, every site language, every placeholder."""
    path = root / TEXTS
    if not path.is_file():
        raise BuildError([f"{TEXTS}:1: the file is missing"])
    try:
        text = path.read_text(encoding="utf-8")
        f = recipe_check.TomlFile(TEXTS, text, tomllib.loads(text))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise BuildError([f"{TEXTS}:1: not valid TOML in UTF-8: {exc}"]) from exc
    problems = []
    for key in TEXT_KEYS:
        if key not in f.data:
            problems.append((1, f"no text '{key}'"))
    for key, entry in f.data.items():
        line = f.key_line(key)
        if key not in TEXT_KEYS:
            problems.append((line, f"unknown text '{key}'"))
            continue
        if not isinstance(entry, dict):
            problems.append((line, f"{key}: must hold one text per site language"))
            continue
        for language in languages:
            value = entry.get(language)
            if language not in entry:
                problems.append((line, f"{key}: no text for '{language}'"))
            elif not isinstance(value, str) or not value.strip():
                problems.append((line, f"{key}: the text for '{language}' is empty"))
            elif key == "decimal_mark" and value not in DECIMAL_MARKS:
                problems.append((line, f"{key}: the text for '{language}' must be {' or '.join(DECIMAL_MARKS)}"))
            else:
                problems += [(line, f"{key}: the text for '{language}' lacks {{{name}}}")
                             for name in TEXT_KEYS[key] if "{" + name + "}" not in value]
        problems += [(line, f"{key}: '{language}' is not a site language") for language in entry if language not in languages]
    if problems:
        raise BuildError([f"{TEXTS}:{line}: {message}" for line, message in sorted(problems)])
    return f.data


def load_templates(root: Path) -> dict[str, str]:
    templates, missing = {}, []
    for name in (*(f"{name}.html" for name in PAGE_TEMPLATES), WORKER):
        path = root / TEMPLATES / name
        if path.is_file():
            templates[name.removesuffix(".html")] = path.read_text(encoding="utf-8")
        else:
            missing.append(f"{TEMPLATES}/{name}:1: the file is missing")
    if missing:
        raise BuildError(missing)
    return templates


# Pages ------------------------------------------------------------------------
class Site:
    """Renders the pages of a collection that passed the recipe check."""

    def __init__(self, collection: recipe_check.Collection, texts: dict[str, dict[str, str]], templates: dict[str, str]):
        self.c = collection
        self.texts = texts
        self.templates = templates

    def template(self, name: str, **values: object) -> Html:
        try:
            return render(self.templates[name], **values)
        except (KeyError, ValueError) as exc:
            # string.Template names the placeholder it can't fill, or the place of a stray $.
            raise BuildError([f"{TEMPLATES}/{name}.html:1: the template can't be filled: {exc}"]) from exc

    def text(self, key: str, language: str) -> str:
        return self.texts[key][language]

    def slugs(self, language: str) -> list[str]:
        """The recipes in the order of their titles in the language."""
        return sorted(self.c.recipes, key=lambda slug: (self.c.recipes[slug]["title"][language].casefold(), slug))

    # Parts of a page
    def named(self, here: str, language: str | None, default: str) -> list[Html]:
        """The page's own address and its address in each language, for a search engine.

        They are full addresses, like those `shared` and `recipe_data` write,
        so they need the `address` setting (RF-22). `default` is the page for
        a reader whose language the site lacks.
        """
        address = self.c.address
        if not address:
            return []
        return [
            render('<link rel="canonical" href="$href">', href=address + (f"{language}/{here}" if language else "")),
            *(render('<link rel="alternate" hreflang="$code" href="$href">', code=code, href=f"{address}{code}/{here}")
              for code in self.c.languages),
            render('<link rel="alternate" hreflang="x-default" href="$href">', href=address + default)]

    def shared(self, kind: str, language: str, own: str, title: str, description: str | None = None,
               image: str | None = None) -> list[Html]:
        """What a link to the page shows where it is sent on: in a message, or on another site."""
        address = self.c.address
        if not address:
            return []
        facts = [("og:type", kind), ("og:title", title), ("og:description", description),
                 ("og:site_name", self.text("site_title", language)), ("og:url", address + own),
                 ("og:image", address + image if image else None)]
        return [render('<meta property="$name" content="$value">', name=name, value=value) for name, value in facts if value]

    def page(self, language: str, folder: str, here: str, title: str, description: str | None, content: Html,
             meta: list[Html] | None = None, scripts: tuple[str, ...] = ()) -> Html:
        """The shell of every page in a language. `here` is the page's address inside
        the language's folder, and the switcher leads to the same address in each language."""
        languages = [
            render('<li><a href="$href" lang="$code" hreflang="$code" data-language="$code"$current>$name</a></li>',
                   href=link(f"{code}/{here}", folder), code=code, name=self.text("language_name", code),
                   current=Html(' aria-current="page"') if code == language else "")
            for code in self.c.languages]
        return self.template(
            "page", language=language, title=title, content=content, languages=join(languages),
            description=render('<meta name="description" content="$text">', text=description) if description else "",
            meta=join(meta or []), worker=link(WORKER, folder),
            scripts=join([render('<script src="$src" defer></script>', src=link(f"static/{name}", folder)) for name in scripts]),
            static=link("static", folder), home=link(f"{language}/", folder),
            list=link(f"{language}/{LIST_PAGE}", folder), list_title=self.text("list_title", language),
            list_current=Html(' aria-current="page"') if here == LIST_PAGE else "",
            site_title=self.text("site_title", language), skip_to_content=self.text("skip_to_content", language),
            language_switcher=self.text("language_switcher", language))

    def stepper(self, language: str, servings: int | str) -> Html:
        """The control that sets the servings of a recipe, on its own page and on the shopping list."""
        return self.template("stepper", servings=servings, servings_label=self.text("servings", language),
                             list_fewer=self.text("list_fewer", language), list_more=self.text("list_more", language))

    def pick(self, slug: str, language: str, stepper: bool) -> Html:
        """The control that puts a recipe on the shopping list. It is hidden until the
        list's script shows it, because without scripts there is no list (ADR 0008)."""
        servings = self.c.recipes[slug]["servings"]
        return self.template("pick", slug=slug, servings=servings,
                             stepper=self.stepper(language, servings) if stepper else "",
                             list_add=self.text("list_add", language), list_drop=self.text("list_drop", language))

    def time(self, minutes: int, language: str) -> str:
        return duration(minutes, self.text("hours_short", language), self.text("minutes_short", language))

    def tags(self, recipe: dict, language: str, index: str | None = None) -> Html | str:
        """A recipe's tags. Given the index's address, each leads to the index filtered by it."""
        tags = []
        for tag in recipe.get("tags", []):
            name = esc(self.c.tags[tag]["name"][language])
            if index:
                # What the search's script reads from an address: search.js.
                name = render('<a class="tag" href="$href">$name</a>', href=f"{index}#tags={tag}", name=name)
            tags.append(render("<li>$name</li>", name=name))
        return render('<ul class="tags">$tags</ul>', tags=join(tags)) if tags else ""

    def names(self, recipe: dict, language: str) -> list[str]:
        """The names of a recipe's ingredients, each once, in the order the recipe uses them."""
        return list(dict.fromkeys(self.c.ingredients[item["id"]]["name"][language] for item in recipe["ingredients"]))

    def found_by(self, recipe: dict, language: str) -> list[str]:
        """What a search finds a recipe by: its title, then each ingredient's name (ADR 0012). A card
        of an index holds them one on each line, and the application's data as a list (AD-10)."""
        return [recipe["title"][language], *self.names(recipe, language)]

    def used_tags(self) -> list[str]:
        """The tags that a recipe carries, in the catalogue's order, like the tags on a recipe."""
        used = {tag for recipe in self.c.recipes.values() for tag in recipe.get("tags", [])}
        return [tag for tag in self.c.tags if tag in used]

    def photo(self, slug: str, name: str, folder: str, alt: str, lazy: bool = False) -> Html:
        return render('<img src="$src" alt="$alt"$lazy>', src=link(f"{PHOTOS}/{slug}/{name}", folder), alt=alt,
                      lazy=Html(' loading="lazy"') if lazy else "")

    def amount(self, item: dict, language: str) -> tuple[float, str, str] | None:
        """The quantity as it is, the quantity as written, and the unit's label, in
        the unit the language shows it as (RF-20)."""
        if "quantity" not in item:
            return None
        # The recipe check judged the quantity by the same conversion and the same rounding (RF-15).
        quantity, shown = recipe_check.shown_as(self.c.units, item["quantity"], item["unit"], language)
        return quantity, recipe_check.number(quantity, self.text("decimal_mark", language)), self.c.units[shown]["label"][language]

    def ingredient(self, item: dict, language: str) -> Html:
        """One ingredient line: the name first, then that the cook may leave it
        out, then the amount, then the note (RF-18, RF-27).

        The number stands apart with the quantity it was rounded from, so that
        shopping-list-page.js can write it again for other servings.
        """
        amount = ""
        if shown := self.amount(item, language):
            quantity, written, label = shown
            amount = render(' <span class="amount"><span data-quantity="$quantity">$written</span>\u00a0$label</span>',
                            quantity=quantity, written=written, label=label)
        return render(
            '<li><span class="ingredient-name">$name$optional</span>$amount$note</li>',
            name=self.c.ingredients[item["id"]]["name"][language], amount=amount,
            # Inside the name's element, so that it wraps with the name on a narrow screen
            # and the amount keeps the end of the line. In brackets, so that the line
            # reads as one without the stylesheet too.
            optional=render(' <span class="ingredient-optional" data-optional>($text)</span>', text=self.text("optional", language))
            if item.get("optional") else "",
            note=render(' <span class="ingredient-note">$note</span>', note=item["note"][language]) if "note" in item else "")

    def parts(self, recipe: dict) -> list[tuple[str | None, list[tuple[str | None, list[dict]]]]]:
        """A recipe's ingredient lines as a page lays them out: in parts, each with its groups.

        A part is the name of a choice with the groups a cook chooses one
        of (RF-26), or None with groups every cook needs. A group is its key
        with its lines, or None with the lines that have no group. A new
        group starts wherever the group changes: RF-23 keeps a group's lines
        together, and those with no group first. A new part starts wherever
        the choice changes: RF-26 keeps the alternatives together. The
        site's page and the application's data both read this (AD-11).
        """
        def one_of(group: tuple[str | None, list[dict]]) -> str | None:
            return recipe["groups"][group[0]].get("one_of") if group[0] is not None else None

        # A list of lists first: one groupby inside another would lose its place.
        groups = [(key, list(items)) for key, items in itertools.groupby(recipe["ingredients"], key=lambda item: item.get("group"))]
        return [(choice, list(alternatives)) for choice, alternatives in itertools.groupby(groups, key=one_of)]

    def ingredients(self, recipe: dict, language: str) -> Html:
        """The ingredient lines: one list, or a list under each group's heading (RF-24).

        Each heading stands once, above its own lines. The groups a cook
        chooses one of stand in a box of their own, under a sentence that
        says so (RF-27), and the box shows where the choice ends.
        """
        parts = []
        for choice, alternatives in self.parts(recipe):
            lists = []
            for key, items in alternatives:
                if key is not None:
                    lists.append(render("<h3>$heading</h3>", heading=recipe["groups"][key]["heading"][language]))
                lists.append(render("<ul>\n$lines\n</ul>", lines=join([self.ingredient(item, language) for item in items])))
            if choice is None:
                parts += lists
            else:
                # The name has the form of an id (RF-26), so it can be part of one.
                parts.append(render('<div class="one-of" role="group" aria-labelledby="one-of-$choice" data-one-of>\n'
                                    '<p class="one-of-label" id="one-of-$choice">$text</p>\n$lists\n</div>',
                                    choice=choice, text=self.text("one_of", language), lists=join(lists)))
        return join(parts)

    def left_off(self, recipe: dict, item: dict) -> bool:
        """Whether a cook may do without an ingredient line: the cook may leave it out
        (RF-25), or its group is one of several to choose from (RF-26). The shopping
        list leaves such a line off until the reader adds the ingredient (ADR 0016),
        and a recipe's estimate does not count it (ADR 0023): one rule for both."""
        return bool(item.get("optional")) or "one_of" in recipe.get("groups", {}).get(item.get("group"), {})

    def line(self, item: dict, language: str) -> str:
        """An ingredient line as plain text, in the order a page shows it (RF-18)."""
        shown = self.amount(item, language)
        text = self.c.ingredients[item["id"]]["name"][language] + (f" {shown[1]} {shown[2]}" if shown else "")
        return text + (f", {item['note'][language]}" if "note" in item else "")

    def recipe_data(self, slug: str, language: str) -> Html:
        """The recipe as schema.org's Recipe, which a search engine reads beside the page."""
        recipe = self.c.recipes[slug]
        source = recipe["source"]
        address = self.c.address
        person = lambda name: {"@type": "Person", "name": name}
        data = {
            "@context": "https://schema.org", "@type": "Recipe", "name": recipe["title"][language], "inLanguage": language,
            "description": recipe.get("description", {}).get(language),
            "url": f"{address}{language}/{slug}/" if address else None,
            "image": [f"{address}{PHOTOS}/{slug}/{name}" for name in recipe.get("photos", [])] if address else None,
            "recipeYield": str(recipe["servings"]),
            "totalTime": iso_duration(recipe["total_minutes"]) if "total_minutes" in recipe else None,
            "recipeCategory": [self.c.tags[tag]["name"][language] for tag in recipe.get("tags", [])],
            "recipeIngredient": [self.line(item, language) for item in recipe["ingredients"]],
            "recipeInstructions": [{"@type": "HowToStep", "text": step[language]} for step in recipe["steps"]],
            # Where it came from, as the page says under the recipe (ADR 0010).
            "author": person(source["name"]) if source["kind"] == "person" and "name" in source else None,
            "isBasedOn": source["url"] if source["kind"] == "web" else
            {"@type": "Book", "name": source["title"], "author": person(source["author"])} if source["kind"] == "book" else None,
        }
        return structured({key: value for key, value in data.items() if value})

    def source(self, source: dict, language: str) -> Html:
        """Where the recipe came from, which every recipe page shows (ADR 0010)."""
        kind = source["kind"]
        if kind == "web":
            # RF-12 holds the address to http or https, so it can't carry a script.
            name = source.get("title") or urlsplit(source["url"]).hostname or source["url"]
            return render('<a href="$url" rel="noopener noreferrer">$name</a>', url=source["url"], name=name)
        if kind == "book":
            return fill(self.text("source_book", language), title=render("<cite>$title</cite>", title=source["title"]),
                        author=source["author"])
        if kind == "person" and "name" in source:
            return fill(self.text("source_person", language), name=source["name"])
        return esc(self.text("source_person_unnamed" if kind == "person" else "source_own", language))

    # Pages
    def start(self) -> Html:
        """The page at the site's address. Its script sends the reader on to a language."""
        languages = [render('<li><a href="$code/" lang="$code" hreflang="$code" data-language="$code">$name</a></li>',
                            code=code, name=self.text("language_name", code)) for code in self.c.languages]
        return self.template("start", language=self.c.languages[0], codes=" ".join(self.c.languages),
                             title=" · ".join(self.text("site_title", code) for code in self.c.languages),
                             meta=join(self.named("", None, "")), languages=join(languages))

    def not_found(self, address: str) -> Html:
        """The page for an address that leads nowhere. It is served at that address,
        whatever its depth, so everything it names has a full address (RF-22)."""
        return self.in_every_language("not-found", "not_found", address)

    def not_kept(self) -> Html:
        """The notice for a page the reader's browser does not keep, without a connection.

        The worker answers with it at any depth too. Its links are relative
        all the same, so that they hold wherever the site is served: the
        worker puts the address it is served at into the head.
        """
        return self.in_every_language("not-kept", "not_kept", "")

    def in_every_language(self, template: str, key: str, address: str) -> Html:
        """A page of no language: a site text and a link to the index in each, from `address` on."""
        codes = self.c.languages
        return self.template(
            template, language=codes[0], title=" · ".join(self.text("site_title", code) for code in codes),
            static=f"{address}static",
            sentences=join([render('<p lang="$code">$text</p>', code=code, text=self.text(key, code)) for code in codes]),
            languages=join([render('<li><a href="$href" lang="$code" hreflang="$code" data-language="$code">$name</a></li>',
                                   href=f"{address}{code}/", code=code, name=self.text("language_name", code)) for code in codes]))

    def search(self, language: str) -> Html:
        """The search on an index, with a button for each tag a recipe carries. It is
        hidden until its script shows it: without scripts nothing can filter."""
        buttons = [render('<button type="button" class="tag-filter" data-tag="$tag" aria-pressed="false">$name</button>',
                          tag=tag, name=self.c.tags[tag]["name"][language]) for tag in self.used_tags()]
        tags = render('<div class="tag-filters" role="group" aria-label="$label">\n$buttons\n</div>',
                      label=self.text("search_tags", language), buttons=join(buttons)) if buttons else ""
        return self.template("search", tags=tags, **{key: self.text(key, language) for key in SEARCH_TEXTS})

    def index(self, language: str) -> Html:
        cards = []
        for slug in self.slugs(language):
            recipe = self.c.recipes[slug]
            title = recipe["title"][language]
            photos = recipe.get("photos", [])
            cards.append(self.template(
                "card", href=link(f"{language}/{slug}/", language), title=title, tags=self.tags(recipe, language),
                # What the search finds the recipe by: search.js reads one name on each line.
                slug=slug, tag_ids=" ".join(recipe.get("tags", [])), search="\n".join(self.found_by(recipe, language)),
                pick=self.pick(slug, language, stepper=False),
                photo=self.photo(slug, photos[0], language, alt="", lazy=True) if photos else "",
                description=render("<p>$text</p>", text=recipe["description"][language]) if "description" in recipe else "",
                time=render('<p class="card-time">$time</p>', time=self.time(recipe["total_minutes"], language))
                if "total_minutes" in recipe else ""))
        recipes = (render('<ul class="cards">\n$cards\n</ul>', cards=join(cards)) if cards
                   else render('<p class="empty">$text</p>', text=self.text("no_recipes", language)))
        title = self.text("site_title", language)
        # Where the Android application is (ADR 0022): another host, which the link leads to and nothing is loaded from.
        application = render('<p class="more"><a class="application-link" href="$href" rel="noopener noreferrer">$text</a></p>',
                             href=self.c.application, text=self.text("application_link", language)) if self.c.application else ""
        content = self.template("index", site_title=title, recipes=recipes, search=self.search(language) if cards else "",
                                nutrition=link(f"{language}/{NUTRITION_PAGE}", language),
                                nutrition_title=self.text("nutrition_title", language), application=application)
        # A reader whose language the site lacks is sent on by the start page.
        meta = self.named("", language, "") + self.shared("website", language, f"{language}/", title)
        return self.page(language, language, "", title, None, content, meta, ("search.js", "search-page.js") if cards else ())

    def recipe(self, language: str, slug: str) -> Html:
        recipe = self.c.recipes[slug]
        folder = f"{language}/{slug}"
        title = recipe["title"][language]
        description = recipe.get("description", {}).get(language)
        # The servings follow the control for them, so the page's script has to find them.
        facts = [("servings", recipe["servings"], Html(" data-servings-fact"))]
        facts += [(key, self.time(recipe[fact], language), "")
                  for key, fact in (("active_time", "active_minutes"), ("total_time", "total_minutes")) if fact in recipe]
        photos = [self.photo(slug, name, folder, alt=title) for name in recipe.get("photos", [])]
        notes = [render("<li>$text</li>", text=note[language]) for note in recipe.get("notes", [])]
        content = self.template(
            "recipe", title=title, tags=self.tags(recipe, language, index=link(f"{language}/", folder)),
            servings=recipe["servings"], decimal_mark=self.text("decimal_mark", language),
            pick=self.pick(slug, language, stepper=True),
            description=render('<p class="description">$text</p>', text=description) if description else "",
            facts=join([render("<div><dt>$label</dt> <dd$hook>$value</dd></div>", label=self.text(key, language), value=value,
                               hook=hook) for key, value, hook in facts]),
            photo=render('<figure class="photo">$photo</figure>', photo=photos[0]) if photos else "",
            ingredients_heading=self.text("ingredients", language),
            ingredients=self.ingredients(recipe, language),
            method_heading=self.text("method", language),
            # Hidden until the page's script scales the amounts: the steps and the notes stay as written (RF-13).
            servings_notice=fill(self.text("servings_notice", language), servings=recipe["servings"]),
            steps=join([render("<li>$text</li>", text=step[language]) for step in recipe["steps"]]),
            notes=render('<section class="notes">\n<h2>$heading</h2>\n<ul>\n$notes\n</ul>\n</section>',
                         heading=self.text("notes", language), notes=join(notes)) if notes else "",
            photos=render('<div class="more-photos">\n$photos\n</div>', photos=join(photos[1:])) if photos[1:] else "",
            estimate=self.estimate(recipe, language, folder),
            source_label=self.text("source", language), source=self.source(recipe["source"], language))
        names = recipe.get("photos", [])
        # A recipe has no page outside the languages, so the first site language stands for it.
        meta = [*self.named(f"{slug}/", language, f"{self.c.languages[0]}/{slug}/"),
                *self.shared("article", language, f"{folder}/", title, description, f"{PHOTOS}/{slug}/{names[0]}" if names else None),
                self.recipe_data(slug, language)]
        return self.page(language, folder, f"{slug}/", f"{title} · {self.text('site_title', language)}", description, content, meta)

    def shopping_list(self, language: str) -> Html:
        """The shopping list's page. It holds the list's texts, and the parts its script
        repeats as <template> elements, so every word on it is escaped here."""
        title = self.text("list_title", language)
        texts: dict[str, object] = {key: self.text(key, language) for key in LIST_TEXTS}
        # The script writes the day a chosen store's shelves were checked into the sentence (ADR 0020).
        texts["list_store_checked"] = fill(self.text("list_store_checked", language), date=Html("<time data-store-checked></time>"))
        content = self.template(
            "list", data=link(f"{language}/{LIST_DATA}", language), home=link(f"{language}/", language),
            # The script fills in each recipe's servings.
            stepper=self.stepper(language, ""), **texts)
        # A reader's list is in their own browser (ADR 0008), so this page holds nothing to find.
        meta = [Html('<meta name="robots" content="noindex">')]
        return self.page(language, language, LIST_PAGE, f"{title} · {self.text('site_title', language)}", None, content, meta)

    # The ingredients' figures
    def figure_rows(self, figures: dict, language: str, scaled: dict | None = None) -> dict[bool, list[Row]]:
        """A row for each figure, in the recipe format's order (RF-30): those of a food label under
        True, and the vitamins and the minerals under False. The energy is one row, in both of its units.

        `scaled` is a second set of figures, which a script writes again for
        other servings. Each of its numbers is written beside the first, with
        what it is scaled from. A page of the site and the application's
        data both read these rows, so the two show the same (AD-15, AD-16).
        """
        mark = self.text("decimal_mark", language)

        def number(name: str) -> Number:
            whole = name in ENERGY
            # The unit stays beside its number, also where it is two words.
            unit = self.text(UNIT_TEXTS[recipe_check.FIGURES[name]], language).replace(" ", "\u00a0")
            written = figure(figures[name], mark, whole)
            if scaled is None:
                return Number(written, unit, whole)
            return Number(written, unit, whole, figure(scaled[name], mark, whole), scales_from(scaled[name], whole))

        rows: dict[bool, list[Row]] = {True: [], False: []}
        for name in recipe_check.FIGURES:
            if name in ENERGY[1:]:  # on the row of the first energy
                continue
            rows[name in LABEL_FIGURES].append(Row(self.text(figure_text(name), language), name in PART_OF,
                                                   [number(shown) for shown in (ENERGY if name in ENERGY else (name,))]))
        return rows

    def figure_lines(self, line: str, figures: dict, language: str, scaled: dict | None = None) -> dict[bool, list[Html]]:
        """The markup of each row of figure_rows().

        `line` is the markup of one line, with a place for the figure's name, for its number
        with the unit, and for the class of a figure that is part of the one above it.

        Each number of `scaled`, which shopping-list-page.js writes again for other servings,
        stands apart, with what it is scaled from and whether it is written whole whatever
        its size, and `line` has a second place, for these.
        """
        def written(number: Number, second: bool) -> Html:
            text = esc(number.scaled if second else number.text)
            if second:
                text = render('<span data-figure="$value"$whole>$number</span>', value=number.scales,
                              whole=Html(" data-whole-number") if number.whole else "", number=text)
            return render("$number\u00a0$unit", number=text, unit=number.unit)

        def cell(row: Row, second: bool) -> Html | str:
            if second and scaled is None:
                return ""
            # Where the energy's two numbers do not fit on a line, the stroke stays with the first.
            return Html("\u00a0/ ".join(written(number, second) for number in row.numbers))

        return {label: [render(line, name=row.name, part=Html(' class="figure-part"') if row.part else "",
                               value=cell(row, False), scaled=cell(row, True)) for row in rows]
                for label, rows in self.figure_rows(figures, language, scaled).items()}

    def figures(self, figures: dict, language: str) -> Html:
        """An ingredient's figures for 100 g of its food: the figures of a food label, then the
        vitamins and the minerals, each in the recipe format's order (RF-30).

        Each figure is a line of its own, with its name and then the number, as a food label
        has it. So the name wraps where it must, and no line sets the width of another.
        """
        rows = self.figure_lines("<div$part><dt>$name</dt> <dd>$value</dd></div>", figures, language)
        return render('<p class="figures-basis">$basis</p>\n<dl class="figures">\n$label\n</dl>\n<dl class="figures">\n$others\n</dl>',
                      basis=self.text("nutrition_per_100g", language), label=join(rows[True]), others=join(rows[False]))

    def food(self, key: str, language: str) -> Html:
        """One ingredient's entry on the page of the ingredients' figures: its figures, the food
        they are the figures of, and what a decilitre and a piece of it weigh (ADR 0017)."""
        ingredient = self.c.ingredients[key]
        if "per_100g" in ingredient:
            # RF-29: an ingredient that has figures names their food. The food table's name leads to its credit.
            food = ingredient["food"]
            table = render('<a href="#table-$id">$name</a>', id=food["table"], name=self.c.food_tables[food["table"]]["name"])
            parts = [self.figures(ingredient["per_100g"], language),
                     render('<p class="food-source">$text</p>',
                            text=fill(self.text("nutrition_source", language), table=table, id=food["id"]))]
        else:
            parts = [render('<p class="food-none">$text</p>', text=self.text("nutrition_none", language))]
        parts += [render('<p class="food-weight">$label <span class="amount">$amount\u00a0$unit</span> '
                         '<span class="weight-from">($origin)</span></p>', **weight) for weight in self.weights(ingredient, language)]
        return self.template("food", id=key, ingredient=ingredient["name"][language], parts=join(parts))

    def weights(self, ingredient: dict, language: str) -> list[dict[str, str]]:
        """What a decilitre and a piece of an ingredient weigh, as a page says it: the words before
        the weight, the weight with its unit, and where it came from (RF-32).

        A weight is an amount, and is written as one. The weights stand in
        the order of the format's measures, whatever the order of the entry,
        and a piece at the weight of what is eaten of it (RF-33).
        """
        mark = self.text("decimal_mark", language)
        return [{"label": self.text(f"nutrition_weight_{measure}", language),
                 "amount": recipe_check.number(weight_of(ingredient["weights"][measure]), mark),
                 "unit": self.text("unit_g", language),
                 "origin": self.text(f"nutrition_from_{ingredient['weights'][measure]['from']}", language)}
                for measure in recipe_check.WEIGHTS if measure in ingredient.get("weights", {})]

    def tables(self) -> list[dict[str, str]]:
        """The food tables that a figure of the catalogue comes from, each with its id and what its
        credit shows (ADR 0017), in the order of the catalogue's file, which is the order they are tried in.

        A food table that no figure comes from is left out: nothing of it is shown.
        """
        used = {ingredient["food"]["table"] for ingredient in self.c.ingredients.values() if "food" in ingredient}
        return [{"id": key} | {name: table[name] for name in ("name", "address", "credit", "edition", "licence", "licence_address")}
                for key, table in self.c.food_tables.items() if key in used]

    def foods(self, language: str) -> list[str]:
        """The ingredients of the catalogue in the order of their names in the language, as an index lists its recipes."""
        names = {key: ingredient["name"][language] for key, ingredient in self.c.ingredients.items()}
        return sorted(names, key=lambda key: (names[key].casefold(), key))

    def credits(self, language: str) -> Html | str:
        """The food tables that a figure of the catalogue comes from, each named by the words it
        asks for, with its licence and a link to it (ADR 0017).

        Only an <a> leads to a food table, so a page loads nothing from one
        (ADR 0005). A food table that no figure comes from is not named: the
        page then shows nothing of it.
        """
        tables = [render(
            '<li class="food-table" id="table-$id">\n'
            '<a class="food-table-name" href="$address" rel="noopener noreferrer">$name</a>\n'
            '<span class="food-table-credit">$credit</span>\n'
            '<span class="food-table-terms">$edition_label: $edition. $licence_label: '
            '<a href="$licence_address" rel="noopener noreferrer">$licence</a>.</span>\n</li>',
            edition_label=self.text("nutrition_edition", language), licence_label=self.text("nutrition_licence", language), **table)
            for table in self.tables()]
        if not tables:
            return ""
        return render('<section class="food-tables" aria-labelledby="tables-heading">\n<h2 id="tables-heading">$heading</h2>\n'
                      '<p>$text</p>\n<ul>\n$tables\n</ul>\n</section>', heading=self.text("nutrition_sources", language),
                      text=self.text("nutrition_sources_text", language), tables=join(tables))

    def nutrition(self, language: str) -> Html:
        """The page of the ingredients' figures: what 100 g of each ingredient of the catalogue
        holds, where the figures come from, and how a recipe's figures are estimated from them.

        It shows no sum of a recipe: a recipe's own page has that. Its ingredients stand in the order of their names in the
        language, as an index lists its recipes.
        """
        keys = self.foods(language)
        title = self.text("nutrition_title", language)
        intro = self.text("nutrition_intro", language)
        content = self.template(
            "nutrition", title=title, intro=intro, how_heading=self.text("nutrition_how", language),
            **{key: self.text(f"nutrition_{key}", language) for key in ("how_sum", "how_left_out", "how_estimate")},
            sources=self.credits(language), foods_heading=self.text("ingredients", language),
            # An ingredient's id has the form of an id (RF-2), so it can be part of one.
            index=join([render('<li><a class="ingredient-name" href="#ingredient-$id">$name</a></li>', id=key,
                               name=self.c.ingredients[key]["name"][language]) for key in keys]),
            foods=join([self.food(key, language) for key in keys]))
        # The page has no address outside the languages, so the first site language stands for it, as for a recipe.
        meta = [*self.named(NUTRITION_PAGE, language, f"{self.c.languages[0]}/{NUTRITION_PAGE}"),
                *self.shared("article", language, f"{language}/{NUTRITION_PAGE}", title, intro)]
        return self.page(language, language, NUTRITION_PAGE, f"{title} · {self.text('site_title', language)}", intro, content, meta)

    # The estimate of a recipe
    def grams(self, item: dict) -> Fraction | None:
        """What a line with a quantity weighs, or None where the catalogue can't weigh it.

        A mass is its own weight. A volume or a count gets one from what a
        decilitre or a piece of the ingredient weighs, by the unit's factor:
        a tablespoon of 15 ml weighs 0.15 of the decilitre. The weight serves
        the estimate only, and no page shows it for a line (ADR 0017).
        """
        unit = self.c.units[item["unit"]]
        amount = exact(item["quantity"]) * exact(unit["factor"])
        if unit["dimension"] == "mass":
            return amount
        measure, size = MEASURES[unit["dimension"]]
        weights = self.c.ingredients[item["id"]].get("weights", {})
        return amount / size * weight_of(weights[measure]) if measure in weights else None

    def sum(self, recipe: dict) -> Sum:
        """What the whole recipe holds, by the lines that ADR 0023 counts.

        A line is counted when every cook needs it, it has a quantity, its
        ingredient has figures, and the quantity is a mass or the ingredient
        has a weight for its measure. A line a cook may do without is left
        out by the rule that leaves it off the shopping list (ADR 0016). Any
        other line that is not counted gives its ingredient to `left_out`,
        which a page names: nothing is left out silently.
        """
        total = dict.fromkeys(recipe_check.FIGURES, Fraction(0))
        left_out: dict[str, None] = {}
        counted = do_without = False
        for item in recipe["ingredients"]:
            if self.left_off(recipe, item):
                do_without = True
                continue
            figures = self.c.ingredients[item["id"]].get("per_100g")
            weight = self.grams(item) if figures and "quantity" in item else None
            if weight is None:
                left_out[item["id"]] = None
                continue
            counted = True
            for name in total:
                total[name] += weight / 100 * exact(figures[name])
        return Sum(total if counted else None, list(left_out), do_without)

    def estimate(self, recipe: dict, language: str, folder: str) -> Html | str:
        """What one serving of a recipe holds and what the whole recipe holds, with the notice that
        says what the figures are (ADR 0023).

        The figures of a food label are a table, and the vitamins and the
        minerals a second one that is closed until a reader opens it. The
        notice is part of the same template, so that no page gets the one
        without the other: it names each ingredient that is not counted, and
        leads to the page that says how the figures are worked out, where
        the food tables are credited (ADR 0017). A recipe with no counted
        line gets nothing at all.

        The whole recipe is written for the recipe's own servings, with what
        shopping-list-page.js scales each figure from when a reader sets
        other servings. One serving holds the same at any servings, so its
        figures carry nothing for a script.
        """
        total = self.sum(recipe)
        if total.figures is None:
            return ""
        # Each part names its role: on a narrow screen the stylesheet lays a row out as something
        # else than a table's row, and some browsers then forget what the table is.
        rows = self.figure_lines('<tr$part role="row"><th scope="row" role="rowheader">$name</th> <td role="cell">$value</td> '
                                 '<td role="cell">$scaled</td></tr>', self.serving(recipe, total), language, scaled=total.figures)
        left_out = self.left_out(total, language)
        return self.template(
            "estimate", heading=self.text("estimate_title", language), per_serving=self.text("estimate_per_serving", language),
            whole_recipe=self.text("estimate_whole_recipe", language),
            label=join(rows[True]), more=self.text("estimate_more", language), others=join(rows[False]),
            notice=self.text("estimate_notice", language),
            left_out=render('<p class="estimate-left-out">$text</p>', text=left_out) if left_out else "",
            no_advice=self.text("estimate_no_advice", language),
            how=link(f"{language}/{NUTRITION_PAGE}", folder), how_text=self.text("estimate_how", language))

    @staticmethod
    def serving(recipe: dict, total: Sum) -> dict[str, Fraction]:
        """What one serving holds: the sum by the recipe's own servings, whatever servings a reader sets (ADR 0023)."""
        return {name: value / recipe["servings"] for name, value in total.figures.items()}

    def left_out(self, total: Sum, language: str) -> str:
        """What a recipe's notice says of the lines that its estimate does not count, or nothing
        where every line is counted (ADR 0023).

        One sentence names each ingredient that is left out for lack of a
        quantity, of figures or of a weight. A second says that what a cook
        may do without is not counted, and names none of it.
        """
        said = []
        if total.left_out:
            names = ", ".join(self.c.ingredients[key]["name"][language] for key in total.left_out)
            said.append(filled(self.text("estimate_not_counted", language), names=names))
        if total.do_without:
            said.append(self.text("estimate_do_without", language))
        return " ".join(said)

    def data(self, language: str) -> dict:
        """What the shopping list adds up from, in one language (ADR 0008)."""
        c = self.c
        units = {}
        for key, unit in c.units.items():
            units[key] = {"dimension": unit["dimension"], "factor": unit["factor"], "label": unit["label"][language]}
            if language in unit.get("show_as", {}):
                units[key]["show_as"] = unit["show_as"][language]
        return {
            "language": language,
            "decimal_mark": self.text("decimal_mark", language),
            # A list, because the order is the order of the shop (RF-4).
            "sections": [{"id": key, "name": section["name"][language]} for key, section in c.sections.items()],
            "units": units,
            "ingredients": {key: {"name": i["name"][language], "section": i["section"], "staple": i.get("staple", False)}
                            for key, i in c.ingredients.items()},
            "recipes": {slug: {"title": r["title"][language], "servings": r["servings"],
                               # A line carries `off` only when it is left off, so most lines are as short as before.
                               "ingredients": [{k: item[k] for k in ("id", "quantity", "unit") if k in item}
                                               | ({"off": True} if self.left_off(r, item) else {})
                                               for item in r["ingredients"]]}
                        for slug, r in sorted(c.recipes.items())},
            # A list, because the order is the order the stores are offered in. A store's fields are facts,
            # so every language's file holds the same (RF-34).
            "stores": [self.store(key, store) for key, store in c.stores.items()],
        }

    @staticmethod
    def store(key: str, store: dict) -> dict:
        """A store as the shopping list reads it: its walk, and the shelf of each ingredient there (ADR 0020)."""
        # `terms_read` stays in the catalogue: no page shows the day a site's terms were read.
        held = {"id": key, "name": store["name"], "checked": store["checked"].isoformat(), "from": store["from"]}
        held |= {k: store[k] for k in ("address", "credit") if k in store}
        # The walk keeps the order of the file: the list follows it, and never sorts it by its labels (RF-37).
        return held | {"walk": list(store["walk"]), "shelves": dict(store["shelves"])}

    def write(self, root: Path, out: Path) -> int:
        """Write the whole tree into an empty folder. Returns the number of pages."""
        pages = {"index.html": self.start(), NOT_KEPT: self.not_kept()}
        if self.c.address:
            pages[NOT_FOUND] = self.not_found(self.c.address)
        for language in self.c.languages:
            pages[f"{language}/index.html"] = self.index(language)
            pages[f"{language}/{LIST_PAGE}"] = self.shopping_list(language)
            pages[f"{language}/{NUTRITION_PAGE}"] = self.nutrition(language)
            for slug in self.c.recipes:
                pages[f"{language}/{slug}/index.html"] = self.recipe(language, slug)
        for rel, page in pages.items():
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            (out / rel).write_text(page, encoding="utf-8")
        for language in self.c.languages:
            (out / language / LIST_DATA).write_text(
                json.dumps(self.data(language), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        if (root / STATIC).is_dir():
            shutil.copytree(root / STATIC, out / "static")
        self.photos(root, out)
        # Last, because it names every file above.
        (out / WORKER).write_text(self.worker(out), encoding="utf-8")
        return len(pages)

    def photos(self, root: Path, out: Path) -> None:
        """Copy each photo that a recipe lists to photos/<slug>/ in a folder the build writes."""
        for slug, recipe in self.c.recipes.items():
            for name in recipe.get("photos", []):
                (out / PHOTOS / slug).mkdir(parents=True, exist_ok=True)
                # A photo is copied as it is: it was resized before it was committed (ADR 0006).
                shutil.copyfile(root / recipe_check.RECIPES / slug / name, out / PHOTOS / slug / name)

    # The application's data
    def app_line(self, item: dict, language: str) -> dict:
        """One ingredient line as the application shows it (AD-12): what Site.ingredient writes into a page."""
        line: dict[str, object] = {"id": item["id"], "name": self.c.ingredients[item["id"]]["name"][language]}
        if item.get("optional"):
            line["optional"] = True
        if shown := self.amount(item, language):
            # The quantity is what a page holds as data-quantity, and the amount is the page's own number.
            line["quantity"], line["amount"], line["label"] = shown
        if "note" in item:
            line["note"] = item["note"][language]
        return line

    def app_source(self, source: dict, language: str) -> dict[str, str]:
        """Where a recipe came from, in the words of Site.source, and a web recipe's address (AD-14, ADR 0010)."""
        kind = source["kind"]
        if kind == "web":
            return {"text": source.get("title") or urlsplit(source["url"]).hostname or source["url"], "url": source["url"]}
        if kind == "book":
            return {"text": filled(self.text("source_book", language), title=source["title"], author=source["author"])}
        if kind == "person" and "name" in source:
            return {"text": filled(self.text("source_person", language), name=source["name"])}
        return {"text": self.text("source_person_unnamed" if kind == "person" else "source_own", language)}

    def app_estimate(self, recipe: dict, language: str) -> dict | None:
        """A recipe's estimate with every part of its notice, or None for a recipe with no counted
        line (AD-15).

        The figures and the notice are one object, as they are one template
        of the site: the application's data never holds the one without the
        other (ADR 0023). The build works the sum out, and the application
        only writes the whole recipe's figures again for other servings.
        """
        total = self.sum(recipe)
        if total.figures is None:
            return None

        def held(row: Row) -> dict:
            numbers = [{"serving": number.text, "recipe": number.scaled, "figure": number.scales}
                       | ({"whole_number": True} if number.whole else {}) | {"unit": number.unit} for number in row.numbers]
            return {"name": row.name} | ({"part": True} if row.part else {}) | {"numbers": numbers}

        rows = self.figure_rows(self.serving(recipe, total), language, scaled=total.figures)
        left_out = self.left_out(total, language)
        return {"label": [held(row) for row in rows[True]], "others": [held(row) for row in rows[False]],
                # A paragraph each, in the order of the site's notice. The link that ends it stands apart.
                "notice": [self.text("estimate_notice", language), *([left_out] if left_out else []),
                           self.text("estimate_no_advice", language)],
                "how": self.text("estimate_how", language)}

    def app_recipe(self, slug: str, language: str) -> dict:
        """One recipe as the application shows it, in one language (AD-9): what Site.recipe and
        Site.index write into pages. A key with nothing to hold is left out, and a list never is (AD-4)."""
        recipe = self.c.recipes[slug]
        held: dict[str, object] = {"slug": slug, "title": recipe["title"][language]}
        if "description" in recipe:
            held["description"] = recipe["description"][language]
        held["servings"] = recipe["servings"]
        held["servings_notice"] = filled(self.text("servings_notice", language), servings=recipe["servings"])
        for key, fact in (("active_time", "active_minutes"), ("total_time", "total_minutes")):
            if fact in recipe:
                held[key] = self.time(recipe[fact], language)
        held["tags"] = list(recipe.get("tags", []))
        held["photos"] = list(recipe.get("photos", []))
        held["search"] = self.found_by(recipe, language)
        held["ingredients"] = [
            ({"one_of": True} if choice is not None else {})
            | {"groups": [({"heading": recipe["groups"][key]["heading"][language]} if key is not None else {})
                          | {"lines": [self.app_line(item, language) for item in items]} for key, items in groups]}
            for choice, groups in self.parts(recipe)]
        # A step's times are facts of the step, which no servings change (RF-39). Each stands with how a
        # page writes a time, so the application writes none itself.
        held["steps"] = [{"text": step[language],
                          "times": [{"minutes": minutes, "text": self.time(minutes, language)}
                                    for minutes in step.get(recipe_check.STEP_TIMES, [])]} for step in recipe["steps"]]
        held["notes"] = [note[language] for note in recipe.get("notes", [])]
        held["source"] = self.app_source(recipe["source"], language)
        if estimate := self.app_estimate(recipe, language):
            held["estimate"] = estimate
        return held

    def app_food(self, key: str, language: str) -> dict:
        """One ingredient's figures as the application shows them (AD-16): what Site.food writes into a page."""
        ingredient = self.c.ingredients[key]
        held: dict[str, object] = {"id": key, "name": ingredient["name"][language]}
        if "per_100g" in ingredient:
            rows = self.figure_rows(ingredient["per_100g"], language)
            held["figures"] = {name: [{"name": row.name} | ({"part": True} if row.part else {})
                                      | {"numbers": [{"per_100g": number.text, "unit": number.unit} for number in row.numbers]}
                                      for row in rows[label]] for name, label in (("label", True), ("others", False))}
            food = ingredient["food"]
            held["source"] = {"text": filled(self.text("nutrition_source", language),
                                             table=self.c.food_tables[food["table"]]["name"], id=food["id"]),
                              "table": food["table"]}
        return held | {"weights": self.weights(ingredient, language)}

    def app(self, language: str) -> dict:
        """Everything the application shows in one language (AD-6)."""
        return {
            "language": language,
            "decimal_mark": self.text("decimal_mark", language),
            "texts": {key: self.text(key, language) for key in TEXT_KEYS if key not in APP_WRITTEN and key not in SITE_ONLY},
            "tags": [{"id": tag, "name": self.c.tags[tag]["name"][language]} for tag in self.used_tags()],
            # In the order of the index.
            "recipes": [self.app_recipe(slug, language) for slug in self.slugs(language)],
            "nutrition": {"tables": self.tables(), "ingredients": [self.app_food(key, language) for key in self.foods(language)]},
            # The site's data file as it is, so that the two lists add up from the same (AD-17).
            "list": self.data(language),
            "list_address": f"{self.c.address}{language}/{LIST_PAGE}",
        }

    def app_about(self) -> dict:
        """What the application's data is: its version, the site's address and the languages (AD-3)."""
        return {"version": APP_VERSION, "address": self.c.address,
                "languages": [{"code": code, "name": self.text("language_name", code), "title": self.text("site_title", code)}
                              for code in self.c.languages]}

    def app_write(self, root: Path, out: Path) -> None:
        """Write the application's data into an empty folder (AD-2)."""
        files = {APP_DATA: self.app_about()} | {f"{language}.json": self.app(language) for language in self.c.languages}
        for name, held in files.items():
            (out / name).write_text(json.dumps(held, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        self.photos(root, out)

    def worker(self, out: Path) -> str:
        """The service worker for the tree in `out`: what it keeps, and a version of it.

        It keeps the files of no language from the first visit, a language's
        pages and data file from when a page of it is first opened, and a
        photo from when a page first shows it (ADR 0014). The version is one
        hash of all of these but the photos, and of the worker's own template,
        so a changed page or static file is a worker with another version, and
        a browser fetches what it keeps again only then. A photo has a hash of
        its own, which changes this file and not the version: the worker then
        keeps its copy, and fetches the photo when a page next shows it (the
        addendum to ADR 0014).
        """
        shared, languages, photos = [], {code: [] for code in self.c.languages}, {}
        digest = hashlib.sha256(self.templates[WORKER].encode("utf-8"))
        for path in sorted(p for p in out.rglob("*") if p.is_file()):
            rel = path.relative_to(out).as_posix()
            held = hashlib.sha256(path.read_bytes())
            if rel.startswith(f"{PHOTOS}/"):
                photos[rel] = held.hexdigest()[:16]
                continue
            digest.update(rel.encode("utf-8") + b"\0" + held.digest())
            # A page by its folder, which is what a link names and a browser asks for.
            name = "index.html"
            address = (rel[:-len(name)] or "./") if rel == name or rel.endswith(f"/{name}") else rel
            languages.get(rel.split("/")[0], shared).append(address)
        try:
            return string.Template(self.templates[WORKER]).substitute(
                version=json.dumps(digest.hexdigest()[:16]), shared=json.dumps(sorted(shared)),
                languages=json.dumps({code: sorted(files) for code, files in languages.items()}), photos=json.dumps(photos))
        except (KeyError, ValueError) as exc:
            raise BuildError([f"{TEMPLATES}/{WORKER}:1: the template can't be filled: {exc}"]) from exc


# Links ------------------------------------------------------------------------
class Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.found: list[tuple[str, str, str]] = []  # (tag, address, rel)

    def handle_starttag(self, tag, attrs):
        rel = dict(attrs).get("rel") or ""
        self.found += [(tag, value, rel) for name, value in attrs if name in ("href", "src") and value is not None]


def broken_links(out: Path, address: str | None = None) -> list[str]:
    """The links in a built tree that would not work on the published site, sorted.

    The site is served under a path (ADR 0005), so a link inside it must be
    relative and must stay inside the tree. Only an <a> may lead to another
    host: a page loads nothing from one. A <link> that names a page for a
    search engine holds a full address, which must be a page of the tree
    under `address`, the site's own (RF-22). So must everything NOT_FOUND
    names, because that page is served at any depth.
    """
    def exists(target: str, folder: bool) -> bool:
        file = out / target
        # GitHub Pages serves a folder's index.html at the folder's address.
        return (file / "index.html" if folder or file.is_dir() else file).is_file()

    problems = []
    for page in sorted(out.rglob("*.html")):
        rel = page.relative_to(out).as_posix()
        parser = Links()
        parser.feed(page.read_text(encoding="utf-8"))
        parser.close()
        for tag, found, kind in parser.found:
            url = urlsplit(found)
            if rel == NOT_FOUND or (tag == "link" and kind in NAMES_A_PAGE):
                if not address or not found.startswith(address):
                    problems.append(f"{rel}: '{found}' is not under the site's address (RF-22)")
                elif not exists(found[len(address):], found.endswith("/")):
                    problems.append(f"{rel}: '{found}' leads to no file")
                continue
            if url.scheme or url.netloc:
                if tag != "a":
                    problems.append(f"{rel}: '{found}' loads from another host (ADR 0005)")
                continue
            if not url.path:  # a place on the page itself
                continue
            if url.path.startswith("/"):
                problems.append(f"{rel}: '{found}' starts with /, so it breaks under the site's path (ADR 0005)")
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(rel), url.path))
            if target == ".." or target.startswith("../"):
                problems.append(f"{rel}: '{found}' leaves the site")
                continue
            if not exists(target, url.path.endswith("/")):
                problems.append(f"{rel}: '{found}' leads to no file")
    return sorted(problems)


# The build ----------------------------------------------------------------------
def inside(folder: Path, other: Path) -> bool:
    return folder == other or other in folder.parents


def build(root: Path, out: Path, app: Path | None = None) -> tuple[int, recipe_check.Collection]:
    """Build the site into `out`, and the application's data into `app` where one is named, or
    raise BuildError and leave both as they were."""
    collection, problems = recipe_check.load(root)
    if problems:
        raise BuildError([problem.render() for problem in problems])
    site = Site(collection, load_texts(root, collection.languages), load_templates(root))
    folders = {out: "--out"} | ({app: "--app"} if app else {})
    if app and (inside(app, out) or inside(out, app)):
        # Inside the output folder the data would be published with the site (ADR 0021).
        raise BuildError([f"{app}: the application's data and the site need two folders, neither inside the other (AD-1)"])
    if app and not collection.address:
        raise BuildError([f"{recipe_check.SETTINGS}:1: the application's data needs 'address', "
                          "for the links that the application writes (AD-3)"])
    for folder, option in folders.items():
        if folder.exists() and (not folder.is_dir() or (any(folder.iterdir()) and not (folder / MARKER).is_file())):
            # The folder is emptied before each build, and the option can name any folder.
            raise BuildError([f"{folder} holds files this script did not write: empty it, or name another folder with {option}"])
    # Each is built beside its folder and moved into place, so a failed build publishes nothing by halves.
    works: dict[Path, Path] = {}
    try:
        for folder in folders:
            folder.parent.mkdir(parents=True, exist_ok=True)
            works[folder] = Path(tempfile.mkdtemp(prefix=f"{folder.name}.", dir=folder.parent))
        pages = site.write(root, works[out])
        broken = broken_links(works[out], collection.address)
        if broken:
            raise BuildError(broken)
        if app:
            site.app_write(root, works[app])
        for folder, work in works.items():
            (work / MARKER).write_text("Written by tools/build_site.py, which empties this folder before each build.\n",
                                       encoding="utf-8")
            work.chmod(0o755)
        # Only now, when nothing more can fail but the move itself.
        for folder, work in works.items():
            if folder.exists():
                shutil.rmtree(folder)
            work.rename(folder)
    finally:
        for work in works.values():
            shutil.rmtree(work, ignore_errors=True)
    return pages, collection


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=None, help="repository root (default: this script's repository)")
    parser.add_argument("--out", default=None, help=f"the folder to write the site to (default: {OUT}/ in the root)")
    parser.add_argument("--app", nargs="?", const="", default=None, metavar="DIR",
                        help=f"also write the application's data, to this folder (default: {APP_OUT}/ in the root)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent.parent
    out = Path(args.out).resolve() if args.out else root / OUT
    app = None if args.app is None else Path(args.app).resolve() if args.app else root / APP_OUT
    try:
        pages, collection = build(root, out, app)
    except BuildError as exc:
        for problem in exc.problems:
            print(problem)
        print(f"build_site: {len(exc.problems)} error(s), nothing built")
        return 1
    except Exception as exc:  # an internal error must not look like a problem in a recipe
        print(f"build_site: internal error: {exc!r}", file=sys.stderr)
        return 2
    where = lambda folder: f"{folder.relative_to(root).as_posix()}/" if folder.is_relative_to(root) else str(folder)
    if app:
        print(f"build_site: the application's data, version {APP_VERSION}, in {where(app)}")
    print(f"build_site: OK ({pages} page(s), {len(collection.recipes)} recipe(s), "
          f"{len(collection.languages)} language(s)) in {where(out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
