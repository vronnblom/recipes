#!/usr/bin/env python3
"""Build the recipe site from the recipe files.

Usage:
    python3 tools/build_site.py [--root DIR] [--out DIR]

Writes a start page and, for each site language, an index, a page per recipe
and the shopping list's page with its data file. It copies the photos and
the static files. It stops, and writes nothing, on a recipe that fails
tools/recipe_check.py, on a site text that lacks a language and on a link
that would break when the site is served under a path. The tool is described
in docs/components/build-script.md.

Standard library only (Python 3.11+): no step of the build installs a
package (ADR 0006).
"""
from __future__ import annotations

import argparse
import html
import json
import posixpath
import re
import shutil
import string
import sys
import tempfile
import tomllib
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import recipe_check

OUT = "_site"
TEXTS = "site/texts.toml"
TEMPLATES = "site/templates"
STATIC = "site/static"
# The build leaves this file in a folder it wrote, and empties no folder without it.
MARKER = ".build_site"

PAGE_TEMPLATES = ("page", "start", "index", "card", "recipe", "pick", "stepper", "list")
# The shopping list's page and its data file, in each language's folder. A slug
# holds no dot (RF-8), so neither name can be a recipe's address.
LIST_PAGE = "shopping-list.html"
LIST_DATA = "shopping-list.json"
# The site's own texts, each with the placeholders it must hold.
TEXT_KEYS: dict[str, tuple[str, ...]] = {
    "language_name": (), "site_title": (), "language_switcher": (), "skip_to_content": (), "no_recipes": (),
    "servings": (), "active_time": (), "total_time": (), "hours_short": (), "minutes_short": (), "decimal_mark": (),
    "ingredients": (), "method": (), "notes": (),
    "source": (), "source_own": (), "source_person": ("name",), "source_person_unnamed": (),
    "source_book": ("title", "author"),
    "list_title": (), "list_add": (), "list_drop": (), "list_fewer": (), "list_more": (), "list_unavailable": (),
    "list_recipes": (), "list_empty": (), "list_browse": (), "list_to_buy": (), "list_remove": (),
    "list_off": (), "list_off_hint": (), "list_put_on": (),
    "list_copy_link": (), "list_copy_text": (), "list_copied": (), "list_copy_manual": (),
    "list_clear": (), "list_clear_confirm": (),
    "list_link_found": (), "list_link_use": (), "list_link_keep": (), "list_link_unreadable": (), "list_load_failed": (),
}
# The site texts the shopping list's page shows, which its template names as they are.
LIST_TEXTS = tuple(key for key in TEXT_KEYS if key.startswith("list_"))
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


def link(target: str, folder: str) -> str:
    """The relative address of a path in the site, seen from a page in `folder`.

    Every address inside the site is relative, so the site works under any
    path it is served at (ADR 0005). A folder's address ends in /.
    """
    rel = posixpath.relpath(target.rstrip("/") or ".", folder or ".")
    return rel + "/" if target.endswith("/") or not target else rel


# Numbers ------------------------------------------------------------------------
def number(value: float, mark: str) -> str:
    """A quantity as a page shows it: at most two decimals, no trailing zeros (RF-21)."""
    return f"{value:.2f}".rstrip("0").rstrip(".").replace(".", mark)


