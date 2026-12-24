"""Tests of the application's data, which tools/build_site.py writes when it is asked to.

The Android application packs the recipes when it is built, and reads them
from this output (ADR 0021). Its form is a contract, and each of its rules
has a case here, named by the rule's id. Most cases build the small
collection of the build's own tests and hold the data to the page that
shows the same thing: what a reader of the site sees and what a reader of
the application sees come from one build, and must not differ. The
repository's own recipes are built too.
"""
from __future__ import annotations

import contextlib
import html
import io
import json
import re
import tomllib
import unittest
from pathlib import Path

from support import ROOT, Tree
from test_build_site import (ADDRESS, LANGUAGES, NUTRITION, SETTINGS, TEXTS, Page, Site, entries, estimate, estimate_rows,
                             figures_scaled_from, files, floured, said_under, scaled_from, servings_notices, source, worker)
from test_recipe_check import FILES, INGREDIENTS, RECIPE, STORES, chosen, figured, grouped, timed

import build_site
import recipe_check

CONTRACT = "docs/reference/application-data.md"
# The ids of the contract's rules, as its page defines them and as a case here cites them.
DEFINED = re.compile(r"^- \*\*(AD-\d+)\.\*\*", re.M)
EGGS = '\n[[ingredients]]\nid = "egg"\nquantity = 3\nunit = "pcs"\n'


def run(root: Path, *args: str) -> tuple[int, str]:
    """Run the build on a root, and give its exit code and what it printed."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = build_site.main(["--root", str(root), *args])
    return code, out.getvalue()


def held(folder: Path, name: str) -> dict:
    """One JSON file of the application's data."""
    return json.loads((folder / name).read_text(encoding="utf-8"))


def lines(recipe: dict) -> list[dict]:
    """Every ingredient line of a recipe in the data, in the order a page shows them."""
    return [line for part in recipe["ingredients"] for group in part["groups"] for line in group["lines"]]


def words(text: str) -> str:
    """A text of the data as a test reads a page's words: a no-break space is a space."""
    return " ".join(text.replace("\u00a0", " ").split())


def estimated_example(site: Site) -> None:
    """Give the pancakes an estimate: the milk and three eggs are counted, the flour and the salt are named."""
    figured(site)
    site.append(RECIPE, EGGS)


class App(Site):
    """The small collection, built with the application's data beside the site."""

    def __init__(self) -> None:
        super().__init__()
        self.app = self.root / build_site.APP_OUT

    def build(self, *args: str) -> tuple[int, str]:
        return run(self.root, *(args or ("--app",)))

    def data(self, language: str) -> dict:
        return held(self.app, f"{language}.json")

    def recipe(self, language: str, slug: str = "pannkakor") -> dict:
        return {recipe["slug"]: recipe for recipe in self.data(language)["recipes"]}[slug]


