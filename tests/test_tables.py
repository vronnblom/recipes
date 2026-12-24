"""Tests of the tables of cases in tests/: every table is read by both implementations.

A rule of the site's scripts that the application writes again has its cases
in a table, a JSON file in tests/, so that both implementations are held to
the same cases (ADR 0021). A table that one side does not read holds that
side to nothing, and no failing test would show it. So the Node tests read
every table, and the application's tests in Kotlin read every table but the
ones NOT_YET names: the rules that the application does not have yet. Today
it has every one, and NOT_YET names none.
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
# The tests of the application's rules, which the application's workflow runs with Gradle.
KOTLIN_TESTS = "android/*/src/test/kotlin/**/*.kt"
# How a Kotlin test reads a table: by its name in tests/, written out in a call of table().
TABLE = re.compile(r"""\btable\(\s*"([^"/]+\.json)"\s*\)""")
# The tables that the Kotlin tests do not read yet: those of a rule that the site's script has and the
# application is still to write again. A table leaves this list in the change that writes its rule in Kotlin.
# The application has every rule today. A rule that the site gains first is named here until it is written again.
NOT_YET: tuple[str, ...] = ()


def tables(root: Path) -> list[str]:
    """The name of every table of cases."""
    return sorted(path.name for path in root.glob(TABLES))


def read_by(root: Path, pattern: str, reads: re.Pattern[str]) -> dict[str, list[str]]:
    """The tables that the test files of one implementation read, each with the files that read it."""
    found: dict[str, list[str]] = {}
    for path in sorted(root.glob(pattern)):
        for name in reads.findall(path.read_text(encoding="utf-8")):
            found.setdefault(name, []).append(path.relative_to(root).as_posix())
    return found


def problems(root: Path, not_yet: tuple[str, ...] = NOT_YET) -> list[str]:
    """What is wrong with the tables.

    A table that one side's tests do not read, a test that reads a table that is not there, and a table
    that `not_yet` still names though the Kotlin tests read it, or though it is gone.
    """
    names = tables(root)
    node = read_by(root, NODE_TESTS, REQUIRE)
    kotlin = read_by(root, KOTLIN_TESTS, TABLE)
    found = [f"tests/{name}: no test in {NODE_TESTS} reads this table" for name in names if name not in node]
    found += [f"tests/{name}: no test in {KOTLIN_TESTS} reads this table, and NOT_YET does not name it"
              for name in names if name not in kotlin and name not in not_yet]
    found += [f"{reader}: reads tests/{name}, which is not there"
              for side in (node, kotlin) for name, readers in sorted(side.items()) if name not in names
              for reader in readers]
    found += [f"tests/{name}: NOT_YET names this table, and {kotlin[name][0]} reads it"
              for name in not_yet if name in kotlin and name in names]
    found += [f"tests/{name}: NOT_YET names this table, which is not there" for name in not_yet if name not in names]
    return found


