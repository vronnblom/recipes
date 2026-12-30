"""Tests of tools/build_site.py.

Each case builds a site from a small collection with two site languages, so
a build that names a language in its code fails here. The templates and the
static files are the repository's own, and the site's own texts are the
repository's cut down to those two languages. The repository's own site must
build too.
"""
from __future__ import annotations

import contextlib
import html
import io
import json
import re
import shutil
import subprocess
import tomllib
import unittest
from fractions import Fraction
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock
from urllib.parse import urljoin, urlsplit

from support import ROOT, Tree
from test_recipe_check import APPLICATION, FILES, INGREDIENTS, MILK, PHOTO, RECIPE, STORES, TABLES, chosen, figured, grouped, timed

import build_site
import recipe_check

TEXTS = "site/texts.toml"
LANGUAGES = ("sv", "en")
# The address the small collection's settings give the site, under a path as
# ADR 0005 serves it. No link may leave its path.
ADDRESS = "https://example.test/recipes/"
SETTINGS = "site.toml"
WORKER = "sw.js"
NOT_FOUND = "404.html"
NOT_KEPT = "not-kept.html"
# The page of the ingredients' figures, in each language's folder.
NUTRITION = "nutrition.html"
NODE = shutil.which("node")
# Numbers and how a page writes them, which the Node tests read too.
NUMBERS = ROOT / "tests/numbers.json"
# Figures of energy and of nutrients, and how a page writes them.
FIGURES = ROOT / "tests/figures.json"
# Figures for the small collection's flour, from the food table that its other figures do not come from.
FLOUR = """\
food = { table = "western", id = "20081" }
per_100g = { energy_kj = 1523, energy_kcal = 364, fat = 1, saturated_fat = 0.2, carbohydrate = 76.3, sugars = 0.3, fibre = 2.7, protein = 10.3, salt = 0, vitamin_a = 0, vitamin_d = 0, vitamin_b12 = 0, vitamin_c = 0, folate = 26, calcium = 15, iron = 1.17, potassium = 107 }
"""
# Scales the amounts of recipe pages to each recipe's own servings, with the site's own script.
SCALE = """
const list = require(process.argv[1]);
const rows = JSON.parse(require("fs").readFileSync(0, "utf8"));
console.log(JSON.stringify(rows.map(([quantity, own, mark]) => list.scaled(quantity, own, own, mark))));
"""
# The same for the figures of the whole recipe in each page's estimate.
SCALE_FIGURES = """
const list = require(process.argv[1]);
const rows = JSON.parse(require("fs").readFileSync(0, "utf8"));
console.log(JSON.stringify(rows.map(([value, own, mark, whole]) => list.scaledFigure(value, own, own, mark, whole))));
"""
# Adds up a built data file with the site's own script, as a reader's browser does.
ADD_UP = """
const list = require(process.argv[1]);
const data = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
const state = list.fromFragment(process.argv[3]).state;
console.log(JSON.stringify(list.addUp(data, list.tidy(state, data))));
"""


def add_up(out: Path, language: str, fragment: str) -> dict:
    """What the shopping list's script makes of a built data file and a shared link."""
    proc = subprocess.run([NODE, "-e", ADD_UP, str(out / "static/shopping-list.js"),
                           str(out / language / "shopping-list.json"), fragment],
                          capture_output=True, text=True, encoding="utf-8")
    if proc.returncode:
        raise AssertionError(proc.stderr)
    return json.loads(proc.stdout)


def amounts(result: dict) -> dict[str, str]:
    """Each item on an added-up list by its id, with its amount: those under a store section, with no store chosen every item."""
    return {item["id"]: item["amount"] for section in result["sections"] for item in section["items"]}


def walk(result: dict) -> list[tuple[str, str, str]]:
    """The items of an added-up list that have a shelf in its chosen store, in the order of the store's walk."""
    return [(item["shelf"], item["id"], item["amount"]) for item in result["walk"]]


def scaled_from(html: str) -> list[tuple[float, str]]:
    """Each number on a recipe page that the script scales: what it scales from, and what the build wrote."""
    return [(float(quantity), text) for quantity, text in re.findall(r'<span data-quantity="([^"]*)">([^<]*)</span>', html)]


def entries(page: str) -> dict[str, str]:
    """Each ingredient's entry on the page of the ingredients' figures, as it stands, by the ingredient's id and in the page's order."""
    return {key: f"<li{rest}</li>"
            for key, rest in re.findall(r'<li class="food" id="ingredient-([^"]+)"(.*?)</li>', page, re.S)}


def floured(site: Tree) -> None:
    """Give the small collection's flour its figures, from the second food table."""
    name = 'name = { sv = "vetemjöl", en = "wheat flour" }\n'
    site.replace(INGREDIENTS, name, name + FLOUR)


def estimate(page: str) -> str | None:
    """The estimate of a recipe's energy and nutrients on its page, as it stands, or None where the page has none."""
    found = re.findall(r'<section class="estimate".*?</section>', page, re.S)
    if len(found) > 1:
        raise AssertionError(f"{len(found)} estimates on one page")
    return found[0] if found else None


def estimate_rows(page: str) -> list[tuple[str, str, str]]:
    """Each row of a recipe page's estimate as it stands: the figure's name, its cell for one serving, and its cell for the whole recipe."""
    return re.findall(r'<tr[^>]*><th scope="row"[^>]*>([^<]*)</th>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td></tr>', estimate(page) or "")


def estimated(page: str) -> dict[str, str]:
    """Each figure of a recipe page's estimate by its name, as the page writes it for one serving."""
    return {html.unescape(name): html.unescape(value).replace("\u00a0", " ") for name, value, _ in estimate_rows(page)}


def estimated_whole(page: str) -> dict[str, str]:
    """The same for the whole recipe, at the recipe's own servings: what a reader sees before a script runs."""
    return {html.unescape(name): Page(value).text for name, _, value in estimate_rows(page)}


def figures_scaled_from(page: str) -> list[tuple[float, bool, str]]:
    """Each number of a recipe page's estimate that the script scales: what it scales from, whether it
    is written as a whole number, and what the build wrote."""
    return [(float(value), bool(whole), text) for value, whole, text
            in re.findall(r'<span data-figure="([^"]*)"( data-whole-number)?>([^<]*)</span>', estimate(page) or "")]


def said_under(page: str) -> str:
    """The words under a recipe page's estimate: what it is, what it leaves out, and the link to how it is worked out."""
    found = re.search(r'<div class="estimate-notice">.*?</div>', estimate(page) or "", re.S)
    return Page(found.group(0)).text if found else ""


def servings_notices(page: str) -> list[tuple[bool, str]]:
    """Each notice of the servings a recipe's texts are written for: whether it is hidden, and its words."""
    return [("hidden" in attrs.split(), html.unescape(words))
            for attrs, words in re.findall(r"<p\b([^>]*\bdata-servings-notice\b[^>]*)>([^<]*)</p>", page)]


def files(out: Path) -> dict[str, bytes]:
    """Every file of a built site, by its path."""
    return {path.relative_to(out).as_posix(): path.read_bytes() for path in sorted(out.rglob("*")) if path.is_file()}


def worker(out: Path) -> dict:
    """What the build wrote into the service worker: its version, its lists of files and its photos."""
    text = (out / WORKER).read_text(encoding="utf-8")
    return {name.lower(): json.loads(re.search(rf"^var {name} = (.*);$", text, re.M).group(1))
            for name in ("VERSION", "SHARED", "LANGUAGES", "PHOTOS")}


def toml_texts(texts: dict[str, dict[str, str]], languages: tuple[str, ...]) -> str:
    """The site's own texts as TOML, with only the given languages."""
    lines = []
    for key, entry in texts.items():
        lines.append(f"[{key}]")
        lines += [f"{language} = {json.dumps(entry[language], ensure_ascii=False)}" for language in languages]
        lines.append("")
    return "\n".join(lines)


class Site(Tree):
    """The small collection of the recipe checker's tests, with what the build needs beside it."""

    def __init__(self) -> None:
        super().__init__()
        for rel, text in FILES.items():
            self.write(rel, text)
        self.path(PHOTO).write_bytes(b"a photo" * 64)
        for folder in ("site/templates", "site/static"):
            shutil.copytree(ROOT / folder, self.path(folder))
        self.write(TEXTS, toml_texts(tomllib.loads((ROOT / TEXTS).read_text(encoding="utf-8")), LANGUAGES))
        self.out = self.root / "_site"

    def build(self) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = build_site.main(["--root", str(self.root)])
        return code, out.getvalue()

    def page(self, rel: str) -> str:
        return (self.out / rel).read_text(encoding="utf-8")


class Page(HTMLParser):
    """What a test asks of a built page: its links, its attributes and its words."""

    def __init__(self, html: str) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str, dict]] = []  # (tag, address, attributes)
        self.tags: list[tuple[str, dict]] = []
        self.words: list[str] = []
        self.scripts: list[tuple[dict, str]] = []  # (attributes, what the script holds)
        self._script: dict | None = None
        self.labels: list[tuple[str | None, str]] = []  # (the id of what it names, its words)
        self._label: list[str] | None = None
        self.feed(html)
        self.close()
        self.text = " ".join(" ".join(self.words).replace("\u00a0", " ").split())

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        for name in ("href", "src"):
            if name in attrs:
                self.links.append((tag, attrs[name], attrs))
        if tag == "script":
            self._script = attrs
        if tag == "label":
            self._label = []
            self.labels.append((attrs.get("for"), ""))

    def handle_endtag(self, tag):
        if tag == "script":
            self._script = None
        if tag == "label" and self._label is not None:
            self.labels[-1] = (self.labels[-1][0], " ".join("".join(self._label).split()))
            self._label = None

    def handle_data(self, data):
        if self._label is not None:
            self._label.append(data)
        # What a script holds is not a word a reader sees.
        if self._script is None:
            self.words.append(data)
        else:
            self.scripts.append((self._script, data))

    def link(self, tag: str = "a", **wanted: str) -> dict:
        """The one link of a kind that has these attributes."""
        found = [attrs for kind, _, attrs in self.links if kind == tag and all(attrs.get(k) == v for k, v in wanted.items())]
        if len(found) != 1:
            raise AssertionError(f"{len(found)} <{tag}> links with {wanted}")
        return found[0]

    def head(self, rel: str) -> dict[str | None, str]:
        """The addresses the head names with <link rel>, by their hreflang."""
        return {attrs.get("hreflang"): address for tag, address, attrs in self.links if tag == "link" and attrs.get("rel") == rel}

    def meta(self) -> dict[str, str]:
        """The <meta> elements, by their name or property."""
        return {attrs.get("name") or attrs.get("property"): attrs.get("content") for tag, attrs in self.tags
                if tag == "meta" and ("name" in attrs or "property" in attrs)}

    def all(self, attribute: str) -> list[dict]:
        """The attributes of every element that has the attribute."""
        return [attrs for _, attrs in self.tags if attribute in attrs]

    def recipe_data(self) -> dict:
        """The recipe as a search engine reads it."""
        found = [data for attrs, data in self.scripts if attrs.get("type") == "application/ld+json"]
        if len(found) != 1:
            raise AssertionError(f"{len(found)} blocks of structured data")
        return json.loads(found[0])


def source(text: str):
    return lambda s: s.replace(RECIPE, '[source]\nkind = "own"\n', text)