class AppDataTest(unittest.TestCase):
    def setUp(self):
        self.site = App()
        self.addCleanup(self.site.close)

    def built(self, *args: str) -> App:
        code, output = self.site.build(*args)
        self.assertEqual(code, 0, output)
        return self.site

    def failed(self, *args: str) -> str:
        code, output = self.site.build(*args)
        self.assertEqual(code, 1, output)
        return output

    def texts(self) -> dict[str, dict[str, str]]:
        return tomllib.loads(self.site.read(TEXTS))

    # The folder -------------------------------------------------------------
    def test_the_data_is_written_only_when_it_is_asked_for(self):
        # AD-1: the Pages workflow runs the build with no argument, and must get the site alone.
        site = self.site
        code, output = run(site.root)
        self.assertEqual((code, output), (0, "build_site: OK (11 page(s), 1 recipe(s), 2 language(s)) in _site/\n"))
        self.assertFalse(site.app.exists())
        code, output = site.build()
        self.assertEqual((code, output), (0, f"build_site: the application's data, version {build_site.APP_VERSION}, in _app/\n"
                                             "build_site: OK (11 page(s), 1 recipe(s), 2 language(s)) in _site/\n"))
        self.assertTrue(site.app.is_dir())

    def test_the_site_is_the_same_with_and_without_the_data(self):
        # AD-1: the data is no part of the published site (ADR 0021). Neither the folder that Pages serves
        # nor the service worker's lists change with it.
        site = self.site
        code, output = run(site.root)
        self.assertEqual(code, 0, output)
        plain, lists = files(site.out), worker(site.out)
        self.built()
        self.assertEqual(files(site.out), plain)
        self.assertEqual(worker(site.out), lists)
        self.assertIn("en/shopping-list.json", plain)
        # No file of the data is in the site's folder, and no page or list of the site names one.
        named = [*lists["shared"], *(rel for kept in lists["languages"].values() for rel in kept), *lists["photos"]]
        for rel in files(site.app):
            # A photo is in both, under the same path, and so is the mark of a folder that the build wrote.
            if not rel.startswith("photos/") and rel != build_site.MARKER:
                self.assertNotIn(rel, plain)
                self.assertNotIn(rel, named)
        for rel, content in plain.items():
            self.assertNotIn(build_site.APP_OUT.encode(), content, rel)
            self.assertNotIn(build_site.APP_DATA.encode(), content, rel)

    def test_the_data_is_never_written_into_the_folder_that_is_served(self):
        # AD-1: inside the output folder it would be published, and kept by every reader's service worker.
        site = self.site
        # Each folder by its whole path: a relative one is read from where the tests are run.
        for args in (("--app", str(site.out / "app")), ("--app", str(site.out)), ("--out", str(site.app / "site"), "--app")):
            with self.subTest(args=args):
                output = self.failed(*args)
                self.assertIn("the application's data and the site need two folders, neither inside the other (AD-1)", output)
                self.assertIn("build_site: 1 error(s), nothing built", output)
                self.assertFalse(site.out.exists())
                self.assertFalse(site.app.exists())

    def test_the_folder_holds_the_data_of_every_language_and_every_photo(self):
        # AD-2: the version and the languages, one file for each site language, and each photo as it is.
        site = self.built()
        self.assertEqual(sorted(files(site.app)), sorted([
            build_site.MARKER, "data.json", "sv.json", "en.json", "photos/pannkakor/pannkakor.jpg"]))
        self.assertEqual(files(site.app)["photos/pannkakor/pannkakor.jpg"], site.path("recipes/pannkakor/pannkakor.jpg").read_bytes())
        for name in ("data.json", "sv.json", "en.json"):
            self.assertIsInstance(held(site.app, name), dict, name)
        # A recipe with no photo has none, and a collection with no photo has no folder for them.
        site.replace(RECIPE, 'photos = ["pannkakor.jpg"]\n', "")
        site.delete("recipes/pannkakor/pannkakor.jpg")
        self.built()
        self.assertEqual(sorted(files(site.app)), sorted([build_site.MARKER, "data.json", "sv.json", "en.json"]))
        self.assertEqual(site.recipe("en")["photos"], [])

    def test_a_recipe_names_its_photos_and_each_is_a_file(self):
        # AD-18: the first is the main photo, as in the recipe file.
        site = self.site
        site.replace(RECIPE, 'photos = ["pannkakor.jpg"]', 'photos = ["stack.jpg", "pannkakor.jpg"]')
        site.path("recipes/pannkakor/stack.jpg").write_bytes(b"another" * 9)
        self.built()
        for language in LANGUAGES:
            self.assertEqual(site.recipe(language)["photos"], ["stack.jpg", "pannkakor.jpg"], language)
        kept = {rel: content for rel, content in files(site.app).items() if rel.startswith("photos/")}
        self.assertEqual(kept, {rel: content for rel, content in files(site.out).items() if rel.startswith("photos/")})
        self.assertEqual(sorted(kept), ["photos/pannkakor/pannkakor.jpg", "photos/pannkakor/stack.jpg"])

    def test_the_build_empties_only_a_folder_it_wrote(self):
        site = self.site
        site.app.mkdir()
        (site.app / "notes.txt").write_text("mine", encoding="utf-8")
        output = self.failed()
        self.assertIn("holds files this script did not write", output)
        self.assertEqual((site.app / "notes.txt").read_text(encoding="utf-8"), "mine")
        # Nothing by halves: the site is not built either.
        self.assertFalse(site.out.exists())
        (site.app / "notes.txt").unlink()
        self.built()
        # A rebuild drops what a recipe that is gone left behind.
        (site.app / "fi.json").write_text("{}", encoding="utf-8")
        self.built()
        self.assertFalse((site.app / "fi.json").exists())

    def test_app_names_another_folder(self):
        site = self.site
        elsewhere = site.root.parent / "elsewhere"
        code, output = site.build("--app", str(elsewhere))
        self.assertEqual(code, 0, output)
        self.assertIn(f"in {elsewhere}\n", output)
        self.assertTrue((elsewhere / "data.json").is_file())
        self.assertFalse(site.app.exists())
        self.assertTrue((site.out / "index.html").is_file())

    def test_a_site_that_fails_to_build_leaves_no_data(self):
        site = self.site
        site.replace("site/templates/recipe.html", "$title", '<a href="/nowhere">$title</a>')
        output = self.failed()
        self.assertIn("starts with /", output)
        self.assertFalse(site.app.exists())
        self.assertFalse(site.out.exists())
        self.assertEqual([p.name for p in site.root.iterdir() if p.name.startswith(("_site.", "_app."))], [])

    # data.json --------------------------------------------------------------
    def test_the_data_names_its_version_the_address_and_the_languages(self):
        # AD-3.
        site = self.built()
        self.assertEqual(held(site.app, "data.json"), {
            "version": build_site.APP_VERSION, "address": ADDRESS,
            # In the site's order, each with its own name for itself and the site's title in it,
            # which is the application's name there (ADR 0021).
            "languages": [{"code": "sv", "name": "Svenska", "title": "Recept"},
                          {"code": "en", "name": "English", "title": "Recipes"}]})
        self.assertIsInstance(build_site.APP_VERSION, int)
        self.assertGreaterEqual(build_site.APP_VERSION, 1)

    def test_without_an_address_the_data_is_refused_and_nothing_is_built(self):
        # AD-3: the site is built without an address (RF-22), and the application's links are not.
        site = self.site
        site.replace(SETTINGS, f'address = "{ADDRESS}"\n', "")
        output = self.failed()
        self.assertEqual(output, "site.toml:1: the application's data needs 'address', for the links that the application writes (AD-3)\n"
                                 "build_site: 1 error(s), nothing built\n")
        self.assertFalse(site.app.exists())
        self.assertFalse(site.out.exists())
        code, output = run(site.root)
        self.assertEqual(code, 0, output)

    # A language's file ----------------------------------------------------------
    def test_a_key_with_nothing_to_hold_is_left_out_and_a_list_is_always_there(self):
        # AD-4, on the barest recipe the format allows.
        site = self.site
        site.write(RECIPE, 'original_language = "sv"\nservings = 2\n\n[source]\nkind = "own"\n\n[title]\nsv = "Pannkakor"\n'
                           'en = "Pancakes"\n\n[[ingredients]]\nid = "salt"\n\n[[steps]]\nsv = "Stek."\nen = "Fry."\n')
        site.delete("recipes/pannkakor/pannkakor.jpg")
        self.built()
        texts = self.texts()
        self.assertEqual(site.recipe("en"), {
            "slug": "pannkakor", "title": "Pancakes", "servings": 2,
            "servings_notice": texts["servings_notice"]["en"].replace("{servings}", "2"),
            "tags": [], "photos": [], "search": ["Pancakes", "salt"],
            "ingredients": [{"groups": [{"lines": [{"id": "salt", "name": "salt"}]}]}],
            "steps": [{"text": "Fry.", "times": []}], "notes": [], "source": {"text": texts["source_own"]["en"]}})
        self.assertEqual(site.data("en")["tags"], [])

    def test_a_text_is_plain_text(self):
        # AD-5: a page escapes a text, and the data holds it as the recipe file writes it.
        site = self.site
        site.replace(RECIPE, 'en = "Pancakes"', 'en = "Pan<b>cakes</b> & \\"jam\\""')
        site.replace(RECIPE, 'en = "a pinch"', 'en = "a <i>pinch</i>"')
        source('[source]\nkind = "book"\ntitle = "Vår <kokbok>"\nauthor = "K & F"\n')(site)
        self.built()
        recipe = site.recipe("en")
        self.assertEqual(recipe["title"], 'Pan<b>cakes</b> & "jam"')
        self.assertEqual(recipe["search"][0], 'Pan<b>cakes</b> & "jam"')
        self.assertEqual(lines(recipe)[2]["note"], "a <i>pinch</i>")
        self.assertEqual(recipe["source"], {"text": "Vår <kokbok> by K & F"})
        self.assertEqual(site.data("en")["list"]["recipes"]["pannkakor"]["title"], 'Pan<b>cakes</b> & "jam"')
        raw = (site.app / "en.json").read_text(encoding="utf-8")
        for escaped in ("&lt;", "&amp;", "&quot;", "<cite>"):
            self.assertNotIn(escaped, raw)
        # The page shows the same words.
        self.assertIn('Pan<b>cakes</b> & "jam"', Page(site.page("en/pannkakor/index.html")).text)

    def test_a_languages_file_is_in_its_language(self):
        # AD-6.
        site = self.built()
        for language, mark in (("sv", ","), ("en", ".")):
            data = site.data(language)
            self.assertEqual(list(data), ["language", "decimal_mark", "texts", "tags", "recipes", "nutrition", "list", "list_address"])
            self.assertEqual((data["language"], data["decimal_mark"]), (language, mark))
        self.assertEqual(site.data("sv")["recipes"][0]["title"], "Pannkakor")
        self.assertEqual(site.data("en")["recipes"][0]["title"], "Pancakes")

    def test_the_texts_are_the_site_texts_that_the_application_shows(self):
        # AD-7: every site text but those the build writes where they are shown, and those of a page in a browser.
        site = self.built()
        texts = self.texts()
        left_out = [*build_site.APP_WRITTEN, *build_site.SITE_ONLY]
        self.assertEqual(len(left_out), len(set(left_out)))
        self.assertEqual([key for key in left_out if key not in build_site.TEXT_KEYS], [])
        for language in LANGUAGES:
            self.assertEqual(site.data(language)["texts"],
                             {key: entry[language] for key, entry in texts.items() if key not in left_out}, language)
        held_texts = site.data("en")["texts"]
        for key in ("site_title", "servings", "ingredients", "optional", "one_of", "method", "notes", "source", "list_add",
                    "list_off_hint", "list_store_none", "search_label", "nutrition_how_sum", "estimate_title", "estimate_more",
                    "hours_short", "minutes_short"):
            self.assertIn(key, held_texts)
        # The application writes the day a store was checked, as the reader's browser does on the site.
        self.assertIn("{date}", held_texts["list_store_checked"])
        # A text of the notice stands in an estimate and nowhere else, so that no screen has the figures without it (ADR 0023).
        for key in texts:
            self.assertEqual(key in left_out, key not in held_texts, key)
            if key.startswith(("figure_", "unit_")) or key in ("estimate_notice", "estimate_not_counted", "estimate_do_without",
                                                                "estimate_no_advice", "estimate_how", "decimal_mark"):
                self.assertNotIn(key, held_texts)
        for key in ("skip_to_content", "not_found", "not_kept", "list_unavailable", "list_load_failed", "application_link"):
            self.assertIn(key, build_site.SITE_ONLY)
        # A placeholder that the build fills is filled in the data. What is left is the application's to fill:
        # the day a store was checked, and what a timer is for and what is left of it (ADR 0021).
        left = {"list_store_checked": {"date"}, "app_timer_start": {"time"}, "app_timer_left": {"left"},
                "app_timer_step": {"step", "time"}, "app_timer_up": {"step", "time"}}
        for language in LANGUAGES:
            for key, text in site.data(language)["texts"].items():
                self.assertEqual(set(re.findall(r"\{(\w+)\}", text)), left.get(key, set()), f"{language}: {key}")
        raw = (site.app / "en.json").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r"\{(\w+)\}", raw)), {"date", "time", "left", "step"})

    def test_the_tags_are_those_a_recipe_carries(self):
        # AD-8: the buttons of the index's search, in the catalogue's order.
        site = self.site
        site.append("catalogue/tags.toml", '\n[soup]\nname = { sv = "Soppa", en = "Soup" }\n\n[main]\nname = { sv = "Huvudrätt", en = "Main" }\n')
        site.replace(RECIPE, 'tags = ["dessert"]', 'tags = ["main", "dessert"]')
        self.built()
        self.assertEqual(site.data("en")["tags"], [{"id": "dessert", "name": "Dessert"}, {"id": "main", "name": "Main"}])
        self.assertEqual(site.data("sv")["tags"], [{"id": "dessert", "name": "Efterrätt"}, {"id": "main", "name": "Huvudrätt"}])
        buttons = [(attrs["data-tag"]) for attrs in Page(site.page("en/index.html")).all("data-tag")]
        self.assertEqual([tag["id"] for tag in site.data("en")["tags"]], buttons)
        # A recipe's own tags are in the order of its file, as its page shows them.
        self.assertEqual(site.recipe("en")["tags"], ["main", "dessert"])

    # A recipe ---------------------------------------------------------------
    def test_the_recipes_stand_in_the_order_of_the_index(self):
        # AD-9: by title in the language, so the order differs between two languages.
        site = self.site
        other = FILES[RECIPE].replace('sv = "Pannkakor"\nen = "Pancakes"', 'sv = "Äggröra"\nen = "Buttered eggs"')
        site.write("recipes/eggs/recipe.toml", other.replace('photos = ["pannkakor.jpg"]\n', ""))
        self.built()
        for language, slugs in (("sv", ["pannkakor", "eggs"]), ("en", ["eggs", "pannkakor"])):
            self.assertEqual([recipe["slug"] for recipe in site.data(language)["recipes"]], slugs, language)
            cards = [attrs["data-card"] for attrs in Page(site.page(f"{language}/index.html")).all("data-card")]
            self.assertEqual(cards, slugs, language)

    def test_a_recipe_holds_what_its_page_shows(self):
        # AD-9.
        site = self.built()
        texts = self.texts()
        self.assertEqual(site.recipe("en"), {
            "slug": "pannkakor", "title": "Pancakes", "description": "Thin pancakes.", "servings": 4,
            "servings_notice": texts["servings_notice"]["en"].replace("{servings}", "4"),
            "active_time": "30\u00a0min", "total_time": "45\u00a0min", "tags": ["dessert"], "photos": ["pannkakor.jpg"],
            "search": ["Pancakes", "wheat flour", "milk", "salt"],
            # English shows dl as ml in this collection (RF-20).
            "ingredients": [{"groups": [{"lines": [
                {"id": "wheat-flour", "name": "wheat flour", "quantity": 250.0, "amount": "250", "label": "ml"},
                {"id": "milk", "name": "milk", "quantity": 600.0, "amount": "600", "label": "ml"},
                {"id": "salt", "name": "salt", "note": "a pinch"}]}]}],
            "steps": [{"text": "Whisk together.", "times": []}, {"text": "Fry.", "times": []}],
            "notes": ["Serve with jam."], "source": {"text": "Our own recipe"}})
        swedish = site.recipe("sv")
        self.assertEqual(lines(swedish)[0], {"id": "wheat-flour", "name": "vetemjöl", "quantity": 2.5, "amount": "2,5", "label": "dl"})
        # The facts read as the page writes them, with its labels among the texts.
        page = Page(site.page("sv/pannkakor/index.html")).text
        held_texts = site.data("sv")["texts"]
        for key, value in (("servings", "4"), ("active_time", swedish["active_time"]), ("total_time", swedish["total_time"])):
            self.assertIn(f"{held_texts[key]} {words(value)}", page, key)
        # A time of an hour or more is written in hours and minutes, as on the page.
        site.replace(RECIPE, "total_minutes = 45", "total_minutes = 840")
        site.replace(RECIPE, "active_minutes = 30", "active_minutes = 90")
        self.built()
        self.assertEqual((site.recipe("en")["active_time"], site.recipe("en")["total_time"]), ("1\u00a0h 30\u00a0min", "14\u00a0h"))
        self.assertIn("14 h", Page(site.page("en/pannkakor/index.html")).text)

    def test_the_notice_of_the_servings_is_the_pages(self):
        # AD-9: the build fills in the recipe's own servings, as on its page.
        site = self.site
        site.replace(RECIPE, "servings = 4", "servings = 6")
        self.built()
        for language in LANGUAGES:
            notice = site.recipe(language)["servings_notice"]
            self.assertIn("6", notice)
            self.assertNotIn("{", notice)
            self.assertEqual(servings_notices(site.page(f"{language}/pannkakor/index.html")), [(True, notice)], language)

    def test_what_a_search_finds_a_recipe_by_is_what_the_index_holds(self):
        # AD-10: the title, then each ingredient's name once, as a card of the index has them (ADR 0012).
        site = self.site
        chosen(site)
        site.append(RECIPE, '\n[[ingredients]]\nid = "milk"\ngroup = "salty"\n')
        self.built()
        for language in LANGUAGES:
            card, = Page(site.page(f"{language}/index.html")).all("data-card")
            recipe = site.recipe(language)
            self.assertEqual(recipe["search"], card["data-search"].split("\n"), language)
            self.assertEqual(recipe["tags"], card["data-tags"].split(), language)
        # An optional ingredient and each alternative count, and an ingredient of two lines is named once.
        self.assertEqual(site.recipe("en")["search"], ["Pancakes", "wheat flour", "milk", "salt"])

    def test_the_groups_stand_as_the_page_has_them(self):
        # AD-11: the lines with no group first, then each group under its heading (RF-23, RF-24).
        site = self.site
        grouped(site)
        site.replace(RECIPE, 'id = "wheat-flour"\ngroup = "batter"', 'id = "wheat-flour"')
        self.built()
        recipe = site.recipe("en")
        self.assertEqual([[(group.get("heading"), [line["id"] for line in group["lines"]]) for group in part["groups"]]
                          for part in recipe["ingredients"]],
                         [[(None, ["wheat-flour"]), ("Batter", ["milk"]), ("Seasoning", ["salt"])]])
        self.assertNotIn("heading", recipe["ingredients"][0]["groups"][0])
        self.assertNotIn("one_of", recipe["ingredients"][0])
        self.assertEqual(site.recipe("sv")["ingredients"][0]["groups"][1]["heading"], "Smet")
        section = re.search(r'<section class="ingredients".*?</section>', site.page("en/pannkakor/index.html"), re.S).group(0)
        self.assertEqual(re.findall(r"<h3>([^<]*)</h3>", section), ["Batter", "Seasoning"])

    def test_a_choice_is_a_part_of_its_own_and_ends_where_the_page_ends_it(self):
        # AD-11: the groups a cook chooses one of stand together, marked, and a group after them stands outside (RF-26, RF-27).
        site = self.site
        chosen(site)
        self.built()
        shape = lambda recipe: [(part.get("one_of"), [group["heading"] for group in part["groups"]]) for part in recipe["ingredients"]]
        self.assertEqual(shape(site.recipe("en")), [(None, ["Batter"]), (True, ["Sweet", "Salty"])])
        # An optional line says so, and no other line carries the mark (RF-25).
        self.assertEqual([line.get("optional") for line in lines(site.recipe("en"))], [None, None, True])
        self.assertEqual(lines(site.recipe("en"))[2], {"id": "salt", "name": "salt", "optional": True, "note": "a pinch"})
        # The first two groups as the alternatives, and the third for every cook: the choice ends before it.
        for old, new in (('[groups.batter]\nheading = { sv = "Smet", en = "Batter" }', '[groups.batter]\nheading = { sv = "Smet", en = "Batter" }\none_of = "finish"'),
                         ('[groups.salty]\nheading = { sv = "Salt", en = "Salty" }\none_of = "finish"', '[groups.salty]\nheading = { sv = "Salt", en = "Salty" }')):
            site.replace(RECIPE, old, new)
        self.built()
        self.assertEqual(shape(site.recipe("en")), [(True, ["Batter", "Sweet"]), (None, ["Salty"])])
        section = re.search(r'<section class="ingredients".*?</section>', site.page("en/pannkakor/index.html"), re.S).group(0)
        box = section[section.index('<div class="one-of"'):section.index("</div>")]
        self.assertEqual(re.findall(r"<h3>([^<]*)</h3>", box), ["Batter", "Sweet"])
        # The sentence above a choice is a text of the site, which the data holds once.
        self.assertIn(words(site.data("en")["texts"]["one_of"]), Page(box).text)

    def test_a_line_holds_what_the_page_shows_and_what_it_is_scaled_from(self):
        # AD-12: the number that a line is scaled from is the page's data-quantity, in the unit the language
        # shows (RF-20) and not rounded, and the amount is the page's own (RF-21).
        site = self.site
        site.replace(RECIPE, 'id = "milk"\nquantity = 6\nunit = "dl"', 'id = "milk"\nquantity = 0.33333\nunit = "dl"')
        chosen(site)
        self.built()
        for language, quantities in (("sv", [2.5, 0.33333]), ("en", [250, 33.333])):
            page = site.page(f"{language}/pannkakor/index.html")
            found = [line for line in lines(site.recipe(language)) if "quantity" in line]
            self.assertEqual([(line["quantity"], line["amount"]) for line in found], scaled_from(page), language)
            self.assertEqual([line["quantity"] for line in found], quantities, language)
            # Each line reads as the page's: the name, that it is optional, the amount with its label, the note (RF-18).
            optional = site.data(language)["texts"]["optional"]
            shown = Page(re.search(r'<section class="ingredients".*?</section>', page, re.S).group(0)).text
            for line in lines(site.recipe(language)):
                text = line["name"] + (f" ({optional})" if line.get("optional") else "")
                text += f" {line['amount']} {line['label']}" if "quantity" in line else ""
                self.assertIn(text + (f" {line['note']}" if "note" in line else ""), shown, language)
        # A line with no quantity has no amount and no label either.
        salt = lines(site.recipe("en"))[2]
        self.assertEqual([key for key in ("quantity", "amount", "label") if key in salt], [])

    def test_a_step_carries_its_times(self):
        # AD-13: the minutes as the recipe file states them (RF-39), each with how a page writes a time.
        site = self.site
        timed(site, first="[90]", second="[2, 720, 2]")
        self.built()
        for language in LANGUAGES:
            texts = site.data(language)["texts"]
            hours, minutes = texts["hours_short"], texts["minutes_short"]
            self.assertEqual(site.recipe(language)["steps"], [
                {"text": {"sv": "Vispa ihop.", "en": "Whisk together."}[language],
                 "times": [{"minutes": 90, "text": f"1\u00a0{hours} 30\u00a0{minutes}"}]},
                {"text": {"sv": "Stek.", "en": "Fry."}[language],
                 "times": [{"minutes": 2, "text": f"2\u00a0{minutes}"}, {"minutes": 720, "text": f"12\u00a0{hours}"},
                           {"minutes": 2, "text": f"2\u00a0{minutes}"}]}], language)
        # The times are no part of the site (ADR 0021): its files are as they are without them.
        with_times = files(site.out)
        other = App()
        self.addCleanup(other.close)
        code, output = other.build()
        self.assertEqual(code, 0, output)
        self.assertEqual(files(other.out), with_times)
        self.assertEqual([step["times"] for step in other.recipe("en")["steps"]], [[], []])

    def test_the_source_reads_as_on_the_page(self):
        # AD-14, ADR 0010: every recipe says where it came from, and a web recipe has its address.
        cases = [
            ('[source]\nkind = "own"\n', {"text": "Our own recipe"}),
            ('[source]\nkind = "person"\n', {"text": "A recipe we were given"}),
            ('[source]\nkind = "person"\nname = "Aunt <Maj>"\n', {"text": "Recipe from Aunt <Maj>"}),
            ('[source]\nkind = "book"\ntitle = "Vår kokbok"\nauthor = "KF"\n', {"text": "Vår kokbok by KF"}),
            ('[source]\nkind = "book"\ntitle = "{author}"\nauthor = "{title}"\n', {"text": "{author} by {title}"}),
            ('[source]\nkind = "web"\nurl = "https://example.com/p?a=1&b=2"\ntitle = "Example"\n',
             {"text": "Example", "url": "https://example.com/p?a=1&b=2"}),
            ('[source]\nkind = "web"\nurl = "https://www.example.com/pannkakor"\n',
             {"text": "www.example.com", "url": "https://www.example.com/pannkakor"}),
        ]
        for text, expected in cases:
            with self.subTest(source=text):
                site = App()
                self.addCleanup(site.close)
                source(text)(site)
                code, output = site.build()
                self.assertEqual(code, 0, output)
                self.assertEqual(site.recipe("en")["source"], expected)
                page = Page(site.page("en/pannkakor/index.html"))
                self.assertIn(f"{site.data('en')['texts']['source']}: {expected['text']}", page.text)
                outside = [a for tag, a, _ in page.links if tag == "a" and a.startswith("http")]
                self.assertEqual(outside, [expected["url"]] if "url" in expected else [])

    # The estimate -----------------------------------------------------------
    def test_a_recipes_figures_stand_with_every_part_of_its_notice(self):
        # AD-15, ADR 0023: the figures and the notice are one object, as they are one template of the site.
        site = self.site
        estimated_example(site)
        self.built()
        for language in LANGUAGES:
            page = site.page(f"{language}/pannkakor/index.html")
            found = site.recipe(language)["estimate"]
            self.assertEqual(list(found), ["label", "others", "notice", "how"], language)
            rows = [*found["label"], *found["others"]]
            # Each row is the page's: the figure's name, and its numbers for one serving and for the whole recipe.
            shown = estimate_rows(page)
            self.assertEqual([row["name"] for row in rows], [html.unescape(name) for name, _, _ in shown], language)
            for row, (_, serving, whole) in zip(rows, shown):
                self.assertEqual("\u00a0/ ".join(f"{n['serving']}\u00a0{n['unit']}" for n in row["numbers"]), html.unescape(serving), row["name"])
                self.assertEqual(" / ".join(f"{n['recipe']} {words(n['unit'])}" for n in row["numbers"]), Page(whole).text, row["name"])
            # What the whole recipe's numbers are scaled from, and which are whole numbers whatever their size.
            numbers = [number for row in rows for number in row["numbers"]]
            self.assertEqual([(n["figure"], n.get("whole_number", False), n["recipe"]) for n in numbers], figures_scaled_from(page), language)
            self.assertEqual(len(numbers), len(recipe_check.FIGURES), language)
            # The figures of a food label first, and the vitamins and the minerals apart, as the page has two tables.
            self.assertEqual(len(found["label"]), len(build_site.LABEL_FIGURES) - 1, language)
            self.assertEqual(len(found["others"]), len(recipe_check.FIGURES) - len(build_site.LABEL_FIGURES), language)
            self.assertEqual([row["name"] for row in rows if row.get("part")],
                             [site_text[language] for site_text in (self.texts()["figure_saturated_fat"], self.texts()["figure_sugars"])])
            # Every word under the page's figures is in the data, in the page's order.
            self.assertEqual(" ".join([*map(words, found["notice"]), words(found["how"])]), said_under(page), language)
            self.assertEqual(found["how"], self.texts()["estimate_how"][language], language)
        english = site.recipe("en")["estimate"]
        self.assertEqual(english["notice"], ["An estimate, worked out from the raw ingredients. Cooking changes some of the figures.",
                                             "Not counted: wheat flour, salt.", "This is not dietary advice."])
        self.assertEqual(english["label"][0], {"name": "Energy", "numbers": [
            {"serving": "666", "recipe": "2663", "figure": 2662.704, "whole_number": True, "unit": "kJ"},
            {"serving": "159", "recipe": "637", "figure": 637.1568, "whole_number": True, "unit": "kcal"}]})
        self.assertEqual(english["label"][2], {"name": "of which saturates", "part": True, "numbers": [
            {"serving": "4.8", "recipe": "19", "figure": 19.2036, "unit": "g"}]})
        # A unit of two words keeps them together, as on the page.
        self.assertEqual(english["others"][0]["numbers"][0]["unit"], "µg\u00a0RAE")
        self.assertEqual(site.recipe("sv")["estimate"]["label"][1]["numbers"][0]["serving"], "9,9")

    def test_the_notice_says_what_a_cook_may_do_without(self):
        # AD-15: the sentence for an optional line and a choice stands with the one that names what is not counted.
        site = self.site
        figured(site)
        site.replace(RECIPE, 'id = "milk"', 'id = "milk"\noptional = true')
        site.append(RECIPE, EGGS)
        self.built()
        texts = self.texts()
        for language, names in (("sv", "vetemjöl, salt"), ("en", "wheat flour, salt")):
            found = site.recipe(language)["estimate"]
            self.assertEqual(found["notice"], [
                texts["estimate_notice"][language],
                texts["estimate_not_counted"][language].replace("{names}", names) + " " + texts["estimate_do_without"][language],
                texts["estimate_no_advice"][language]], language)
            self.assertEqual(" ".join([*found["notice"], found["how"]]), said_under(site.page(f"{language}/pannkakor/index.html")), language)

    def test_a_recipe_with_no_counted_line_has_neither_figures_nor_notice(self):
        # AD-15, ADR 0023: a catalogue with no figures, and one whose only figures are of a line a cook may do without.
        plain = self.built()
        choice = App()
        self.addCleanup(choice.close)
        figured(choice)
        chosen(choice)
        code, output = choice.build()
        self.assertEqual(code, 0, output)
        texts = self.texts()
        for site in (plain, choice):
            for language in LANGUAGES:
                recipe = site.recipe(language)
                self.assertNotIn("estimate", recipe, language)
                self.assertIsNone(estimate(site.page(f"{language}/pannkakor/index.html")), language)
                raw = json.dumps(recipe, ensure_ascii=False)
                for key in ("estimate_notice", "estimate_no_advice", "estimate_how", "estimate_do_without"):
                    self.assertNotIn(texts[key][language], raw, f"{language}: {key}")

    def test_no_figure_of_a_recipe_stands_outside_its_estimate(self):
        # AD-19, ADR 0023: the search and the shopping list use no figure, and a notice could not stand with one there.
        site = self.site
        estimated_example(site)
        self.built()
        texts = self.texts()
        for language in LANGUAGES:
            data = site.data(language)
            self.assertIn("estimate", data["recipes"][0])
            del data["recipes"][0]["estimate"]
            del data["nutrition"]
            raw = json.dumps([data, held(site.app, "data.json")], ensure_ascii=False)
            for key in ("unit_kj", "unit_kcal", "figure_saturated_fat", "figure_potassium", "estimate_notice", "estimate_no_advice"):
                self.assertNotIn(texts[key][language], raw, f"{language}: {key}")
            for key in ("per_100g", "figure", "serving\"", "energy_kj"):
                self.assertNotIn(f'"{key}', raw, f"{language}: {key}")

    # The ingredients' figures ---------------------------------------------------
    def test_the_ingredients_figures_stand_with_the_food_tables_credits(self):
        # AD-16, ADR 0017: each ingredient of the catalogue as its entry on the page has it, and the credit
        # of each food table that a figure comes from.
        site = self.site
        figured(site)
        floured(site)
        self.built()
        texts = self.texts()
        tables = tomllib.loads(site.read("catalogue/food-tables.toml"))
        for language in LANGUAGES:
            found = site.data(language)["nutrition"]
            self.assertEqual(list(found), ["tables", "ingredients"], language)
            # In the order of the catalogue's file, with every field a credit shows. The day a licence was
            # read is the catalogue's own.
            self.assertEqual(found["tables"], [
                {"id": key, **{name: tables[key][name] for name in ("name", "address", "credit", "edition", "licence", "licence_address")}}
                for key in ("nordic", "western")], language)
            shown = entries(site.page(f"{language}/{NUTRITION}"))
            # In the order of the names in the language, as the page lists them.
            self.assertEqual([entry["id"] for entry in found["ingredients"]], list(shown), language)
            for entry in found["ingredients"]:
                # The food table's name is a link on the page, which parts it from the comma after it.
                text = Page(shown[entry["id"]]).text.replace(" ,", ",")
                self.assertEqual(list(entry)[:2], ["id", "name"])
                self.assertIn(entry["name"], text)
                for row in [*entry["figures"]["label"], *entry["figures"]["others"]] if "figures" in entry else []:
                    numbers = " / ".join(f"{n['per_100g']} {words(n['unit'])}" for n in row["numbers"])
                    self.assertIn(f"{row['name']} {numbers}", text, f"{language}/{entry['id']}")
                if "figures" in entry:
                    self.assertIn(words(entry["source"]["text"]), text, f"{language}/{entry['id']}")
                    self.assertEqual(len([n for rows in entry["figures"].values() for row in rows for n in row["numbers"]]),
                                     len(recipe_check.FIGURES))
                else:
                    self.assertNotIn("source", entry)
                    self.assertIn(texts["nutrition_none"][language], text)
                for weight in entry["weights"]:
                    self.assertEqual(list(weight), ["label", "amount", "unit", "origin"])
                    self.assertIn(words(f"{weight['label']} {weight['amount']} {weight['unit']} ({weight['origin']})"), text)
        english = {entry["id"]: entry for entry in site.data("en")["nutrition"]["ingredients"]}
        self.assertEqual(list(english), ["egg", "milk", "salt", "wheat-flour"])
        self.assertEqual(english["salt"], {"id": "salt", "name": "salt", "weights": []})
        self.assertEqual(english["milk"]["source"], {"text": "Source: Nordic table, food 01.001", "table": "nordic"})
        self.assertEqual(english["milk"]["figures"]["label"][0], {"name": "Energy", "numbers": [
            {"per_100g": "264", "unit": "kJ"}, {"per_100g": "63", "unit": "kcal"}]})
        self.assertEqual(english["milk"]["figures"]["label"][2], {"name": "of which saturates", "part": True,
                                                                 "numbers": [{"per_100g": "2.3", "unit": "g"}]})
        self.assertEqual(english["milk"]["weights"], [{"label": texts["nutrition_weight_dl"]["en"], "amount": "103",
                                                       "unit": "g", "origin": texts["nutrition_from_table"]["en"]}])
        # A piece weighs what is eaten of it (RF-33): 63 g × 88 % = 55.44 g.
        self.assertEqual(english["egg"]["weights"][0]["amount"], "55.44")
        self.assertEqual(english["wheat-flour"]["source"]["table"], "western")

    def test_a_food_table_that_no_figure_comes_from_has_no_credit(self):
        # AD-16: the application shows nothing of it, as the page names none (ADR 0017).
        site = self.site
        figured(site)
        self.built()
        self.assertEqual([table["id"] for table in site.data("en")["nutrition"]["tables"]], ["nordic"])
        plain = App()
        self.addCleanup(plain.close)
        code, output = plain.build()
        self.assertEqual(code, 0, output)
        self.assertEqual(plain.data("en")["nutrition"]["tables"], [])
        self.assertEqual([list(entry) for entry in plain.data("en")["nutrition"]["ingredients"]], [["id", "name", "weights"]] * 3)

    # The shopping list ----------------------------------------------------------
    def test_the_list_adds_up_from_what_the_sites_data_file_holds(self):
        # AD-17: the same content as the site's data file (ADR 0008), with what the list leaves off marked
        # by the same rule (ADR 0016) and the stores as they are (ADR 0020).
        site = self.site
        chosen(site)
        self.built()
        for language in LANGUAGES:
            data = site.data(language)
            self.assertEqual(data["list"], json.loads(site.page(f"{language}/shopping-list.json")), language)
            self.assertEqual(data["list"]["recipes"]["pannkakor"]["ingredients"], [
                {"id": "wheat-flour", "quantity": 2.5, "unit": "dl"}, {"id": "milk", "quantity": 6, "unit": "dl", "off": True},
                {"id": "salt", "off": True}], language)
            self.assertEqual([store["id"] for store in data["list"]["stores"]], ["corner-shop", "big-market"], language)
            self.assertEqual(data["list"]["stores"][0]["walk"], ["B4", "12", "3"], language)
            # A link that the application writes is a link to the list's page of the published site (ADR 0021).
            self.assertEqual(data["list_address"], f"{ADDRESS}{language}/shopping-list.html", language)
            self.assertTrue((site.out / language / "shopping-list.html").is_file())
        site.write(STORES, "# No store yet.\n")
        self.built()
        self.assertEqual(site.data("en")["list"]["stores"], [])

    # The contract page ----------------------------------------------------------
    def test_every_rule_of_the_contract_has_a_case_here(self):
        # A rule that no test names is one that the build may break unseen.
        page = (ROOT / CONTRACT).read_text(encoding="utf-8")
        defined = DEFINED.findall(page)
        self.assertGreater(len(defined), 10)
        self.assertEqual(len(defined), len(set(defined)))
        cited = set(re.findall(r"\bAD-\d+\b", Path(__file__).read_text(encoding="utf-8")))
        self.assertEqual([rule for rule in defined if rule not in cited], [])
        self.assertEqual(sorted(cited - set(defined)), [])

    def test_the_contract_page_names_the_version_and_the_texts_that_are_left_out(self):
        page = (ROOT / CONTRACT).read_text(encoding="utf-8")
        self.assertIn(f"This page describes version `{build_site.APP_VERSION}`", page)
        rule = re.search(r"^- \*\*AD-7\.\*\*.*?(?=^- \*\*AD-8\.\*\*)", page, re.S | re.M).group(0)
        named = set(re.findall(r"`(\w+?)(?:_?…)?`", rule))
        for key in [*build_site.APP_WRITTEN, *build_site.SITE_ONLY]:
            # A family of texts is named by what its keys start with, such as `figure_…`.
            self.assertTrue(key in named or any(key.startswith(f"{name}_") for name in named), key)

    def test_the_examples_on_the_contract_page_are_what_the_build_writes(self):
        examples = [json.loads(block) for block in
                    re.findall(r"^```json\n(.*?)^```", (ROOT / CONTRACT).read_text(encoding="utf-8"), re.S | re.M)]
        about, recipe, choice, ingredient = examples
        # The small collection, with what gives its recipe times and an estimate.
        site = self.site
        estimated_example(site)
        timed(site)
        self.built()
        self.assertEqual(about, held(site.app, "data.json"))
        self.assertEqual(recipe, site.recipe("en"))
        self.assertEqual(ingredient, {entry["id"]: entry for entry in site.data("en")["nutrition"]["ingredients"]}["egg"])
        other = App()
        self.addCleanup(other.close)
        chosen(other)
        code, output = other.build()
        self.assertEqual(code, 0, output)
        self.assertEqual(choice, other.recipe("en")["ingredients"])


