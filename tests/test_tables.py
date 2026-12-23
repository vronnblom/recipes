"""Tests of the tables of cases in tests/: every table is read by the Node tests.

A rule of the site's scripts that the application writes again has its cases
in a table, a JSON file in tests/, so that both implementations are held to
the same cases (ADR 0021). A table that one side does not read holds that
side to nothing, and no failing test would show it. The application's side
does not exist yet: its tests are to be listed here beside the Node tests.
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from support import ROOT, Tree

TABLES = "tests/*.json"
# The tests of the site's scripts, which CI and the Stop hook run by this pattern.
NODE_TESTS = "tests/js/*.test.js"
# How a Node test reads a table: by its path from tests/js/, written out, so that this test can find it.
REQUIRE = re.compile(r"""require\(\s*["']\.\./([^"'/]+\.json)["']\s*\)""")


def tables(root: Path) -> list[str]:
    """The name of every table of cases."""
    return sorted(path.name for path in root.glob(TABLES))


def read_by(root: Path, pattern: str, reads: re.Pattern[str]) -> dict[str, list[str]]:
    """The tables that the test files of one implementation read, each with the files that read it."""
    found: dict[str, list[str]] = {}
    for path in sorted(root.glob(pattern)):
        for name in reads.findall(path.read_text(encoding="utf-8")):
            found.setdefault(name, []).append(path.name)
    return found


def problems(root: Path) -> list[str]:
    """What is wrong with the tables: one that no Node test reads, and a Node test that reads one that is not there."""
    names = tables(root)
    node = read_by(root, NODE_TESTS, REQUIRE)
    found = [f"tests/{name}: no test in {NODE_TESTS} reads this table" for name in names if name not in node]
    found += [f"tests/js/{reader}: reads tests/{name}, which is not there"
              for name, readers in sorted(node.items()) if name not in names for reader in readers]
    return found


class Tables(unittest.TestCase):
    def test_every_table_is_read_by_the_node_tests(self) -> None:
        self.assertEqual(problems(ROOT), [])

    def test_the_tables_are_the_ones_the_docs_name(self) -> None:
        # A new table is found by its name alone, so a page must say what it holds: the shopping list's page
        # for the list's tables and the two for a scaled recipe page, and the search's page for its own.
        pages = {
            "docs/components/shopping-list.md": [name for name in tables(ROOT) if name != "search.json"],
            "docs/components/search.md": ["search.json"],
        }
        self.assertIn("search.json", tables(ROOT))
        for page, names in pages.items():
            text = (ROOT / page).read_text(encoding="utf-8")
            for name in names:
                self.assertTrue(f"`tests/{name}`" in text, f"{page} does not name tests/{name}")

    def test_every_table_is_json_that_holds_something(self) -> None:
        self.assertGreater(len(tables(ROOT)), 2)
        for name in tables(ROOT):
            table = json.loads((ROOT / "tests" / name).read_text(encoding="utf-8"))
            self.assertIsInstance(table, (list, dict), name)
            self.assertTrue(table, f"tests/{name} is empty")

    def test_a_table_that_no_node_test_reads_is_named(self) -> None:
        tree = Tree()
        self.addCleanup(tree.close)
        tree.write("tests/numbers.json", "[]\n")
        tree.write("tests/list-links.json", "{}\n")
        tree.write("tests/forgotten.json", "[]\n")
        tree.write("tests/js/list.test.js", 'const numbers = require("../numbers.json");\nconst links = require(\'../list-links.json\');\n')
        # A file that the pattern of the Node tests does not match is not run, so what it reads is read by no test.
        tree.write("tests/js/helper.js", 'const forgotten = require("../forgotten.json");\n')
        self.assertEqual(problems(tree.root), [f"tests/forgotten.json: no test in {NODE_TESTS} reads this table"])
        # Naming a table in a comment is not reading it.
        tree.write("tests/js/other.test.js", "// tests/forgotten.json holds the cases.\n")
        self.assertEqual(len(problems(tree.root)), 1)
        tree.write("tests/js/other.test.js", 'const forgotten = require("../forgotten.json");\n')
        self.assertEqual(problems(tree.root), [])

    def test_a_node_test_that_reads_a_table_that_is_not_there_is_named(self) -> None:
        tree = Tree()
        self.addCleanup(tree.close)
        tree.write("tests/numbers.json", "[]\n")
        tree.write("tests/js/list.test.js", 'require("../numbers.json");\nrequire("../renamed.json");\n')
        self.assertEqual(problems(tree.root), ["tests/js/list.test.js: reads tests/renamed.json, which is not there"])


if __name__ == "__main__":
    unittest.main()
