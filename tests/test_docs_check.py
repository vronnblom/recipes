"""Tests of tools/docs_check.py and tools/scaffold.py.

Each case copies the repository, plants one fault and expects the check's
message. The repository itself must pass, so it stays an example of its own
rules.
"""
from __future__ import annotations

import contextlib
import io
import unittest

from support import ROOT, TODAY, Fixture, docs_check, next_number

ADR1 = "docs/adr/0001-record-architecture-decisions.md"
ADR2 = "docs/adr/0002-documentation-system.md"
NEXT_ADR = next_number("docs/adr", 4)
NEXT_ITEM = next_number("docs/backlog/items", 3)
NEXT_TASK = next_number("plans", 3)
TASKS_HEADER = "| Task | Title | Status | Plan | Notes |\n|---|---|---|---|---|\n"


def open_item(f: Fixture) -> str:
    """A new Open item: the cases must not depend on what the backlog holds."""
    return f.scaffold("backlog", "A new item")


def task_row(status: str, notes: str = "") -> callable:
    return lambda f: f.replace("docs/roadmap/status.md", TASKS_HEADER, TASKS_HEADER + f"| 001 | A task | {status} | — | {notes} |\n")


# (name, mutation, expected message fragment)
CASES = [
    ("broken link", lambda f: f.append("docs/glossary.md", "\nSee [x](missing.md).\n"), "link target does not exist: missing.md"),
    ("broken anchor", lambda f: f.append("docs/glossary.md", "\nSee [x](architecture.md#nowhere).\n"), "no heading for anchor #nowhere"),
    ("anchor into code", lambda f: f.append("docs/glossary.md", "\nSee [x](../tools/scaffold.py#top).\n"), "anchor into a non-Markdown file"),
    ("link leaves repo", lambda f: f.append("docs/glossary.md", "\nSee [x](../../outside.md).\n"), "link leaves the repository"),
    ("fence without language", lambda f: f.append("docs/glossary.md", "\n```\nplain\n```\n"), "code fence has no language"),
    ("unclosed fence", lambda f: f.append("docs/glossary.md", "\n```text\nnever closed\n"), "code fence is never closed"),
    ("two H1s", lambda f: f.append("docs/glossary.md", "\n# Another title\n"), "exactly one H1, found 2"),
    ("unlisted page", lambda f: f.write("docs/guides/orphan.md", "# Orphan\n"), "not listed in docs/README.md"),
    ("missing docs pointer in code", lambda f: f.append("tools/scaffold.py", "\n# see docs/nowhere.md\n"), "names a docs page that does not exist: docs/nowhere.md"),
    ("ADR gap", lambda f: (f.rename("docs/adr/0004-work-tiers.md", "docs/adr/0005-work-tiers.md")), "without gaps: expected 0004, found 0005"),
    ("ADR H1 number", lambda f: f.replace(ADR2, "# 0002.", "# 0009."), "H1 must be '# 0002. Title'"),
    ("ADR missing section", lambda f: f.replace(ADR2, "## Consequences", "## Results"), "sections must start ## Context, ## Decision, ## Consequences"),
    ("ADR stray section", lambda f: f.append(ADR2, "\n## Notes\n\nx\n"), "unexpected section '## Notes'"),
    ("ADR bad status", lambda f: f.replace(ADR2, "- **Status:** Accepted", "- **Status:** Accepted; amended by 0004"), "status must be Proposed, Accepted, Withdrawn"),
    ("ADR missing field", lambda f: f.replace(ADR2, "- **Deciders:** the repository's owner\n", ""), "missing field '- **Deciders:**'"),
    ("ADR title too long", lambda f: f.replace(ADR2, "# 0002. One home per fact", "# 0002. " + "Very long " * 10 + "one home per fact"), "the limit is 80"),
    ("ADR not indexed", lambda f: f.write(f"docs/adr/{NEXT_ADR}-new.md", f.read("docs/adr/template.md").replace("NNNN", NEXT_ADR).replace("<Title>", "New").replace("YYYY-MM-DD", TODAY)), f"ADR {NEXT_ADR} has no row in the index"),
    ("ADR index title", lambda f: f.replace("docs/adr/README.md", "| One home per fact, checked", "| One home per fact, enforced"), "index title"),
    ("ADR index orphan", lambda f: f.append("docs/adr/README.md", "| [9999](9999-ghost.md) | Ghost | Accepted |\n"), "index lists ADR 9999, which has no file"),
    ("ADR one-sided supersession", lambda f: f.replace(ADR1, "- **Status:** Accepted", "- **Status:** Superseded by [0002](0002-documentation-system.md)"), "must list ADR 0001 under Supersedes"),
    ("backlog not indexed", lambda f: f.write(f"docs/backlog/items/{NEXT_ITEM}-more.md", f"# {NEXT_ITEM}. More\n\n- **Status:** Open\n- **Closed:** none\n"), f"backlog item {NEXT_ITEM} has no row in the index"),
    ("backlog status mismatch", lambda f: f.replace(open_item(f), "- **Status:** Open\n- **Closed:** none", "- **Status:** Done\n- **Closed:** 2026-11-06"), "index status 'Open' differs from the item's 'Done'"),
    ("backlog closed while open", lambda f: f.replace(open_item(f), "- **Closed:** none", "- **Closed:** 2026-11-06"), "has 'Closed: none'"),
    ("status value", task_row("Halfway"), "status 'Halfway' is not a status value"),
    ("status notes too long", task_row("Planned", "x" * 201), "Notes cell is 201 characters"),
    ("plan without workstages", lambda f: (f.write("plans/001-thing/plan.md", "# Plan\n"), f.write("plans/001-thing/log.md", "# Log\n")), "needs a '## Workstages' table"),
    ("vocabulary", lambda f: f.append("docs/guides/add-a-check.md", "\nOpen a ticket for it.\n"), "'ticket' is listed under Never say"),
    ("CLAUDE.md over budget", lambda f: f.append("CLAUDE.md", "\n" + "- filler\n" * 40), "the budget is 60"),
    ("status heading in agent file", lambda f: f.append("AGENTS.md", "\n## Status\n\nWS 3 merged.\n"), "agent files hold no 'Status' section"),
    ("process citation in code", lambda f: f.append("tools/scaffold.py", "\n# as decided in plans/007-cache/plan.md\n"), "cites the process record plans/007-cache/plan.md"),
    ("unknown principle", lambda f: f.append("docs/glossary.md", "\nThis follows P-99.\n"), "cites principle P-99, which is not defined"),
    ("unknown DoD item", lambda f: f.append("docs/glossary.md", "\nSee DOD-42.\n"), "cites Definition of Done item DOD-42"),
    ("unknown recipe format rule", lambda f: f.append("docs/glossary.md", "\nSee RF-99.\n"), "cites recipe format rule RF-99, which is not defined"),
    ("unknown application data rule", lambda f: f.append("docs/glossary.md", "\nSee AD-99.\n"), "cites application data rule AD-99, which is not defined"),
    ("unknown ADR", lambda f: f.append("docs/glossary.md", "\nSee ADR 0099.\n"), "cites ADR 0099, which is not defined"),
    ("unknown backlog item", lambda f: f.append("docs/glossary.md", "\nSee backlog item 077.\n"), "cites backlog item 077"),
    ("unlisted top-level entry", lambda f: f.write("scripts/run.sh", "echo hi\n"), "no row for the top-level entry `scripts`"),
    ("undocumented tool", lambda f: f.write("tools/extra.py", "print('x')\n"), "tool: `tools/extra.py` is not named in docs/architecture.md"),
    ("undocumented skill", lambda f: f.write(".claude/skills/new/SKILL.md", "---\nname: brand-new\ndescription: x\n---\n\n# New\n"), "skill: `brand-new` is not named"),
    ("undocumented unit", lambda f: f.append("catalogue/units.toml", "\n[cup]\ndimension = \"volume\"\n"), "unit: `cup` is not named in docs/reference/recipe-format.md"),
    ("undocumented food table", lambda f: f.append("catalogue/food-tables.toml", "\n[fineli]\nname = \"Fineli\"\n"),
     "food table: `fineli` is not named in docs/reference/recipe-format.md"),
    ("undocumented site text", lambda f: f.append("site/texts.toml", "\n[greeting]\nsv = \"Hej\"\n"), "site text: `greeting` is not named in docs/components/build-script.md"),
    ("impossible review date", lambda f: f.set_last_reviewed("docs/architecture.md", "2026-02-30"), "docs/architecture.md:1: last_reviewed 2026-02-30 is not a real date"),
    ("undocumented setting", lambda f: f.append("tools/docs_check.toml", "\n[mystery]\nx = 1\n"), "checker setting: `mystery` is not named"),
]


