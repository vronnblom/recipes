"""Shared helpers for the Claude Code hooks in this folder.

The hooks reuse tools/docs_check.py's Markdown parser instead of keeping a
second copy of it. Standard library only.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def project_root() -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    return Path(env).resolve() if env else Path(__file__).resolve().parents[2]


def read_input() -> dict:
    """The hook's JSON input, or {} when there is none or it is not JSON."""
    try:
        data = sys.stdin.read()
        return json.loads(data) if data.strip() else {}
    except (json.JSONDecodeError, OSError):
        return {}


def docs_check(root: Path):
    """Import tools/docs_check.py from the project root."""
    sys.path.insert(0, str(root / "tools"))
    import docs_check as module  # noqa: E402  (path set just above)
    return module


def emit(payload: dict) -> None:
    print(json.dumps(payload))