class RepositoryAppDataTest(unittest.TestCase):
    """The data of the repository's own recipes, and the files that name its folder."""

    @classmethod
    def setUpClass(cls):
        cls.tree = Tree()
        cls.addClassCleanup(cls.tree.close)
        cls.out, cls.app, cls.plain = cls.tree.root / "site", cls.tree.root / "app", cls.tree.root / "plain"
        code, output = run(ROOT, "--out", str(cls.out), "--app", str(cls.app))
        assert code == 0, output
        code, output = run(ROOT, "--out", str(cls.plain))
        assert code == 0, output
        cls.settings = tomllib.loads((ROOT / "site.toml").read_text(encoding="utf-8"))
        cls.languages = cls.settings["languages"]
        cls.recipes = {path.name: tomllib.loads((path / "recipe.toml").read_text(encoding="utf-8"))
                       for path in sorted((ROOT / "recipes").iterdir())}

    def page(self, rel: str) -> str:
        return (self.out / rel).read_text(encoding="utf-8")

    def test_every_recipe_language_and_photo_is_there(self):
        # AD-2, AD-9, AD-18: everything is on the phone from the install (ADR 0021).
        self.assertGreaterEqual(len(self.recipes), 7)
        self.assertEqual(len(self.languages), 4)
        about = held(self.app, "data.json")
        self.assertEqual((about["version"], about["address"]), (build_site.APP_VERSION, self.settings["address"]))
        self.assertEqual([language["code"] for language in about["languages"]], self.languages)
        texts = tomllib.loads((ROOT / TEXTS).read_text(encoding="utf-8"))
        photos = sorted(f"photos/{slug}/{name}" for slug, recipe in self.recipes.items() for name in recipe.get("photos", []))
        self.assertEqual(sorted(files(self.app)), sorted([build_site.MARKER, "data.json", *(f"{code}.json" for code in self.languages), *photos]))
        for language in about["languages"]:
            code = language["code"]
            self.assertEqual((language["name"], language["title"]), (texts["language_name"][code], texts["site_title"][code]))
            data = held(self.app, f"{code}.json")
            self.assertEqual(data["language"], code)
            found = {recipe["slug"]: recipe for recipe in data["recipes"]}
            self.assertEqual(sorted(found), sorted(self.recipes), code)
            for slug, recipe in self.recipes.items():
                self.assertEqual(found[slug]["title"], recipe["title"][code], f"{code}/{slug}")
                self.assertEqual(found[slug]["photos"], recipe.get("photos", []), f"{code}/{slug}")
                self.assertEqual([step["text"] for step in found[slug]["steps"]], [step[code] for step in recipe["steps"]], f"{code}/{slug}")
                self.assertEqual(found[slug]["notes"], [note[code] for note in recipe.get("notes", [])], f"{code}/{slug}")
        for rel in photos:
            self.assertEqual((self.app / rel).read_bytes(), (ROOT / "recipes" / rel.removeprefix("photos/")).read_bytes(), rel)

    def test_the_repositorys_site_is_the_same_with_and_without_the_data(self):
        # AD-1: what Pages serves, and what a reader's browser keeps.
        self.assertEqual(files(self.out), files(self.plain))
        self.assertEqual(worker(self.out), worker(self.plain))
        self.assertGreater(len(files(self.out)), 40)

    def test_every_line_is_the_pages(self):
        # AD-11, AD-12: the lines in the page's order, each with the page's number and what it is scaled from.
        amounts = 0
        for language in self.languages:
            data = held(self.app, f"{language}.json")
            for recipe in data["recipes"]:
                slug = recipe["slug"]
                page = self.page(f"{language}/{slug}/index.html")
                found = lines(recipe)
                self.assertEqual([line["id"] for line in found], [item["id"] for item in self.recipes[slug]["ingredients"]], f"{language}/{slug}")
                self.assertEqual([(line["quantity"], line["amount"]) for line in found if "quantity" in line], scaled_from(page), f"{language}/{slug}")
                amounts += len(scaled_from(page))
                section = re.search(r'<section class="ingredients".*?</section>', page, re.S).group(0)
                self.assertEqual([words(group["heading"]) for part in recipe["ingredients"] for group in part["groups"] if "heading" in group],
                                 [Page(heading).text for heading in re.findall(r"<h3>.*?</h3>", section)], f"{language}/{slug}")
                self.assertEqual(sum(1 for part in recipe["ingredients"] if part.get("one_of")), section.count("data-one-of"), f"{language}/{slug}")
                self.assertEqual(sum(1 for line in found if line.get("optional")), section.count("data-optional"), f"{language}/{slug}")
        self.assertGreater(amounts, 100)
        # The focaccia is the recipe the choice was made for: two groups for every cook, and three toppings to choose one of.
        focaccia = {recipe["slug"]: recipe for recipe in held(self.app, "en.json")["recipes"]}["focaccia"]
        self.assertEqual([(part.get("one_of"), len(part["groups"])) for part in focaccia["ingredients"]], [(None, 2), (True, 3)])

    def test_every_step_carries_the_times_of_its_recipe_file(self):
        # AD-13, RF-39.
        timed_steps = 0
        for language in self.languages:
            for recipe in held(self.app, f"{language}.json")["recipes"]:
                steps = self.recipes[recipe["slug"]]["steps"]
                self.assertEqual([[time["minutes"] for time in step["times"]] for step in recipe["steps"]],
                                 [step.get("minutes", []) for step in steps], f"{language}/{recipe['slug']}")
                timed_steps += sum(1 for step in recipe["steps"] if step["times"])
        self.assertGreaterEqual(timed_steps, 17 * len(self.languages))
        # Twelve hours of soaking, as the pea soup's page would write a time.
        soup = {recipe["slug"]: recipe for recipe in held(self.app, "sv.json")["recipes"]}["artsoppa"]
        self.assertIn({"minutes": 720, "text": "12\u00a0h"}, [time for step in soup["steps"] for time in step["times"]])

    def test_every_estimate_is_the_pages_with_its_notice(self):
        # AD-15, ADR 0023: the same recipes have an estimate as on the site, and none has figures without the notice.
        estimates = 0
        for language in self.languages:
            for recipe in held(self.app, f"{language}.json")["recipes"]:
                page = self.page(f"{language}/{recipe['slug']}/index.html")
                where = f"{language}/{recipe['slug']}"
                self.assertEqual("estimate" in recipe, estimate(page) is not None, where)
                if "estimate" not in recipe:
                    continue
                estimates += 1
                found = recipe["estimate"]
                numbers = [number for row in [*found["label"], *found["others"]] for number in row["numbers"]]
                self.assertEqual([(n["figure"], n.get("whole_number", False), n["recipe"]) for n in numbers], figures_scaled_from(page), where)
                self.assertEqual([row["name"] for row in [*found["label"], *found["others"]]],
                                 [html.unescape(name) for name, _, _ in estimate_rows(page)], where)
                self.assertGreaterEqual(len(found["notice"]), 2, where)
                self.assertEqual(" ".join([*map(words, found["notice"]), words(found["how"])]), said_under(page), where)
        self.assertGreater(estimates, len(self.languages))

    def test_the_search_the_list_and_the_figures_are_the_sites(self):
        # AD-10, AD-16, AD-17.
        catalogue = tomllib.loads((ROOT / "catalogue/ingredients.toml").read_text(encoding="utf-8"))
        used = {entry["food"]["table"] for entry in catalogue.values() if "food" in entry}
        for language in self.languages:
            data = held(self.app, f"{language}.json")
            cards = {attrs["data-card"]: attrs for attrs in Page(self.page(f"{language}/index.html")).all("data-card")}
            self.assertEqual([recipe["slug"] for recipe in data["recipes"]], list(cards), language)
            for recipe in data["recipes"]:
                self.assertEqual(recipe["search"], cards[recipe["slug"]]["data-search"].split("\n"), f"{language}/{recipe['slug']}")
                self.assertEqual(recipe["tags"], cards[recipe["slug"]]["data-tags"].split(), f"{language}/{recipe['slug']}")
            self.assertEqual(data["list"], json.loads(self.page(f"{language}/shopping-list.json")), language)
            self.assertEqual(data["list_address"], f"{self.settings['address']}{language}/shopping-list.html", language)
            shown = entries(self.page(f"{language}/{NUTRITION}"))
            self.assertEqual([entry["id"] for entry in data["nutrition"]["ingredients"]], list(shown), language)
            self.assertEqual(sorted(shown), sorted(catalogue), language)
            for entry in data["nutrition"]["ingredients"]:
                self.assertEqual("figures" in entry, "per_100g" in catalogue[entry["id"]], f"{language}/{entry['id']}")
            self.assertEqual({table["id"] for table in data["nutrition"]["tables"]}, used, language)

    def test_the_datas_folder_is_ignored_and_pages_does_not_ask_for_it(self):
        # AD-1, ADR 0021: the folder, .gitignore and the workflows change together, and the site never waits
        # for the application.
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn(f"/{build_site.APP_OUT}/", ignored)
        # The folder the build works in, which a killed build leaves behind.
        self.assertIn(f"/{build_site.APP_OUT}.*/", ignored)
        self.assertNotEqual(build_site.APP_OUT, build_site.OUT)
        for workflow in ("pages.yml", "docs.yml"):
            text = (ROOT / ".github/workflows" / workflow).read_text(encoding="utf-8")
            self.assertNotIn("--app", text, workflow)
            self.assertNotIn(build_site.APP_OUT, text, workflow)


if __name__ == "__main__":
    unittest.main()
