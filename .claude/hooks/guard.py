#!/usr/bin/env python3
"""PreToolUse hook: refuse risky git commands and ask before rewriting an Accepted ADR.

Bash: denies a force push, a push to main or master, --no-verify (and
`git commit -n`), and `git add -f`. It reads every command itself rather than
relying on a settings matcher, so it also catches git behind `VAR=x`, `env`,
`bash -c "..."` (also `bash -lc`), `&&`/`;`/`|` chains and one command per line.

Edit, Write, MultiEdit: asks before a change to an ADR that is no longer
Proposed, unless the file it would leave differs only in its Status line
(ADR 0001). It applies the edit in memory and compares the two files.

A guardrail, not a security boundary: an unusual command can get past it.
On input it cannot parse it allows the call and says so on stderr.

Env: CLAUDE_PROJECT_DIR (the repository root).
"""
from __future__ import annotations

import re
import shlex
import subprocess
import sys
from pathlib import Path

from hooklib import emit, project_root, read_input

PROTECTED = {"main", "master"}
SHELLS = {"bash", "sh", "zsh", "dash"}
ADR_RE = re.compile(r"docs/adr/\d{4}-[a-z0-9-]+\.md$")


def segments(command: str) -> list[list[str]]:
    """Split a shell command into simple commands, each a token list."""
    command = command.replace("\\\n", " ")  # a continued line is one line
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|\n")
        # shlex drops whitespace before it looks at punctuation, so a newline
        # left in whitespace joined every line into one command.
        lexer.whitespace = " \t\r"
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        return [part.split() for part in re.split(r"[;&|\n]", command) if part.strip()]
    result, current = [], []
    for tok in tokens:
        if tok and set(tok) <= set(";&|\n"):
            if current:
                result.append(current)
            current = []
        else:
            current.append(tok)
    if current:
        result.append(current)
    return result


def strip_prefix(tokens: list[str]) -> list[str]:
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tok) or tok in ("env", "command", "exec", "time", "nohup"):
            i += 1
        elif tok == "sudo":
            i += 1
            while i < len(tokens) and tokens[i].startswith("-"):
                i += 1
        else:
            break
    return tokens[i:]


def git_parts(tokens: list[str]) -> tuple[str, list[str], str | None] | None:
    """(subcommand, its arguments, -C directory) of a git command, or None."""
    if not tokens or Path(tokens[0]).name != "git":
        return None
    i, cwd = 1, None
    while i < len(tokens) and tokens[i].startswith("-"):
        if tokens[i] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace") and i + 1 < len(tokens):
            if tokens[i] == "-C":
                cwd = tokens[i + 1]
            i += 2
        else:
            i += 1
    if i >= len(tokens):
        return None
    return tokens[i], tokens[i + 1:], cwd


def short_flags(args: list[str]) -> str:
    return "".join(a[1:] for a in args if re.match(r"^-[A-Za-z]+$", a))


def current_branch(root: Path, cwd: str | None) -> str:
    where = (root / cwd) if cwd else root
    try:
        return subprocess.run(["git", "branch", "--show-current"], cwd=where,
                              capture_output=True, text=True).stdout.strip()
    except OSError:
        return ""


def check_git(sub: str, args: list[str], cwd: str | None, root: Path) -> str | None:
    if "--no-verify" in args or (sub == "commit" and "n" in short_flags(args)):
        return "skipping git hooks (--no-verify) is not allowed: fix what the hook reports"
    if sub == "add" and ("--force" in args or "f" in short_flags(args)):
        return ("git add -f is not allowed: an ignored file is ignored on purpose. "
                "If it belongs in the repository, change .gitignore and say why")
    if sub == "push":
        if any(a == "-f" or a.startswith("--force") or (a.startswith("+") and len(a) > 1) for a in args) \
                or "f" in short_flags(args):
            return "force push is not allowed: push a new commit instead"
        if "--all" in args or "--branches" in args or "--mirror" in args:
            return "pushing every branch (--all, --mirror) is not allowed: push one branch by name"
        refs = [a for a in args if not a.startswith("-")]
        targets = [r.split(":")[-1].removeprefix("refs/heads/") for r in refs[1:]]
        if any(t in PROTECTED for t in targets):
            return "pushing to main or master is not allowed: push a branch and open a pull request"
        # No refspec, or HEAD/@ as the destination, pushes the current branch.
        if (not targets or any(t in ("HEAD", "@") for t in targets)) \
                and current_branch(root, cwd) in PROTECTED:
            return "you are on main or master: create a branch, then push that"
    return None


