#!/usr/bin/env python3
"""Stop hook: run the full checks before Claude stops, when anything changed.

Runs `tools/docs_check.py --strict`, `tools/recipe_check.py`, when `tests/`
exists `python3 -m unittest discover -s tests`, and when `tests/js/` holds
tests `node --test` on them: the commands CI runs. It skips them when the tree
(tracked and untracked, not ignored) is the one that last passed. On failure
it blocks the stop with the failing output. It blocks at most MAX_BLOCKS stops
in a row, whether or not the tree changed in between, then lets the stop
through with a warning, so it can never loop (ADR 0003). The count starts
again when the checks pass or a new turn begins (`stop_hook_active` false).

The tests of the site's scripts need Node (ADR 0008, ADR 0012). Where Node is not installed
the hook says that they did not run, and does not block for it: nothing in the
tree can fix that, and CI runs them.

State: claude-stop-check.json in the git directory, found with
`git rev-parse --git-path` because in a worktree `.git` is a file.
Env: CLAUDE_PROJECT_DIR (the repository root).
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

from hooklib import emit, project_root, read_input

MAX_BLOCKS = 3
TAIL_LINES = 60
JS_TESTS = "tests/js/*.test.js"
NO_NODE = "node is not installed, so the tests of the site's scripts in tests/js/ did not run. CI runs them."


def tree_key(root: Path) -> str:
    files = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                           cwd=root, capture_output=True, check=True).stdout.decode().split("\0")
    digest = hashlib.sha256()
    for rel in sorted(f for f in files if f):
        path = root / rel
        digest.update(rel.encode() + b"\0")
        if path.is_file():
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def run_checks(root: Path) -> tuple[bool, str, str]:
    """Whether the checks pass, the output of those that fail, and a note on one that could not run."""
    # Each command with the words it is shown by, which leave out the interpreter's path.
    commands = [("tools/docs_check.py --strict", [sys.executable, "tools/docs_check.py", "--strict"]),
                ("tools/recipe_check.py", [sys.executable, "tools/recipe_check.py"])]
    if (root / "tests").is_dir():
        commands.append(("-m unittest discover -s tests -q", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"]))
    note = ""
    js_tests = sorted(path.relative_to(root).as_posix() for path in root.glob(JS_TESTS))
    node = shutil.which("node")
    if js_tests and node:
        # The spec reporter lists the failures again at the end, where the tail keeps them.
        commands.append((f"node --test {' '.join(js_tests)}", [node, "--test", "--test-reporter=spec", *js_tests]))
    elif js_tests:
        note = NO_NODE
    output = []
    for shown, cmd in commands:
        proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
        if proc.returncode != 0:
            text = (proc.stdout + proc.stderr).strip().splitlines()
            output.append(f"$ {shown}\n" + "\n".join(text[-TAIL_LINES:]))
    return not output, "\n\n".join(output), note


def state_path(root: Path) -> Path:
    out = subprocess.run(["git", "rev-parse", "--git-path", "claude-stop-check.json"],
                         cwd=root, capture_output=True, text=True, check=True).stdout.strip()
    return root / out  # relative to root unless git printed an absolute path


def main() -> int:
    data = read_input()
    root = project_root()
    try:
        key = tree_key(root)
        state_file = state_path(root)
    except (OSError, subprocess.CalledProcessError):
        return 0  # not a git checkout: nothing to compare against
    try:
        state = json.loads(state_file.read_text())
    except (OSError, json.JSONDecodeError):
        state = {}
    if state.get("green") == key:
        return 0
    ok, output, note = run_checks(root)
    if ok:
        state = {"green": key}
    else:
        # Count blocked stops in a row, not per tree: a partial fix changes the
        # tree, and a per-tree count let every partial fix reset the limit.
        # stop_hook_active is false on the first stop of a turn.
        again = data.get("stop_hook_active", True)
        blocks = state.get("blocks", 0) + 1 if again else 1
        state = {"green": state.get("green"), "blocks": blocks}
    try:
        state_file.write_text(json.dumps(state))
    except OSError:
        pass
    if ok:
        if note:
            emit({"systemMessage": note})
        return 0
    if note:
        output += f"\n\n{note}"
    if state["blocks"] > MAX_BLOCKS:
        emit({"systemMessage": f"Checks still fail after {MAX_BLOCKS} attempts; stopping anyway. Run /check to see them."})
        return 0
    emit({"decision": "block",
          "reason": f"The checks fail (attempt {state['blocks']} of {MAX_BLOCKS}). Fix the cause, then stop again:\n\n{output}"})
    return 0


if __name__ == "__main__":
    sys.exit(main())
