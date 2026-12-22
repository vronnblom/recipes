"""Tests of the Claude Code hooks in .claude/hooks/, fed hook input on stdin."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import unittest

from support import Fixture

ADR1 = "docs/adr/0001-record-architecture-decisions.md"


class HookFixture(Fixture):
    def hook(self, name: str, payload: dict, path: str | None = None) -> subprocess.CompletedProcess:
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.root))
        if path is not None:
            env["PATH"] = path
        return subprocess.run([sys.executable, str(self.root / ".claude/hooks" / name)],
                              input=json.dumps(payload), capture_output=True, text=True, env=env, cwd=self.root)

    def decision(self, payload: dict) -> str | None:
        proc = self.hook("guard.py", payload)
        if not proc.stdout.strip():
            return None
        return json.loads(proc.stdout)["hookSpecificOutput"]["permissionDecision"]


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.f = HookFixture()
        self.on_branch("feature")

    def tearDown(self):
        self.f.close()

    def on_branch(self, name: str) -> None:
        # The fixture has no commits, so switch the unborn branch by name.
        self.f.git("symbolic-ref", "HEAD", f"refs/heads/{name}")

    def bash(self, command: str) -> str | None:
        return self.f.decision({"tool_name": "Bash", "tool_input": {"command": command}})

    def test_denied_commands(self):
        for command in [
            "git push --force",
            "git push -f origin feature",
            "git push --force-with-lease origin feature",
            "git push origin +feature",
            "git push origin HEAD:main",
            "FOO=1 git push origin master",
            "cd sub && git push origin main",
            "bash -c 'git push --force origin feature'",
            "git commit --no-verify -m x",
            "git commit -nm x",
            "git add -f build/out.txt",
            "git -C . add --force x",
            "env GIT_TRACE=1 git add -Af",
            "git status\ngit push --force origin feature",  # one command per line
            "git status\n  git add -f x",
            "git push \\\n  --force origin feature",  # a continued line
            "bash -lc 'git push -f'",  # -c inside a group of short flags
            "sh -ec 'git add -f x'",
            "git push --all",
            "git push --mirror origin",
        ]:
            with self.subTest(command):
                self.assertEqual(self.bash(command), "deny")

    def test_allowed_commands(self):
        for command in [
            "git push -u origin feature",
            "git status",
            "git add docs/glossary.md",
            "git commit -am 'mention --force in a message'",
            "echo git push --force",
            "python3 tools/docs_check.py",
        ]:
            with self.subTest(command):
                self.assertIsNone(self.bash(command))

    def test_plain_push_on_main_is_denied(self):
        self.on_branch("main-copy")
        self.assertIsNone(self.bash("git push"))
        self.on_branch("main")
        self.assertEqual(self.bash("git push"), "deny")
        self.assertEqual(self.bash("git push origin"), "deny")
        for command in ["git push origin HEAD", "git push -u origin HEAD", "git push origin @", "git push origin HEAD:HEAD"]:
            with self.subTest(command):
                self.assertEqual(self.bash(command), "deny")
        self.on_branch("feature")
        self.assertIsNone(self.bash("git push -u origin HEAD"))

    def test_settled_adr_edits_ask(self):
        path = str(self.f.path(ADR1))
        edit = lambda old: {"tool_name": "Edit", "tool_input": {"file_path": path, "old_string": old, "new_string": "x"}}
        self.assertIsNone(self.f.decision(edit("Accepted")))  # the Status line only
        self.assertEqual(self.f.decision(edit("## Context")), "ask")
        self.assertEqual(self.f.decision({"tool_name": "Write", "tool_input": {"file_path": path, "content": "x"}}), "ask")

    def test_settled_adr_edit_is_judged_by_its_result(self):
        path = str(self.f.path(ADR1))
        text = self.f.read(ADR1)
        status = "- **Status:** Accepted"
        superseded = "- **Status:** Superseded by [0005](0005-x.md)"
        edit = lambda **kw: self.f.decision({"tool_name": "Edit", "tool_input": {"file_path": path, **kw}})
        self.assertIsNone(edit(old_string=status, new_string=superseded))
        self.assertEqual(edit(old_string="e", new_string="E", replace_all=True), "ask")
        self.assertEqual(edit(old_string="Accepted", new_string="Accepted\n\n## Decision\nsomething else"), "ask")
        self.assertEqual(edit(old_string="Accepted", new_string=""), "ask")  # no status left
        multi = {"tool_name": "MultiEdit", "tool_input": {"file_path": path, "edits": [
            {"old_string": "Accepted", "new_string": "Withdrawn"}, {"old_string": "Withdrawn", "new_string": "Withdrawn\nmore"}]}}
        self.assertEqual(self.f.decision(multi), "ask")
        write = lambda content: self.f.decision({"tool_name": "Write", "tool_input": {"file_path": path, "content": content}})
        self.assertIsNone(write(text.replace(status, superseded)))
        self.assertEqual(write(text.replace(status, superseded) + "\nmore\n"), "ask")

    def test_proposed_adr_edits_are_free(self):
        rel = self.f.scaffold("adr", "Try a thing")
        path = str(self.f.path(rel))
        payload = {"tool_name": "Edit", "tool_input": {"file_path": path, "old_string": "## Context", "new_string": "x"}}
        self.assertIsNone(self.f.decision(payload))

    def test_bad_input_is_allowed(self):
        proc = self.f.hook("guard.py", {"tool_name": "Bash", "tool_input": {"command": "git push 'unterminated"}})
        self.assertEqual(proc.returncode, 0)


class PostEditTest(unittest.TestCase):
    def test_reports_problems_of_the_edited_page(self):
        f = HookFixture()
        try:
            f.write("docs/guides/new.md", "# New\n\nSee [x](missing.md).\n")
            proc = f.hook("post_edit.py", {"tool_name": "Write", "tool_input": {"file_path": str(f.path("docs/guides/new.md"))}})
            self.assertEqual(proc.returncode, 2)
            self.assertIn("link target does not exist", proc.stderr)
            proc = f.hook("post_edit.py", {"tool_name": "Edit", "tool_input": {"file_path": str(f.path("docs/glossary.md"))}})
            self.assertEqual(proc.returncode, 0, proc.stderr)
            proc = f.hook("post_edit.py", {"tool_name": "Edit", "tool_input": {"file_path": str(f.path("tools/scaffold.py"))}})
            self.assertEqual(proc.returncode, 0)
        finally:
            f.close()


class SessionStartTest(unittest.TestCase):
    def test_prints_active_tasks_and_proposed_adrs(self):
        f = HookFixture()
        try:
            header = "| Task | Title | Status | Plan | Notes |\n|---|---|---|---|---|\n"
            # Numbers the repository's own table does not reach: a planted task must not be taken for a real one.
            f.replace("docs/roadmap/status.md", header,
                      header + "| 901 | Add a cache | In progress (WS 1/3) | — | |\n| 902 | Later | Not started | — | |\n")
            # Planted beside the repository's own records, whatever those are.
            proposed = f.scaffold("adr", "Try a thing").split("/")[-1][:4]
            f.scaffold("backlog", "Tidy the guides")
            open_items = sum(row.endswith(("| Open |", "| Decided |")) for row in f.read("docs/backlog/backlog.md").splitlines())
            proc = f.hook("session_start.py", {"hook_event_name": "SessionStart"})
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("task 901 Add a cache: In progress (WS 1/3) -> next: /implement-task 901", proc.stdout)
            self.assertNotIn("task 902", proc.stdout)
            self.assertRegex(proc.stdout, rf"ADRs still Proposed \(only their Deciders accept them\): .*\b{proposed}\b")
            self.assertIn(f"Backlog: {open_items} open item(s)", proc.stdout)
        finally:
            f.close()


class StopCheckTest(unittest.TestCase):
    def setUp(self):
        self.f = HookFixture()
        # A fast stand-in test suite, so the hook does not run these tests again.
        for name in os.listdir(self.f.path("tests")):
            if name.endswith(".py"):
                self.f.delete(f"tests/{name}")
        self.f.write("tests/test_ok.py", "import unittest\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        pass\n")
        # The same for the tests of the site's scripts, which need Node. The cases that are about them put one back.
        shutil.rmtree(self.f.path("tests/js"))

    def tearDown(self):
        self.f.close()

    def stop(self, again: bool | None = None, path: str | None = None) -> dict:
        payload = {"hook_event_name": "Stop"}
        if again is not None:
            payload["stop_hook_active"] = again
        proc = self.f.hook("stop_check.py", payload, path)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout) if proc.stdout.strip() else {}

    def assert_bounded(self, break_tree) -> None:
        self.assertEqual(self.stop(), {})  # green, nothing to say
        for attempt in (1, 2, 3):
            break_tree(attempt)
            out = self.stop(again=attempt > 1)
            self.assertEqual(out.get("decision"), "block", out)
            self.assertIn(f"attempt {attempt} of 3", out["reason"])
            self.assertIn("link target does not exist", out["reason"])
        break_tree(4)
        self.assertIn("stopping anyway", self.stop(again=True)["systemMessage"])

    def test_blocks_a_bounded_number_of_times(self):
        self.assert_bounded(lambda n: n == 1 and self.f.append("docs/glossary.md", "\nSee [x](missing.md).\n"))

    def test_partial_fixes_do_not_reset_the_count(self):
        # Each attempt changes the tree but leaves a broken link.
        self.assert_bounded(lambda n: self.f.append("docs/glossary.md", f"\nSee [x](missing-{n}.md).\n"))

    def test_a_new_turn_resets_the_count(self):
        self.f.append("docs/glossary.md", "\nSee [x](missing.md).\n")
        for _ in range(3):
            self.stop(again=True)
        self.assertIn("attempt 1 of 3", self.stop(again=False)["reason"])

    def test_state_is_kept_in_a_worktree(self):
        # In a linked worktree .git is a file that points at the git directory.
        shutil.rmtree(self.f.path(".git"))
        gitdir = self.f.root.parent / "gitdir"
        self.f.git("init", "-q", "-b", "feature", f"--separate-git-dir={gitdir}")
        self.assertTrue(self.f.path(".git").is_file())
        self.assert_bounded(lambda n: n == 1 and self.f.append("docs/glossary.md", "\nSee [x](missing.md).\n"))
        self.assertTrue((gitdir / "claude-stop-check.json").is_file())

    def test_a_recipe_that_fails_the_check_blocks(self):
        # A stray file, so the case does not depend on which recipes the repository holds.
        self.f.write("recipes/notes.txt", "from the cookbook\n")
        out = self.stop()
        self.assertEqual(out.get("decision"), "block", out)
        self.assertIn("$ tools/recipe_check.py", out["reason"])
        self.assertIn("recipes/notes.txt:1: only recipe folders belong in recipes/", out["reason"])

    def test_a_failing_test_of_the_shopping_list_blocks(self):
        if not shutil.which("node"):
            self.skipTest("node is not installed")
        self.f.write("tests/js/ok.test.js", 'require("node:test")("fine", () => {});\n')
        self.assertEqual(self.stop(), {})
        self.f.write("tests/js/broken.test.js", 'require("node:test")("broken", () => { throw new Error("planted"); });\n')
        out = self.stop()
        self.assertEqual(out.get("decision"), "block", out)
        self.assertIn("$ node --test tests/js/broken.test.js tests/js/ok.test.js", out["reason"])
        self.assertIn("planted", out["reason"])

    def test_without_node_the_stop_goes_through_with_a_warning(self):
        # The hook can't install Node. It says what did not run, and CI runs it.
        self.f.write("tests/js/broken.test.js", 'require("node:test")("broken", () => { throw new Error("planted"); });\n')
        tools = self.f.root.parent / "bin"
        tools.mkdir()
        (tools / "git").symlink_to(shutil.which("git"))
        out = self.stop(path=str(tools))
        self.assertNotIn("decision", out)
        self.assertIn("node is not installed", out["systemMessage"])
        # A failure elsewhere still blocks, and the warning comes with it.
        self.f.append("docs/glossary.md", "\nSee [x](missing.md).\n")
        out = self.stop(path=str(tools))
        self.assertEqual(out.get("decision"), "block", out)
        self.assertIn("link target does not exist", out["reason"])
        self.assertIn("node is not installed", out["reason"])

    def test_warnings_block_as_in_ci(self):
        # The same --strict check as CI: a page overdue for review is a warning there.
        self.f.set_last_reviewed("docs/architecture.md", "2000-01-01")
        out = self.stop()
        self.assertEqual(out.get("decision"), "block", out)
        self.assertIn("last reviewed 2000-01-01", out["reason"])


if __name__ == "__main__":
    unittest.main()
