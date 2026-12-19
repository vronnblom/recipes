#!/usr/bin/env python3
"""SessionStart hook: print where the work stands, so a fresh session knows its next step.

Prints the branch, each active task in docs/roadmap/status.md with the skill
to run next, the ADRs still Proposed, and the count of open backlog items.
Its output goes into the session's context. It never fails the session: on
any error it prints what it could.

Env: CLAUDE_PROJECT_DIR (the repository root; default: two folders up).
"""
from __future__ import annotations

import re
import subprocess
import sys

from hooklib import docs_check, project_root, read_input

# Status value -> skill to run next. Keep in step with docs/roadmap/status.md
# ("Status values") and the regex in tools/docs_check.toml.
NEXT = {
    "Not started": "/plan-task",
    "Planned": "/implement-task",
    "In progress": "/implement-task",
    "In review": "/review-task",
}
ACTIVE = ("Planned", "In progress", "In review", "Blocked")


def table_rows(dc, root, rel, section, first_header):
    path = root / rel
    if not path.is_file():
        return []
    md = dc.parse_markdown(path.read_text(encoding="utf-8"))
    rng = dc.section(md, section) if section else (0, len(md.raw) + 1)
    rows = []
    for line, header, body in dc.tables(md):
        if rng and rng[0] < line < rng[1] and header and header[0] == first_header:
            rows += [dict(zip(header, cells)) for _, cells in body]
    return rows


def main() -> int:
    read_input()
    root = project_root()
    out = []
    try:
        branch = subprocess.run(["git", "branch", "--show-current"], cwd=root,
                                capture_output=True, text=True).stdout.strip()
        out.append(f"Branch: {branch or '(detached)'}")
    except OSError:
        pass
    try:
        dc = docs_check(root)
        tasks = table_rows(dc, root, "docs/roadmap/status.md", "Tasks", "Task")
        active = [t for t in tasks if t.get("Status", "").startswith(ACTIVE)]
        if active:
            out.append("Active tasks (docs/roadmap/status.md):")
            for t in active:
                status = t.get("Status", "")
                skill = NEXT.get(re.sub(r" \(.*\)$", "", status))
                step = f" -> next: {skill} {t.get('Task')}" if skill else ""
                notes = f" [{t['Notes']}]" if t.get("Notes") else ""
                out.append(f"  task {t.get('Task')} {t.get('Title')}: {status}{step}{notes}")
        else:
            waiting = sum(1 for t in tasks if t.get("Status") == "Not started")
            out.append(f"No active tasks ({waiting} not started).")
        adrs = table_rows(dc, root, "docs/adr/README.md", "Index", "ADR")
        proposed = [re.sub(r"\]\(.*", "", a["ADR"]).lstrip("[") for a in adrs if a.get("Status") == "Proposed"]
        if proposed:
            out.append("ADRs still Proposed (only their Deciders accept them): " + ", ".join(proposed))
        items = table_rows(dc, root, "docs/backlog/backlog.md", None, "Item")
        open_items = [i for i in items if i.get("Status") in ("Open", "Decided")]
        if items:
            out.append(f"Backlog: {len(open_items)} open item(s) (docs/backlog/backlog.md).")
    except Exception as exc:  # the session must start even if a page is malformed
        out.append(f"(session_start: could not read the status pages: {exc})")
    out.append("Rules: AGENTS.md. Checks: /check. Status lives only in docs/roadmap/status.md.")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
