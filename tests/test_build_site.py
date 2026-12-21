"""Tests of tools/build_site.py.

Each case builds a site from a small collection with two site languages, so
a build that names a language in its code fails here. The templates and the
static files are the repository's own, and the site's own texts are the
repository's cut down to those two languages. The repository's own site must
build too.
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import shutil
import tomllib
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock
from urllib.parse import urljoin, urlsplit

from support import ROOT, Tree
from test_recipe_check import FILES, PHOTO, RECIPE

import build_site

TEXTS = "site/texts.toml"
LANGUAGES = ("sv", "en")
# The address ADR 0005 serves the site at. No link may leave its path.
ADDRESS = "https://example.test/recipes/"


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
        self.feed(html)
        self.close()
        self.text = " ".join(" ".join(self.words).replace("\u00a0", " ").split())

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        for name in ("href", "src"):
            if name in attrs:
                self.links.append((tag, attrs[name], attrs))

    def handle_data(self, data):
        self.words.append(data)

    def link(self, **wanted: str) -> dict:
        """The one link that has these attributes."""
        found = [attrs for _, _, attrs in self.links if all(attrs.get(k) == v for k, v in wanted.items())]
        if len(found) != 1:
            raise AssertionError(f"{len(found)} links with {wanted}")
        return found[0]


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
            build_site.MARKER, "index.html",
            "sv/index.html", "sv/pannkakor/index.html", "sv/shopping-list.json",
            "en/index.html", "en/pannkakor/index.html", "en/shopping-list.json",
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
        seen = 0
        for path in site.out.rglob("*.html"):
            address = urljoin(ADDRESS, path.relative_to(site.out).as_posix())
            for tag, link, _ in Page(path.read_text(encoding="utf-8")).links:
                target = urlsplit(urljoin(address, link))
                self.assertEqual(target.netloc, "example.test", f"{path}: {link} leaves the site")
                self.assertTrue(target.path.startswith("/recipes/"), f"{path}: {link} leaves the base path")
                rel = target.path.removeprefix("/recipes/")
                file = site.out / (rel + "index.html" if rel.endswith("/") or not rel else rel)
                self.assertTrue(file.is_file(), f"{path}: {link} leads nowhere")
                seen += 1
        self.assertGreater(seen, 20)
        self.assertEqual(build_site.broken_links(site.out), [])

    def test_a_broken_link_is_found(self):
        site = self.built()
        page = site.out / "sv/index.html"
        html = page.read_text(encoding="utf-8")
        page.write_text(html.replace("</main>", '<a href="/sv/">a</a><a href="saknas/">b</a><a href="../../x/">c</a>'
                                                '<img src="https://example.com/a.jpg"><a href="https://example.com/">d</a></main>'),
                        encoding="utf-8")
        self.assertEqual(build_site.broken_links(site.out), [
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
                outside = [a for tag, a, _ in page.links if urlsplit(a).scheme]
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
            (lambda s: s.replace(TEXTS, 'en = "."', 'en = ";"'), "decimal_mark: the text for 'en' must be , or ."),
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

    def test_a_quantity_is_shown_in_the_unit_of_the_language(self):
        # RF-20: this collection shows dl as ml in English, by the two factors.
        site = self.built()
        self.assertIn("wheat flour 250 ml", Page(site.page("en/pannkakor/index.html")).text)
        self.assertIn("milk 600 ml", Page(site.page("en/pannkakor/index.html")).text)
        self.assertIn("vetemjöl 2,5 dl", Page(site.page("sv/pannkakor/index.html")).text)

    def test_a_number_is_written_as_the_language_writes_it(self):
        # RF-21: the decimal mark of the language, at most two decimals, no trailing zeros.
        self.assertEqual(build_site.number(2.5, ","), "2,5")
        self.assertEqual(build_site.number(2.5, "."), "2.5")
        self.assertEqual(build_site.number(250.0, ","), "250")
        self.assertEqual(build_site.number(1 / 3, ","), "0,33")
        self.assertEqual(build_site.number(0.1 * 3 * 100, "."), "30")
        self.assertEqual(build_site.number(1000, ","), "1000")
        site = self.site
        site.replace(RECIPE, 'id = "milk"\nquantity = 6\nunit = "dl"', 'id = "milk"\nquantity = 1.5\nunit = "g"')
        self.built()
        self.assertIn("mjölk 1,5 g", Page(site.page("sv/pannkakor/index.html")).text)
        self.assertIn("milk 1.5 g", Page(site.page("en/pannkakor/index.html")).text)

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
        self.assertEqual(recipe.link(src="../../photos/pannkakor/pannkakor.jpg")["alt"], "Pancakes")
        index = Page(site.page("en/index.html"))
        self.assertIn(("img", "../photos/pannkakor/pannkakor.jpg"), [(t, a) for t, a, _ in index.links])

    def test_the_tags_are_named_in_the_language(self):
        site = self.built()
        self.assertIn("Efterrätt", Page(site.page("sv/pannkakor/index.html")).text)
        self.assertIn("Dessert", Page(site.page("en/index.html")).text)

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
        self.assertEqual((code, output), (0, "build_site: OK (5 page(s), 1 recipe(s), 2 language(s)) in _site/\n"))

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
            for slug in slugs:
                self.assertTrue((tree.root / language / slug / "index.html").is_file(), f"{language}/{slug}")
        self.assertEqual(build_site.broken_links(tree.root), [])
        # RF-20 on the site's own catalogue: Russian shows dl as ml.
        self.assertIn("600 мл", Page((tree.root / "ru/pannkakor/index.html").read_text(encoding="utf-8")).text)
        self.assertIn("6 dl", Page((tree.root / "sv/pannkakor/index.html").read_text(encoding="utf-8")).text)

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
