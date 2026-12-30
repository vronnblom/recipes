"""Tests of the script that reads a store's shelves off its website (ADR 0020).

No test asks the site for anything: each hands the script pages written here,
built as the site builds its own, with made-up products.
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import unittest
import urllib.error
import urllib.request
from unittest import mock

from support import ROOT, Tree

import find_shelves

SITE = "https://www.s-kaupat.fi"
STORES = f"""[big-market]
name = "Big Market"
checked = 2026-12-01
from = "site"
address = "{SITE}/myymala/big-market/42"
terms_read = 2026-12-01
walk = ["B4", "12"]

[big-market.shelves]
onion = "12"

[walked]
name = "Walked"
checked = 2026-12-01
from = "walk"
walk = ["1"]

[walked.shelves]
"""
INGREDIENTS = """[onion]
name = { fi = "sipuli" }

[smoked-ham]
name = { fi = "palvikinkku" }
"""


def page(*rows: tuple) -> str:
    """A page as the site builds one: its data in a script, with each product under a key of its own."""
    state = {"ROOT_QUERY": {"total": len(rows)}}
    for ean, name, aisle, *rest in rows:
        store = rest[0] if rest else "42"
        state[f'Product:{{"id":"{ean}","storeId":"{store}"}}'] = {
            "ean": ean, "name": name, "storeId": store,
            "location": aisle and {"aisle": aisle, "floor": rest[1] if len(rest) > 1 else 1}}
    data = json.dumps({"props": {"pageProps": {"apolloState": state}}})
    return f'<html><script id="__NEXT_DATA__" type="application/json">{data}</script></html>'


def product(ean: str, *row: object) -> dict:
    return {f"{SITE}/tuote/x/{ean}?storeId=42": page((ean, *row))}


class FindShelvesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tree = Tree()
        self.addCleanup(self.tree.close)
        self.tree.write("catalogue/stores.toml", STORES)
        self.tree.write("catalogue/ingredients.toml", INGREDIENTS)

    def run_it(self, *args: str, pages: dict | None = None) -> tuple[int, str, str]:
        """The script's exit code, what it printed and what it complained of. A page that is not in `pages` fails the test."""
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(find_shelves, "fetch", side_effect=lambda url: (pages or {})[url]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = find_shelves.main(["--root", str(self.tree.root), *args])
        return code, out.getvalue(), err.getvalue()

    def test_missing_names_the_ingredients_with_no_shelf(self) -> None:
        self.assertEqual(self.run_it("missing", "big-market"), (0, "smoked-ham: palvikinkku\n", ""))

    def test_products_that_agree_give_a_shelf_of_the_walk(self) -> None:
        pages = product("1", "Ham, whole ", "B4") | product("2", "Ham, half", "B4")
        code, out, _ = self.run_it("shelves", "big-market", "smoked-ham=1,2", pages=pages)
        self.assertEqual((code, out), (0, "smoked-ham: B4, which is in the walk\n  B4  1 Ham, whole\n  B4  2 Ham, half\n"))

    def test_a_shelf_outside_the_walk_is_the_owners_to_place(self) -> None:
        out = self.run_it("shelves", "big-market", "smoked-ham=1", pages=product("1", "Ham", "30"))[1]
        self.assertIn("30, which is NOT in the walk: ask the owner", out)

    def test_products_that_differ_give_no_shelf(self) -> None:
        pages = product("1", "Ham", "B4") | product("2", "Ham, sliced", "12")
        out = self.run_it("shelves", "big-market", "smoked-ham=1,2", pages=pages)[1]
        self.assertIn("smoked-ham: they differ (B4, 12)", out)

    def test_a_product_the_store_lacks_does_not_count(self) -> None:
        pages = product("1", "Ham", "B4") | product("2", "Other ham", None)
        out = self.run_it("shelves", "big-market", "smoked-ham=1,2", pages=pages)[1]
        self.assertIn("smoked-ham: B4, which is in the walk", out)
        self.assertIn("none  2 Other ham", out)
        out = self.run_it("shelves", "big-market", "smoked-ham=2", pages=pages)[1]
        self.assertIn("smoked-ham: no shelf", out)

    def test_another_stores_shelf_is_not_read(self) -> None:
        out = self.run_it("shelves", "big-market", "smoked-ham=1", pages=product("1", "Ham", "B4", "43"))[1]
        self.assertIn("smoked-ham: no shelf", out)

    def test_another_floor_is_named(self) -> None:
        out = self.run_it("shelves", "big-market", "smoked-ham=1", pages=product("1", "Ham", "B4", "42", 2))[1]
        self.assertIn("B4, floor 2  1 Ham", out)

    def test_an_ingredient_takes_one_to_five_products(self) -> None:
        for asked in ("smoked-ham=1,2,3,4,5,6", "smoked-ham=", "smoked-ham", "smoked-ham=ham"):
            with self.subTest(asked):
                code, out, err = self.run_it("shelves", "big-market", asked)
                self.assertEqual((code, out), (1, ""))
                self.assertIn("1 to 5 products' numbers", err)

    def test_a_wrong_store_or_ingredient_is_refused_before_a_page_is_read(self) -> None:
        for args, message in ((("shelves", "big-market", "hamm=1"), "hamm: no ingredient"),
                              (("shelves", "corner-shop", "smoked-ham=1"), "corner-shop: no store"),
                              (("shelves", "walked", "smoked-ham=1"), "walked: its shelves are not from")):
            with self.subTest(args):
                code, _, err = self.run_it(*args)
                self.assertEqual(code, 1)
                self.assertIn(message, err)

    def test_a_category_lists_the_stores_products(self) -> None:
        pages = {f"{SITE}/tuotteet/liha/kinkut?storeId=42": page(("1", "Ham", None), ("2", "Not here", None, "43"))}
        code, out, _ = self.run_it("category", "big-market", "/liha/kinkut/", pages=pages)
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0], "1 Ham")
        self.assertNotIn("Not here", out)

    def test_a_category_with_nothing_in_it_says_so(self) -> None:
        code, _, err = self.run_it("category", "big-market", "lihaa", pages={f"{SITE}/tuotteet/lihaa?storeId=42": page()})
        self.assertEqual(code, 1)
        self.assertIn("lihaa: the store has no product there", err)

    def test_find_reads_the_sitemap_by_every_word(self) -> None:
        def sitemap(*addresses: str) -> str:
            return "".join(f"<url><loc>{address}</loc></url>" for address in addresses)
        pages = {
            f"{SITE}/sitemap_index.xml": sitemap(f"{SITE}/sitemap_products_0.xml", f"{SITE}/sitemap_product_categories_0.xml",
                                                 f"{SITE}/sitemap_stores_0.xml"),
            f"{SITE}/sitemap_products_0.xml": sitemap(f"{SITE}/tuote/iso-ylikypsa-kinkku/11", f"{SITE}/tuote/ylikypsa-kinkku/12",
                                                      f"{SITE}/tuote/kinkku/13"),
            f"{SITE}/sitemap_product_categories_0.xml": sitemap(f"{SITE}/tuotteet/liha/ylikypsat-kinkut",
                                                                f"{SITE}/tuotteet/liha/ylikypsa-kinkku"),
        }
        code, out, _ = self.run_it("find", "Kinkku", "ylikypsä", pages=pages)
        self.assertEqual((code, out), (0, "Categories: 1\n  liha/ylikypsa-kinkku\nProducts, of any store: 2\n"
                                          "  12 ylikypsa-kinkku\n  11 iso-ylikypsa-kinkku\n"))

    def test_a_page_built_another_way_says_so(self) -> None:
        for text in ("<html></html>", '<script id="__NEXT_DATA__">{}</script>', '<script id="__NEXT_DATA__">{</script>'):
            with self.subTest(text):
                code, _, err = self.run_it("shelves", "big-market", "smoked-ham=1", pages={f"{SITE}/tuote/x/1?storeId=42": text})
                self.assertEqual(code, 1)
                self.assertIn("The site has changed", err)

    def test_a_refusal_is_not_got_round(self) -> None:
        refusal = urllib.error.HTTPError(SITE, 403, "Forbidden", {}, io.BytesIO())
        self.addCleanup(refusal.close)
        with mock.patch.object(find_shelves, "PAUSE", 0), mock.patch.object(find_shelves.OPENER, "open", side_effect=refusal) as asked:
            with self.assertRaisesRegex(find_shelves.Failure, "refused"):
                find_shelves.fetch(f"{SITE}/tuote/x/1")
        self.assertEqual(asked.call_count, 1)
        # It asks for the address alone, and adds no header that gives it another program's name.
        self.assertEqual(asked.call_args.args, (f"{SITE}/tuote/x/1",))

    def test_no_other_host_is_asked(self) -> None:
        with mock.patch.object(find_shelves.OPENER, "open") as asked:
            for url in ("https://api.s-kaupat.fi/", "https://www.s-kaupat.fi.example.com/", "http://www.s-kaupat.fi/"):
                with self.subTest(url), self.assertRaisesRegex(find_shelves.Failure, "no other host"):
                    find_shelves.fetch(url)
        asked.assert_not_called()

    def test_a_redirect_stays_on_the_site(self) -> None:
        ask = urllib.request.Request(f"{SITE}/tuote/x/1")
        handler = find_shelves.SameSite()
        self.assertEqual(handler.redirect_request(ask, None, 301, "", {}, f"{SITE}/tuote/ham/1").full_url, f"{SITE}/tuote/ham/1")
        with self.assertRaisesRegex(find_shelves.Failure, "sends on to"):
            handler.redirect_request(ask, None, 301, "", {}, "https://example.com/")

    def test_the_repositorys_store_can_be_read(self) -> None:
        entry, store = find_shelves.store_of(ROOT, "prisma-sello")
        self.assertRegex(store, re.compile(r"^\d+$"))
        self.assertTrue(entry["walk"])


if __name__ == "__main__":
    unittest.main()
