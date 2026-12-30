#!/usr/bin/env python3
"""Reads the shelves of ingredients off the website of a store of S Group.

For a store of catalogue/stores.toml whose shelves are from www.s-kaupat.fi
(ADR 0020). A session runs it by the find-shelves skill:

    find_shelves.py missing prisma-sello
    find_shelves.py find ruokakerma
    find_shelves.py category prisma-sello maito-munat-ja-rasvat/kermat/ruokakermat
    find_shelves.py shelves prisma-sello cooking-cream=6414893385498,6408430014729

- missing: the ingredients that have no shelf in the store.
- find: the site's categories and products whose address has every word.
- category: the products of a category that the store has.
- shelves: the shelf of each product, and what follows for its ingredient.

It writes nothing. Which products stand for an ingredient is the session's to
choose, and where a new shelf comes in the walk is the owner's to say.

It reads what the site gives every visitor and search engine: the sitemap that
its robots.txt names, a category's page and a product's page. It never asks
the site's search at api.s-kaupat.fi, which refuses whoever does not call
itself the site's own page. It asks for one page at a time, with a pause
between two, and for at most five products of an ingredient.

Python standard library only (ADR 0006).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import tomllib
import urllib.error
import urllib.request
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://www.s-kaupat.fi"
# The address of a store's page ends with the id that the site knows the store by.
STORE = re.compile(re.escape(SITE) + r"/myymala/[^/]+/(\d+)/?")
STATE = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL)
PRODUCT = re.compile(re.escape(SITE) + r"/tuote/([^/<]+)/(\d+)")
CATEGORY = re.compile(re.escape(SITE) + r"/tuotteet/([^<]+)")
# "A few products for each ingredient" (ADR 0020).
MOST = 5
PAUSE = 0.5
SHOWN = 40


class Failure(Exception):
    """What stops the script, in words for whoever ran it."""


class Product(NamedTuple):
    ean: str
    name: str
    shelf: str | None
    floor: int | None


class SameSite(urllib.request.HTTPRedirectHandler):
    """Follows the site to another of its own pages, and to no other host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D102, ANN001, ANN201
        if not newurl.startswith(f"{SITE}/"):
            raise Failure(f"{req.full_url}: the site sends on to {newurl}, which is not a page of {SITE}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(SameSite)


def fetch(url: str) -> str:
    """A page of the site, as any visitor gets it."""
    if not url.startswith(f"{SITE}/"):
        raise Failure(f"{url}: not a page of {SITE}, and this script reads no other host")
    time.sleep(PAUSE)
    try:
        with OPENER.open(url, timeout=30) as answer:
            return answer.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise Failure(f"{url}: the site has no such page") from error
        raise Failure(f"{url}: the site refused the page ({error.code}). Do not try to get round it: ask the owner") from error
    except (urllib.error.URLError, TimeoutError) as error:
        raise Failure(f"{url}: no answer ({error}). The session's network has to allow the host") from error


def read(root: Path, name: str) -> dict:
    return tomllib.loads((root / "catalogue" / f"{name}.toml").read_text(encoding="utf-8"))


def store_of(root: Path, key: str) -> tuple[dict, str]:
    """A store's entry, and the id that the site knows it by."""
    stores = read(root, "stores")
    if key not in stores:
        raise Failure(f"{key}: no store of catalogue/stores.toml. It has: {', '.join(stores) or 'none'}")
    address = STORE.fullmatch(stores[key].get("address", ""))
    if stores[key].get("from") != "site" or address is None:
        raise Failure(f"{key}: its shelves are not from {SITE}, so none is read there (RF-36)")
    return stores[key], address[1]


def products(page: str, store: str, url: str) -> list[Product]:
    """The products a page holds for the store, in the page's order."""
    found = STATE.search(page)
    try:
        state = json.loads(found[1])["props"]["pageProps"]["apolloState"]
        rows = [value for key, value in state.items() if key.startswith("Product:") and value["storeId"] == store]
        return [Product(row["ean"], row["name"].strip(), *place(row.get("location"))) for row in rows]
    except (TypeError, KeyError, ValueError, AttributeError) as error:
        raise Failure(f"{url}: the page is not built as this script knows it. The site has changed, and the script has to follow") from error


def place(location: dict | None) -> tuple[str | None, int | None]:
    """A product's shelf and its floor. The site gives none for a product that the store does not have."""
    if not location or not location.get("aisle"):
        return None, None
    return location["aisle"].strip(), location.get("floor")


def plain(words: str) -> list[str]:
    """Words as the site writes them in an address: lower case, and no dots or rings over a letter."""
    return re.findall(r"[a-z0-9]+", words.lower().translate(str.maketrans("äöåéü", "aoaeu")))


def verdict(found: list[Product], walk: list[str]) -> str:
    """What the products' shelves say of their ingredient's (ADR 0020)."""
    shelves = list(dict.fromkeys(product.shelf for product in found if product.shelf))
    if not shelves:
        return "no shelf: the store has none of them"
    if len(shelves) > 1:
        return f"they differ ({', '.join(shelves)}): leave out what is another food, or ask the owner which one"
    if shelves[0] in walk:
        return f"{shelves[0]}, which is in the walk"
    return f"{shelves[0]}, which is NOT in the walk: ask the owner where they pass it"


def missing(root: Path, key: str) -> None:
    entry, _ = store_of(root, key)
    for ingredient, value in read(root, "ingredients").items():
        if ingredient not in entry["shelves"]:
            print(f"{ingredient}: {value['name'].get('fi', ingredient)}")


def find(words: list[str]) -> None:
    wanted = plain(" ".join(words))
    if not wanted:
        raise Failure("no word to look for")
    maps = re.findall(r"<loc>([^<]+)</loc>", fetch(f"{SITE}/sitemap_index.xml"))
    for title, part, pattern in (("Categories", "sitemap_product_categories_", CATEGORY), ("Products, of any store", "sitemap_products_", PRODUCT)):
        hits = []
        for address in maps:
            if part in address:
                for hit in pattern.finditer(fetch(address)):
                    if all(word in hit[1] for word in wanted):
                        hits.append(" ".join(reversed(hit.groups())))
        # The shortest address first: it is the plainest product, or the widest category.
        hits.sort(key=lambda hit: (len(hit), hit))
        print(f"{title}: {len(hits)}" + (f", the first {SHOWN}" if len(hits) > SHOWN else ""))
        for hit in hits[:SHOWN]:
            print(f"  {hit}")


def category(root: Path, key: str, path: str) -> None:
    _, store = store_of(root, key)
    url = f"{SITE}/tuotteet/{path.strip('/')}?storeId={store}"
    found = products(fetch(url), store, url)
    if not found:
        raise Failure(f"{path}: the store has no product there, or the site has no such category. Take its path from find")
    for product in found:
        print(f"{product.ean} {product.name}")
    # A page holds the first 24 of a category.
    print("A page holds a category's first products only: use a narrower category, or find, for another one.")


def shelves(root: Path, key: str, asked: list[str]) -> None:
    entry, store = store_of(root, key)
    known = read(root, "ingredients")
    wanted = {}
    for one in asked:
        ingredient, _, eans = one.partition("=")
        wanted[ingredient] = [ean for ean in dict.fromkeys(eans.split(",")) if ean]
        if ingredient not in known:
            raise Failure(f"{ingredient}: no ingredient of catalogue/ingredients.toml")
        if not all(re.fullmatch(r"\d+", ean) for ean in wanted[ingredient]) or not 1 <= len(wanted[ingredient]) <= MOST:
            raise Failure(f"{one}: write <ingredient>=<number>,<number> with 1 to {MOST} products' numbers (ADR 0020)")
    for ingredient, eans in wanted.items():
        found = []
        for ean in eans:
            # The site finds the product by its number, whatever name stands before it.
            url = f"{SITE}/tuote/x/{ean}?storeId={store}"
            found += [product for product in products(fetch(url), store, url) if product.ean == ean]
        print(f"{ingredient}: {verdict(found, entry['walk'])}")
        for product in found:
            floor = "" if product.floor in (None, 1) else f", floor {product.floor}"
            print(f"  {product.shelf or 'none'}{floor}  {product.ean} {product.name}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Reads the shelves of ingredients off the website of a store of S Group.")
    parser.add_argument("--root", default=None, help="repository root (default: this script's repository)")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("missing", help="the ingredients that have no shelf in the store")
    one.add_argument("store")
    one = commands.add_parser("find", help="the site's categories and products whose address has every word")
    one.add_argument("words", nargs="+")
    one = commands.add_parser("category", help="the products of a category that the store has")
    one.add_argument("store")
    one.add_argument("path", help="as find prints it, such as maito-munat-ja-rasvat/kermat")
    one = commands.add_parser("shelves", help="the shelf of each product, and what follows for its ingredient")
    one.add_argument("store")
    one.add_argument("ingredients", nargs="+", metavar="ingredient=number,number")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve() if args.root else ROOT
    try:
        if args.command == "missing":
            missing(root, args.store)
        elif args.command == "find":
            find(args.words)
        elif args.command == "category":
            category(root, args.store, args.path)
        else:
            shelves(root, args.store, args.ingredients)
    except Failure as failure:
        print(f"find_shelves: {failure}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