def check_command(command: str, root: Path, depth: int = 0) -> str | None:
    for seg in segments(command):
        tokens = strip_prefix(seg)
        if not tokens:
            continue
        # -c may sit in a group of short flags: bash -lc, sh -ec.
        flag = next((i for i, t in enumerate(tokens[1:], 1) if re.match(r"^-[A-Za-z]*c[A-Za-z]*$", t)), None)
        if Path(tokens[0]).name in SHELLS and flag is not None and depth < 3:
            inner = next((t for t in tokens[flag + 1:] if not t.startswith("-")), None)
            if inner is not None:
                reason = check_command(inner, root, depth + 1)
                if reason:
                    return reason
            continue
        parts = git_parts(tokens)
        if parts:
            reason = check_git(*parts, root)
            if reason:
                return reason
    return None


STATUS_RE = re.compile(r"^- \*\*Status:\*\* (.+)$")


def status_index(lines: list[str]) -> int | None:
    return next((i for i, line in enumerate(lines) if STATUS_RE.match(line)), None)


def edited_text(tool: str, tool_input: dict, text: str) -> str | None:
    """The file the call would leave, or None when the edit cannot apply."""
    if tool == "Write":
        return tool_input.get("content", "")
    edits = tool_input.get("edits", []) if tool == "MultiEdit" else [tool_input]
    for e in edits:
        old, new = e.get("old_string", ""), e.get("new_string", "")
        if not old or old not in text:
            return None
        text = text.replace(old, new) if e.get("replace_all") else text.replace(old, new, 1)
    return text


def only_status_changed(before: str, after: str) -> bool:
    """True when the two files differ in nothing but the Status line."""
    old, new = before.splitlines(), after.splitlines()
    i = status_index(old)
    if i is None or len(old) != len(new) or not STATUS_RE.match(new[i]):
        return False
    return old[:i] == new[:i] and old[i + 1:] == new[i + 1:]


def check_edit(tool: str, tool_input: dict, root: Path) -> str | None:
    file_path = tool_input.get("file_path", "")
    path = Path(file_path)
    if not path.is_absolute():
        path = root / path
    try:
        rel = path.resolve().relative_to(root).as_posix()
    except ValueError:
        return None
    if not ADR_RE.search(rel):
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    lines = text.splitlines()
    i = status_index(lines)
    if i is None or STATUS_RE.match(lines[i]).group(1).strip() == "Proposed":
        return None
    after = edited_text(tool, tool_input, text)
    if after is not None and only_status_changed(text, after):
        return None
    return (f"{rel} is no longer Proposed. An accepted decision is never rewritten: "
            "write a new ADR that supersedes it (/adr), or add a dated Addendum that only clarifies. "
            "Allow only for a typo or a broken link")


def main() -> int:
    data = read_input()
    root = project_root()
    tool = data.get("tool_name", "")
    tool_input = data.get("tool_input") or {}
    try:
        if tool == "Bash":
            reason = check_command(tool_input.get("command", ""), root)
            if reason:
                emit({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}})
        elif tool in ("Edit", "Write", "MultiEdit"):
            reason = check_edit(tool, tool_input, root)
            if reason:
                emit({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": "ask",
                                             "permissionDecisionReason": reason}})
    except Exception as exc:  # never block work because the guard itself broke
        print(f"guard.py: could not check this call ({exc!r}); allowing it", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
