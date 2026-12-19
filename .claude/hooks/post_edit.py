#!/usr/bin/env python3
"""PostToolUse hook: check the Markdown page just edited and report problems at once.

Runs `tools/docs_check.py --files <page>` (the per-page checks only, in a
second or so). On problems it exits 2, which shows them to Claude so they are
fixed while the page is still in mind. Non-Markdown files are not checked here;
the Stop hook checks everything.

Env: CLAUDE_PROJECT_DIR (the repository root).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from hooklib import project_root, read_input


def main() -> int:
    data = read_input()
    root = project_root()
    file_path = (data.get("tool_input") or {}).get("file_path", "")
    if not file_path.endswith(".md"):
        return 0
    path = Path(file_path)
    if not path.is_absolute():
        path = root / path
    proc = subprocess.run(
        [sys.executable, str(root / "tools/docs_check.py"), "--root", str(root), "--files", str(path)],
        capture_output=True, text=True,
    )
    if proc.returncode == 1:
        print(proc.stdout.strip(), file=sys.stderr)
        return 2
    if proc.returncode != 0:
        print(f"post_edit.py: docs_check failed to run: {proc.stderr.strip()}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