class Tables(unittest.TestCase):
    def test_every_table_is_read_by_both_implementations(self) -> None:
        self.assertEqual(problems(ROOT), [])

    def test_the_kotlin_tests_read_the_tables_of_the_rules_that_the_application_has(self) -> None:
        # problems() alone would pass with every table in NOT_YET, and with no Kotlin test at all.
        kotlin = read_by(ROOT, KOTLIN_TESTS, TABLE)
        self.assertEqual(sorted(kotlin), sorted(set(tables(ROOT)) - set(NOT_YET)))
        for name in ("numbers.json", "figures.json", "scaled-amounts.json", "scaled-figures.json", "search.json",
                     "list-added-up.json", "list-links.json", "list-stored.json", "store-dates.json"):
            self.assertIn(name, kotlin)
        # A rule is in the part without Android, and its own tests hold it to its table on a plain JVM. A test
        # of a screen may read the table too, to hold the screen to it: alone, it would hold the rule to nothing.
        for name, readers in kotlin.items():
            self.assertTrue(any(reader.startswith("android/rules/") for reader in readers), f"{name}: {readers}")
            for reader in readers:
                self.assertTrue(reader.startswith(("android/rules/", "android/app/")), reader)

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

    def planted(self) -> Tree:
        """Two tables, each read by a Node test and by a Kotlin test."""
        tree = Tree()
        self.addCleanup(tree.close)
        tree.write("tests/numbers.json", "[]\n")
        tree.write("tests/list-links.json", "{}\n")
        tree.write("tests/js/list.test.js", 'const numbers = require("../numbers.json");\nconst links = require(\'../list-links.json\');\n')
        tree.write("android/rules/src/test/kotlin/WrittenTest.kt", 'val numbers = table("numbers.json")\nval links = table( "list-links.json" )\n')
        self.assertEqual(problems(tree.root, ()), [])
        return tree

    def test_a_table_that_no_node_test_reads_is_named(self) -> None:
        tree = self.planted()
        tree.write("tests/forgotten.json", "[]\n")
        tree.write("android/rules/src/test/kotlin/ForgottenTest.kt", 'val forgotten = table("forgotten.json")\n')
        # A file that the pattern of the Node tests does not match is not run, so what it reads is read by no test.
        tree.write("tests/js/helper.js", 'const forgotten = require("../forgotten.json");\n')
        self.assertEqual(problems(tree.root, ()), [f"tests/forgotten.json: no test in {NODE_TESTS} reads this table"])
        # Naming a table in a comment is not reading it.
        tree.write("tests/js/other.test.js", "// tests/forgotten.json holds the cases.\n")
        self.assertEqual(len(problems(tree.root, ())), 1)
        tree.write("tests/js/other.test.js", 'const forgotten = require("../forgotten.json");\n')
        self.assertEqual(problems(tree.root, ()), [])

    def test_a_table_that_no_kotlin_test_reads_is_named(self) -> None:
        tree = self.planted()
        tree.write("tests/forgotten.json", "[]\n")
        tree.write("tests/js/other.test.js", 'const forgotten = require("../forgotten.json");\n')
        missing = [f"tests/forgotten.json: no test in {KOTLIN_TESTS} reads this table, and NOT_YET does not name it"]
        self.assertEqual(problems(tree.root, ()), missing)
        # Code that is no test is not run as one, and naming a table in a comment or in a text is not reading it.
        tree.write("android/rules/src/main/kotlin/Forgotten.kt", 'val forgotten = table("forgotten.json")\n')
        tree.write("android/rules/src/test/kotlin/OtherTest.kt", '// tests/forgotten.json holds the cases.\nval where = "forgotten.json"\n')
        self.assertEqual(problems(tree.root, ()), missing)
        # A table whose rule the application does not have yet is named, and then no Kotlin test needs to read it.
        self.assertEqual(problems(tree.root, ("forgotten.json",)), [])
        tree.write("android/rules/src/test/kotlin/OtherTest.kt", 'val forgotten = table("forgotten.json")\n')
        self.assertEqual(problems(tree.root, ()), [])

    def test_a_table_that_is_read_is_no_longer_one_to_wait_for(self) -> None:
        # The list of the tables that wait would otherwise only grow, and hide a test that was taken away again.
        tree = self.planted()
        self.assertEqual(problems(tree.root, ("list-links.json",)),
                         ["tests/list-links.json: NOT_YET names this table, and android/rules/src/test/kotlin/WrittenTest.kt reads it"])
        self.assertEqual(problems(tree.root, ("renamed.json",)), ["tests/renamed.json: NOT_YET names this table, which is not there"])

    def test_a_test_that_reads_a_table_that_is_not_there_is_named(self) -> None:
        tree = self.planted()
        tree.append("tests/js/list.test.js", 'require("../renamed.json");\n')
        self.assertEqual(problems(tree.root, ()), ["tests/js/list.test.js: reads tests/renamed.json, which is not there"])
        tree.append("android/rules/src/test/kotlin/WrittenTest.kt", 'val gone = table("moved.json")\n')
        self.assertEqual(problems(tree.root, ()), [
            "tests/js/list.test.js: reads tests/renamed.json, which is not there",
            "android/rules/src/test/kotlin/WrittenTest.kt: reads tests/moved.json, which is not there",
        ])


if __name__ == "__main__":
    unittest.main()