class BuildSiteTest(unittest.TestCase):
    def setUp(self):
        self.site = Site()
        self.addCleanup(self.site.close)

    def built(self) -> Site:
        code, output = self.site.build()
        self.assertEqual(code, 0, output)
        return self.site

    def failed(self) -> str:
        code, output = self.site.build()
        self.assertEqual(code, 1, output)
        return output

    # The tree ---------------------------------------------------------------
    def test_the_tree_has_every_page_for_every_language(self):
        site = self.built()
        files = sorted(p.relative_to(site.out).as_posix() for p in site.out.rglob("*") if p.is_file())
        self.assertEqual(files, sorted([
            build_site.MARKER, "index.html", NOT_FOUND, NOT_KEPT, WORKER,
            "sv/index.html", "sv/pannkakor/index.html", "sv/shopping-list.html", "sv/shopping-list.json", "sv/nutrition.html",
            "en/index.html", "en/pannkakor/index.html", "en/shopping-list.html", "en/shopping-list.json", "en/nutrition.html",
            "photos/pannkakor/pannkakor.jpg",
            *(p.relative_to(ROOT / "site").as_posix() for p in (ROOT / "site/static").rglob("*") if p.is_file()),
        ]))
        self.assertEqual((site.out / "photos/pannkakor/pannkakor.jpg").read_bytes(), site.path(PHOTO).read_bytes())

    def test_a_page_is_in_its_language(self):
        site = self.built()
        for language, title, step in (("sv", "Pannkakor", "Vispa ihop."), ("en", "Pancakes", "Whisk together.")):
            page = Page(site.page(f"{language}/pannkakor/index.html"))
            self.assertIn(("html", {"lang": language}), page.tags)
            self.assertIn(title, page.text)
            self.assertIn(step, page.text)
            index = Page(site.page(f"{language}/index.html"))
            self.assertIn(("html", {"lang": language}), index.tags)
            self.assertEqual(index.link(href="pannkakor/")["href"], "pannkakor/")
            self.assertIn(title, index.text)
        self.assertNotIn("Whisk together.", site.page("sv/pannkakor/index.html"))

    def test_the_language_switcher_stays_on_the_same_recipe(self):
        site = self.built()
        recipe = Page(site.page("sv/pannkakor/index.html"))
        self.assertEqual(recipe.link(hreflang="en")["href"], "../../en/pannkakor/")
        self.assertEqual(recipe.link(hreflang="sv")["aria-current"], "page")
        index = Page(site.page("sv/index.html"))
        self.assertEqual(index.link(hreflang="en")["href"], "../en/")
        # A link that changes the language says which one, so the script can remember it.
        self.assertEqual(recipe.link(hreflang="en")["data-language"], "en")
        # The shopping list is one list in every language, so its switcher stays on it.
        shopping = Page(site.page("sv/shopping-list.html"))
        self.assertEqual(shopping.link(hreflang="en")["href"], "../en/shopping-list.html")
        self.assertEqual(shopping.link(hreflang="sv")["aria-current"], "page")

    def test_the_start_page_offers_the_languages_in_their_order(self):
        site = self.built()
        start = Page(site.page("index.html"))
        html = dict(start.tags)["html"]
        # The first site language is the one a reader gets when the browser asks for none of them.
        self.assertEqual(html["data-languages"], "sv en")
        self.assertEqual([attrs["href"] for tag, _, attrs in start.links if "data-language" in attrs], ["sv/", "en/"])
        self.assertIn("Svenska", start.text)
        self.assertIn("English", start.text)

    def test_the_index_lists_the_recipes_by_title(self):
        site = self.site
        other = FILES[RECIPE].replace('sv = "Pannkakor"\nen = "Pancakes"', 'sv = "Äggröra"\nen = "Buttered eggs"')
        site.write("recipes/eggs/recipe.toml", other.replace('photos = ["pannkakor.jpg"]\n', ""))
        self.built()
        slugs = lambda language: [a for _, a, attrs in Page(site.page(f"{language}/index.html")).links
                                  if attrs.get("class") == "card-link"]
        self.assertEqual(slugs("sv"), ["pannkakor/", "eggs/"])
        self.assertEqual(slugs("en"), ["eggs/", "pannkakor/"])
        self.assertIn("Thin pancakes.", Page(site.page("en/index.html")).text)

    def test_no_recipes_is_not_an_error(self):
        shutil.rmtree(self.site.path("recipes"))
        site = self.built()
        self.assertTrue((site.out / "en/index.html").is_file())

    # Links ------------------------------------------------------------------
    def test_every_link_resolves_under_the_base_path(self):
        site = self.built()
        seen, leaves = 0, []
        for path in site.out.rglob("*.html"):
            address = urljoin(ADDRESS, path.relative_to(site.out).as_posix())
            for tag, link, attrs in Page(path.read_text(encoding="utf-8")).links:
                # One link is meant to leave the site: an index's link to where the application is (RF-40).
                if (tag, link, attrs.get("class")) == ("a", APPLICATION, "application-link"):
                    leaves.append(path.relative_to(site.out).as_posix())
                    continue
                target = urlsplit(urljoin(address, link))
                self.assertEqual(target.netloc, "example.test", f"{path}: {link} leaves the site")
                self.assertTrue(target.path.startswith("/recipes/"), f"{path}: {link} leaves the base path")
                rel = target.path.removeprefix("/recipes/")
                file = site.out / (rel + "index.html" if rel.endswith("/") or not rel else rel)
                self.assertTrue(file.is_file(), f"{path}: {link} leads nowhere")
                seen += 1
        self.assertGreater(seen, 20)
        self.assertEqual(sorted(leaves), [f"{language}/index.html" for language in sorted(LANGUAGES)])
        self.assertEqual(build_site.broken_links(site.out, ADDRESS), [])

    def test_a_broken_link_is_found(self):
        site = self.built()
        page = site.out / "sv/index.html"
        html = page.read_text(encoding="utf-8")
        page.write_text(html.replace("</main>", '<a href="/sv/">a</a><a href="saknas/">b</a><a href="../../x/">c</a>'
                                                '<img src="https://example.com/a.jpg"><a href="https://example.com/">d</a></main>'),
                        encoding="utf-8")
        self.assertEqual(build_site.broken_links(site.out, ADDRESS), [
            "sv/index.html: '../../x/' leaves the site",
            "sv/index.html: '/sv/' starts with /, so it breaks under the site's path (ADR 0005)",
            "sv/index.html: 'https://example.com/a.jpg' loads from another host (ADR 0005)",
            "sv/index.html: 'saknas/' leads to no file",
        ])

    def test_a_template_with_a_broken_link_stops_the_build(self):
        self.site.replace("site/templates/page.html", 'href="$home"', 'href="/"')
        output = self.failed()
        self.assertIn("'/' starts with /, so it breaks under the site's path (ADR 0005)", output)
        self.assertIn("build_site: ", output.splitlines()[-1])

    # An address that does not exist -------------------------------------------
    def test_the_not_found_page_speaks_every_language(self):
        site = self.built()
        page = Page(site.page(NOT_FOUND))
        texts = tomllib.loads(site.read(TEXTS))
        # The page belongs to no language, so each sentence says which one it is in.
        self.assertEqual([attrs["lang"] for tag, attrs in page.tags if tag == "p"], list(LANGUAGES))
        for language in LANGUAGES:
            self.assertIn(texts["site_title"][language], page.text)
            self.assertIn(texts["not_found"][language], page.text)
            self.assertEqual(page.link(hreflang=language)["href"], f"{ADDRESS}{language}/")
        # What language.js reads on the start page to send the reader on. Here the reader chooses.
        self.assertEqual(page.all("data-languages"), [])

    def test_the_not_found_page_works_from_a_nested_address(self):
        # GitHub Pages serves the page at whatever address was asked for, at any depth.
        site = self.built()
        links = Page(site.page(NOT_FOUND)).links
        self.assertEqual({tag for tag, _, _ in links}, {"a", "link", "script"})
        for asked in ("saknas", "sv/no-such-recipe/", "sv/pannkakor/a/b.html"):
            for _, link, _ in links:
                target = urljoin(ADDRESS + asked, link)
                self.assertTrue(target.startswith(ADDRESS), f"{asked}: {link} leaves the site")
                rel = target.removeprefix(ADDRESS)
                file = site.out / (rel + "index.html" if rel.endswith("/") or not rel else rel)
                self.assertTrue(file.is_file(), f"{asked}: {link} leads nowhere")

    def test_a_broken_link_on_the_not_found_page_is_found(self):
        site = self.built()
        path = site.out / NOT_FOUND
        path.write_text(path.read_text(encoding="utf-8").replace(
            "</main>", f'<a href="sv/">a</a><a href="/recipes/sv/">b</a><a href="{ADDRESS}fi/">c</a>'
                       f'<script src="{ADDRESS}static/no.js"></script><img src="https://example.com/a.jpg"></main>'), encoding="utf-8")
        # A relative link works at the top of the site, where the file is, and not where the page is served.
        self.assertEqual(build_site.broken_links(site.out, ADDRESS), [
            "404.html: '/recipes/sv/' is not under the site's address (RF-22)",
            "404.html: 'https://example.com/a.jpg' is not under the site's address (RF-22)",
            "404.html: 'https://example.test/recipes/fi/' leads to no file",
            "404.html: 'https://example.test/recipes/static/no.js' leads to no file",
            "404.html: 'sv/' is not under the site's address (RF-22)",
        ])

    def test_without_an_address_there_is_no_not_found_page(self):
        site = self.site
        site.replace(SETTINGS, f'address = "{ADDRESS}"\n', "")
        self.built()
        self.assertFalse((site.out / NOT_FOUND).exists())
        self.assertNotIn(NOT_FOUND, worker(site.out)["shared"])

    # Texts ------------------------------------------------------------------
    def test_a_text_is_escaped(self):
        site = self.site
        site.replace(RECIPE, 'en = "Pancakes"', 'en = "Pancakes <b>&</b> \\"jam\\" $title ${x}"')
        site.replace(RECIPE, 'en = "Whisk together."', 'en = "Whisk <script>alert(1)</script> together."')
        site.replace("catalogue/ingredients.toml", 'en = "milk"', 'en = "milk <i>"')
        site.replace(TEXTS, '[ingredients]\nsv = ', '[ingredients]\nen = "Ingredients <&>"\nsv = ')
        site.replace(TEXTS, '\nen = "Ingredients"\n', "\n")
        self.built()
        for rel in ("en/pannkakor/index.html", "en/index.html"):
            html = site.page(rel)
            self.assertIn("Pancakes &lt;b&gt;&amp;&lt;/b&gt; &quot;jam&quot; $title ${x}", html)
            self.assertNotIn("<b>&</b>", html)
        html = site.page("en/pannkakor/index.html")
        self.assertNotIn("<script>alert", html)
        self.assertIn("milk &lt;i&gt;", html)
        self.assertIn("Ingredients &lt;&amp;&gt;", html)
        # The data file is JSON, which has its own escaping.
        data = json.loads(site.page("en/shopping-list.json"))
        self.assertEqual(data["recipes"]["pannkakor"]["title"], 'Pancakes <b>&</b> "jam" $title ${x}')

    def test_a_recipe_page_shows_its_source(self):
        cases = [
            ('[source]\nkind = "own"\n', "Source: Our own recipe", None),
            ('[source]\nkind = "person"\n', "Source: A recipe we were given", None),
            ('[source]\nkind = "person"\nname = "Aunt <Maj>"\n', "Source: Recipe from Aunt <Maj>", None),
            ('[source]\nkind = "book"\ntitle = "Vår kokbok"\nauthor = "KF"\n', "Source: Vår kokbok by KF", None),
            ('[source]\nkind = "web"\nurl = "https://example.com/p?a=1&b=2"\ntitle = "Example"\n',
             "Source: Example", "https://example.com/p?a=1&b=2"),
            ('[source]\nkind = "web"\nurl = "https://www.example.com/pannkakor"\n',
             "Source: www.example.com", "https://www.example.com/pannkakor"),
        ]
        for text, shown, address in cases:
            with self.subTest(source=text):
                site = Site()
                self.addCleanup(site.close)
                source(text)(site)
                code, output = site.build()
                self.assertEqual(code, 0, output)
                page = Page(site.page("en/pannkakor/index.html"))
                self.assertIn(shown, page.text)
                outside = [a for tag, a, _ in page.links if tag == "a" and urlsplit(a).scheme]
                self.assertEqual(outside, [address] if address else [])

    def test_a_site_text_without_a_language_stops_the_build(self):
        cases = [
            (lambda s: s.replace(TEXTS, '\nen = "Ingredients"\n', "\n"), "ingredients: no text for 'en'"),
            (lambda s: s.replace(TEXTS, 'en = "Ingredients"', 'en = " "'), "ingredients: the text for 'en' is empty"),
            (lambda s: s.replace(TEXTS, 'en = "Ingredients"', 'en = "Ingredients"\nfi = "Ainekset"'),
             "ingredients: 'fi' is not a site language"),
            (lambda s: s.append(TEXTS, '\n[greeting]\nsv = "Hej"\nen = "Hello"\n'), "unknown text 'greeting'"),
            (lambda s: s.write(TEXTS, re.sub(r"\[method\]\n(?:\w+ = .*\n)+", "", s.read(TEXTS))), f"{TEXTS}:1: no text 'method'"),
            (lambda s: s.replace(TEXTS, 'en = "Recipe from {name}"', 'en = "Recipe from a friend"'),
             "source_person: the text for 'en' lacks {name}"),
            (lambda s: s.write(TEXTS, re.sub(r"(\nen = .*)\{servings\}", r"\g<1>4", s.read(TEXTS))), "servings_notice: the text for 'en' lacks {servings}"),
            # The day a store's shelves were checked is written into its sentence in the reader's browser.
            (lambda s: s.write(TEXTS, re.sub(r"(\[list_store_checked\]\n(?:\w+ = .*\n)*?en = .*)\{date\}", r"\g<1>today", s.read(TEXTS))),
             "list_store_checked: the text for 'en' lacks {date}"),
            (lambda s: s.replace(TEXTS, 'en = "."', 'en = ";"'), "decimal_mark: the text for 'en' must be , or ."),
            # A figure the format gains needs its name on a page: the build asks for one text for each figure.
            (lambda s: s.write(TEXTS, re.sub(r"\[figure_iron\]\n(?:\w+ = .*\n)+", "", s.read(TEXTS))), f"{TEXTS}:1: no text 'figure_iron'"),
            (lambda s: s.write(TEXTS, "[site_title\n"), f"{TEXTS}:1: not valid TOML"),
            (lambda s: s.delete(TEXTS), f"{TEXTS}:1: the file is missing"),
            (lambda s: s.delete("site/templates/recipe.html"), "site/templates/recipe.html:1: the file is missing"),
        ]
        for mutate, message in cases:
            with self.subTest(message=message):
                site = Site()
                self.addCleanup(site.close)
                mutate(site)
                code, output = site.build()
                self.assertEqual(code, 1, output)
                self.assertIn(message, output)
                self.assertFalse(site.out.exists())

    # The recipe -------------------------------------------------------------
    def test_a_recipe_that_fails_the_check_stops_the_build(self):
        self.site.replace(RECIPE, 'id = "milk"', 'id = "oat-milk"')
        output = self.failed()
        self.assertIn(f"{RECIPE}:24: ingredient 2: 'oat-milk' is not in catalogue/ingredients.toml (RF-14)", output)
        self.assertEqual(output.splitlines()[-1], "build_site: 1 error(s), nothing built")
        self.assertFalse(self.site.out.exists())

    def test_an_ingredient_line_shows_the_name_then_the_amount_then_the_note(self):
        # RF-18. The amount is marked up, so the order is read from the words.
        site = self.site
        site.replace(RECIPE, 'id = "milk"\nquantity = 6\nunit = "dl"\n',
                     'id = "milk"\nquantity = 6\nunit = "dl"\n\n[ingredients.note]\nsv = "kall"\nen = "cold"\n')
        self.built()
        self.assertIn("mjölk 6 dl kall", Page(site.page("sv/pannkakor/index.html")).text)
        # An ingredient without a quantity shows its name and its note (RF-15).
        self.assertIn("salt en nypa", Page(site.page("sv/pannkakor/index.html")).text)
        self.assertIn("salt a pinch", Page(site.page("en/pannkakor/index.html")).text)

    def test_a_group_heading_stands_above_its_own_lines(self):
        # RF-24: in the page's language, in the order of the list, each group a list of its own.
        site = self.site
        grouped(site)
        self.built()
        for language, text in (("sv", "Ingredienser Smet vetemjöl 2,5 dl mjölk 6 dl Smaksättning salt en nypa Gör så här"),
                               ("en", "Ingredients Batter wheat flour 250 ml milk 600 ml Seasoning salt a pinch Method")):
            html = site.page(f"{language}/pannkakor/index.html")
            self.assertIn(text, Page(html).text)
            section = re.search(r'<section class="ingredients".*?</section>', html, re.S).group(0)
            self.assertEqual(re.findall(r"<(h2|h3|ul|li)\b", section), ["h2", "h3", "ul", "li", "li", "h3", "ul", "li"])
        self.assertNotIn("Batter", site.page("sv/pannkakor/index.html"))

    def test_ingredients_without_a_group_stand_above_the_first_heading(self):
        site = self.site
        grouped(site)
        site.replace(RECIPE, 'id = "wheat-flour"\ngroup = "batter"', 'id = "wheat-flour"')
        self.built()
        html = site.page("en/pannkakor/index.html")
        self.assertIn("Ingredients wheat flour 250 ml Batter milk 600 ml Seasoning salt a pinch Method", Page(html).text)
        section = re.search(r'<section class="ingredients".*?</section>', html, re.S).group(0)
        self.assertEqual(re.findall(r"<(h2|h3|ul|li)\b", section), ["h2", "ul", "li", "h3", "ul", "li", "h3", "ul", "li"])

    def test_a_recipe_without_groups_has_one_list_and_no_heading_in_it(self):
        site = self.built()
        html = site.page("sv/pannkakor/index.html")
        self.assertIn("Ingredienser vetemjöl 2,5 dl mjölk 6 dl salt en nypa Gör så här", Page(html).text)
        section = re.search(r'<section class="ingredients".*?</section>', html, re.S).group(0)
        self.assertEqual(re.findall(r"<(h2|h3|ul|li)\b", section), ["h2", "ul", "li", "li", "li"])
        self.assertNotIn("<h3", html)

    def test_groups_change_nothing_but_the_recipe_page(self):
        # The shopping list adds up by id whatever the group, and a search engine and the search read one list.
        site = self.built()
        plain = {rel: site.page(rel) for rel in ("en/shopping-list.json", "sv/shopping-list.json", "en/index.html")}
        plain_data = Page(site.page("en/pannkakor/index.html")).recipe_data()
        grouped(site)
        self.built()
        self.assertEqual({rel: site.page(rel) for rel in plain}, plain)
        self.assertEqual(json.loads(plain["en/shopping-list.json"])["recipes"]["pannkakor"]["ingredients"], [
            {"id": "wheat-flour", "quantity": 2.5, "unit": "dl"}, {"id": "milk", "quantity": 6, "unit": "dl"}, {"id": "salt"}])
        self.assertEqual(Page(site.page("en/pannkakor/index.html")).recipe_data(), plain_data)
        self.assertEqual(plain_data["recipeIngredient"], ["wheat flour 250 ml", "milk 600 ml", "salt, a pinch"])

    def test_the_times_of_a_step_change_no_file(self):
        # The step's words say the time already, and a page can't ring (RF-39, ADR 0021).
        site = self.built()
        plain = files(site.out)
        timed(site)
        self.built()
        self.assertEqual(files(site.out), plain)
        self.assertIn("en/pannkakor/index.html", plain)

    def test_an_optional_ingredient_says_so_on_its_line(self):
        # RF-27: in the page's language, after the name and before the amount and the note (RF-18).
        site = self.site
        site.replace(RECIPE, 'id = "milk"', 'id = "milk"\noptional = true')
        site.replace(RECIPE, 'id = "salt"', 'id = "salt"\noptional = true')
        site.replace(RECIPE, 'id = "wheat-flour"', 'id = "wheat-flour"\noptional = false')
        self.built()
        texts = tomllib.loads(site.read(TEXTS))["optional"]
        self.assertNotEqual(texts["sv"], texts["en"])
        for language, text in (("sv", "Ingredienser vetemjöl 2,5 dl mjölk ({optional}) 6 dl salt ({optional}) en nypa Gör så här"),
                               ("en", "Ingredients wheat flour 250 ml milk ({optional}) 600 ml salt ({optional}) a pinch Method")):
            html = site.page(f"{language}/pannkakor/index.html")
            self.assertIn(text.format(optional=texts[language]), Page(html).text, language)
            # Only the lines of the two ingredients a cook may leave out.
            self.assertEqual(len(Page(html).all("data-optional")), 2, language)
            self.assertIn(f'<li><span class="ingredient-name">salt <span class="ingredient-optional" data-optional>({texts[language]})</span></span>', html)
        # A recipe with no such ingredient says nothing of it, and neither does any other page.
        for rel in ("en/index.html", "en/shopping-list.html"):
            self.assertEqual(Page(site.page(rel)).all("data-optional"), [], rel)

    def test_a_choice_says_that_the_cook_chooses_one_before_its_first_alternative(self):
        # RF-27: the groups that share a one_of name stand together under one sentence, in the page's language.
        site = self.site
        chosen(site)
        self.built()
        texts = tomllib.loads(site.read(TEXTS))
        self.assertNotEqual(texts["one_of"]["sv"], texts["one_of"]["en"])
        for language, text in (("sv", "Ingredienser Smet vetemjöl 2,5 dl {one_of} Söt mjölk 6 dl Salt salt ({optional}) en nypa Gör så här"),
                               ("en", "Ingredients Batter wheat flour 250 ml {one_of} Sweet milk 600 ml Salty salt ({optional}) a pinch Method")):
            html = site.page(f"{language}/pannkakor/index.html")
            self.assertIn(text.format(one_of=texts["one_of"][language], optional=texts["optional"][language]), Page(html).text, language)
            section = re.search(r'<section class="ingredients".*?</section>', html, re.S).group(0)
            # The group every cook needs is outside the choice, and both alternatives are inside it.
            self.assertEqual(re.findall(r"<(h2|h3|ul|li|div|p)\b|<(/div)>", section),
                             [(tag, "") for tag in ("h2", "h3", "ul", "li", "div", "p", "h3", "ul", "li", "h3", "ul", "li")] + [("", "/div")])
            # The sentence names the choice for a screen reader too.
            box, = Page(html).all("data-one-of")
            self.assertEqual((box["role"], box["aria-labelledby"]), ("group", "one-of-finish"))
            self.assertIn(f'<p class="one-of-label" id="one-of-finish">{texts["one_of"][language]}</p>', section)

    def test_a_group_after_a_choice_stands_outside_it(self):
        # A reader must see where the choice ends: the first two groups are alternatives, the third is for every cook.
        site = self.site
        chosen(site)
        for old, new in (('[groups.batter]\nheading = { sv = "Smet", en = "Batter" }', '[groups.batter]\nheading = { sv = "Smet", en = "Batter" }\none_of = "finish"'),
                         ('[groups.salty]\nheading = { sv = "Salt", en = "Salty" }\none_of = "finish"', '[groups.salty]\nheading = { sv = "Salt", en = "Salty" }')):
            site.replace(RECIPE, old, new)
        self.built()
        html = site.page("en/pannkakor/index.html")
        section = re.search(r'<section class="ingredients".*?</section>', html, re.S).group(0)
        self.assertEqual(re.findall(r"<(h2|h3|ul|li|div|p)\b|<(/div)>", section),
                         [(tag, "") for tag in ("h2", "div", "p", "h3", "ul", "li", "h3", "ul", "li")] + [("", "/div")]
                         + [(tag, "") for tag in ("h3", "ul", "li")])
        self.assertLess(section.index("</div>"), section.index("Salty"))

    def test_an_optional_ingredient_and_a_choice_change_nothing_a_search_reads(self):
        # The recipe data and the search hold the ingredients as they are, whatever a cook may leave out.
        site = self.built()
        index = site.page("en/index.html")
        plain_data = Page(site.page("en/pannkakor/index.html")).recipe_data()
        chosen(site)
        self.built()
        self.assertEqual(site.page("en/index.html"), index)
        self.assertEqual(Page(site.page("en/pannkakor/index.html")).recipe_data(), plain_data)
        # The amounts are scaled as they are too.
        self.assertEqual(scaled_from(site.page("en/pannkakor/index.html")), [(250.0, "250"), (600.0, "600")])

    def test_a_quantity_is_shown_in_the_unit_of_the_language(self):
        # RF-20: this collection shows dl as ml in English, by the two factors.
        site = self.built()
        self.assertIn("wheat flour 250 ml", Page(site.page("en/pannkakor/index.html")).text)
        self.assertIn("milk 600 ml", Page(site.page("en/pannkakor/index.html")).text)
        self.assertIn("vetemjöl 2,5 dl", Page(site.page("sv/pannkakor/index.html")).text)

    def test_a_number_is_written_as_the_language_writes_it(self):
        # RF-21: the decimal mark of the language, at most two decimals, no trailing zeros.
        # A recipe page shows numbers of the build's and of the script's, so tests/js/ reads the same table.
        numbers = json.loads(NUMBERS.read_text(encoding="utf-8"))
        self.assertIn(0.625, [row["value"] for row in numbers], "the table holds an exact tie")
        for row in numbers:
            self.assertEqual(recipe_check.number(row["value"], row["mark"]), row["text"], row["value"])
        site = self.site
        site.replace(RECIPE, 'id = "milk"\nquantity = 6\nunit = "dl"', 'id = "milk"\nquantity = 1.5\nunit = "g"')
        self.built()
        self.assertIn("mjölk 1,5 g", Page(site.page("sv/pannkakor/index.html")).text)
        self.assertIn("milk 1.5 g", Page(site.page("en/pannkakor/index.html")).text)

    def test_a_recipe_page_carries_what_the_script_scales_from(self):
        site = self.site
        site.replace(RECIPE, 'id = "milk"\nquantity = 6\nunit = "dl"', 'id = "milk"\nquantity = 0.33333\nunit = "dl"')
        self.built()
        # The quantity is in the unit the language shows (RF-20), and is not rounded. The salt has none, and carries nothing.
        for language, mark, quantities, texts in (("sv", ",", [2.5, 0.33333], ["2,5", "0,33"]),
                                                  ("en", ".", [250, 33.333], ["250", "33.33"])):
            html = site.page(f"{language}/pannkakor/index.html")
            found = scaled_from(html)
            self.assertEqual([quantity for quantity, _ in found], quantities, language)
            self.assertEqual([text for _, text in found], texts, language)
            page = Page(html)
            # The recipe's own servings and the mark, once, and the one fact that follows the reader's servings.
            self.assertEqual([(a["data-own-servings"], a["data-decimal-mark"]) for a in page.all("data-own-servings")], [("4", mark)])
            self.assertIn("<dd data-servings-fact>4</dd>", html)
            self.assertEqual(len(page.all("data-servings-fact")), 1)
        # The script writes the number alone: the label and the no-break space stand beside it.
        self.assertIn('<span class="amount"><span data-quantity="2.5">2,5</span>\u00a0dl</span>', site.page("sv/pannkakor/index.html"))
        # An index shows no amounts.
        self.assertEqual(Page(site.page("en/index.html")).all("data-quantity"), [])

    def test_a_recipe_page_says_which_servings_its_texts_are_written_for(self):
        site = self.site
        site.replace(RECIPE, "servings = 4", "servings = 6")
        self.built()
        texts = tomllib.loads(site.read(TEXTS))["servings_notice"]
        self.assertNotEqual(texts["sv"], texts["en"])
        for language in LANGUAGES:
            page = site.page(f"{language}/pannkakor/index.html")
            # One notice, in the page's language, with the recipe's own servings where the text has
            # its place for them. It is hidden: a step and a note are texts (RF-13), and they are
            # right until the page's script scales the amounts beside them.
            self.assertEqual(servings_notices(page), [(True, texts[language].replace("{servings}", "6"))], language)
            # It stands in the method, between the heading and the first step.
            self.assertLess(page.index('id="method-heading"'), page.index("data-servings-notice"), language)
            self.assertLess(page.index("data-servings-notice"), page.index("<ol>"), language)
        # No other page scales an amount.
        for rel in ("en/index.html", "en/shopping-list.html", "index.html"):
            self.assertEqual(servings_notices(site.page(rel)), [], rel)

    def test_times_are_shown_in_hours_and_minutes(self):
        site = self.site
        site.replace(RECIPE, "total_minutes = 45", "total_minutes = 840")
        self.built()
        text = Page(site.page("en/pannkakor/index.html")).text
        self.assertIn("Active time 30 min", text)
        self.assertIn("Total time 14 h", text)
        self.assertIn("Servings 4", text)
        self.assertEqual(build_site.duration(90, "h", "min"), "1\u00a0h 30\u00a0min")

    def test_a_recipe_without_the_optional_fields_builds(self):
        site = self.site
        text = site.read(RECIPE)
        for part in ("active_minutes = 30\n", "total_minutes = 45\n", 'tags = ["dessert"]\n', 'photos = ["pannkakor.jpg"]\n',
                     '[description]\nsv = "Tunna pannkakor."\nen = "Thin pancakes."\n',
                     '[[notes]]\nsv = "Servera med sylt."\nen = "Serve with jam."\n'):
            self.assertIn(part, text)
            text = text.replace(part, "")
        site.write(RECIPE, text)
        site.delete(PHOTO)
        self.built()
        page = Page(site.page("en/pannkakor/index.html"))
        self.assertNotIn("Total time", page.text)
        self.assertNotIn("Notes", page.text)
        self.assertEqual([a for tag, a, _ in page.links if tag == "img"], [])

    def test_a_photo_is_shown_on_the_recipe_and_on_the_index(self):
        site = self.built()
        recipe = Page(site.page("en/pannkakor/index.html"))
        self.assertIn(("img", "../../photos/pannkakor/pannkakor.jpg"), [(t, a) for t, a, _ in recipe.links])
        self.assertEqual(recipe.link("img", src="../../photos/pannkakor/pannkakor.jpg")["alt"], "Pancakes")
        index = Page(site.page("en/index.html"))
        self.assertIn(("img", "../photos/pannkakor/pannkakor.jpg"), [(t, a) for t, a, _ in index.links])

    def test_the_tags_are_named_in_the_language(self):
        site = self.built()
        self.assertIn("Efterrätt", Page(site.page("sv/pannkakor/index.html")).text)
        self.assertIn("Dessert", Page(site.page("en/index.html")).text)

    # The ingredients' figures ---------------------------------------------------
    def test_the_figures_page_is_in_its_language(self):
        site = self.built()
        for language, other, title, site_title in (("sv", "en", "Ingrediensernas näringsvärden", "Recept"),
                                                   ("en", "sv", "Energy and nutrients of the ingredients", "Recipes")):
            html = site.page(f"{language}/{NUTRITION}")
            page = Page(html)
            self.assertIn(("html", {"lang": language}), page.tags)
            self.assertIn(f"<title>{title} · {site_title}</title>", html)
            self.assertIn(f"<h1>{title}</h1>", html)
            # The language switcher stays on the page.
            self.assertEqual(page.link(hreflang=other)["href"], f"../{other}/{NUTRITION}")
            self.assertEqual(page.link(hreflang=language)["aria-current"], "page")
            # What a link to the page shows where it is sent on.
            self.assertEqual((page.meta()["og:title"], page.meta()["og:url"]), (title, f"{ADDRESS}{language}/{NUTRITION}"))
            # Each index leads to the page, by its title. The search lists recipes, and not this page.
            index = Page(site.page(f"{language}/index.html"))
            self.assertEqual(index.link(**{"class": "nutrition-link"})["href"], NUTRITION)
            self.assertIn(title, index.text)
            self.assertEqual([attrs["data-card"] for attrs in index.all("data-card")], ["pannkakor"])
        # A recipe page with no estimate does not lead to the page: it is found from an index.
        self.assertNotIn(NUTRITION, [address.rsplit("/", 1)[-1] for _, address, _ in Page(site.page("en/pannkakor/index.html")).links])

    def test_each_index_leads_to_where_the_application_is(self):
        # The site says where the Android application is (ADR 0022): a link under an index's recipes,
        # to the address of the settings (RF-40), in the page's own words.
        site = self.built()
        for language, words in (("sv", "Recepten som app för Android"), ("en", "The recipes as an Android application")):
            index = Page(site.page(f"{language}/index.html"))
            found = index.link(**{"class": "application-link"})
            self.assertEqual((found["href"], found["rel"]), (APPLICATION, "noopener noreferrer"))
            self.assertIn(words, index.text)
            # It stands under the recipes, after the link to the ingredients' figures.
            html = site.page(f"{language}/index.html")
            self.assertLess(html.index('class="cards"'), html.index("nutrition-link"))
            self.assertLess(html.index("nutrition-link"), html.index("application-link"))
            # An index alone has it: a reader finds the application where they find the recipes.
            for rel in (f"{language}/pannkakor/index.html", f"{language}/shopping-list.html", f"{language}/{NUTRITION}"):
                self.assertNotIn(APPLICATION, site.page(rel), rel)
                self.assertNotIn(words, Page(site.page(rel)).text, rel)
        for rel in ("index.html", NOT_FOUND, NOT_KEPT):
            self.assertNotIn(APPLICATION, site.page(rel), rel)
        # The link leaves the site, and nothing is loaded from where it leads (ADR 0005).
        self.assertEqual(build_site.broken_links(site.out, ADDRESS), [])
        self.assertNotIn(APPLICATION, site.page(WORKER))

    def test_an_index_with_no_recipe_still_leads_to_the_application(self):
        site = self.site
        shutil.rmtree(site.path("recipes/pannkakor"))
        self.built()
        self.assertEqual(Page(site.page("en/index.html")).link(**{"class": "application-link"})["href"], APPLICATION)

    def test_without_the_setting_no_page_leads_to_an_application(self):
        # A collection whose settings name no application has a site with no word of one (RF-40).
        site = self.site
        with_it = self.built().out
        held = files(with_it)
        site.replace(SETTINGS, f'application = "{APPLICATION}"\n', "")
        self.built()
        without = files(site.out)
        for language in LANGUAGES:
            html = site.page(f"{language}/index.html")
            self.assertNotIn("application-link", html)
            self.assertNotIn("Android", html)
        # Nothing else of the site differs but the indexes, and the worker's version, which follows them.
        self.assertEqual(sorted(without), sorted(held))
        self.assertEqual(sorted(rel for rel in held if held[rel] != without[rel]),
                         sorted([*(f"{language}/index.html" for language in LANGUAGES), WORKER]))

    def test_the_figures_page_has_an_entry_for_every_ingredient(self):
        site = self.site
        figured(site)
        self.built()
        catalogue = tomllib.loads(site.read(INGREDIENTS))
        # In the order of the names in the language, as an index lists its recipes by title.
        for language, order in (("sv", ["milk", "salt", "wheat-flour", "egg"]), ("en", ["egg", "milk", "salt", "wheat-flour"])):
            html = site.page(f"{language}/{NUTRITION}")
            found = entries(html)
            self.assertEqual(list(found), order, language)
            self.assertEqual(sorted(found), sorted(catalogue), language)
            page = Page(html)
            for key in catalogue:
                # The list above the entries leads to each one, by the ingredient's name.
                self.assertEqual(page.link(href=f"#ingredient-{key}")["href"], f"#ingredient-{key}", language)
                self.assertIn(catalogue[key]["name"][language], Page(found[key]).text, language)
        # The figures as the catalogue holds them, in the order of a food label, each with its unit.
        english = entries(site.page(f"en/{NUTRITION}"))
        self.assertIn("milk Per 100 g Energy 264 kJ / 63 kcal Fat 3.5 g of which saturates 2.3 g Carbohydrate 4.5 g "
                      "of which sugars 4.5 g Fibre 0 g Protein 3.4 g Salt 0.1 g Vitamin A 31 µg RAE Vitamin D 0 µg "
                      "Vitamin B12 0.4 µg Vitamin C 0 mg Folate 5 µg Calcium 115 mg Iron 0 mg Potassium 157 mg",
                      Page(english["milk"]).text)
        # With the decimal mark of the language.
        swedish = entries(site.page(f"sv/{NUTRITION}"))
        self.assertIn("mjölk Per 100 g Energi 264 kJ / 63 kcal Fett 3,5 g varav mättat fett 2,3 g Kolhydrat 4,5 g "
                      "varav sockerarter 4,5 g Fiber 0 g Protein 3,4 g Salt 0,1 g Vitamin A 31 µg RAE Vitamin D 0 µg "
                      "Vitamin B12 0,4 µg Vitamin C 0 mg Folat 5 µg Kalcium 115 mg Järn 0 mg Kalium 157 mg",
                      Page(swedish["milk"]).text)
        # A figure from 10 up is a whole number: the egg's 10.7 g of fat.
        self.assertIn("Energy 620 kJ / 149 kcal Fat 11 g of which saturates 3 g", Page(english["egg"]).text)
        # One line for the energy and one for each other figure. A number keeps its unit beside it.
        self.assertEqual(len(re.findall(r"<dt\b", english["milk"])), len(recipe_check.FIGURES) - 1)
        self.assertIn("<div><dt>Fat</dt> <dd>3.5\u00a0g</dd></div>", english["milk"])
        self.assertIn("<dd>31\u00a0µg\u00a0RAE</dd>", english["milk"])
        # The entry names the food table and the food there, and leads to the food table's credit.
        source = Page(english["milk"])
        self.assertEqual(source.link(href="#table-nordic")["href"], "#table-nordic")
        self.assertIn("Source: Nordic table", source.text)
        self.assertIn("food 01.001", source.text)

    def test_an_ingredient_without_figures_has_its_entry_and_says_so(self):
        site = self.site
        figured(site)
        self.built()
        for language, name, text in (("sv", "vetemjöl", "Inga värden för den här ingrediensen."),
                                     ("en", "wheat flour", "No figures for this ingredient.")):
            found = entries(site.page(f"{language}/{NUTRITION}"))
            self.assertEqual(Page(found["wheat-flour"]).text, f"{name} {text}", language)
            self.assertNotIn("<dl", found["wheat-flour"], language)
            self.assertNotIn(text, Page(found["milk"]).text, language)
        # A catalogue with no figures at all still has its page, with every entry and no food table.
        plain = Site()
        self.addCleanup(plain.close)
        code, output = plain.build()
        self.assertEqual(code, 0, output)
        html = plain.page(f"en/{NUTRITION}")
        self.assertEqual({key: "<dl" in entry for key, entry in entries(html).items()},
                         {"milk": False, "salt": False, "wheat-flour": False})
        page = Page(html)
        self.assertNotIn("Where the figures come from", page.text)
        self.assertEqual([address for tag, address, _ in page.links if tag == "a" and urlsplit(address).scheme], [])

    def test_a_weight_is_shown_with_where_it_came_from(self):
        site = self.site
        figured(site)
        self.built()
        english = entries(site.page(f"en/{NUTRITION}"))
        swedish = entries(site.page(f"sv/{NUTRITION}"))
        self.assertIn("1 dl weighs 103 g (from the food table)", Page(english["milk"]).text)
        self.assertIn("1 dl väger 103 g (enligt livsmedelstabellen)", Page(swedish["milk"]).text)
        # A piece weighs what is eaten of it (RF-33): 88 % of the 63 g that the scale showed.
        self.assertIn("1 piece weighs 55.44 g (weighed in our kitchen)", Page(english["egg"]).text)
        self.assertIn("1 st väger 55,44 g (vägt i vårt kök)", Page(swedish["egg"]).text)
        # An ingredient has only the weights the catalogue gives it.
        self.assertNotIn("weighs", Page(english["salt"]).text)
        self.assertNotIn("1 piece", Page(english["milk"]).text)
        # A weight needs no figures: the owner may weigh an ingredient that no food table has.
        site.replace(INGREDIENTS, 'name = { sv = "salt", en = "salt" }\n',
                     'name = { sv = "salt", en = "salt" }\nweights = { dl = { g = 12.5, from = "scale" } }\n')
        self.built()
        self.assertEqual(Page(entries(site.page(f"en/{NUTRITION}"))["salt"]).text,
                         "salt No figures for this ingredient. 1 dl weighs 12.5 g (weighed in our kitchen)")

    def test_the_figures_page_credits_each_food_table_a_figure_comes_from(self):
        # ADR 0017: each food table is named as it asks, with its licence and a link to it, while a figure of it is shown.
        site = self.site
        figured(site)
        self.built()
        nordic = {"https://example.test/nordic/", "https://example.test/by/"}
        western = {"https://example.test/western/", "https://example.test/zero/"}
        outside = lambda page: [address for tag, address, _ in page.links if tag == "a" and urlsplit(address).scheme]
        credits = lambda html: re.findall(r'<li class="food-table" id="table-([^"]+)"', html)
        for language, words in (("sv", ("Varifrån värdena kommer", "Utgåva: 2026", "Licens: CC BY 4.0")),
                                ("en", ("Where the figures come from", "Edition: 2026", "Licence: CC BY 4.0"))):
            html = site.page(f"{language}/{NUTRITION}")
            page = Page(html)
            self.assertEqual(credits(html), ["nordic"], language)
            # The words the food table asks to be named by are its own, in every language.
            self.assertIn("Nordic table 2026. Example Food Agency.", page.text, language)
            for word in words:
                self.assertIn(word, page.text, language)
            self.assertEqual(page.link(href="https://example.test/nordic/")["rel"], "noopener noreferrer", language)
            self.assertEqual(sorted(outside(page)), sorted(nordic), language)
            # No figure comes from the other food table, so the page does not name it.
            self.assertNotIn("Western table", page.text, language)
            # The figures were rounded and worked out from the food tables' own, and the page says so.
            self.assertIn(tomllib.loads(site.read(TEXTS))["nutrition_sources_text"][language], page.text, language)
        # A figure from the second food table brings its credit, after the first: the order is the catalogue's.
        floured(site)
        self.built()
        html = site.page(f"en/{NUTRITION}")
        self.assertEqual(credits(html), ["nordic", "western"])
        self.assertIn("Example Department of Agriculture. Western table.", Page(html).text)
        self.assertEqual(sorted(outside(Page(html))), sorted(nordic | western))
        self.assertEqual(Page(entries(html)["wheat-flour"]).link(href="#table-western")["href"], "#table-western")
        # And a food table that the last figure has left loses it.
        other = Site()
        self.addCleanup(other.close)
        floured(other)
        code, output = other.build()
        self.assertEqual(code, 0, output)
        self.assertEqual(credits(other.page(f"en/{NUTRITION}")), ["western"])

    def test_the_figures_page_is_kept_and_its_links_hold(self):
        site = self.site
        figured(site)
        self.built()
        outside = {"https://example.test/nordic/", "https://example.test/by/"}
        kept = worker(site.out)["languages"]
        for language in LANGUAGES:
            # In its language's list, so a reader has it without a connection (ADR 0014).
            self.assertIn(f"{language}/{NUTRITION}", kept[language])
            address = urljoin(ADDRESS, f"{language}/{NUTRITION}")
            page = Page(site.page(f"{language}/{NUTRITION}"))
            ids = [attrs["id"] for _, attrs in page.tags if "id" in attrs]
            self.assertEqual(len(ids), len(set(ids)), language)
            seen = 0
            for tag, link, _ in page.links:
                if link in outside:
                    # A link to a food table loads nothing from it (ADR 0005).
                    self.assertEqual(tag, "a", link)
                    continue
                target = urlsplit(urljoin(address, link))
                self.assertEqual(target.netloc, "example.test", f"{link} leaves the site")
                self.assertTrue(target.path.startswith("/recipes/"), f"{link} leaves the base path")
                rel = target.path.removeprefix("/recipes/")
                self.assertTrue((site.out / (rel + "index.html" if rel.endswith("/") or not rel else rel)).is_file(), link)
                # The build's link check reads no fragment, so a place on the page is held to an id here.
                if link.startswith("#"):
                    self.assertIn(link[1:], ids, language)
                    seen += 1
            # The link that jumps over the header, one link for each entry, and one from each entry that
            # has figures to its food table.
            self.assertEqual(seen, 1 + 4 + 2, language)
        self.assertEqual(build_site.broken_links(site.out, ADDRESS), [])

    def test_a_text_of_the_figures_page_is_escaped(self):
        site = self.site
        figured(site)
        site.replace(INGREDIENTS, 'en = "milk"', 'en = "milk <i>"')
        site.replace(INGREDIENTS, 'id = "01.001"', 'id = "01<b>&"')
        site.replace(TABLES, 'credit = "Nordic table 2026. Example Food Agency."', 'credit = "Nordic <script>alert(1)</script> & Co."')
        site.replace(TABLES, 'name = "Nordic table"', 'name = "Nordic \\"table\\""')
        site.replace(TABLES, 'edition = "2026"', 'edition = "2026 $title ${x}"')
        self.built()
        html = site.page(f"en/{NUTRITION}")
        self.assertIn("milk &lt;i&gt;", html)
        self.assertIn("01&lt;b&gt;&amp;", html)
        self.assertIn("Nordic &lt;script&gt;alert(1)&lt;/script&gt; &amp; Co.", html)
        self.assertIn("Nordic &quot;table&quot;", html)
        self.assertIn("2026 $title ${x}", html)
        self.assertNotIn("<script>alert", html)
        self.assertNotIn("<i>", html)

    def test_a_figure_is_written_as_the_language_writes_it(self):
        # Energy as a whole number. Any other figure as a whole number from 10 up, and with one decimal below 10.
        # The cases are a table of their own, as those of a quantity are, and tests/js/ holds the script's figure() to the same table.
        cases = json.loads(FIGURES.read_text(encoding="utf-8"))
        for row in cases:
            self.assertEqual(build_site.figure(row["value"], row["mark"], row.get("whole", False)), row["text"], row)
        values = [row["value"] for row in cases]
        self.assertIn(0.25, values, "the table holds an exact tie")
        self.assertIn(9.96, values, "the table holds a figure that is rounded up to 10")
        self.assertIn(12.5, values, "the table holds an exact tie from 10 up")
        self.assertTrue(any(row.get("whole") for row in cases), "the table holds an energy")
        self.assertEqual({row["mark"] for row in cases}, {",", "."})

    def test_every_figure_has_its_name_and_its_unit_among_the_site_texts(self):
        # The list of figures is the recipe format's (RF-30). A figure it gains must have its words on a page.
        for name, unit in recipe_check.FIGURES.items():
            self.assertIn(build_site.figure_text(name), build_site.TEXT_KEYS, name)
            self.assertIn(build_site.UNIT_TEXTS[unit], build_site.TEXT_KEYS, unit)
        # The figures of a food label stand first, in the format's own order.
        self.assertEqual(tuple(recipe_check.FIGURES)[:len(build_site.LABEL_FIGURES)], build_site.LABEL_FIGURES)
        self.assertLess(len(build_site.LABEL_FIGURES), len(recipe_check.FIGURES))
        for part, whole in build_site.PART_OF.items():
            self.assertLess(list(recipe_check.FIGURES).index(whole), list(recipe_check.FIGURES).index(part))
        # A weight has its words too: for each measure the format gives one, and for each place one comes from.
        for key in (*(f"nutrition_weight_{measure}" for measure in recipe_check.WEIGHTS),
                    *(f"nutrition_from_{origin}" for origin in recipe_check.WEIGHED_BY)):
            self.assertIn(key, build_site.TEXT_KEYS)
        # And the repository's own file has every one of them, in every site language: the build stops on a gap.
        texts = tomllib.loads((ROOT / TEXTS).read_text(encoding="utf-8"))
        self.assertEqual(sorted(texts), sorted(build_site.TEXT_KEYS))

    # The estimate of a recipe ---------------------------------------------------
    def test_a_recipe_page_shows_the_estimate_for_one_serving(self):
        # ADR 0023. The pancakes for four, with three eggs in them:
        #   wheat flour  2.5 dl   no figures in this catalogue          not counted
        #   milk         6 dl     6 × 103 g                             = 618 g
        #   salt         a pinch  no quantity                           not counted
        #   eggs         3 pcs    3 × 63 g, of which 88 % is eaten      = 166.32 g
        # Each figure is 6.18 × the milk's for 100 g + 1.6632 × the egg's, divided by the four servings:
        #   energy        (6.18 × 264 + 1.6632 × 620) / 4 = 2662.704 / 4 = 665.676    666 kJ
        #                 (6.18 × 63  + 1.6632 × 149) / 4 = 637.1568 / 4 = 159.2892   159 kcal
        #   fat           (6.18 × 3.5 + 1.6632 × 10.7) / 4 = 39.42624 / 4 = 9.85656   9.9 g
        #   saturated fat (6.18 × 2.3 + 1.6632 × 3) / 4 = 19.2036 / 4 = 4.8009        4.8 g
        #   carbohydrate  (6.18 × 4.5 + 1.6632 × 0.3) / 4 = 28.30896 / 4 = 7.07724    7.1 g
        #   sugars        the same                                                    7.1 g
        #   fibre         0                                                           0 g
        #   protein       (6.18 × 3.4 + 1.6632 × 13) / 4 = 42.6336 / 4 = 10.6584      11 g
        #   salt          (6.18 × 0.1 + 1.6632 × 0.4) / 4 = 1.28328 / 4 = 0.32082     0.3 g
        #   vitamin A     (6.18 × 31 + 1.6632 × 175) / 4 = 482.64 / 4 = 120.66        121 µg RAE
        #   vitamin D     (1.6632 × 2.5) / 4 = 4.158 / 4 = 1.0395                     1 µg
        #   vitamin B12   (6.18 × 0.4 + 1.6632 × 1.3) / 4 = 4.63416 / 4 = 1.15854     1.2 µg
        #   vitamin C     0                                                           0 mg
        #   folate        (6.18 × 5 + 1.6632 × 68) / 4 = 143.9976 / 4 = 35.9994       36 µg
        #   calcium       (6.18 × 115 + 1.6632 × 55) / 4 = 802.176 / 4 = 200.544      201 mg
        #   iron          (1.6632 × 2) / 4 = 3.3264 / 4 = 0.8316                      0.8 mg
        #   potassium     (6.18 × 157 + 1.6632 × 140) / 4 = 1203.108 / 4 = 300.777    301 mg
        site = self.site
        figured(site)
        site.append(RECIPE, '\n[[ingredients]]\nid = "egg"\nquantity = 3\nunit = "pcs"\n')
        self.built()
        english = site.page("en/pannkakor/index.html")
        self.assertEqual(estimated(english), {
            "Energy": "666 kJ / 159 kcal", "Fat": "9.9 g", "of which saturates": "4.8 g", "Carbohydrate": "7.1 g",
            "of which sugars": "7.1 g", "Fibre": "0 g", "Protein": "11 g", "Salt": "0.3 g",
            "Vitamin A": "121 µg RAE", "Vitamin D": "1 µg", "Vitamin B12": "1.2 µg", "Vitamin C": "0 mg", "Folate": "36 µg",
            "Calcium": "201 mg", "Iron": "0.8 mg", "Potassium": "301 mg"})
        # In the order of a food label, and with the decimal mark of the language.
        self.assertEqual(list(estimated(english))[:8], ["Energy", "Fat", "of which saturates", "Carbohydrate", "of which sugars",
                                                        "Fibre", "Protein", "Salt"])
        swedish = site.page("sv/pannkakor/index.html")
        self.assertEqual(estimated(swedish), {
            "Energi": "666 kJ / 159 kcal", "Fett": "9,9 g", "varav mättat fett": "4,8 g", "Kolhydrat": "7,1 g",
            "varav sockerarter": "7,1 g", "Fiber": "0 g", "Protein": "11 g", "Salt": "0,3 g",
            "Vitamin A": "121 µg RAE", "Vitamin D": "1 µg", "Vitamin B12": "1,2 µg", "Vitamin C": "0 mg", "Folat": "36 µg",
            "Kalcium": "201 mg", "Järn": "0,8 mg", "Kalium": "301 mg"})
        for language, heading, column, more in (("sv", "Näringsvärde", "Per portion", "Vitaminer och mineraler"),
                                                ("en", "Energy and nutrients", "Per serving", "Vitamins and minerals")):
            html = site.page(f"{language}/pannkakor/index.html")
            section = estimate(html)
            self.assertIn(f'<h2 id="estimate-heading">{heading}</h2>', section, language)
            # The figures of a food label are a table, with what each column is for.
            tables = re.findall(r"<table\b.*?</table>", section, re.S)
            self.assertEqual([len(re.findall(r"<tr\b", table)) for table in tables], [1 + 8, 1 + 8], language)
            for table in tables:
                self.assertIn(f'<td role="cell"></td><th scope="col" role="columnheader">{column}</th>', table, language)
            # The vitamins and the minerals stand under them, closed until a reader opens them.
            closed, = re.findall(r"<details\b([^>]*)>(.*?)</details>", section, re.S)
            self.assertNotIn("open", closed[0].split(), language)
            self.assertIn(f"<summary>{more}</summary>", closed[1], language)
            self.assertNotIn(tables[0], closed[1], language)
            self.assertIn(tables[1], closed[1], language)
            # A number keeps its unit beside it, and a part stands under its whole.
            self.assertIn('<td role="cell">121\u00a0µg\u00a0RAE</td>', section, language)
            self.assertEqual(len(re.findall(r'<tr class="figure-part" role="row">', section)), 2, language)
            # The energy's two numbers may part where they do not fit on a line, and the stroke stays with the first.
            self.assertIn('<td role="cell">666\u00a0kJ\u00a0/ 159\u00a0kcal</td>', section, language)
            # No amount of the recipe stands here, and a figure for one serving is nothing a script writes:
            # it is the same whatever servings a reader sets.
            self.assertEqual(Page(section).all("data-quantity"), [], language)
            for _, serving, _ in estimate_rows(html):
                self.assertNotIn("<", serving, language)
            # The estimate stands after the recipe itself, and before its source.
            self.assertLess(html.index('class="method"'), html.index('class="estimate"'), language)
            self.assertLess(html.index('class="estimate"'), html.index('class="source"'), language)
        # No amount of the recipe is shown in grams by it (ADR 0017).
        self.assertIn("eggs 3 pcs", Page(english).text)
        self.assertNotIn("618", english)
        self.assertNotIn("166", english)

    def test_a_recipe_page_shows_the_estimate_for_the_whole_recipe(self):
        # The same pancakes for four. The whole recipe holds the sum itself, before it is divided:
        #   energy        2662.704   2663 kJ        637.1568   637 kcal
        #   fat           39.42624   39 g           saturated fat  19.2036   19 g
        #   carbohydrate  28.30896   28 g           sugars         the same  28 g
        #   fibre         0          0 g            protein        42.6336   43 g
        #   salt          1.28328    1.3 g          vitamin A      482.64    483 µg RAE
        #   vitamin D     4.158      4.2 µg         vitamin B12    4.63416   4.6 µg
        #   vitamin C     0          0 mg           folate         143.9976  144 µg
        #   calcium       802.176    802 mg         iron           3.3264    3.3 mg
        #   potassium     1203.108   1203 mg
        site = self.site
        figured(site)
        site.append(RECIPE, '\n[[ingredients]]\nid = "egg"\nquantity = 3\nunit = "pcs"\n')
        self.built()
        english = site.page("en/pannkakor/index.html")
        self.assertEqual(estimated_whole(english), {
            "Energy": "2663 kJ / 637 kcal", "Fat": "39 g", "of which saturates": "19 g", "Carbohydrate": "28 g",
            "of which sugars": "28 g", "Fibre": "0 g", "Protein": "43 g", "Salt": "1.3 g",
            "Vitamin A": "483 µg RAE", "Vitamin D": "4.2 µg", "Vitamin B12": "4.6 µg", "Vitamin C": "0 mg", "Folate": "144 µg",
            "Calcium": "802 mg", "Iron": "3.3 mg", "Potassium": "1203 mg"})
        swedish = site.page("sv/pannkakor/index.html")
        self.assertEqual({name: estimated_whole(swedish)[name] for name in ("Energi", "Salt", "Vitamin D", "Vitamin B12", "Järn")},
                         {"Energi": "2663 kJ / 637 kcal", "Salt": "1,3 g", "Vitamin D": "4,2 µg", "Vitamin B12": "4,6 µg", "Järn": "3,3 mg"})
        # What the script scales from is the sum, not rounded, in the order of the rows. Only the energy's
        # two numbers are written whole whatever their size.
        sums = [2662.704, 637.1568, 39.42624, 19.2036, 28.30896, 28.30896, 0, 42.6336, 1.28328,
                482.64, 4.158, 4.63416, 0, 143.9976, 802.176, 3.3264, 1203.108]
        for language, serving, whole in (("sv", "Per portion", "Hela receptet"), ("en", "Per serving", "Whole recipe")):
            html = site.page(f"{language}/pannkakor/index.html")
            found = figures_scaled_from(html)
            self.assertEqual([value for value, _, _ in found], sums, language)
            self.assertEqual([number for _, number, _ in found], [True, True] + [False] * 15, language)
            # Each table says what its two columns are for.
            section = estimate(html)
            tables = re.findall(r"<table\b.*?</table>", section, re.S)
            self.assertEqual(len(tables), 2, language)
            for table in tables:
                self.assertIn(f'<tr role="row"><td role="cell"></td><th scope="col" role="columnheader">{serving}</th> '
                              f'<th scope="col" role="columnheader">{whole}</th></tr>', table, language)
            # The script writes the number alone: the unit and the no-break space stand beside it.
            self.assertIn('<td role="cell"><span data-figure="482.64">483</span>\u00a0µg\u00a0RAE</td>', section, language)
            self.assertIn('<td role="cell"><span data-figure="2662.704" data-whole-number>2663</span>\u00a0kJ\u00a0/ '
                          '<span data-figure="637.1568" data-whole-number>637</span>\u00a0kcal</td>', section, language)
            # On a phone the stylesheet lays a row out as a grid, so each part of both tables names its role.
            parts = Page(section)
            roles = {"table": "table", "thead": "rowgroup", "tbody": "rowgroup", "tr": "row", "td": "cell"}
            for tag, attrs in parts.tags:
                if tag in roles or tag == "th":
                    wanted = roles.get(tag) or {"col": "columnheader", "row": "rowheader"}[attrs["scope"]]
                    self.assertEqual(attrs.get("role"), wanted, f"{language}: <{tag}>")
            self.assertEqual(len([tag for tag, _ in parts.tags if tag == "tr"]), 2 * (1 + 8), language)
            # The script finds the figures from the element that has the recipe's own servings and the mark,
            # and nothing outside the estimate is a figure for it.
            page = Page(html)
            self.assertEqual(len(page.all("data-own-servings")), 1, language)
            self.assertEqual(len(page.all("data-figure")), 17, language)
            self.assertEqual(len(Page(section).all("data-figure")), 17, language)
            self.assertLess(html.index("data-own-servings"), html.index("data-figure"), language)
            self.assertLess(html.rindex("data-figure"), html.index("</article>"), language)
        # Without scripts the page keeps these: they are for the recipe's own servings, and other servings
        # of the recipe hold other figures for one serving and the same for the whole recipe.
        site.replace(RECIPE, "servings = 4", "servings = 2")
        self.built()
        html = site.page("en/pannkakor/index.html")
        self.assertEqual(estimated(html)["Energy"], "1331 kJ / 319 kcal")
        self.assertEqual(estimated_whole(html)["Energy"], "2663 kJ / 637 kcal")
        self.assertEqual([value for value, _, _ in figures_scaled_from(html)], sums)
        # No other page has a figure for the script.
        for rel in ("en/index.html", f"en/{NUTRITION}", "en/shopping-list.html"):
            self.assertEqual(Page(site.page(rel)).all("data-figure"), [], rel)

    def test_the_script_writes_for_the_recipes_own_servings_what_the_build_wrote(self):
        # The build adds up in fractions, and a script scales from a float. A sum that ends exactly on a
        # tie may have a float just under it: 1.45 is one, and is written 1.4 where the sum is 1.5.
        self.assertEqual(build_site.figure(Fraction(29, 20), "."), "1.5")
        self.assertEqual(build_site.figure(1.45, "."), "1.4")
        self.assertEqual(build_site.figure(build_site.scales_from(Fraction(29, 20), False), "."), "1.5")
        # A float that is written as the sum is stays as it is, and so does a sum that a float holds.
        for value in (Fraction("2662.704"), Fraction(1, 3), Fraction(25, 2), Fraction(0), Fraction("9.94"), Fraction("0.05")):
            for whole in (False, True):
                self.assertEqual(build_site.scales_from(value, whole), float(value), value)
        # The other way: a sum just under a tie that a float holds, which the nearest float would take up to.
        under = Fraction(25, 2) - Fraction(1, 10 ** 20)
        self.assertEqual(float(under), 12.5)
        self.assertEqual(build_site.figure(under, "."), "12")
        self.assertEqual(build_site.figure(build_site.scales_from(under, False), "."), "12")
        self.assertLess(12.5 - build_site.scales_from(under, False), 1e-14)
        # 9.95 is 10, and its float is 9.9: the float taken is 10 too.
        for value, whole in ((Fraction(29, 20), False), (under, False), (Fraction(17, 2) - Fraction(1, 10 ** 20), True),
                             (Fraction("9.95"), False), (Fraction("0.15"), False)):
            self.assertEqual(build_site.figure(build_site.scales_from(value, whole), ".", whole), build_site.figure(value, ".", whole))
        # On a page: 1450 g of milk hold 14.5 × 0.1 g of salt, which is 1.45 g, and 14.5 × 3.4 = 49.3 g of protein.
        site = self.site
        figured(site)
        site.replace(RECIPE, 'id = "milk"\nquantity = 6\nunit = "dl"', 'id = "milk"\nquantity = 1450\nunit = "g"')
        self.built()
        for language, salt in (("sv", "1,5 g"), ("en", "1.5 g")):
            html = site.page(f"{language}/pannkakor/index.html")
            self.assertEqual(estimated_whole(html)["Salt"], salt, language)
            self.assertEqual(estimated_whole(html)["Protein"], "49 g", language)
            mark = Page(html).all("data-own-servings")[0]["data-decimal-mark"]
            found = figures_scaled_from(html)
            self.assertEqual(len(found), 17, language)
            # figure() in the script writes what figure() in the build writes, case by case (tests/figures.json),
            # so this is what the script writes at the recipe's own servings.
            for value, whole, text in found:
                self.assertEqual(build_site.figure(value, mark, whole), text, f"{language}: {value}")
            # The number alone: the script writes no unit. The energy's 913.5 kcal is a tie that a float holds.
            self.assertIn((1.4500000000000002, False, salt.split()[0]), found, language)
            self.assertIn((913.5, True, "914"), found, language)

    def test_the_estimate_says_what_it_is_and_what_it_leaves_out(self):
        # ADR 0023: no figures of a recipe without the notice, which names what is not counted.
        site = self.site
        figured(site)
        site.append(RECIPE, '\n[[ingredients]]\nid = "egg"\nquantity = 3\nunit = "pcs"\n')
        self.built()
        # The flour has no figures and the salt has no quantity: each is named, in the order of the recipe.
        self.assertEqual(said_under(site.page("en/pannkakor/index.html")),
                         "An estimate, worked out from the raw ingredients. Cooking changes some of the figures. "
                         "Not counted: wheat flour, salt. This is not dietary advice. How the figures are worked out")
        texts = tomllib.loads(site.read(TEXTS))
        for language, names in (("sv", "vetemjöl, salt"), ("en", "wheat flour, salt")):
            html = site.page(f"{language}/pannkakor/index.html")
            said = said_under(html)
            for key in ("estimate_notice", "estimate_no_advice", "estimate_how"):
                self.assertIn(texts[key][language], said, f"{language}: {key}")
            self.assertIn(texts["estimate_not_counted"][language].replace("{names}", names), said, language)
            # The recipe has no optional line and no choice, so the notice has no sentence for them.
            self.assertNotIn(texts["estimate_do_without"][language], said, language)
            # The link leads to the page that says how the figures are worked out, where the food tables' credits are (ADR 0017).
            page = Page(estimate(html))
            self.assertEqual([address for _, address, _ in page.links], [f"../{NUTRITION}"], language)
            self.assertEqual(page.link(href=f"../{NUTRITION}")["class"], "estimate-how", language)
        self.assertEqual(len({texts["estimate_notice"][language] for language in LANGUAGES}), len(LANGUAGES))
        self.assertEqual(build_site.broken_links(site.out, ADDRESS), [])
        # An ingredient is named once, however many of its lines are left out.
        site.append(RECIPE, '\n[[ingredients]]\nid = "salt"\n')
        self.built()
        self.assertIn("Not counted: wheat flour, salt. This", said_under(site.page("en/pannkakor/index.html")))

    def test_a_text_of_the_estimate_is_escaped(self):
        site = self.site
        figured(site)
        site.replace(INGREDIENTS, 'name = { sv = "salt", en = "salt" }', 'name = { sv = "salt", en = "salt <b>&</b>" }')
        site.replace(TEXTS, 'en = "How the figures are worked out"', 'en = "How <i>the</i> figures \\" onclick=\\"alert(1)"')
        site.replace(TEXTS, 'en = "Not counted: {names}."', 'en = "Not <u>counted</u>: {names}."')
        self.built()
        section = estimate(site.page("en/pannkakor/index.html"))
        self.assertIn("Not &lt;u&gt;counted&lt;/u&gt;: wheat flour, salt &lt;b&gt;&amp;&lt;/b&gt;.", section)
        self.assertIn("How &lt;i&gt;the&lt;/i&gt; figures &quot; onclick=&quot;alert(1)", section)
        for markup in ("<b>", "<i>", "<u>", 'onclick="'):
            self.assertNotIn(markup, section)

    def test_a_line_that_nothing_weighs_is_left_out_of_the_estimate_and_named(self):
        # ADR 0023: a quantity that is no mass needs the ingredient's weight for its measure (ADR 0017).
        site = self.site
        figured(site)
        floured(site)
        # The flour has figures now, and no weight of a decilitre. The milk has that weight, and none of a piece.
        site.append(RECIPE, '\n[[ingredients]]\nid = "milk"\nquantity = 2\nunit = "pcs"\n')
        self.built()
        html = site.page("en/pannkakor/index.html")
        # The six decilitres of milk alone: 6 × 103 g = 618 g, so (6.18 × 264) / 4 = 407.88 kJ and (6.18 × 63) / 4 = 97.335 kcal.
        self.assertEqual(estimated(html)["Energy"], "408 kJ / 97 kcal")
        # (6.18 × 3.4) / 4 = 5.253 g of protein.
        self.assertEqual(estimated(html)["Protein"], "5.3 g")
        # The milk is named for its line by the piece, the last of the recipe, though its other line is counted.
        self.assertIn("Not counted: wheat flour, salt, milk.", said_under(html))

    def test_a_line_by_weight_and_a_staple_are_counted(self):
        # ADR 0023: a quantity that is a mass is counted as it is written, and a staple is counted as any other ingredient.
        site = self.site
        figured(site)
        floured(site)
        site.replace(RECIPE, 'id = "wheat-flour"\nquantity = 2.5\nunit = "dl"', 'id = "wheat-flour"\nquantity = 120\nunit = "g"')
        site.replace(RECIPE, 'id = "milk"\nquantity = 6\nunit = "dl"', 'id = "milk"\nquantity = 50\nunit = "ml"')
        site.replace(INGREDIENTS, '[milk]\nsection = "dairy"\n', '[milk]\nsection = "dairy"\nstaple = true\n')
        self.built()
        html = site.page("en/pannkakor/index.html")
        # The flour is 120 g, with no weight of a measure. The milk is 50 ml: half a decilitre of 103 g is 51.5 g,
        # by the unit's factor.
        #   energy        (1.2 × 1523 + 0.515 × 264) / 4 = 1963.56 / 4 = 490.89     491 kJ
        #                 (1.2 × 364 + 0.515 × 63) / 4 = 469.245 / 4 = 117.31125    117 kcal
        #   fat           (1.2 × 1 + 0.515 × 3.5) / 4 = 3.0025 / 4 = 0.750625       0.8 g
        #   carbohydrate  (1.2 × 76.3 + 0.515 × 4.5) / 4 = 93.8775 / 4 = 23.469375  23 g
        #   protein       (1.2 × 10.3 + 0.515 × 3.4) / 4 = 14.111 / 4 = 3.52775     3.5 g
        #   iron          (1.2 × 1.17 + 0) / 4 = 1.404 / 4 = 0.351                  0.4 mg
        found = estimated(html)
        self.assertEqual({name: found[name] for name in ("Energy", "Fat", "Carbohydrate", "Protein", "Iron")},
                         {"Energy": "491 kJ / 117 kcal", "Fat": "0.8 g", "Carbohydrate": "23 g", "Protein": "3.5 g", "Iron": "0.4 mg"})
        self.assertIn("Not counted: salt.", said_under(html))
        # The figures are for the recipe's own servings: half as many servings hold twice as much each.
        site.replace(RECIPE, "servings = 4", "servings = 2")
        self.built()
        # 1963.56 / 2 = 981.78 kJ, and 469.245 / 2 = 234.6225 kcal.
        self.assertEqual(estimated(site.page("en/pannkakor/index.html"))["Energy"], "982 kJ / 235 kcal")

    def test_what_a_cook_may_do_without_is_left_out_of_the_estimate(self):
        # ADR 0023: an optional line and the alternatives of a choice are not counted, as the shopping list
        # leaves them off (ADR 0016). The notice says so in one sentence, and names none of them.
        site = self.site
        figured(site)
        floured(site)
        chosen(site)
        site.replace(RECIPE, 'quantity = 2.5\nunit = "dl"', 'quantity = 120\nunit = "g"')
        self.built()
        texts = tomllib.loads(site.read(TEXTS))
        self.assertNotEqual(texts["estimate_do_without"]["sv"], texts["estimate_do_without"]["en"])
        for language in LANGUAGES:
            html = site.page(f"{language}/pannkakor/index.html")
            # The flour alone, in the group every cook needs: (1.2 × 1523) / 4 = 456.9 kJ and (1.2 × 364) / 4 = 109.2 kcal.
            # The milk is one alternative of the choice, and has figures and a weight: it is not counted.
            self.assertEqual(list(estimated(html).values())[0], "457 kJ / 109 kcal", language)
            said = said_under(html)
            self.assertIn(texts["estimate_do_without"][language], said, language)
            # The salt is optional and in the other alternative. Nothing is named, so the notice has no list.
            self.assertNotIn(texts["estimate_not_counted"][language].split("{names}")[0].strip(), said, language)
            self.assertEqual(said, " ".join(texts[key][language] for key in
                                            ("estimate_notice", "estimate_do_without", "estimate_no_advice", "estimate_how")), language)
        # An optional line outside any choice is left out too.
        other = Site()
        self.addCleanup(other.close)
        figured(other)
        other.replace(RECIPE, 'id = "milk"', 'id = "milk"\noptional = true')
        other.append(RECIPE, '\n[[ingredients]]\nid = "egg"\nquantity = 3\nunit = "pcs"\n')
        code, output = other.build()
        self.assertEqual(code, 0, output)
        html = other.page("en/pannkakor/index.html")
        # The three eggs alone: (1.6632 × 620) / 4 = 257.796 kJ and (1.6632 × 149) / 4 = 61.9542 kcal.
        self.assertEqual(estimated(html)["Energy"], "258 kJ / 62 kcal")
        self.assertEqual(said_under(html), "An estimate, worked out from the raw ingredients. Cooking changes some of the "
                                       "figures. Not counted: wheat flour, salt. " + texts["estimate_do_without"]["en"]
                                       + " This is not dietary advice. How the figures are worked out")

    def test_a_recipe_with_no_counted_line_shows_no_figures(self):
        # ADR 0023. A catalogue with no figures, and one whose only figures are of a line a cook may do without.
        plain = self.built()
        choice = Site()
        self.addCleanup(choice.close)
        figured(choice)
        chosen(choice)
        code, output = choice.build()
        self.assertEqual(code, 0, output)
        texts = tomllib.loads(plain.read(TEXTS))
        for site in (plain, choice):
            for language in LANGUAGES:
                html = site.page(f"{language}/pannkakor/index.html")
                self.assertIsNone(estimate(html), language)
                # No heading, no notice and no link without the figures.
                for key in ("estimate_title", "estimate_notice", "estimate_no_advice", "estimate_how"):
                    self.assertNotIn(texts[key][language], Page(html).text, f"{language}: {key}")
                self.assertNotIn(NUTRITION, [address.rsplit("/", 1)[-1] for _, address, _ in Page(html).links], language)

    def test_only_a_recipe_page_shows_an_estimate(self):
        # ADR 0023: no figures of a recipe without the notice, and none in what a program reads.
        site = self.site
        figured(site)
        site.append(RECIPE, '\n[[ingredients]]\nid = "egg"\nquantity = 3\nunit = "pcs"\n')
        self.built()
        self.assertIsNotNone(estimate(site.page("en/pannkakor/index.html")))
        for rel in ("index.html", "en/index.html", "en/shopping-list.html", f"en/{NUTRITION}", NOT_FOUND, NOT_KEPT):
            self.assertIsNone(estimate(site.page(rel)), rel)
            self.assertNotIn("666", site.page(rel), rel)
        self.assertNotIn("666", site.page("en/shopping-list.json"))
        # The recipe data that a search engine reads holds no figure: the notice could not travel with it.
        data = Page(site.page("en/pannkakor/index.html")).recipe_data()
        self.assertNotIn("nutrition", data)
        self.assertNotIn("666", json.dumps(data))

    def test_the_figures_change_nothing_but_the_estimate(self):
        # ADR 0017: a weight converts no amount. ADR 0023: the recipe data, the search and the shopping list use no figure.
        site = self.built()
        rels = [path.relative_to(site.out).as_posix() for path in site.out.rglob("*")
                if path.is_file() and path.name not in (NUTRITION, WORKER)]
        plain = {rel: (site.out / rel).read_bytes() for rel in rels}
        self.assertIn("en/shopping-list.json", plain)
        # The same ingredients, two of them with figures and one of those with a weight. A new ingredient
        # would be a new entry of the data file.
        name = 'name = { sv = "mjölk", en = "milk" }\n'
        site.replace(INGREDIENTS, name, name + MILK)
        floured(site)
        self.built()
        for rel in rels:
            found = (site.out / rel).read_bytes()
            if rel.endswith("/pannkakor/index.html"):
                # The recipe page is as it was, but for the estimate.
                section = estimate(found.decode("utf-8"))
                self.assertIsNotNone(section, rel)
                found = found.decode("utf-8").replace(section + "\n", "").encode("utf-8")
            self.assertEqual(found, plain[rel], rel)

    def test_a_measure_is_as_large_as_the_unit_of_its_name(self):
        # A weight is of one decilitre or of one piece (RF-32), and a line's weight follows by its unit's factor.
        units = tomllib.loads((ROOT / "catalogue/units.toml").read_text(encoding="utf-8"))
        self.assertEqual(sorted(measure for measure, _ in build_site.MEASURES.values()), sorted(recipe_check.WEIGHTS))
        for dimension, (measure, size) in build_site.MEASURES.items():
            self.assertEqual((units[measure]["dimension"], units[measure]["factor"]), (dimension, size), measure)
        # Every dimension but mass needs one: a mass is counted as it is written.
        self.assertEqual(sorted([*build_site.MEASURES, "mass"]), sorted(recipe_check.DIMENSIONS))

    # The data file ----------------------------------------------------------
    def test_the_data_file_holds_what_the_shopping_list_adds_up(self):
        site = self.built()
        data = json.loads(site.page("en/shopping-list.json"))
        self.assertEqual(data["language"], "en")
        self.assertEqual(data["decimal_mark"], ".")
        # The store sections come in the order of the shop (RF-4).
        self.assertEqual(data["sections"], [{"id": "dairy", "name": "Dairy"}, {"id": "pantry", "name": "Pantry"}])
        self.assertEqual(data["units"]["dl"], {"dimension": "volume", "factor": 100, "label": "dl", "show_as": "ml"})
        self.assertEqual(data["units"]["g"], {"dimension": "mass", "factor": 1, "label": "g"})
        self.assertEqual(data["ingredients"]["salt"], {"name": "salt", "section": "pantry", "staple": True})
        self.assertEqual(data["ingredients"]["milk"], {"name": "milk", "section": "dairy", "staple": False})
        self.assertEqual(data["recipes"], {"pannkakor": {"title": "Pancakes", "servings": 4, "ingredients": [
            {"id": "wheat-flour", "quantity": 2.5, "unit": "dl"}, {"id": "milk", "quantity": 6, "unit": "dl"}, {"id": "salt"}]}})
        swedish = json.loads(site.page("sv/shopping-list.json"))
        self.assertEqual(swedish["decimal_mark"], ",")
        self.assertNotIn("show_as", swedish["units"]["dl"])
        self.assertEqual(swedish["ingredients"]["milk"]["name"], "mjölk")

    def test_the_data_file_marks_the_lines_the_shopping_list_leaves_off(self):
        # ADR 0016: an optional ingredient's line, and a line in a group that is one of several.
        site = self.site
        chosen(site)
        self.built()
        for language in LANGUAGES:
            data = json.loads(site.page(f"{language}/shopping-list.json"))
            self.assertEqual(data["recipes"]["pannkakor"]["ingredients"], [
                {"id": "wheat-flour", "quantity": 2.5, "unit": "dl"}, {"id": "milk", "quantity": 6, "unit": "dl", "off": True},
                {"id": "salt", "off": True}], language)
        # An optional ingredient outside any group is marked, and one that says it is needed is not.
        other = Site()
        self.addCleanup(other.close)
        other.replace(RECIPE, 'id = "milk"', 'id = "milk"\noptional = true')
        other.replace(RECIPE, 'id = "salt"', 'id = "salt"\noptional = false')
        code, output = other.build()
        self.assertEqual(code, 0, output)
        self.assertEqual(json.loads(other.page("en/shopping-list.json"))["recipes"]["pannkakor"]["ingredients"], [
            {"id": "wheat-flour", "quantity": 2.5, "unit": "dl"}, {"id": "milk", "quantity": 6, "unit": "dl", "off": True}, {"id": "salt"}])

    def test_the_shopping_list_script_leaves_off_what_the_data_file_marks(self):
        # The data file's mark and the script change together (ADR 0008, ADR 0016).
        if not NODE:
            self.skipTest("node is not installed")
        site = self.site
        chosen(site)
        self.built()
        before = add_up(site.out, "en", "#list=3&r=pannkakor.4")
        self.assertEqual(amounts(before), {"wheat-flour": "250 ml"})
        self.assertEqual(before["off"], [{"id": "milk", "name": "milk", "amount": "600 ml", "staple": False},
                                         {"id": "salt", "name": "salt", "amount": "", "staple": True}])
        after = add_up(site.out, "en", "#list=3&r=pannkakor.4&a=milk")
        self.assertEqual(amounts(after), {"wheat-flour": "250 ml", "milk": "600 ml"})
        self.assertEqual([item["id"] for item in after["off"]], ["salt"])

    def test_the_data_file_is_what_the_shopping_list_script_reads(self):
        # ADR 0008: the data file's shape, the build script and the script change together.
        if not NODE:
            self.skipTest("node is not installed")
        site = self.built()
        english = add_up(site.out, "en", "#list=3&r=pannkakor.8")
        self.assertEqual(english["recipes"], [{"slug": "pannkakor", "title": "Pancakes", "servings": 8}])
        # Twice the recipe's four servings, and dl shown as ml in English here (RF-20).
        self.assertEqual(amounts(english), {"milk": "1200 ml", "wheat-flour": "500 ml"})
        self.assertEqual([section["name"] for section in english["sections"]], ["Dairy", "Pantry"])
        self.assertEqual(english["off"], [{"id": "salt", "name": "salt", "amount": "", "staple": True}])
        swedish = add_up(site.out, "sv", "#list=3&r=pannkakor.4&a=salt")
        # A link of each earlier version opens the same list (shopping-list.js reads all three).
        self.assertEqual(add_up(site.out, "sv", "#list=1&r=pannkakor.4&s=salt"), swedish)
        self.assertEqual(add_up(site.out, "sv", "#list=2&r=pannkakor.4&a=salt"), swedish)
        self.assertEqual(amounts(swedish), {"milk": "6 dl", "wheat-flour": "2,5 dl", "salt": ""})
        # With no store chosen the list names none, and has no walk (ADR 0020).
        self.assertEqual((swedish["store"], swedish["walk"]), (None, []))

    def test_the_data_file_holds_the_stores_as_the_catalogue_has_them(self):
        # ADR 0020: the shelves reach the list in the data file, and the list asks no other host for one.
        site = self.built()
        corner = {"id": "corner-shop", "name": "Corner Shop", "checked": "2026-12-20", "from": "walk",
                  "walk": ["B4", "12", "3"], "shelves": {"wheat-flour": "B4", "milk": "3"}}
        # A store whose shelves are from its own site has the site's address, and the words its terms ask for.
        market = {"id": "big-market", "name": "Big Market", "checked": "2026-11-02", "from": "site",
                  "address": "https://example.test/big-market/", "credit": "Shelves: Big Market.",
                  "walk": ["1", "2"], "shelves": {"milk": "1", "salt": "2"}}
        for language in LANGUAGES:
            # A list in the order of the catalogue, which is the order the stores are offered in. A store's
            # name and its shelves are not translated (RF-34), so every language has the same.
            self.assertEqual(json.loads(site.page(f"{language}/shopping-list.json"))["stores"], [corner, market], language)
        # The walk keeps the order of the file: it is never sorted by its labels (RF-37).
        self.assertNotEqual(corner["walk"], sorted(corner["walk"]))
        # The day the terms were read is the pull request's and the catalogue's to hold. No page shows it.
        self.assertNotIn("terms_read", site.page("en/shopping-list.json"))
        self.assertNotIn("2026-11-01", site.page("en/shopping-list.json"))
        # Terms that ask for no words leave none.
        site.replace(STORES, 'credit = "Shelves: Big Market."\n', "")
        self.built()
        self.assertEqual(json.loads(site.page("en/shopping-list.json"))["stores"][1],
                         {key: value for key, value in market.items() if key != "credit"})

    def test_the_data_file_of_a_site_with_no_store_holds_an_empty_list_of_them(self):
        # The file must exist, and may hold no store (RF-17): the site then offers none.
        site = self.site
        site.write(STORES, "# No store yet.\n")
        self.built()
        for language in LANGUAGES:
            self.assertEqual(json.loads(site.page(f"{language}/shopping-list.json"))["stores"], [], language)
        if NODE:
            # A link that names a store opens with none chosen, and the list is the one with no store.
            self.assertEqual(add_up(site.out, "en", "#list=3&r=pannkakor.4&w=corner-shop"), add_up(site.out, "en", "#list=3&r=pannkakor.4"))

    def test_a_store_s_texts_reach_the_data_file_as_they_are(self):
        # A shelf, a name and the words of a store's terms are text (RF-34, RF-37): JSON holds them as they
        # stand, and the script writes them into the page as text.
        site = self.site
        site.replace(STORES, 'name = "Corner Shop"', 'name = "Corner & <Shop>"')
        site.replace(STORES, '"B4"', '"<B&4>"')
        site.replace(STORES, 'wheat-flour = "B4"', 'wheat-flour = "<B&4>"')
        self.built()
        store = json.loads(site.page("sv/shopping-list.json"))["stores"][0]
        self.assertEqual((store["name"], store["walk"][0], store["shelves"]["wheat-flour"]), ("Corner & <Shop>", "<B&4>", "<B&4>"))

    def test_the_shopping_list_script_follows_the_walk_of_a_built_store(self):
        # ADR 0020: the stores in the data file and the script change together, as the rest of it does (ADR 0008).
        if not NODE:
            self.skipTest("node is not installed")
        site = self.built()
        corner = add_up(site.out, "en", "#list=3&r=pannkakor.4&w=corner-shop&a=salt")
        self.assertEqual(corner["store"], {"id": "corner-shop", "name": "Corner Shop", "checked": "2026-12-20", "from": "walk"})
        # The walk passes the flour before the milk, which the store sections have the other way round.
        self.assertEqual(walk(corner), [("B4", "wheat-flour", "250 ml"), ("3", "milk", "600 ml")])
        # The salt has no shelf there: it comes after the walk, under its store section.
        self.assertEqual([(section["name"], [item["id"] for item in section["items"]]) for section in corner["sections"]], [("Pantry", ["salt"])])
        market = add_up(site.out, "sv", "#list=3&r=pannkakor.4&w=big-market&a=salt")
        self.assertEqual(market["store"], {"id": "big-market", "name": "Big Market", "checked": "2026-11-02", "from": "site",
                                           "address": "https://example.test/big-market/", "credit": "Shelves: Big Market."})
        self.assertEqual(walk(market), [("1", "milk", "6 dl"), ("2", "salt", "")])
        self.assertEqual(amounts(market), {"wheat-flour": "2,5 dl"})
        # The same items with no store chosen, each under its store section.
        none = add_up(site.out, "sv", "#list=3&r=pannkakor.4&a=salt")
        self.assertEqual(amounts(none), {"milk": "6 dl", "wheat-flour": "2,5 dl", "salt": ""})
        self.assertEqual({item["id"]: item["amount"] for item in market["walk"]} | amounts(market), amounts(none))
        # A store the site does not have is no store.
        self.assertEqual(add_up(site.out, "sv", "#list=3&r=pannkakor.4&w=old-shop&a=salt"), none)

    # The shopping list -------------------------------------------------------
    def test_every_page_of_a_language_leads_to_the_shopping_list(self):
        site = self.built()
        for rel, href in (("en/index.html", "shopping-list.html"), ("en/pannkakor/index.html", "../shopping-list.html"),
                          ("en/shopping-list.html", "shopping-list.html"), (f"en/{NUTRITION}", "shopping-list.html")):
            page = Page(site.page(rel))
            self.assertEqual(page.link(**{"class": "list-link"})["href"], href, rel)
            # The script that adds up comes before the one that uses it, and so does the one that searches.
            scripts = [address.rsplit("/", 1)[-1] for tag, address, _ in page.links if tag == "script"]
            search = ["search.js", "search-page.js"] if rel == "en/index.html" else []
            self.assertEqual(scripts, ["language.js", "shopping-list.js", "shopping-list-page.js", *search, "offline.js"], rel)
        self.assertIn("Shopping list", Page(site.page("en/index.html")).text)
        self.assertIn("Inköpslista", Page(site.page("sv/pannkakor/index.html")).text)
        # The start page belongs to no language, and has no list.
        self.assertNotIn("shopping-list", site.page("index.html"))

    def test_a_recipe_can_be_picked_on_the_index_and_on_its_page(self):
        site = self.built()
        for rel in ("en/index.html", "en/pannkakor/index.html"):
            page = Page(site.page(rel))
            picks = [attrs for tag, attrs in page.tags if tag == "button" and "data-pick" in attrs]
            self.assertEqual([(attrs["data-pick"], attrs["data-servings"]) for attrs in picks], [("pannkakor", "4")], rel)
            # Without scripts there is no list, so the script is what shows the control.
            boxes = [attrs for _, attrs in page.tags if "data-pick-box" in attrs]
            self.assertEqual(["hidden" in attrs for attrs in boxes], [True], rel)
            self.assertIn("Add to shopping list", page.text)
            self.assertIn("Remove from shopping list", page.text)
        # On its own page a recipe has a control for the servings too.
        recipe = Page(site.page("en/pannkakor/index.html"))
        steps = [attrs["data-step"] for tag, attrs in recipe.tags if tag == "button" and "data-step" in attrs]
        self.assertEqual(steps, ["-1", "1"])
        self.assertEqual([tag for tag, attrs in recipe.tags if "data-servings-shown" in attrs], ["output"])
        self.assertEqual([tag for tag, attrs in Page(site.page("en/index.html")).tags if "data-step" in attrs], [])

    def test_the_shopping_list_page_is_in_its_language(self):
        site = self.built()
        for language, title, words in (("sv", "Inköpslista · Recept", ("Att köpa", "Kopiera länken", "Töm listan")),
                                       ("en", "Shopping list · Recipes", ("To buy", "Copy link", "Clear the list"))):
            html = site.page(f"{language}/shopping-list.html")
            page = Page(html)
            self.assertIn(("html", {"lang": language}), page.tags)
            self.assertIn(f"<title>{title}</title>", html)
            for word in words:
                self.assertIn(word, page.text)
            # The page names its data file, which the build wrote beside it.
            source = [attrs["data-list"] for _, attrs in page.tags if "data-list" in attrs]
            self.assertEqual(source, ["shopping-list.json"])
            self.assertTrue((site.out / language / source[0]).is_file())
            # The link back to the recipes, for a list with nothing on it.
            self.assertEqual(page.link(**{"class": "list-browse"})["href"], "./")

    def test_a_text_of_the_shopping_list_is_escaped(self):
        site = self.site
        site.replace(TEXTS, 'en = "Copy link"', 'en = "Copy <b>link</b> & \\"more\\""')
        site.replace(TEXTS, 'en = "Remove"', 'en = "Remove\\" onclick=\\"alert(1)"')
        self.built()
        html = site.page("en/shopping-list.html")
        self.assertIn("Copy &lt;b&gt;link&lt;/b&gt; &amp; &quot;more&quot;", html)
        self.assertNotIn('onclick="alert', html)
        # The sentence with the day a store was checked has the build's own <time>, and no markup of the text's.
        site.write(TEXTS, re.sub(r"(\[list_store_checked\]\n(?:\w+ = .*\n)*?en = ).*", r'\g<1>"<i>Checked</i> {date} & so on"', site.read(TEXTS)))
        self.built()
        html = site.page("en/shopping-list.html")
        self.assertIn('&lt;i&gt;Checked&lt;/i&gt; <time data-store-checked></time> &amp; so on', html)

    # The store on the list's page (ADR 0020) ----------------------------------
    def test_the_shopping_list_page_has_the_choice_of_a_store(self):
        site = self.built()
        for language, label, none in (("sv", "Butik", "Ingen butik"), ("en", "Store", "No store")):
            html = site.page(f"{language}/shopping-list.html")
            page = Page(html)
            # One <select>, which its label names, with "no store" first. The script adds the stores.
            choices = [(tag, attrs) for tag, attrs in page.tags if "data-store-choice" in attrs]
            self.assertEqual([tag for tag, _ in choices], ["select"], language)
            self.assertEqual([found for found in page.labels if found[0]], [(choices[0][1]["id"], label)], language)
            options = re.findall(r"<option([^>]*)>([^<]*)</option>", html)
            self.assertEqual(options, [(' value=""', none)], language)
            # The script shows the choice once the data file has a store. Until then, and without one, it is hidden.
            box = [attrs for _, attrs in page.tags if "data-list-store" in attrs]
            self.assertEqual(["hidden" in attrs for attrs in box], [True], language)
            # The page holds no store: the data file does, so one walk serves every language.
            self.assertNotIn("Corner Shop", html, language)
            self.assertNotIn("B4", html, language)

    def test_the_shopping_list_page_has_each_part_the_script_fills_for_a_store(self):
        site = self.built()
        page = Page(site.page("en/shopping-list.html"))

        def parts(attribute: str) -> list[tuple[str, dict]]:
            return [(tag, attrs) for tag, attrs in page.tags if attribute in attrs]

        # What the page says of the chosen store: the day its shelves were checked, where they come from,
        # a link to the store's own site and the words its terms ask for (RF-35, RF-36). All hidden as built.
        self.assertEqual([(tag, "hidden" in attrs) for tag, attrs in parts("data-store-about")], [("p", True)])
        self.assertEqual([tag for tag, _ in parts("data-store-checked")], ["time"])
        self.assertEqual([(attrs["data-store-from"], "hidden" in attrs) for _, attrs in parts("data-store-from")],
                         [("walk", True), ("site", True)])
        self.assertEqual(sorted(a["data-store-from"] for _, a in parts("data-store-from")), sorted(recipe_check.SHELVES_FROM))
        # The link names no address until the script gives it the store's, and tells the store's site nothing of the reader.
        self.assertEqual(parts("data-store-address"), [("a", {"data-store-address": None, "rel": "noopener noreferrer"})])
        self.assertEqual([(tag, "hidden" in attrs) for tag, attrs in parts("data-store-credit")], [("span", True)])
        # The walk, and the heading of the items that have no shelf in the store.
        self.assertEqual([(tag, "hidden" in attrs) for tag, attrs in parts("data-list-walk")], [("ul", True)])
        self.assertEqual([(tag, "hidden" in attrs) for tag, attrs in parts("data-list-rest")], [("h3", True)])
        # A line of the walk is a line of the list with its shelf in front of the name.
        templates = dict(re.findall(r'<template data-list-template="([a-z]+)">(.*?)</template>', site.page("en/shopping-list.html"), re.S))
        marks = [name for name in re.findall(r"data-(tick|shelf|name|amount|action)", templates["walk"])]
        self.assertEqual(marks, ["tick", "shelf", "name", "amount", "action"])
        self.assertEqual(re.sub(r'<span class="shelf">.*?</span></span> ', "", templates["walk"]), templates["item"])

    def test_every_site_text_of_a_store_is_on_the_shopping_list_page(self):
        site = self.built()
        texts = tomllib.loads(site.read(TEXTS))
        keys = [key for key in texts if key.startswith(("list_store", "list_shelf"))]
        self.assertEqual(sorted(keys), ["list_shelf", "list_store", "list_store_checked", "list_store_from_site",
                                        "list_store_from_walk", "list_store_none", "list_store_rest"])
        for language in LANGUAGES:
            text = Page(site.page(f"{language}/shopping-list.html")).text
            for key in keys:
                # The sentence with the date is written around the place of the date.
                for piece in texts[key][language].split("{date}"):
                    self.assertIn(" ".join(piece.split()), text, (language, key))

    def test_the_shopping_list_page_of_a_site_with_no_store_is_built_the_same(self):
        # The page holds the parts and no store, so a site with none has the same page. Its script hides the choice.
        site = self.built()
        with_stores = {language: site.page(f"{language}/shopping-list.html") for language in LANGUAGES}
        site.write(STORES, "# No store yet.\n")
        self.built()
        for language in LANGUAGES:
            self.assertEqual(site.page(f"{language}/shopping-list.html"), with_stores[language], language)
            self.assertEqual(json.loads(site.page(f"{language}/shopping-list.json"))["stores"], [], language)

    def test_the_shopping_list_s_script_finds_its_parts_on_the_pages(self):
        # No test runs shopping-list-page.js. It finds each part by a data- attribute and each repeated part
        # by its <template>, and a part it can't find stops it. So every name it asks for must be on a page:
        # on a built one, or in the template of a part that the small collection's recipe lacks.
        figured(self.site)  # With figures, the recipe page has an estimate, which the script scales.
        site = self.built()
        script = (ROOT / "site/static/shopping-list-page.js").read_text(encoding="utf-8")
        pages = "".join(site.page(f"en/{rel}") for rel in ("shopping-list.html", "pannkakor/index.html", "index.html"))
        pages += "".join(path.read_text(encoding="utf-8") for path in sorted((ROOT / "site/templates").glob("*.html")))

        def missing(names: set[str]) -> list[str]:
            return sorted(name for name in names if not re.search(rf"\bdata-{name}\b", pages))

        asked = set(re.findall(r"""\bpart\(\w+, ["']([a-z-]+)""", script))
        self.assertLessEqual({"list-store", "store-choice", "store-about", "store-checked", "store-address", "store-credit",
                              "list-walk", "list-rest", "shelf"}, asked)
        self.assertEqual(missing(asked), [])
        # The attributes it finds with a selector of its own.
        selected = set(re.findall(r'each\("\[data-([a-z-]+)', script))
        self.assertIn("store-from", selected)
        self.assertEqual(missing(selected), [])
        # itemRow() stamps the template it is given the name of: a line of the list, or one of the walk.
        stamped = set(re.findall(r'\b(?:stamp|itemRow)\("([a-z]+)"', script))
        self.assertLessEqual({"recipe", "section", "item", "walk", "off"}, stamped)
        self.assertEqual(sorted(name for name in stamped if f'<template data-list-template="{name}">' not in pages), [])

    # Finding a recipe ---------------------------------------------------------
    def test_the_search_data_holds_every_title_and_ingredient_name(self):
        site = self.site
        other = FILES[RECIPE].replace('sv = "Pannkakor"\nen = "Pancakes"', 'sv = "Äggröra"\nen = "Buttered eggs"')
        other = other.replace('tags = ["dessert"]\n', "").replace('id = "wheat-flour"\nquantity = 2.5\nunit = "dl"', 'id = "milk"')
        site.write("recipes/eggs/recipe.toml", other.replace('photos = ["pannkakor.jpg"]\n', ""))
        self.built()
        for language, cards in (("sv", {"pannkakor/": ("Pannkakor", "vetemjöl", "mjölk", "salt"), "eggs/": ("Äggröra", "mjölk", "salt")}),
                                ("en", {"pannkakor/": ("Pancakes", "wheat flour", "milk", "salt"), "eggs/": ("Buttered eggs", "milk", "salt")})):
            page = Page(site.page(f"{language}/index.html"))
            found = {attrs["data-card"] + "/": attrs for attrs in page.all("data-card")}
            # One line for the title and one for each ingredient, named once however often the recipe lists it.
            self.assertEqual({href: tuple(attrs["data-search"].split("\n")) for href, attrs in found.items()}, cards, language)
            # The tags by id, so that one filter finds the same recipes in every language.
            self.assertEqual({href: attrs["data-tags"] for href, attrs in found.items()}, {"pannkakor/": "dessert", "eggs/": ""})

    def test_an_index_has_the_search_and_a_button_for_each_tag_in_use(self):
        site = self.site
        site.append("catalogue/tags.toml", '\n[soup]\nname = { sv = "Soppa", en = "Soup" }\n')
        self.built()
        for language, tag, words in (("sv", "Efterrätt", ("Sök på titel eller ingrediens", "Visade recept:", "Visa alla", "Inget recept")),
                                     ("en", "Dessert", ("Search by title or ingredient", "Recipes shown:", "Show all", "No recipe"))):
            html = site.page(f"{language}/index.html")
            page = Page(html)
            # Without scripts nothing can filter, so the script is what shows the search.
            self.assertEqual([("hidden" in attrs, attrs.get("role")) for attrs in page.all("data-search-form")], [(True, "search")], language)
            self.assertEqual([attrs["type"] for attrs in page.all("data-search-input")], ["search"])
            # A tag no recipe carries would filter everything away, so it gets no button.
            self.assertEqual([(attrs["data-tag"], attrs["aria-pressed"]) for attrs in page.all("data-tag")], [("dessert", "false")])
            self.assertIn(tag, page.text)
            for word in words:
                self.assertIn(word, html, language)
            self.assertEqual(["hidden" in attrs for attrs in page.all("data-search-none")], [True])
        # No other page has the search.
        self.assertEqual(Page(site.page("en/pannkakor/index.html")).all("data-search-form"), [])

    def test_the_search_box_has_a_label_a_reader_sees_whole(self):
        site = self.built()
        for language, text in (("sv", "Sök på titel eller ingrediens"), ("en", "Search by title or ingredient")):
            page = Page(site.page(f"{language}/index.html"))
            box, = page.all("data-search-input")
            # A label of its own may wrap on a narrow screen. A text inside the box is cut short there.
            self.assertEqual(page.labels, [(box.get("id"), text)], language)
            self.assertTrue(box.get("id"), language)
            self.assertNotIn("placeholder", box, language)
            # The label is the one name of the box, for a screen reader too.
            self.assertNotIn("aria-label", box, language)

    def test_an_index_without_recipes_has_no_search(self):
        shutil.rmtree(self.site.path("recipes"))
        site = self.built()
        self.assertEqual(Page(site.page("en/index.html")).all("data-search-form"), [])

    def test_a_tag_on_a_recipe_page_leads_to_the_index_filtered_by_it(self):
        site = self.built()
        page = Page(site.page("en/pannkakor/index.html"))
        self.assertEqual([a for _, a, attrs in page.links if attrs.get("class") == "tag"], ["../#tags=dessert"])

    # What a search engine reads ---------------------------------------------------
    def test_each_page_links_its_other_languages(self):
        site = self.built()
        for rel, here, default in (("sv/pannkakor/index.html", "pannkakor/", "sv/pannkakor/"), ("en/pannkakor/index.html", "pannkakor/", "sv/pannkakor/"),
                                   ("sv/index.html", "", ""), ("en/index.html", "", ""),
                                   (f"sv/{NUTRITION}", NUTRITION, f"sv/{NUTRITION}"), (f"en/{NUTRITION}", NUTRITION, f"sv/{NUTRITION}")):
            page = Page(site.page(rel))
            language = rel.split("/")[0]
            self.assertEqual(page.head("canonical"), {None: f"{ADDRESS}{language}/{here}"}, rel)
            # A recipe has no page outside the languages, so the first site language stands for it.
            # The same holds for the page of the ingredients' figures.
            self.assertEqual(page.head("alternate"), {"sv": f"{ADDRESS}sv/{here}", "en": f"{ADDRESS}en/{here}", "x-default": ADDRESS + default}, rel)
        start = Page(site.page("index.html"))
        self.assertEqual(start.head("canonical"), {None: ADDRESS})
        self.assertEqual(start.head("alternate"), {"sv": f"{ADDRESS}sv/", "en": f"{ADDRESS}en/", "x-default": ADDRESS})
        # A reader's list is in their browser, so the list's page has nothing to find.
        shopping = Page(site.page("en/shopping-list.html"))
        self.assertEqual((shopping.head("canonical"), shopping.head("alternate")), ({}, {}))
        self.assertEqual(shopping.meta().get("robots"), "noindex")
        self.assertNotIn("robots", Page(site.page("en/index.html")).meta())

    def test_a_recipe_page_describes_the_recipe_to_a_search_engine(self):
        site = self.site
        site.replace(RECIPE, 'id = "milk"\nquantity = 6\nunit = "dl"\n',
                     'id = "milk"\nquantity = 6\nunit = "dl"\n\n[ingredients.note]\nsv = "kall"\nen = "cold"\n')
        self.built()
        page = Page(site.page("en/pannkakor/index.html"))
        data = page.recipe_data()
        self.assertEqual(data, {
            "@context": "https://schema.org", "@type": "Recipe", "name": "Pancakes", "inLanguage": "en",
            "description": "Thin pancakes.", "recipeYield": "4", "totalTime": "PT45M", "recipeCategory": ["Dessert"],
            # As the page shows them: the name first (RF-18), in the unit of the language (RF-20).
            "recipeIngredient": ["wheat flour 250 ml", "milk 600 ml, cold", "salt, a pinch"],
            "recipeInstructions": [{"@type": "HowToStep", "text": "Whisk together."}, {"@type": "HowToStep", "text": "Fry."}],
            "url": f"{ADDRESS}en/pannkakor/", "image": [f"{ADDRESS}photos/pannkakor/pannkakor.jpg"],
        })
        self.assertEqual(Page(site.page("sv/pannkakor/index.html")).recipe_data()["recipeIngredient"][0], "vetemjöl 2,5 dl")
        # What a link to the recipe shows when it is sent in a message.
        meta = page.meta()
        self.assertEqual({key: meta[key] for key in meta if key.startswith("og:")}, {
            "og:type": "article", "og:title": "Pancakes", "og:description": "Thin pancakes.", "og:site_name": "Recipes",
            "og:url": f"{ADDRESS}en/pannkakor/", "og:image": f"{ADDRESS}photos/pannkakor/pannkakor.jpg"})
        self.assertEqual(Page(site.page("en/index.html")).meta()["og:type"], "website")
        # Only a recipe page describes a recipe.
        self.assertEqual([attrs for attrs, _ in Page(site.page("en/index.html")).scripts], [])

    def test_the_recipe_data_names_where_the_recipe_came_from(self):
        book = {"@type": "Book", "name": "Vår kokbok", "author": {"@type": "Person", "name": "KF"}}
        cases = [
            ('[source]\nkind = "own"\n', {}),
            ('[source]\nkind = "person"\nname = "Aunt Maj"\n', {"author": {"@type": "Person", "name": "Aunt Maj"}}),
            ('[source]\nkind = "book"\ntitle = "Vår kokbok"\nauthor = "KF"\n', {"isBasedOn": book}),
            ('[source]\nkind = "web"\nurl = "https://example.com/p?a=1&b=2"\ntitle = "Example"\n', {"isBasedOn": "https://example.com/p?a=1&b=2"}),
        ]
        for text, expected in cases:
            with self.subTest(source=text):
                site = Site()
                self.addCleanup(site.close)
                source(text)(site)
                code, output = site.build()
                self.assertEqual(code, 0, output)
                data = Page(site.page("en/pannkakor/index.html")).recipe_data()
                self.assertEqual({key: data[key] for key in ("author", "isBasedOn") if key in data}, expected)

    def test_the_recipe_data_cannot_end_its_script(self):
        site = self.site
        site.replace(RECIPE, 'en = "Whisk together."', 'en = "Whisk </script><script>alert(1)</script> & <!-- together."')
        self.built()
        html = site.page("en/pannkakor/index.html")
        self.assertNotIn("</script><script>alert", html)
        self.assertNotIn("<!-- together", html)
        steps = Page(html).recipe_data()["recipeInstructions"]
        self.assertEqual(steps[0]["text"], "Whisk </script><script>alert(1)</script> & <!-- together.")

    def test_without_an_address_no_page_names_one(self):
        # RF-22: the address is for what needs a full address. Every link on these pages is relative.
        site = self.site
        site.replace(SETTINGS, f'address = "{ADDRESS}"\n', "")
        self.built()
        for rel in ("index.html", "en/index.html", "en/pannkakor/index.html", f"en/{NUTRITION}"):
            page = Page(site.page(rel))
            self.assertEqual((page.head("canonical"), page.head("alternate")), ({}, {}), rel)
            self.assertEqual([key for key in page.meta() if key.startswith("og:")], [], rel)
            # Where the application is has an address of its own, on another host (RF-40).
            self.assertNotIn("https://", site.page(rel).replace("https://schema.org", "").replace(APPLICATION, ""), rel)
        data = Page(site.page("en/pannkakor/index.html")).recipe_data()
        self.assertEqual((data["name"], "url" in data, "image" in data), ("Pancakes", False, False))

    def test_a_link_in_the_head_that_leaves_the_site_is_found(self):
        site = self.built()
        page = site.out / "sv/index.html"
        html = page.read_text(encoding="utf-8")
        page.write_text(html.replace("</head>", '<link rel="alternate" hreflang="fi" href="https://example.test/recipes/fi/">'
                                                '<link rel="canonical" href="https://example.com/sv/">'
                                                '<link rel="stylesheet" href="https://example.test/recipes/static/site.css"></head>'),
                        encoding="utf-8")
        self.assertEqual(build_site.broken_links(site.out, ADDRESS), [
            "sv/index.html: 'https://example.com/sv/' is not under the site's address (RF-22)",
            "sv/index.html: 'https://example.test/recipes/fi/' leads to no file",
            "sv/index.html: 'https://example.test/recipes/static/site.css' loads from another host (ADR 0005)",
        ])

    # Without a connection ---------------------------------------------------------
    def test_the_service_workers_file_list_matches_the_built_tree(self):
        site = self.built()
        files = [p.relative_to(site.out).as_posix() for p in site.out.rglob("*") if p.is_file()]
        # A page is kept under the address a link names it by: its folder's.
        pages = sorted(re.sub(r"(^|/)index\.html$", r"\1", rel) or "./" for rel in files
                       if rel not in (build_site.MARKER, WORKER) and not rel.startswith("photos/"))
        found = worker(site.out)
        self.assertEqual(list(found["languages"]), list(LANGUAGES))
        # Every file is in exactly one list, so nothing is missing and nothing is fetched twice.
        self.assertEqual(sorted([*found["shared"], *(rel for kept in found["languages"].values() for rel in kept)]), pages)
        # A reader of one language fetches nothing of another.
        for language, kept in found["languages"].items():
            self.assertEqual([rel for rel in kept if not rel.startswith(f"{language}/")], [], language)
            # The index, which the worker keeps last and tells a whole language by.
            self.assertIn(f"{language}/", kept)
            self.assertIn(f"{language}/pannkakor/", kept)
            self.assertIn(f"{language}/shopping-list.json", kept)
            self.assertEqual([rel for rel in found["shared"] if rel.startswith(f"{language}/")], [], language)
        for rel in ("./", NOT_FOUND, NOT_KEPT, "static/shopping-list.js"):
            self.assertIn(rel, found["shared"])
        # A photo is kept when a reader first sees it, so the first visit does not fetch them all.
        self.assertEqual(list(found["photos"]), ["photos/pannkakor/pannkakor.jpg"])
        for address in [*pages, *found["photos"]]:
            file = site.out / address
            self.assertTrue((file / "index.html" if address.endswith("/") else file).is_file(), address)

    def test_the_service_worker_changes_when_the_site_does(self):
        site = self.built()
        first = worker(site.out)
        self.built()
        self.assertEqual(worker(site.out), first)
        # A browser fetches the site again when the worker's version has changed, and not before.
        # A photo changes the worker's file and not its version: the worker and offline.js read
        # nothing but the version to tell the two apart.
        site.replace(RECIPE, 'en = "Whisk together."', 'en = "Whisk it together."')
        self.built()
        second = worker(site.out)
        self.assertNotEqual(second["version"], first["version"])
        self.assertEqual(second["photos"], first["photos"])
        site.path(PHOTO).write_bytes(b"another photo" * 32)
        self.built()
        third = worker(site.out)
        self.assertEqual(third["version"], second["version"])
        self.assertNotEqual(third["photos"], second["photos"])
        # One version stands for every list: the files of no language, and a text of one language only.
        site.replace("site/static/site.css", "color-scheme: light dark;", "color-scheme: light;")
        self.built()
        fourth = worker(site.out)
        self.assertNotEqual(fourth["version"], third["version"])
        site.replace(TEXTS, 'sv = "Gör så här"', 'sv = "Så här gör du"')
        self.built()
        self.assertNotEqual(worker(site.out)["version"], fourth["version"])

    def test_the_notice_for_a_page_that_is_not_kept_speaks_every_language(self):
        # Without an address too: the notice needs none, unlike the page for an address that does not exist.
        self.site.replace(SETTINGS, f'address = "{ADDRESS}"\n', "")
        site = self.built()
        html = site.page(NOT_KEPT)
        page = Page(html)
        texts = tomllib.loads(site.read(TEXTS))
        self.assertEqual([attrs["lang"] for tag, attrs in page.tags if tag == "p"], list(LANGUAGES))
        for language in LANGUAGES:
            self.assertIn(texts["site_title"][language], page.text)
            self.assertIn(texts["not_kept"][language], page.text)
            self.assertEqual(page.link(hreflang=language)["href"], f"{language}/")
        # The reader chooses: language.js must not send them on.
        self.assertEqual(page.all("data-languages"), [])
        # It has an address of its own, where there is nothing for a search engine to find.
        self.assertEqual(page.meta().get("robots"), "noindex")
        self.assertIn(NOT_KEPT, worker(site.out)["shared"])
        # The worker answers with it at any depth, and puts the site's address after
        # this tag so that its relative links hold there.
        self.assertEqual(html.count("<head>"), 1)
        self.assertIn('"<head>"', site.page(WORKER))
        self.assertIn(f'"{NOT_KEPT}"', site.page(WORKER).split("var PHOTOS", 1)[1])

    def test_every_page_of_a_language_registers_the_service_worker(self):
        site = self.built()
        for rel in ("en/index.html", "en/pannkakor/index.html", "en/shopping-list.html", f"en/{NUTRITION}"):
            page = Page(site.page(rel))
            named = [attrs["data-worker"] for attrs in page.all("data-worker")]
            self.assertEqual(len(named), 1, rel)
            # The worker serves the folder it is in, so it is at the top of the site.
            target = urlsplit(urljoin(urljoin(ADDRESS, rel), named[0]))
            self.assertEqual(target.path, f"/recipes/{WORKER}", rel)
            # The worker keeps the language that the page tells it.
            self.assertEqual(page.all("data-worker")[0]["data-language"], "en", rel)
        self.assertTrue((site.out / WORKER).is_file())

    def test_a_worker_template_that_is_missing_stops_the_build(self):
        self.site.delete("site/templates/sw.js")
        self.assertIn("site/templates/sw.js:1: the file is missing", self.failed())

    # The output folder ------------------------------------------------------
    def test_a_rebuild_drops_the_page_of_a_recipe_that_is_gone(self):
        site = self.built()
        (site.out / "sv/pannkakor/extra.html").write_text("stale", encoding="utf-8")
        shutil.rmtree(site.path("recipes/pannkakor"))
        self.built()
        self.assertFalse((site.out / "sv/pannkakor").exists())

    def test_the_build_empties_only_a_folder_it_wrote(self):
        site = self.site
        site.out.mkdir()
        (site.out / "notes.txt").write_text("mine", encoding="utf-8")
        output = self.failed()
        self.assertIn("holds files this script did not write", output)
        self.assertEqual((site.out / "notes.txt").read_text(encoding="utf-8"), "mine")

    def test_out_names_another_folder(self):
        site = self.site
        elsewhere = site.root.parent / "elsewhere"
        with contextlib.redirect_stdout(io.StringIO()):
            code = build_site.main(["--root", str(site.root), "--out", str(elsewhere)])
        self.assertEqual(code, 0)
        self.assertTrue((elsewhere / "sv/index.html").is_file())
        self.assertFalse(site.out.exists())

    def test_output_is_summarised(self):
        code, output = self.site.build()
        self.assertEqual((code, output), (0, "build_site: OK (11 page(s), 1 recipe(s), 2 language(s)) in _site/\n"))

    def test_internal_error_exits_2(self):
        err = io.StringIO()
        with mock.patch.object(build_site, "build", side_effect=RuntimeError("boom")), contextlib.redirect_stderr(err):
            code = build_site.main(["--root", str(self.site.root)])
        self.assertEqual(code, 2)
        self.assertIn("build_site: internal error", err.getvalue())