def duration(minutes: int, hours_label: str, minutes_label: str) -> str:
    hours, rest = divmod(minutes, 60)
    parts = [f"{hours}\u00a0{hours_label}"] if hours else []
    if rest or not hours:
        parts.append(f"{rest}\u00a0{minutes_label}")
    return " ".join(parts)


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
    for name in PAGE_TEMPLATES:
        path = root / TEMPLATES / f"{name}.html"
        if path.is_file():
            templates[name] = path.read_text(encoding="utf-8")
        else:
            missing.append(f"{TEMPLATES}/{name}.html:1: the file is missing")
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
    def page(self, language: str, folder: str, here: str, title: str, description: str | None, content: Html) -> Html:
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
            static=link("static", folder), home=link(f"{language}/", folder),
            list=link(f"{language}/{LIST_PAGE}", folder), list_title=self.text("list_title", language),
            list_current=Html(' aria-current="page"') if here == LIST_PAGE else "",
            site_title=self.text("site_title", language), skip_to_content=self.text("skip_to_content", language),
            language_switcher=self.text("language_switcher", language))

    def stepper(self, language: str, servings: int | str) -> Html:
        """The control that sets the servings of a recipe on the shopping list."""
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

    def tags(self, recipe: dict, language: str) -> Html | str:
        tags = [render("<li>$name</li>", name=self.c.tags[tag]["name"][language]) for tag in recipe.get("tags", [])]
        return render('<ul class="tags">$tags</ul>', tags=join(tags)) if tags else ""

    def photo(self, slug: str, name: str, folder: str, alt: str, lazy: bool = False) -> Html:
        return render('<img src="$src" alt="$alt"$lazy>', src=link(f"photos/{slug}/{name}", folder), alt=alt,
                      lazy=Html(' loading="lazy"') if lazy else "")

    def amount(self, item: dict, language: str) -> str | None:
        """The quantity and the unit's label, in the unit the language shows it as (RF-20)."""
        if "quantity" not in item:
            return None
        quantity, unit = item["quantity"], self.c.units[item["unit"]]
        shown = unit.get("show_as", {}).get(language)
        if shown:
            quantity = quantity * unit["factor"] / self.c.units[shown]["factor"]
            unit = self.c.units[shown]
        return f"{number(quantity, self.text('decimal_mark', language))}\u00a0{unit['label'][language]}"

    def ingredient(self, item: dict, language: str) -> Html:
        """One ingredient line: the name first, then the amount, then the note (RF-18)."""
        amount = self.amount(item, language)
        return render(
            '<li><span class="ingredient-name">$name</span>$amount$note</li>',
            name=self.c.ingredients[item["id"]]["name"][language],
            amount=render(' <span class="amount">$amount</span>', amount=amount) if amount else "",
            note=render(' <span class="ingredient-note">$note</span>', note=item["note"][language]) if "note" in item else "")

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
                             languages=join(languages))

    def index(self, language: str) -> Html:
        cards = []
        for slug in self.slugs(language):
            recipe = self.c.recipes[slug]
            title = recipe["title"][language]
            photos = recipe.get("photos", [])
            cards.append(self.template(
                "card", href=link(f"{language}/{slug}/", language), title=title, tags=self.tags(recipe, language),
                pick=self.pick(slug, language, stepper=False),
                photo=self.photo(slug, photos[0], language, alt="", lazy=True) if photos else "",
                description=render("<p>$text</p>", text=recipe["description"][language]) if "description" in recipe else "",
                time=render('<p class="card-time">$time</p>', time=self.time(recipe["total_minutes"], language))
                if "total_minutes" in recipe else ""))
        recipes = (render('<ul class="cards">\n$cards\n</ul>', cards=join(cards)) if cards
                   else render('<p class="empty">$text</p>', text=self.text("no_recipes", language)))
        title = self.text("site_title", language)
        return self.page(language, language, "", title, None, self.template("index", site_title=title, recipes=recipes))

    def recipe(self, language: str, slug: str) -> Html:
        recipe = self.c.recipes[slug]
        folder = f"{language}/{slug}"
        title = recipe["title"][language]
        description = recipe.get("description", {}).get(language)
        facts = [("servings", str(recipe["servings"]))]
        facts += [(key, self.time(recipe[fact], language))
                  for key, fact in (("active_time", "active_minutes"), ("total_time", "total_minutes")) if fact in recipe]
        photos = [self.photo(slug, name, folder, alt=title) for name in recipe.get("photos", [])]
        notes = [render("<li>$text</li>", text=note[language]) for note in recipe.get("notes", [])]
        content = self.template(
            "recipe", title=title, tags=self.tags(recipe, language), pick=self.pick(slug, language, stepper=True),
            description=render('<p class="description">$text</p>', text=description) if description else "",
            facts=join([render("<div><dt>$label</dt> <dd>$value</dd></div>", label=self.text(key, language), value=value)
                        for key, value in facts]),
            photo=render('<figure class="photo">$photo</figure>', photo=photos[0]) if photos else "",
            ingredients_heading=self.text("ingredients", language),
            ingredients=join([self.ingredient(item, language) for item in recipe["ingredients"]]),
            method_heading=self.text("method", language),
            steps=join([render("<li>$text</li>", text=step[language]) for step in recipe["steps"]]),
            notes=render('<section class="notes">\n<h2>$heading</h2>\n<ul>\n$notes\n</ul>\n</section>',
                         heading=self.text("notes", language), notes=join(notes)) if notes else "",
            photos=render('<div class="more-photos">\n$photos\n</div>', photos=join(photos[1:])) if photos[1:] else "",
            source_label=self.text("source", language), source=self.source(recipe["source"], language))
        return self.page(language, folder, f"{slug}/", f"{title} · {self.text('site_title', language)}", description, content)

    def shopping_list(self, language: str) -> Html:
        """The shopping list's page. It holds the list's texts, and the parts its script
        repeats as <template> elements, so every word on it is escaped here."""
        title = self.text("list_title", language)
        content = self.template(
            "list", data=link(f"{language}/{LIST_DATA}", language), home=link(f"{language}/", language),
            # The script fills in each recipe's servings.
            stepper=self.stepper(language, ""), **{key: self.text(key, language) for key in LIST_TEXTS})
        return self.page(language, language, LIST_PAGE, f"{title} · {self.text('site_title', language)}", None, content)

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
                               "ingredients": [{k: item[k] for k in ("id", "quantity", "unit") if k in item}
                                               for item in r["ingredients"]]}
                        for slug, r in sorted(c.recipes.items())},
        }

    def write(self, root: Path, out: Path) -> int:
        """Write the whole tree into an empty folder. Returns the number of pages."""
        pages = {"index.html": self.start()}
        for language in self.c.languages:
            pages[f"{language}/index.html"] = self.index(language)
            pages[f"{language}/{LIST_PAGE}"] = self.shopping_list(language)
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
        for slug, recipe in self.c.recipes.items():
            for name in recipe.get("photos", []):
                (out / "photos" / slug).mkdir(parents=True, exist_ok=True)
                # A photo is copied as it is: it was resized before it was committed (ADR 0006).
                shutil.copyfile(root / recipe_check.RECIPES / slug / name, out / "photos" / slug / name)
        return len(pages)


