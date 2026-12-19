#!/usr/bin/env python3
"""Create a numbered record from its template and register it in its index.

Usage:
    python3 tools/scaffold.py adr "Title of the decision"
    python3 tools/scaffold.py backlog "Title of the item"
    python3 tools/scaffold.py task slug "Title of the task"

Each command takes the next free number, copies the template, fills in the
number, title and date, adds the index row and prints the new path. The
record is then yours to write; tools/docs_check.py accepts it as created.
Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return "-".join(slug.split("-")[:8]) or "untitled"


def next_number(folder: Path, width: int) -> int:
    pattern = re.compile(rf"^(\d{{{width}}})-")
    numbers = [int(m.group(1)) for p in folder.iterdir() if (m := pattern.match(p.name))] if folder.exists() else []
    return max(numbers, default=0) + 1


def append_row(index: Path, header_start: str, row: str) -> None:
    """Append row after the last row of the first table whose header starts with header_start."""
    lines = index.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        if line.startswith(header_start):
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            lines.insert(j, row)
            index.write_text("\n".join(lines) + "\n", encoding="utf-8")
            return
    raise SystemExit(f"scaffold: no table starting '{header_start}' in {index}")


def fill(template: Path, **values: str) -> str:
    text = template.read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace(key, value)
    return text


def adr(root: Path, title: str, today: str) -> Path:
    folder = root / "docs/adr"
    num = f"{next_number(folder, 4):04d}"
    path = folder / f"{num}-{slugify(title)}.md"
    path.write_text(fill(folder / "template.md", NNNN=num, **{"<Title>": title, "YYYY-MM-DD": today}), encoding="utf-8")
    append_row(folder / "README.md", "| ADR |", f"| [{num}]({path.name}) | {title} | Proposed |")
    return path


def backlog(root: Path, title: str, today: str) -> Path:
    folder = root / "docs/backlog"
    num = f"{next_number(folder / 'items', 3):03d}"
    path = folder / "items" / f"{num}-{slugify(title)}.md"
    path.write_text(fill(folder / "template.md", NNN=num, **{"<Title>": title, "YYYY-MM-DD": today}), encoding="utf-8")
    append_row(folder / "backlog.md", "| Item |", f"| {num} | [{title}](items/{path.name}) | Open |")
    return path


def task(root: Path, slug: str, title: str, today: str) -> Path:
    plans = root / "plans"
    num = f"{next_number(plans, 3):03d}"
    folder = plans / f"{num}-{slugify(slug)}"
    folder.mkdir()
    for name in ("plan.md", "log.md"):
        text = fill(plans / "templates" / name, NNN=num, **{"<Title>": title, "YYYY-MM-DD": today})
        (folder / name).write_text(text, encoding="utf-8")
    append_row(root / "docs/roadmap/status.md", "| Task |",
               f"| {num} | {title} | Not started | [plan](../../plans/{folder.name}/plan.md) | |")
    return folder / "plan.md"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--today", default=dt.date.today().isoformat())
    sub = parser.add_subparsers(dest="kind", required=True)
    sub.add_parser("adr").add_argument("title")
    sub.add_parser("backlog").add_argument("title")
    t = sub.add_parser("task")
    t.add_argument("slug")
    t.add_argument("title")
    args = parser.parse_args(argv)
    root = Path(args.root)
    if args.kind == "adr":
        path = adr(root, args.title, args.today)
    elif args.kind == "backlog":
        path = backlog(root, args.title, args.today)
    else:
        path = task(root, args.slug, args.title, args.today)
    print(path.relative_to(root).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
