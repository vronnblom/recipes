"""Test helpers: a throw-away copy of this repository to plant faults in."""
from __future__ import annotations

import contextlib
import io
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import docs_check  # noqa: E402
import scaffold  # noqa: E402

TODAY = "2026-11-06"


def next_number(folder: str, width: int) -> str:
    """The number scaffold.py gives the next record in `folder`.

    The cases plant records beside the repository's own, so a hard-coded
    number breaks as soon as an ADR, backlog item or task is added.
    """
    return f"{scaffold.next_number(ROOT / folder, width):0{width}d}"


class Tree:
    """A temporary folder to build a repository in, with helpers to edit its files."""

    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "repo"

    def close(self) -> None:
        self._tmp.cleanup()

    def path(self, rel: str) -> Path:
        return self.root / rel

    def read(self, rel: str) -> str:
        return self.path(rel).read_text(encoding="utf-8")

    def write(self, rel: str, text: str) -> None:
        self.path(rel).parent.mkdir(parents=True, exist_ok=True)
        self.path(rel).write_text(text, encoding="utf-8")

    def append(self, rel: str, text: str) -> None:
        self.write(rel, self.read(rel) + text)

    def replace(self, rel: str, old: str, new: str) -> None:
        text = self.read(rel)
        if old not in text:
            raise AssertionError(f"fixture: {old!r} not in {rel}")
        self.write(rel, text.replace(old, new, 1))

    def set_last_reviewed(self, rel: str, date: str) -> None:
        # Whatever date the page carries: it moves each time the page is re-read.
        text, n = re.subn(r"last_reviewed: \d{4}-\d{2}-\d{2}", f"last_reviewed: {date}", self.read(rel), count=1)
        if not n:
            raise AssertionError(f"fixture: no last_reviewed marker in {rel}")
        self.write(rel, text)

    def delete(self, rel: str) -> None:
        self.path(rel).unlink()

    def rename(self, rel: str, new: str) -> None:
        self.path(rel).rename(self.path(new))


class Fixture(Tree):
    """A copy of the repository in a temporary git work tree (no commits needed)."""

    def __init__(self) -> None:
        super().__init__()
        # What Gradle writes in android/ is left behind too: a thousand files that git ignores, on a machine
        # that has built the application, and each fixture would copy them.
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns(".git", "__pycache__", ".gradle", ".kotlin", "build"))
        self.git("init", "-q", "-b", "main")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True, check=True).stdout

    def check(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = docs_check.main(["--root", str(self.root), "--today", TODAY, *args])
        return code, out.getvalue()

    def scaffold(self, *args: str) -> str:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            scaffold.main(["--root", str(self.root), "--today", TODAY, *args])
        return out.getvalue().strip()