# Links ------------------------------------------------------------------------
class Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.found: list[tuple[str, str]] = []  # (tag, address)

    def handle_starttag(self, tag, attrs):
        self.found += [(tag, value) for name, value in attrs if name in ("href", "src") and value is not None]


def broken_links(out: Path) -> list[str]:
    """The links in a built tree that would not work on the published site, sorted.

    The site is served under a path (ADR 0005), so a link inside it must be
    relative and must stay inside the tree. Only an <a> may lead to another
    host: a page loads nothing from one.
    """
    problems = []
    for page in sorted(out.rglob("*.html")):
        rel = page.relative_to(out).as_posix()
        parser = Links()
        parser.feed(page.read_text(encoding="utf-8"))
        parser.close()
        for tag, address in parser.found:
            url = urlsplit(address)
            if url.scheme or url.netloc:
                if tag != "a":
                    problems.append(f"{rel}: '{address}' loads from another host (ADR 0005)")
                continue
            if not url.path:  # a place on the page itself
                continue
            if url.path.startswith("/"):
                problems.append(f"{rel}: '{address}' starts with /, so it breaks under the site's path (ADR 0005)")
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(rel), url.path))
            if target == ".." or target.startswith("../"):
                problems.append(f"{rel}: '{address}' leaves the site")
                continue
            file = out / target
            # GitHub Pages serves a folder's index.html at the folder's address.
            if not (file / "index.html" if url.path.endswith("/") or file.is_dir() else file).is_file():
                problems.append(f"{rel}: '{address}' leads to no file")
    return sorted(problems)


# The build ----------------------------------------------------------------------
def build(root: Path, out: Path) -> tuple[int, recipe_check.Collection]:
    """Build the site into `out`, or raise BuildError and leave `out` as it was."""
    collection, problems = recipe_check.load(root)
    if problems:
        raise BuildError([problem.render() for problem in problems])
    site = Site(collection, load_texts(root, collection.languages), load_templates(root))
    if out.exists() and (not out.is_dir() or (any(out.iterdir()) and not (out / MARKER).is_file())):
        # The folder is emptied before each build, and --out can name any folder.
        raise BuildError([f"{out} holds files this script did not write: empty it, or name another folder with --out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    # Built beside the folder and moved into place, so a failed build publishes nothing by halves.
    work = Path(tempfile.mkdtemp(prefix=f"{out.name}.", dir=out.parent))
    try:
        pages = site.write(root, work)
        broken = broken_links(work)
        if broken:
            raise BuildError(broken)
        (work / MARKER).write_text("Written by tools/build_site.py, which empties this folder before each build.\n",
                                   encoding="utf-8")
        work.chmod(0o755)
        if out.exists():
            shutil.rmtree(out)
        work.rename(out)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return pages, collection


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=None, help="repository root (default: this script's repository)")
    parser.add_argument("--out", default=None, help=f"the folder to write the site to (default: {OUT}/ in the root)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent.parent
    out = Path(args.out).resolve() if args.out else root / OUT
    try:
        pages, collection = build(root, out)
    except BuildError as exc:
        for problem in exc.problems:
            print(problem)
        print(f"build_site: {len(exc.problems)} error(s), nothing built")
        return 1
    except Exception as exc:  # an internal error must not look like a problem in a recipe
        print(f"build_site: internal error: {exc!r}", file=sys.stderr)
        return 2
    where = f"{out.relative_to(root).as_posix()}/" if out.is_relative_to(root) else str(out)
    print(f"build_site: OK ({pages} page(s), {len(collection.recipes)} recipe(s), "
          f"{len(collection.languages)} language(s)) in {where}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