class DocsCheckTest(unittest.TestCase):
    def test_repository_passes(self):
        code, out = run_check("--root", str(ROOT), "--today", TODAY, "--strict")
        self.assertEqual(code, 0, out)

    def test_planted_faults(self):
        for name, mutate, expected in CASES:
            with self.subTest(name):
                f = Fixture()
                try:
                    code, out = f.check()
                    self.assertEqual(code, 0, f"fixture does not pass before the mutation:\n{out}")
                    mutate(f)
                    code, out = f.check()
                    self.assertEqual(code, 1, out)
                    self.assertIn(expected, out)
                finally:
                    f.close()

    def test_a_subagent_worktree_is_not_read(self):
        # Claude Code keeps a subagent's worktree under .claude/worktrees/. Copied without its
        # .git file it is a plain folder with a second set of pages, which are not this repository's.
        f = Fixture()
        try:
            f.write(".claude/worktrees/agent-1/docs/orphan.md", "# Orphan\n\nSee [x](missing.md).\n")
            code, out = f.check()
            self.assertEqual(code, 0, out)
        finally:
            f.close()

    def test_link_to_ignored_path(self):
        f = Fixture()
        try:
            f.write("local/notes.md", "# Notes\n")  # /local/ is in .gitignore
            f.append("docs/glossary.md", "\nSee [notes](../local/notes.md).\n")
            code, out = f.check()
            self.assertEqual(code, 1, out)
            self.assertIn("link to an ignored path", out)
        finally:
            f.close()

    def test_freshness_is_a_warning_unless_strict(self):
        f = Fixture()
        try:
            out = run_check("--root", str(f.root), "--today", "2030-01-01")
            self.assertEqual(out[0], 0, out[1])
            self.assertIn("warning: last reviewed 20", out[1])
            code, text = run_check("--root", str(f.root), "--today", "2030-01-01", "--strict")
            self.assertEqual(code, 1, text)
        finally:
            f.close()

    def test_files_mode_checks_only_the_page(self):
        f = Fixture()
        try:
            f.write("docs/guides/orphan.md", "# Orphan\n\nSee [x](missing.md).\n")
            code, out = f.check("--files", str(f.path("docs/guides/orphan.md")))
            self.assertEqual(code, 1, out)
            self.assertIn("link target does not exist", out)
            self.assertNotIn("not listed in", out)  # a whole-repo check
            code, out = f.check("--files", str(f.path("docs/glossary.md")))
            self.assertEqual(code, 0, out)
        finally:
            f.close()

    def test_internal_error_exits_2(self):
        f = Fixture()
        try:
            # A status regex that does not compile is the checker's failure, not the docs'.
            f.replace("tools/docs_check.toml", "values = '^(Not started", "values = '^((Not started")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code, out = f.check()
            self.assertEqual(code, 2, out)
            self.assertIn("internal error", err.getvalue())
        finally:
            f.close()

    def test_impossible_today_exits_2(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code, out = run_check("--root", str(ROOT), "--today", "2026-02-30")
        self.assertEqual(code, 2, out)
        self.assertIn("internal error", err.getvalue())

    def test_output_is_sorted_and_summarised(self):
        f = Fixture()
        try:
            f.append("docs/glossary.md", "\nSee [x](b.md) and [y](a.md).\n")
            f.append("CONTRIBUTING.md", "\nSee [z](missing.md).\n")
            code, out = f.check()
            lines = out.strip().splitlines()
            self.assertEqual(lines, sorted(lines[:-1]) + [lines[-1]])
            self.assertEqual(lines[-1], "docs_check: 3 error(s), 0 warning(s)")
        finally:
            f.close()


class SlugTest(unittest.TestCase):
    def test_github_slugs(self):
        md = docs_check.parse_markdown("# Title\n## Which page owns what\n## `code` and *em*\n## Repeat\n## Repeat\n")
        self.assertEqual(docs_check.slugs(md), {"title", "which-page-owns-what", "code-and-em", "repeat", "repeat-1"})

    def test_fenced_headings_are_not_headings(self):
        md = docs_check.parse_markdown("# Title\n```text\n# not a heading\n```\n")
        self.assertEqual(docs_check.slugs(md), {"title"})


class ParseTest(unittest.TestCase):
    def test_fence_inside_a_comment_is_not_a_fence(self):
        md = docs_check.parse_markdown("# T\n<!--\n```text\nx\n```\n-->\n<!--\n```\n-->\n## After\n[bad](nope.md)\n")
        self.assertEqual([h[2] for h in md.headings], ["T", "After"])
        self.assertEqual(md.fences, [])
        self.assertIsNone(md.unclosed_fence)
        self.assertEqual(docs_check.links(md), [(11, "nope.md")])

    def test_closing_hashes_need_a_space_before_them(self):
        md = docs_check.parse_markdown("# Using C#\n## Closed ##\n### F# and C# #\n")
        self.assertEqual([h[2] for h in md.headings], ["Using C#", "Closed", "F# and C#"])
        self.assertEqual(docs_check.slugs(md), {"using-c", "closed", "f-and-c"})


class ScaffoldTest(unittest.TestCase):
    def test_new_records_pass_as_created(self):
        f = Fixture()
        try:
            self.assertEqual(f.scaffold("adr", "Use a cache"), f"docs/adr/{NEXT_ADR}-use-a-cache.md")
            self.assertEqual(f.scaffold("backlog", "Tidy the guides"), f"docs/backlog/items/{NEXT_ITEM}-tidy-the-guides.md")
            self.assertEqual(f.scaffold("task", "cache", "Add a cache"), f"plans/{NEXT_TASK}-cache/plan.md")
            code, out = f.check()
            self.assertEqual(code, 0, out)
            self.assertIn(f"| [{NEXT_ADR}]({NEXT_ADR}-use-a-cache.md) | Use a cache | Proposed |", f.read("docs/adr/README.md"))
            self.assertIn(f"| {NEXT_TASK} | Add a cache | Not started |", f.read("docs/roadmap/status.md"))
        finally:
            f.close()


def run_check(*args: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = docs_check.main(list(args))
    return code, out.getvalue()


if __name__ == "__main__":
    unittest.main()