class RepositoryTest(unittest.TestCase):
    """The repository's own site, and the files that name its output folder."""

    def test_the_repository_builds(self):
        tree = Tree()
        self.addCleanup(tree.close)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = build_site.main(["--root", str(ROOT), "--out", str(tree.root)])
        self.assertEqual(code, 0, out.getvalue())
        languages = tomllib.loads((ROOT / "site.toml").read_text(encoding="utf-8"))["languages"]
        slugs = [p.name for p in (ROOT / "recipes").iterdir()]
        self.assertGreaterEqual(len(slugs), 3)
        for language in languages:
            self.assertTrue((tree.root / language / "index.html").is_file())
            self.assertTrue((tree.root / language / "shopping-list.html").is_file())
            for slug in slugs:
                self.assertTrue((tree.root / language / slug / "index.html").is_file(), f"{language}/{slug}")
        # Every recipe page has the notice of its own servings, hidden, in its language.
        notice = tomllib.loads((ROOT / TEXTS).read_text(encoding="utf-8"))["servings_notice"]
        self.assertEqual(len(set(notice.values())), len(languages))
        for language in languages:
            for slug in slugs:
                own = tomllib.loads((ROOT / "recipes" / slug / "recipe.toml").read_text(encoding="utf-8"))["servings"]
                page = (tree.root / language / slug / "index.html").read_text(encoding="utf-8")
                self.assertEqual(servings_notices(page), [(True, notice[language].replace("{servings}", str(own)))],
                                 f"{language}/{slug}")
        settings = tomllib.loads((ROOT / "site.toml").read_text(encoding="utf-8"))
        self.assertEqual(build_site.broken_links(tree.root, settings["address"]), [])
        # Each index leads to where the Android application is, in its own words (ADR 0022).
        words = tomllib.loads((ROOT / TEXTS).read_text(encoding="utf-8"))["application_link"]
        self.assertEqual(len(set(words.values())), len(languages))
        for language in languages:
            index = Page((tree.root / language / "index.html").read_text(encoding="utf-8"))
            self.assertEqual(index.link(**{"class": "application-link"})["href"], settings["application"])
            self.assertIn(words[language], index.text)
        # The search finds a recipe by any of its ingredients, in each language's own words.
        catalogue = tomllib.loads((ROOT / "catalogue/ingredients.toml").read_text(encoding="utf-8"))
        for language in languages:
            cards = {attrs["data-card"]: attrs["data-search"].split("\n")
                     for attrs in Page((tree.root / language / "index.html").read_text(encoding="utf-8")).all("data-card")}
            self.assertEqual(sorted(cards), sorted(slugs))
            for slug in slugs:
                recipe = tomllib.loads((ROOT / "recipes" / slug / "recipe.toml").read_text(encoding="utf-8"))
                self.assertEqual(cards[slug][0], recipe["title"][language])
                for item in recipe["ingredients"]:
                    self.assertIn(catalogue[item["id"]]["name"][language], cards[slug][1:], f"{language}/{slug}")
        # Each page names itself and its other languages at the address the site is published at.
        page = Page((tree.root / "ru/chili-con-carne/index.html").read_text(encoding="utf-8"))
        self.assertEqual(page.head("canonical"), {None: settings["address"] + "ru/chili-con-carne/"})
        self.assertEqual(sorted(page.head("alternate")), sorted([*languages, "x-default"]))
        # The worker has every page of every language, each in its language's list.
        lists = worker(tree.root)["languages"]
        for language in languages:
            kept = lists[language]
            for address in (f"{language}/", f"{language}/shopping-list.html", f"{language}/shopping-list.json",
                            *(f"{language}/{slug}/" for slug in slugs)):
                self.assertIn(address, kept)
        # The page of the ingredients' figures has an entry for each ingredient of the catalogue, with
        # figures where the catalogue has them, and the credit of each food table a figure comes from.
        tables = tomllib.loads((ROOT / "catalogue/food-tables.toml").read_text(encoding="utf-8"))
        used = {entry["food"]["table"] for entry in catalogue.values() if "food" in entry}
        self.assertTrue(used)
        for language in languages:
            html = (tree.root / language / NUTRITION).read_text(encoding="utf-8")
            found = entries(html)
            self.assertEqual(sorted(found), sorted(catalogue), language)
            for key, entry in catalogue.items():
                self.assertEqual("<dl" in found[key], "per_100g" in entry, f"{language}/{key}")
            text = Page(html).text
            for key, table in tables.items():
                self.assertEqual(table["credit"] in text, key in used, f"{language}/{key}")
            self.assertIn(f"{language}/{NUTRITION}", lists[language])
        # The onion's 0.2 mg of iron, as each language writes it.
        self.assertEqual(catalogue["onion"]["per_100g"]["iron"], 0.2)
        self.assertIn("0,2 мг", Page(entries((tree.root / "ru" / NUTRITION).read_text(encoding="utf-8"))["onion"]).text)
        self.assertIn("0.2 mg", Page(entries((tree.root / "en" / NUTRITION).read_text(encoding="utf-8"))["onion"]).text)
        # No estimate stands without its notice (ADR 0023): what it is, that it is no dietary advice, and the
        # link to how it is worked out, where the food tables' credits are. A recipe with no line that can be
        # counted has no estimate, and may be published so: the same recipes have one in every language.
        texts = tomllib.loads((ROOT / TEXTS).read_text(encoding="utf-8"))
        for key in ("estimate_notice", "estimate_no_advice", "estimate_how", "estimate_do_without"):
            self.assertEqual(len(set(texts[key].values())), len(languages), key)
        with_estimate = {language: [slug for slug in slugs
                                    if estimate((tree.root / language / slug / "index.html").read_text(encoding="utf-8"))]
                         for language in languages}
        self.assertIn("tacopaj", with_estimate[languages[0]])
        for language in languages:
            self.assertEqual(with_estimate[language], with_estimate[languages[0]], language)
            for slug in with_estimate[language]:
                html = (tree.root / language / slug / "index.html").read_text(encoding="utf-8")
                self.assertEqual(len(estimated(html)), len(recipe_check.FIGURES) - 1, f"{language}/{slug}")
                self.assertEqual(list(estimated_whole(html)), list(estimated(html)), f"{language}/{slug}")
                self.assertEqual(len(figures_scaled_from(html)), len(recipe_check.FIGURES), f"{language}/{slug}")
                said = said_under(html)
                for key in ("estimate_notice", "estimate_no_advice", "estimate_how"):
                    self.assertIn(texts[key][language], said, f"{language}/{slug}: {key}")
                self.assertEqual([address for _, address, _ in Page(estimate(html)).links], [f"../{NUTRITION}"], f"{language}/{slug}")
            # No other page shows figures of a recipe.
            for rel in ("index.html", "shopping-list.html"):
                self.assertIsNone(estimate((tree.root / language / rel).read_text(encoding="utf-8")), f"{language}/{rel}")
        # The focaccia has a choice, and its notice says that a choice is not counted. It names no topping:
        # garlic is in a topping only, and the dough's yeast has no weight of a teaspoon.
        said = said_under((tree.root / "en/focaccia/index.html").read_text(encoding="utf-8"))
        self.assertIn(texts["estimate_do_without"]["en"], said)
        self.assertNotIn(catalogue["garlic-clove"]["name"]["en"], said)
        self.assertNotIn(texts["estimate_do_without"]["en"], said_under((tree.root / "en/tacopaj/index.html").read_text(encoding="utf-8")))
        # RF-20 on the site's own catalogue: Russian shows dl as ml.
        self.assertIn("200 мл", Page((tree.root / "ru/tacopaj/index.html").read_text(encoding="utf-8")).text)
        self.assertIn("2 dl", Page((tree.root / "sv/tacopaj/index.html").read_text(encoding="utf-8")).text)

    def test_the_repository_adds_up(self):
        # Three of the site's own recipes, one at twice its servings, in a language that shows dl as ml.
        if not NODE:
            self.skipTest("node is not installed")
        tree = Tree()
        self.addCleanup(tree.close)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(build_site.main(["--root", str(ROOT), "--out", str(tree.root)]), 0)
        russian = amounts(add_up(tree.root, "ru", "#list=3&r=chili-con-carne.8,focaccia.6,tacopaj.4"))
        # One onion in the chili for four, and one in the taco pie.
        self.assertEqual(russian["onion"], "3 шт.")
        self.assertEqual(russian["tomato-puree"], "100 мл")
        self.assertNotIn("salt", russian)
        swedish = amounts(add_up(tree.root, "sv", "#list=3&r=chili-con-carne.4,focaccia.12,tacopaj.4&a=salt"))
        self.assertEqual(swedish["grated-cheese"], "2 dl")
        # Only the focaccia says how much salt: 1.25 tsp for six.
        self.assertEqual(swedish["salt"], "2,5 tsk")

    def test_the_repositorys_focaccia_leaves_its_toppings_off_the_list(self):
        # The recipe the choice was made for: three toppings to choose one from (RF-26, ADR 0016).
        if not NODE:
            self.skipTest("node is not installed")
        tree = Tree()
        self.addCleanup(tree.close)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(build_site.main(["--root", str(ROOT), "--out", str(tree.root)]), 0)
        toppings = {"garlic-clove", "fresh-rosemary", "cherry-tomato", "kalamata-olive", "dried-oregano"}
        before = add_up(tree.root, "en", "#list=3&r=focaccia.6")
        self.assertEqual(toppings & set(amounts(before)), set())
        # Under the list: each topping's ingredients, and the olive oil of the one that has it.
        under = {item["id"]: item["amount"] for item in before["off"]}
        self.assertLessEqual(toppings, set(under))
        self.assertEqual((amounts(before)["olive-oil"], under["olive-oil"]), ("5.5 tbsp", "185 ml"))
        # One topping added: its ingredients are on the list, and the olive oil is one line with the whole amount.
        after = add_up(tree.root, "en", "#list=3&r=focaccia.6&a=fresh-rosemary,garlic-clove,olive-oil")
        self.assertEqual({key: amounts(after).get(key) for key in ("garlic-clove", "fresh-rosemary", "olive-oil", "cherry-tomato")},
                         {"garlic-clove": "5 pcs", "fresh-rosemary": "2.5 tsp", "olive-oil": "17.83 tbsp", "cherry-tomato": None})
        self.assertNotIn("olive-oil", {item["id"] for item in after["off"]})
        # The page says which groups are the choice, once, in every language.
        languages = tomllib.loads((ROOT / "site.toml").read_text(encoding="utf-8"))["languages"]
        one_of = tomllib.loads((ROOT / TEXTS).read_text(encoding="utf-8"))["one_of"]
        self.assertEqual(len(set(one_of.values())), len(languages))
        for language in languages:
            page = Page((tree.root / language / "focaccia/index.html").read_text(encoding="utf-8"))
            self.assertEqual(len(page.all("data-one-of")), 1, language)
            self.assertIn(one_of[language], page.text, language)

    def test_the_script_writes_the_repositorys_amounts_as_the_build_did(self):
        # Opening a page must change no amount on it, whichever recipe and language.
        if not NODE:
            self.skipTest("node is not installed")
        tree = Tree()
        self.addCleanup(tree.close)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(build_site.main(["--root", str(ROOT), "--out", str(tree.root)]), 0)
        rows, written = [], []
        for path in sorted(tree.root.glob("*/*/index.html")):
            html = path.read_text(encoding="utf-8")
            page = Page(html).all("data-own-servings")[0]
            for quantity, text in scaled_from(html):
                rows.append([quantity, int(page["data-own-servings"]), page["data-decimal-mark"]])
                written.append(text)
        self.assertGreater(len(rows), 100)
        proc = subprocess.run([NODE, "-e", SCALE, str(tree.root / "static/shopping-list.js")], input=json.dumps(rows),
                              capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout), written)

    def test_the_script_writes_the_repositorys_figures_as_the_build_did(self):
        # Opening a page must change no figure of its estimate, whichever recipe and language.
        if not NODE:
            self.skipTest("node is not installed")
        tree = Tree()
        self.addCleanup(tree.close)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(build_site.main(["--root", str(ROOT), "--out", str(tree.root)]), 0)
        rows, written = [], []
        for path in sorted(tree.root.glob("*/*/index.html")):
            html = path.read_text(encoding="utf-8")
            page = Page(html).all("data-own-servings")[0]
            for value, whole, text in figures_scaled_from(html):
                rows.append([value, int(page["data-own-servings"]), page["data-decimal-mark"], whole])
                written.append(text)
        self.assertGreater(len(rows), 100)
        proc = subprocess.run([NODE, "-e", SCALE_FIGURES, str(tree.root / "static/shopping-list.js")], input=json.dumps(rows),
                              capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout), written)

    def test_the_repositorys_figures_change_no_amount_and_nothing_a_program_reads(self):
        # ADR 0017: no amount is converted. ADR 0023: the recipe data and the shopping list hold no figure.
        # So the site built from a catalogue with no figures and no weights differs in its estimates only.
        bare = Tree()
        self.addCleanup(bare.close)
        for name in ("site.toml", "catalogue", "recipes", "site"):
            copy = shutil.copytree if (ROOT / name).is_dir() else shutil.copyfile
            bare.root.mkdir(parents=True, exist_ok=True)
            copy(ROOT / name, bare.path(name))
        rel = "catalogue/ingredients.toml"
        bare.write(rel, re.sub(r"^(?:food|per_100g|weights) = .*\n", "", bare.read(rel), flags=re.M))
        stripped = tomllib.loads(bare.read(rel))
        whole = tomllib.loads((ROOT / rel).read_text(encoding="utf-8"))
        self.assertEqual(list(stripped), list(whole))
        self.assertEqual([key for key, entry in stripped.items() if {"food", "per_100g", "weights"} & set(entry)], [])
        self.assertTrue(any("per_100g" in entry for entry in whole.values()))
        out = Tree()
        self.addCleanup(out.close)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(build_site.main(["--root", str(ROOT), "--out", str(out.path("with"))]), 0)
            self.assertEqual(build_site.main(["--root", str(bare.root), "--out", str(out.path("without"))]), 0)
        languages = tomllib.loads((ROOT / "site.toml").read_text(encoding="utf-8"))["languages"]
        slugs = sorted(p.name for p in (ROOT / "recipes").iterdir())
        estimates = 0
        for language in languages:
            for name in ("shopping-list.json", "shopping-list.html", "index.html"):
                self.assertEqual(out.read(f"with/{language}/{name}"), out.read(f"without/{language}/{name}"), f"{language}/{name}")
            for slug in slugs:
                page = f"{language}/{slug}/index.html"
                with_figures, without = out.read(f"with/{page}"), out.read(f"without/{page}")
                self.assertEqual(Page(with_figures).recipe_data(), Page(without).recipe_data(), page)
                # Every amount as before, and everything else on the page too: only the estimate is new.
                self.assertEqual(scaled_from(with_figures), scaled_from(without), page)
                self.assertIsNone(estimate(without), page)
                # A recipe with no line that can be counted has no estimate, and its page is the same both ways.
                section = estimate(with_figures)
                self.assertEqual(with_figures.replace(section + "\n", "") if section else with_figures, without, page)
                estimates += bool(section)
        self.assertGreater(estimates, 0)

    def test_the_output_folder_is_ignored_and_is_what_pages_uploads(self):
        # ADR 0006: the output folder, .gitignore and the Pages workflow change together.
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn(f"/{build_site.OUT}/", ignored)
        # The folder the build works in, which a killed build leaves behind.
        self.assertIn(f"/{build_site.OUT}.*/", ignored)
        workflow = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
        self.assertIn(f"path: {build_site.OUT}\n", workflow)
        self.assertIn("python3 tools/build_site.py\n", workflow)
        self.assertNotIn("pip install", workflow)


if __name__ == "__main__":
    unittest.main()
