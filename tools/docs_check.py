#!/usr/bin/env python3
"""Check the repository's documentation against its own rules.

Usage:
    python3 tools/docs_check.py [--strict] [--root DIR] [--today YYYY-MM-DD]
    python3 tools/docs_check.py --files PATH [PATH ...]

The checks and their configuration are described in
docs/components/docs-checker.md; the output format and exit codes are a
contract, docs/reference/docs-check-output.md.

Standard library only (Python 3.11+): it runs in CI, in the Claude Code
hooks and on a bare machine without installing anything.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import os
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

CONFIG_PATH = "tools/docs_check.toml"

# --------------------------------------------------------------------------
# Problems


@dataclass(order=True)
class Problem:
    path: str
    line: int
    message: str
    warning: bool = False

    def render(self) -> str:
        kind = "warning: " if self.warning else ""
        return f"{self.path}:{self.line}: {kind}{self.message}"


@dataclass
class Report:
    problems: list[Problem] = field(default_factory=list)

    def error(self, path: str, line: int, message: str) -> None:
        self.problems.append(Problem(path, line, message))

    def warn(self, path: str, line: int, message: str) -> None:
        self.problems.append(Problem(path, line, message, warning=True))


# --------------------------------------------------------------------------
# Repository access


class Repo:
    def __init__(self, root: Path, config: dict):
        self.root = root
        self.config = config
        self.git = (root / ".git").exists() and _git_available()
        self.files = sorted(self._list_files())
        self._text: dict[str, str | None] = {}

    def _list_files(self) -> list[str]:
        if self.git:
            out = subprocess.run(
                ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                cwd=self.root, capture_output=True, check=True,
            ).stdout.decode()
            # A file deleted in the work tree but still in the index is not a file.
            return [p for p in out.split("\0") if p and (self.root / p).is_file()]
        found = []
        for dirpath, dirnames, filenames in os.walk(self.root):
            dirnames[:] = [d for d in dirnames if d != ".git"]
            for name in filenames:
                rel = os.path.relpath(os.path.join(dirpath, name), self.root)
                found.append(rel.replace(os.sep, "/"))
        return found

    def text(self, rel: str) -> str | None:
        if rel not in self._text:
            try:
                self._text[rel] = (self.root / rel).read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                self._text[rel] = None
        return self._text[rel]

    def markdown(self) -> list[str]:
        return [f for f in self.files if f.endswith(".md")]

    def ignored(self, paths: list[str]) -> set[str]:
        """The subset of repo-relative paths that git ignores."""
        if not self.git or not paths:
            return set()
        proc = subprocess.run(
            ["git", "check-ignore", "--no-index", "--stdin", "-z"],
            cwd=self.root, input="\0".join(paths).encode(), capture_output=True,
        )
        return {p for p in proc.stdout.decode().split("\0") if p}


def _git_available() -> bool:
    try:
        subprocess.run(["git", "--version"], capture_output=True, check=True)
        return True
    except (OSError, subprocess.CalledProcessError):
        return False


def matches(rel: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(rel, p) for p in patterns)


# --------------------------------------------------------------------------
# Markdown parsing

FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
# A closing run of # counts only after a space, as on GitHub: "# C#" keeps its #.
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)(?:\s+#+)?\s*$")
LINK_RE = re.compile(r"(?<!!)\[(?:[^\]\[]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
IMAGE_RE = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)>?")
REFDEF_RE = re.compile(r"^\s{0,3}\[[^\]]+\]:\s+<?(\S+?)>?(?:\s+\"[^\"]*\")?\s*$")
CODESPAN_RE = re.compile(r"(`+)(.+?)\1")


@dataclass
class Line:
    number: int
    text: str  # prose text with code spans blanked; "" inside fences


@dataclass
class Markdown:
    lines: list[Line]
    headings: list[tuple[int, int, str]]  # (line, level, text)
    fences: list[tuple[int, str]]  # (line, info string) of each opening fence
    unclosed_fence: int | None
    raw: list[str]


def strip_codespans(text: str) -> str:
    return CODESPAN_RE.sub(lambda m: " " * len(m.group(0)), text)


def parse_markdown(text: str) -> Markdown:
    raw = text.splitlines()
    lines: list[Line] = []
    headings: list[tuple[int, int, str]] = []
    fences: list[tuple[int, str]] = []
    fence: tuple[str, int, int] | None = None  # (char, length, start line)
    in_front_matter = bool(raw) and raw[0].strip() == "---"
    in_comment = False
    for idx, line in enumerate(raw, start=1):
        if in_front_matter:
            if idx > 1 and line.strip() == "---":
                in_front_matter = False
            lines.append(Line(idx, ""))
            continue
        m = FENCE_RE.match(line)
        if fence is not None:
            if m and m.group(2)[0] == fence[0] and len(m.group(2)) >= fence[1] and not m.group(3).strip():
                fence = None
            lines.append(Line(idx, ""))
            continue
        # HTML comments (front-matter-like metadata) are not prose. They are
        # tested before fences open: a ``` inside a comment is not a fence, and
        # treating it as one swallowed the closing --> and the rest of the page.
        if in_comment:
            if "-->" in line:
                in_comment = False
            lines.append(Line(idx, ""))
            continue
        if line.lstrip().startswith("<!--"):
            if "-->" not in line:
                in_comment = True
            lines.append(Line(idx, ""))
            continue
        if m and (m.group(2)[0] == "~" or "`" not in m.group(3)):
            fence = (m.group(2)[0], len(m.group(2)), idx)
            fences.append((idx, m.group(3).strip()))
            lines.append(Line(idx, ""))
            continue
        prose = strip_codespans(line)
        hm = HEADING_RE.match(line)
        if hm:
            headings.append((idx, len(hm.group(1)), hm.group(2)))
        lines.append(Line(idx, prose))
    return Markdown(lines, headings, fences, fence[2] if fence else None, raw)


def heading_plain(text: str) -> str:
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # links -> their text
    text = text.replace("`", "").replace("*", "")
    return text


def slugs(md: Markdown) -> set[str]:
    """Anchors GitHub generates for the headings of a page."""
    seen: dict[str, int] = {}
    result = set()
    for _, _, text in md.headings:
        base = re.sub(r"[^\w\- ]", "", heading_plain(text).strip().lower()).replace(" ", "-")
        n = seen.get(base, 0)
        result.add(base if n == 0 else f"{base}-{n}")
        seen[base] = n + 1
    return result


def links(md: Markdown) -> list[tuple[int, str]]:
    found = []
    for line in md.lines:
        if not line.text:
            continue
        for m in LINK_RE.finditer(line.text):
            found.append((line.number, m.group(1)))
        for m in IMAGE_RE.finditer(line.text):
            found.append((line.number, m.group(1)))
        rm = REFDEF_RE.match(line.text)
        if rm:
            found.append((line.number, rm.group(1)))
    return found


def tables(md: Markdown) -> list[tuple[int, list[str], list[tuple[int, list[str]]]]]:
    """Each table as (header line, header cells, [(line, cells)])."""
    result = []
    raw = md.raw
    i = 0
    while i < len(raw):
        if md.lines[i].text and raw[i].lstrip().startswith("|") and i + 1 < len(raw) \
                and re.match(r"^\s*\|?\s*:?-{3,}", raw[i + 1]):
            header = split_row(raw[i])
            rows = []
            j = i + 2
            while j < len(raw) and raw[j].lstrip().startswith("|"):
                rows.append((j + 1, split_row(raw[j])))
                j += 1
            result.append((i + 1, header, rows))
            i = j
        else:
            i += 1
    return result


def split_row(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    # A pipe inside a code span does not split cells.
    cells, buf, in_code = [], "", False
    for ch in body:
        if ch == "`":
            in_code = not in_code
        if ch == "|" and not in_code:
            cells.append(buf.strip())
            buf = ""
        else:
            buf += ch
    cells.append(buf.strip())
    return cells


def section(md: Markdown, title: str) -> tuple[int, int] | None:
    """Line range (start, end exclusive) of the H2 section named title."""
    for i, (line, level, text) in enumerate(md.headings):
        if level == 2 and heading_plain(text).strip() == title:
            end = len(md.raw) + 1
            for line2, level2, _ in md.headings[i + 1:]:
                if level2 <= 2:
                    end = line2
                    break
            return line, end
    return None


# --------------------------------------------------------------------------
# Checks


class Checker:
    def __init__(self, repo: Repo, today: dt.date, report: Report):
        self.repo = repo
        self.cfg = repo.config
        self.today = today
        self.r = report
        self._md: dict[str, Markdown] = {}

    def md(self, rel: str) -> Markdown | None:
        if rel not in self._md:
            text = self.repo.text(rel)
            if text is None:
                return None
            self._md[rel] = parse_markdown(text)
        return self._md[rel]

    def scanned(self, rel: str) -> bool:
        return not matches(rel, self.cfg.get("scan", {}).get("exclude", []))

    def is_template(self, rel: str) -> bool:
        return matches(rel, self.cfg.get("templates", []))

    # 1. Markdown hygiene --------------------------------------------------
    def hygiene(self, rel: str) -> None:
        md = self.md(rel)
        if md is None:
            return
        if md.unclosed_fence is not None:
            self.r.error(rel, md.unclosed_fence, "code fence is never closed")
        for line, info in md.fences:
            if not info:
                self.r.error(rel, line, "code fence has no language (use `text` for plain text)")
        if matches(rel, self.cfg.get("hygiene", {}).get("no_h1_ok", [])):
            return
        h1 = [line for line, level, _ in md.headings if level == 1]
        if len(h1) != 1:
            where = h1[1] if len(h1) > 1 else 1
            self.r.error(rel, where, f"page must have exactly one H1, found {len(h1)}")

    # 2. Links ------------------------------------------------------------
    def links(self, rel: str) -> list[tuple[str, int, str]]:
        """Check one page's links; return (target, line, rel) for the ignored-path check."""
        md = self.md(rel)
        if md is None or self.is_template(rel):
            return []
        frozen = matches(rel, self.cfg.get("frozen", []))
        report = self.r.warn if frozen else self.r.error
        out = []
        for line, target in links(md):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                continue  # http:, https:, mailto: ... are not fetched
            path_part, _, anchor = target.partition("#")
            if path_part:
                resolved = os.path.normpath(os.path.join(os.path.dirname(rel), path_part)).replace(os.sep, "/")
                if resolved.startswith(".."):
                    report(rel, line, f"link leaves the repository: {target}")
                    continue
                full = self.repo.root / resolved
                if not full.exists():
                    report(rel, line, f"link target does not exist: {target}")
                    continue
                out.append((resolved, line, rel))
            else:
                resolved = rel
            if anchor:
                if not resolved.endswith(".md"):
                    report(rel, line, f"anchor into a non-Markdown file: {target}")
                    continue
                other = self.md(resolved)
                if other is not None and anchor not in slugs(other):
                    report(rel, line, f"no heading for anchor #{anchor} in {resolved}")
        return out

    def ignored_targets(self, targets: list[tuple[str, int, str]]) -> None:
        ignored = self.repo.ignored(sorted({t for t, _, _ in targets}))
        for target, line, rel in targets:
            if target in ignored:
                self.r.error(rel, line, f"link to an ignored path, which a fresh clone lacks: {target}")

    def code_pointers(self, rel: str) -> None:
        """docs/... pages named in non-Markdown files must exist."""
        if rel.endswith(".md") or not self.scanned(rel):
            return
        text = self.repo.text(rel)
        if text is None:
            return
        for n, line in enumerate(text.splitlines(), start=1):
            for m in re.finditer(r"(?<![\w/.-])(docs/[\w./-]*\.md)", line):
                if not (self.repo.root / m.group(1)).is_file():
                    self.r.error(rel, n, f"names a docs page that does not exist: {m.group(1)}")

    # 3. Map coverage -------------------------------------------------------
    def map_coverage(self) -> None:
        cfg = self.cfg.get("map", {})
        docs = cfg.get("root", "docs")
        index_names = cfg.get("index_names", ["README.md"])
        linked: set[str] = set()
        for rel in self.repo.markdown():
            if rel.startswith(docs + "/") and os.path.basename(rel) in index_names:
                md = self.md(rel)
                for _, target in links(md) if md else []:
                    path_part = target.partition("#")[0]
                    if path_part and not re.match(r"^[a-z]+:", path_part):
                        resolved = os.path.normpath(os.path.join(os.path.dirname(rel), path_part))
                        linked.add(resolved.replace(os.sep, "/"))
        for rel in self.repo.files:
            if not rel.startswith(docs + "/") or rel == f"{docs}/README.md":
                continue
            if rel not in linked and os.path.dirname(rel) not in linked:
                self.r.error(rel, 1, f"not listed in {docs}/README.md or in an index of its folder")

    # 4. ADRs -------------------------------------------------------------
    ADR_FILE = re.compile(r"^(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
    ADR_STATUS = re.compile(r"^(Proposed|Accepted|Withdrawn|Superseded by \[(\d{4})\]\((\d{4}-[a-z0-9-]+\.md)\))$")
    ADR_FIELDS = ("Status", "Date", "Deciders", "Supersedes")

    def adrs(self) -> None:
        cfg = self.cfg.get("adr", {})
        folder = cfg.get("dir", "docs/adr")
        index = f"{folder}/README.md"
        files = [f for f in self.repo.files if os.path.dirname(f) == folder and f.endswith(".md")]
        if not files:
            return
        records = {}
        for rel in files:
            name = os.path.basename(rel)
            if name in ("README.md", "template.md"):
                continue
            m = self.ADR_FILE.match(name)
            if not m:
                self.r.error(rel, 1, "ADR file name must be NNNN-kebab-title.md")
                continue
            rec = self.adr_record(rel, m.group(1), cfg)
            if rec:
                records[m.group(1)] = rec
        numbers = sorted(int(n) for n in records)
        for expected, actual in enumerate(numbers, start=1):
            if expected != actual:
                self.r.error(folder, 1, f"ADR numbers must run from 0001 without gaps: expected {expected:04d}, found {actual:04d}")
                break
        # Supersession is mutual once the new ADR is accepted.
        for num, rec in records.items():
            sup = rec["superseded_by"]
            if sup:
                other = records.get(sup)
                if other is None:
                    self.r.error(rec["path"], rec["status_line"], f"superseded by ADR {sup}, which does not exist")
                elif num not in other["supersedes"]:
                    self.r.error(other["path"], other["supersedes_line"], f"must list ADR {num} under Supersedes")
            for old in rec["supersedes"]:
                target = records.get(old)
                if target is None:
                    self.r.error(rec["path"], rec["supersedes_line"], f"supersedes ADR {old}, which does not exist")
                elif rec["status"] == "Accepted" and target["superseded_by"] != num:
                    self.r.error(target["path"], target["status_line"], f"status must be 'Superseded by [{num}]({os.path.basename(rec['path'])})'")
        self.adr_index(index, records)

    def adr_record(self, rel: str, num: str, cfg: dict) -> dict | None:
        md = self.md(rel)
        if md is None:
            return None
        h1 = [(line, text) for line, level, text in md.headings if level == 1]
        title = ""
        if h1:
            hm = re.match(r"^(\d{4})\. (.+)$", h1[0][1])
            if not hm or hm.group(1) != num:
                self.r.error(rel, h1[0][0], f"H1 must be '# {num}. Title'")
            else:
                title = hm.group(2)
                limit = cfg.get("max_title", 80)
                if len(title) > limit:
                    self.r.error(rel, h1[0][0], f"ADR title is {len(title)} characters; the limit is {limit}")
        fields = {}
        for line in md.lines:
            fm = re.match(r"^- \*\*(\w+):\*\* (.*)$", md.raw[line.number - 1])
            if fm and fm.group(1) in self.ADR_FIELDS and fm.group(1) not in fields:
                fields[fm.group(1)] = (line.number, fm.group(2).strip())
        for name in self.ADR_FIELDS:
            if name not in fields:
                self.r.error(rel, 1, f"missing field '- **{name}:**'")
        status_line, status = fields.get("Status", (1, ""))
        superseded_by = None
        sm = self.ADR_STATUS.match(status)
        if "Status" in fields and not sm:
            self.r.error(rel, status_line, f"status must be Proposed, Accepted, Withdrawn or 'Superseded by [NNNN](NNNN-title.md)', not '{status}'")
        elif sm and sm.group(2):
            superseded_by = sm.group(2)
            if not sm.group(3).startswith(sm.group(2)):
                self.r.error(rel, status_line, "superseded-by link text and target name different ADRs")
        if "Date" in fields and not re.match(r"^\d{4}-\d{2}-\d{2}$", fields["Date"][1]):
            self.r.error(rel, fields["Date"][0], "date must be YYYY-MM-DD")
        sup_line, sup_text = fields.get("Supersedes", (1, "none"))
        supersedes = [] if sup_text == "none" else re.findall(r"\[(\d{4})\]\(\1-[a-z0-9-]+\.md\)", sup_text)
        if sup_text != "none" and not supersedes:
            self.r.error(rel, sup_line, "Supersedes must be 'none' or links like [0003](0003-title.md)")
        self.adr_sections(rel, md)
        return {
            "path": rel, "title": title, "status": status, "status_line": status_line,
            "superseded_by": superseded_by, "supersedes": supersedes, "supersedes_line": sup_line,
        }

    def adr_sections(self, rel: str, md: Markdown) -> None:
        h2 = [(line, heading_plain(text).strip()) for line, level, text in md.headings if level == 2]
        names = [name for _, name in h2]
        required = ["Context", "Decision", "Consequences"]
        if names[:3] != required:
            self.r.error(rel, h2[0][0] if h2 else 1, "sections must start ## Context, ## Decision, ## Consequences, in that order")
            return
        seen_alt = False
        for line, name in h2[3:]:
            if name == "Alternatives" and not seen_alt:
                seen_alt = True
            elif re.match(r"^Addendum \d{4}-\d{2}-\d{2}$", name):
                seen_alt = True  # Alternatives may not follow an addendum
            else:
                self.r.error(rel, line, f"unexpected section '## {name}' (allowed after Consequences: Alternatives, Addendum YYYY-MM-DD)")

    def adr_index(self, index: str, records: dict) -> None:
        md = self.md(index)
        if md is None:
            self.r.error(index, 1, "ADR index is missing")
            return
        rows: dict[str, tuple[int, list[str]]] = {}
        for _, header, body in tables(md):
            if header[:3] == ["ADR", "Title", "Status"]:
                for line, cells in body:
                    m = re.match(r"^\[(\d{4})\]\((\1-[a-z0-9-]+\.md)\)$", cells[0])
                    if not m:
                        self.r.error(index, line, "index row must start | [NNNN](NNNN-title.md) |")
                        continue
                    rows[m.group(1)] = (line, cells)
                    if m.group(1) not in records:
                        self.r.error(index, line, f"index lists ADR {m.group(1)}, which has no file")
                    elif os.path.basename(records[m.group(1)]["path"]) != m.group(2):
                        self.r.error(index, line, f"index links {m.group(2)}, the file is {os.path.basename(records[m.group(1)]['path'])}")
        for num, rec in sorted(records.items()):
            if num not in rows:
                self.r.error(index, 1, f"ADR {num} has no row in the index")
                continue
            line, cells = rows[num]
            if len(cells) < 3:
                self.r.error(index, line, "index row needs ADR, Title and Status cells")
                continue
            if cells[1] != rec["title"]:
                self.r.error(index, line, f"index title '{cells[1]}' differs from the ADR's '{rec['title']}'")
            if cells[2] != rec["status"]:
                self.r.error(index, line, f"index status '{cells[2]}' differs from the ADR's '{rec['status']}'")

    # 5. Backlog ----------------------------------------------------------
    ITEM_FILE = re.compile(r"^(\d{3})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")

    def backlog(self) -> None:
        cfg = self.cfg.get("backlog", {})
        folder = cfg.get("dir", "docs/backlog")
        statuses = cfg.get("statuses", ["Open", "Decided", "Done", "Withdrawn"])
        open_statuses = cfg.get("open_statuses", ["Open", "Decided"])
        items = {}
        for rel in self.repo.files:
            if os.path.dirname(rel) != f"{folder}/items":
                continue
            m = self.ITEM_FILE.match(os.path.basename(rel))
            if not m:
                self.r.error(rel, 1, "backlog item file name must be NNN-kebab-title.md")
                continue
            md = self.md(rel)
            if md is None:
                continue
            h1 = [(line, text) for line, level, text in md.headings if level == 1]
            hm = re.match(r"^(\d{3})\. (.+)$", h1[0][1]) if h1 else None
            if not hm or hm.group(1) != m.group(1):
                self.r.error(rel, h1[0][0] if h1 else 1, f"H1 must be '# {m.group(1)}. Title'")
                continue
            fields = {}
            for n, raw in enumerate(md.raw, start=1):
                fm = re.match(r"^- \*\*(Status|Closed):\*\* (.*)$", raw)
                if fm and fm.group(1) not in fields:
                    fields[fm.group(1)] = (n, fm.group(2).strip())
            status = fields.get("Status", (1, ""))[1]
            if status not in statuses:
                self.r.error(rel, fields.get("Status", (1,))[0], f"status must be one of {', '.join(statuses)}")
            closed_line, closed = fields.get("Closed", (1, None))
            if closed is None:
                self.r.error(rel, 1, "missing field '- **Closed:**'")
            elif status in open_statuses and closed != "none":
                self.r.error(rel, closed_line, f"an item that is {status} has 'Closed: none'")
            elif status not in open_statuses and not re.match(r"^\d{4}-\d{2}-\d{2}$", closed):
                self.r.error(rel, closed_line, "a closed item has 'Closed: YYYY-MM-DD'")
            items[m.group(1)] = (rel, hm.group(2), status)
        if not items:
            return
        for expected, actual in enumerate(sorted(int(n) for n in items), start=1):
            if expected != actual:
                self.r.error(folder, 1, f"backlog numbers must run from 001 without gaps: expected {expected:03d}, found {actual:03d}")
                break
        index = f"{folder}/{cfg.get('index', 'backlog.md')}"
        md = self.md(index)
        if md is None:
            self.r.error(index, 1, "backlog index is missing")
            return
        rows = {}
        for _, header, body in tables(md):
            if header[:3] == ["Item", "Title", "Status"]:
                for line, cells in body:
                    rows[cells[0]] = (line, cells)
        for num, (rel, title, status) in sorted(items.items()):
            if num not in rows:
                self.r.error(index, 1, f"backlog item {num} has no row in the index")
                continue
            line, cells = rows.pop(num)
            expected = f"[{title}](items/{os.path.basename(rel)})"
            if len(cells) < 3 or cells[1] != expected:
                self.r.error(index, line, f"index title cell must be {expected}")
            elif cells[2] != status:
                self.r.error(index, line, f"index status '{cells[2]}' differs from the item's '{status}'")
        for num, (line, _) in rows.items():
            self.r.error(index, line, f"index lists item {num}, which has no file")

    # 6. Status table -----------------------------------------------------
    def status(self) -> None:
        cfg = self.cfg.get("status", {})
        rel = cfg.get("file", "docs/roadmap/status.md")
        md = self.md(rel)
        if md is None:
            return
        pattern = re.compile(cfg.get("values", r"^(Not started|Planned|In progress \(WS \d+/\d+\)|In review|Done|Blocked)$"))
        limit = cfg.get("max_notes", 200)
        sec = section(md, cfg.get("section", "Tasks"))
        if sec is None:
            self.r.error(rel, 1, f"needs a '## {cfg.get('section', 'Tasks')}' section with the task table")
            return
        for line, header, body in tables(md):
            if not sec[0] < line < sec[1]:
                continue
            for line, cells in body:
                for name, cell in zip(header, cells):
                    if name == "Status" and not pattern.match(cell):
                        self.r.error(rel, line, f"status '{cell}' is not a status value (see the page's Status values)")
                    if name == "Notes" and len(cell) > limit:
                        self.r.error(rel, line, f"Notes cell is {len(cell)} characters; the limit is {limit}. Detail goes in the task's log.md")

    def plans(self) -> None:
        cfg = self.cfg.get("plans", {})
        folder = cfg.get("dir", "plans")
        pattern = re.compile(cfg.get("workstage_values", r"^(Not started|In progress|In review|Done|Blocked)$"))
        task_dirs = sorted({f.split("/")[1] for f in self.repo.files
                            if f.startswith(folder + "/") and f.count("/") >= 2 and f.split("/")[1] != "templates"})
        for task in task_dirs:
            if not re.match(r"^\d{3}-[a-z0-9-]+$", task):
                self.r.error(f"{folder}/{task}", 1, "task folder name must be NNN-kebab-slug")
                continue
            plan = f"{folder}/{task}/plan.md"
            md = self.md(plan)
            if md is None:
                self.r.error(f"{folder}/{task}", 1, "task folder has no plan.md")
                continue
            if f"{folder}/{task}/log.md" not in self.repo.files:
                self.r.error(f"{folder}/{task}", 1, "task folder has no log.md")
            sec = section(md, "Workstages")
            found = False
            for line, header, body in tables(md):
                if sec and sec[0] < line < sec[1] and "Status" in header:
                    found = True
                    col = header.index("Status")
                    for row_line, cells in body:
                        if col >= len(cells) or not pattern.match(cells[col]):
                            self.r.error(plan, row_line, "workstage status must be Not started, In progress, In review, Done or Blocked")
            if not found:
                self.r.error(plan, 1, "plan.md needs a '## Workstages' table with a Status column")

    # 7. Vocabulary -------------------------------------------------------
    def vocabulary_terms(self) -> list[str]:
        cfg = self.cfg.get("vocabulary", {})
        md = self.md(cfg.get("glossary", "docs/glossary.md"))
        if md is None:
            return []
        terms = []
        for _, header, body in tables(md):
            if "Never say" in header:
                col = header.index("Never say")
                for _, cells in body:
                    if col < len(cells):
                        for term in cells[col].split(","):
                            term = term.strip().strip('"').strip()
                            if term and term not in ("—", "-"):
                                terms.append(term)
        return terms

    def vocabulary(self, rel: str, terms: list[str]) -> None:
        exempt = self.cfg.get("vocabulary", {}).get("exempt", [])
        md = self.md(rel)
        if md is None or matches(rel, exempt):
            return
        for term in terms:
            rx = re.compile(r"(?<![\w-])" + re.escape(term) + r"(?![\w-])", re.I)
            for line in md.lines:
                if line.text and rx.search(line.text):
                    self.r.error(rel, line.number, f"'{term}' is listed under Never say in the glossary")

    # 8. Agent file budgets -----------------------------------------------
    def budgets(self) -> None:
        cfg = self.cfg.get("agent_files", {})
        for pattern, limit in cfg.get("max_lines", {}).items():
            for rel in self.repo.files:
                if fnmatch.fnmatchcase(rel, pattern):
                    count = len((self.repo.text(rel) or "").splitlines())
                    if count > limit:
                        self.r.error(rel, limit + 1, f"{count} lines; the budget is {limit}. Move detail to the page that owns it and link")
        banned = [b.lower() for b in cfg.get("banned_headings", [])]
        for rel in cfg.get("files", []):
            md = self.md(rel) if rel in self.repo.files else None
            for line, _, text in md.headings if md else []:
                first = heading_plain(text).strip().lower()
                if any(first == b or first.startswith(b + " ") for b in banned):
                    self.r.error(rel, line, f"agent files hold no '{text}' section: status and history live in docs/roadmap/status.md and the CHANGELOG")

    # 9. Process citations and ids ------------------------------------------
    PROCESS_RE = re.compile(r"(?<![\w/.-])((?:plans|docs/audits)/[\w.\-/]*[\w-])")

    def process_citations(self, rel: str) -> None:
        cfg = self.cfg.get("process", {})
        if matches(rel, cfg.get("may_cite", [])) or not self.scanned(rel):
            return
        allowed = cfg.get("allowed_targets", [])
        placeholders = cfg.get("placeholders", [])
        text = self.repo.text(rel)
        if text is None:
            return
        for n, line in enumerate(text.splitlines(), start=1):
            for m in self.PROCESS_RE.finditer(line):
                if not matches(m.group(1), allowed) and not any(t in m.group(1) for t in placeholders):
                    self.r.error(rel, n, f"cites the process record {m.group(1)}: cite an ADR, a contract id or a docs page instead")

    def id_definitions(self) -> dict[str, set[str]]:
        defs: dict[str, set[str]] = {}
        adr_dir = self.cfg.get("adr", {}).get("dir", "docs/adr")
        defs["ADR"] = {m.group(1) for f in self.repo.files if os.path.dirname(f) == adr_dir
                       for m in [self.ADR_FILE.match(os.path.basename(f))] if m}
        item_dir = self.cfg.get("backlog", {}).get("dir", "docs/backlog") + "/items"
        defs["backlog item"] = {m.group(1) for f in self.repo.files if os.path.dirname(f) == item_dir
                                for m in [self.ITEM_FILE.match(os.path.basename(f))] if m}
        for spec in self.cfg.get("ids", []):
            text = self.repo.text(spec["define_file"]) if spec["define_file"] in self.repo.files else ""
            defs[spec["name"]] = set(re.findall(spec["define"], text or "", re.M))
        return defs

    def id_citations(self, rel: str, defs: dict[str, set[str]]) -> None:
        if not self.scanned(rel) or self.is_template(rel):
            return
        text = self.repo.text(rel)
        if text is None:
            return
        patterns = [("ADR", r"\bADR[ -](\d{4})\b"), ("backlog item", r"\bbacklog items? (\d{3})\b")]
        patterns += [(s["name"], s["cite"]) for s in self.cfg.get("ids", [])]
        for n, line in enumerate(text.splitlines(), start=1):
            for name, rx in patterns:
                for m in re.finditer(rx, line):
                    if m.group(1) not in defs.get(name, set()):
                        self.r.error(rel, n, f"cites {name} {m.group(0).split()[-1] if name != 'ADR' else m.group(1)}, which is not defined")

    # 10. Repo layout -----------------------------------------------------
    def layout(self) -> None:
        cfg = self.cfg.get("layout", {})
        rel = cfg.get("page", "docs/architecture.md")
        title = cfg.get("section", "Repo layout")
        md = self.md(rel)
        if md is None:
            return
        sec = section(md, title)
        if sec is None:
            self.r.error(rel, 1, f"needs a '## {title}' section")
            return
        listed = {}
        for line, header, body in tables(md):
            if sec[0] < line < sec[1]:
                for row_line, cells in body:
                    m = re.match(r"^`([^`]+?)/?`", cells[0])
                    if m:
                        listed[m.group(1)] = row_line
        entries = {f.split("/")[0] for f in self.repo.files}
        for entry in sorted(entries - set(listed)):
            self.r.error(rel, sec[0], f"'{title}' table has no row for the top-level entry `{entry}`")
        for entry in sorted(set(listed) - entries):
            self.r.error(rel, listed[entry], f"'{title}' lists `{entry}`, which is not in the repository")

    # 11. Coverage --------------------------------------------------------
    def coverage(self) -> None:
        for rule in self.cfg.get("coverage", []):
            page = rule["page"]
            page_text = self.repo.text(page) if page in self.repo.files else None
            if page_text is None:
                self.r.error(page, 1, f"coverage rule '{rule['name']}' names a page that does not exist")
                continue
            for rel in self.repo.files:
                if not fnmatch.fnmatchcase(rel, rule["glob"]):
                    continue
                if "pattern" in rule:
                    text = self.repo.text(rel) or ""
                    items = [(text[:m.start()].count("\n") + 1, m.group(1)) for m in re.finditer(rule["pattern"], text, re.M)]
                else:
                    items = [(1, os.path.basename(rel) if rule.get("item") == "basename" else rel)]
                for line, item in items:
                    rx = r"(?<![\w/.-])" + re.escape(item) + r"(?![\w-])"
                    if not re.search(rx, page_text):
                        self.r.error(rel, line, f"{rule['name']}: `{item}` is not named in {page}")

    # 12. Freshness -------------------------------------------------------
    FRESH_RE = re.compile(r"<!--\s*last_reviewed:\s*(\d{4}-\d{2}-\d{2})(?:\s*;\s*review_every:\s*(\d+))?\s*-->")

    def freshness(self, rel: str) -> None:
        text = self.repo.text(rel)
        if text is None:
            return
        head = "\n".join(text.splitlines()[:5])
        m = self.FRESH_RE.search(head)
        if not m:
            return
        default = self.cfg.get("freshness", {}).get("review_every", 365)
        every = int(m.group(2) or default)
        try:
            reviewed = dt.date.fromisoformat(m.group(1))
        except ValueError:
            line = head[:m.start()].count("\n") + 1
            self.r.error(rel, line, f"last_reviewed {m.group(1)} is not a real date")
            return
        age = (self.today - reviewed).days
        if age > every:
            self.r.warn(rel, 1, f"last reviewed {m.group(1)}, {age} days ago (review every {every}): re-read it against the code and update the date")


# --------------------------------------------------------------------------
# Driver


def run(root: Path, files: list[str] | None, today: dt.date) -> Report:
    config_file = root / CONFIG_PATH
    config = tomllib.loads(config_file.read_text(encoding="utf-8")) if config_file.exists() else {}
    repo = Repo(root, config)
    report = Report()
    c = Checker(repo, today, report)
    full = files is None
    selected = repo.files if full else [f for f in files if f in repo.files or (root / f).is_file()]
    terms = c.vocabulary_terms()
    defs = c.id_definitions()
    targets = []
    for rel in selected:
        if rel.endswith(".md"):
            c.hygiene(rel)
            targets += c.links(rel)
            c.vocabulary(rel, terms)
            c.freshness(rel)
        c.code_pointers(rel)
        c.process_citations(rel)
        c.id_citations(rel, defs)
    c.ignored_targets(targets)
    if full:
        c.map_coverage()
        c.adrs()
        c.backlog()
        c.status()
        c.plans()
        c.budgets()
        c.layout()
        c.coverage()
    report.problems.sort()
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=None, help="repository root (default: this script's repository)")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    parser.add_argument("--today", default=None, help="date for the freshness check (YYYY-MM-DD)")
    parser.add_argument("--files", nargs="+", default=None, help="check only these pages (repo-relative or absolute)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent.parent
    files = None
    if args.files:
        files = []
        for f in args.files:
            p = Path(f)
            p = p.resolve() if p.is_absolute() else (Path.cwd() / p).resolve()
            try:
                files.append(p.relative_to(root).as_posix())
            except ValueError:
                pass  # outside the repository: nothing to check
    try:
        # Inside the try: a bad --today is the caller's fault, not the docs' (O-5).
        today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
        report = run(root, files, today)
    except Exception as exc:  # an internal error must not look like a docs problem
        print(f"docs_check: internal error: {exc!r}", file=sys.stderr)
        return 2
    errors = [p for p in report.problems if not p.warning or args.strict]
    warnings = [p for p in report.problems if p.warning and not args.strict]
    for p in report.problems:
        print(p.render())
    if errors:
        print(f"docs_check: {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1
    print(f"docs_check: OK ({len(warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
