#!/usr/bin/env python3
"""Says whether this commit can be released, and what its release is made of.

The Android application is released by a workflow that the owner starts by
hand (ADR 0022, docs/components/releases.md). This script holds what that
workflow asks before it builds anything:

- the application's version in android/app/build.gradle.kts is the newest
  version of the CHANGELOG, and its code is the number of versions that the
  CHANGELOG has, so that the code rises by one with each;
- with --runs, the checks passed on the commit: each workflow in CHECKS ran
  for a push of that commit to main, and its last run succeeded. And nothing
  stands under Unreleased in the CHANGELOG, which the notes would leave out;
- with --tags, the version has no release yet and is above every released one.

When all hold it prints the version, its code and whether the release is a
pre-release, as lines that the workflow reads. With --notes it also writes
the version's section of the CHANGELOG to a file, as the release's notes.

Run with no argument, it holds the version to the CHANGELOG alone. A test
does that for every pull request, so a version is never raised without its
section.

It asks no host for anything: the workflow asks GitHub, and hands it the
answers as files. Python standard library only (ADR 0006).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
BUILD = "android/app/build.gradle.kts"
CHANGELOG = "CHANGELOG.md"
# The workflows that must have passed on a commit before it is released: the four checks, and the
# application's own. Each runs on every push to main.
CHECKS = (".github/workflows/docs.yml", ".github/workflows/android.yml")
BRANCH = "main"
UNRELEASED = "Unreleased"
# Three numbers, as the CHANGELOG says its versions are. No number has a zero before it: 0.02.0 and
# 0.2.0 would be one version with two names, and two tags.
VERSION = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")
# A link of the CHANGELOG to a file of the repository. On a release's page it would lead nowhere.
INSIDE = re.compile(r"\]\((?![a-z][a-z0-9+.-]*:|#)([^)\s]+)\)")


class Section(NamedTuple):
    """A section of the CHANGELOG: its heading's name and day, the heading's line, and the lines under it."""

    name: str
    day: str | None
    line: int
    body: str


def order(name: str) -> tuple:
    """What a version is compared by: its numbers, so that 0.10.0 is above 0.9.0."""
    return tuple(int(part) for part in name.split("."))


def prerelease(name: str) -> bool:
    """An unfinished application is published as a pre-release (ADR 0022): every version below 1."""
    return order(name)[0] == 0


def build_version(root: Path = ROOT) -> tuple:
    """The version's code and its name, as the application's build file writes them, and what is wrong with them."""
    text = (root / BUILD).read_text(encoding="utf-8")
    problems = []

    def written(key: str) -> str | None:
        found = re.findall(rf"^\s*{key}\s*=\s*(.*?)\s*$", text, re.M)
        if len(found) != 1:
            problems.append(f"{BUILD}: {key} is written {len(found)} times, and must be written once")
            return None
        return found[0]

    code, name = written("versionCode"), written("versionName")
    if code is not None and not re.fullmatch(r"[1-9]\d*", code):
        problems.append(f"{BUILD}: versionCode is {code}, and must be a whole number above zero")
        code = None
    if name is not None:
        quoted = re.fullmatch(r'"([^"]*)"', name)
        if not quoted or not VERSION.fullmatch(quoted.group(1)):
            problems.append(f"{BUILD}: versionName is {name}, and must be three numbers in quotes, such as \"0.2.0\"")
            name = None
        else:
            name = quoted.group(1)
    return (int(code) if code is not None else None), name, problems


def sections(text: str) -> tuple:
    """The sections of the CHANGELOG in the order of the page, and each heading that is none of a version."""
    found: list = []
    odd: list = []
    head: tuple | None = None
    body: list = []

    def close() -> None:
        if head is not None:
            found.append(Section(head[0], head[1], head[2], "\n".join(body)))

    for number, line in enumerate(text.splitlines(), 1):
        if not line.startswith("## "):
            body.append(line)
            continue
        close()
        body = []
        heading = re.fullmatch(r"## \[([^\]]+)\](?: - (.+?))?\s*", line)
        if heading is None:
            odd.append(f"{CHANGELOG}:{number}: {line.strip()!r} is no heading of a version: write it as ## [1.2.3] - 2026-12-24")
            head = None
        else:
            head = (heading.group(1), heading.group(2), number)
    close()
    return found, odd


def versions(root: Path = ROOT) -> tuple:
    """The released versions of the CHANGELOG, the newest first, and what is wrong with the page's headings."""
    found, problems = sections((root / CHANGELOG).read_text(encoding="utf-8"))
    unreleased = [part for part in found if part.name == UNRELEASED]
    if len(unreleased) > 1:
        problems.append(f"{CHANGELOG}:{unreleased[1].line}: [{UNRELEASED}] stands twice")
    elif not found or found[0].name != UNRELEASED:
        problems.append(f"{CHANGELOG}: the first section is not [{UNRELEASED}]: what the next release changes is written there")
    elif found[0].day is not None:
        problems.append(f"{CHANGELOG}:{found[0].line}: [{UNRELEASED}] has a day, and nothing in it is released")
    released = [part for part in found if part.name != UNRELEASED]
    good = []
    for part in released:
        where = f"{CHANGELOG}:{part.line}"
        if not VERSION.fullmatch(part.name):
            problems.append(f"{where}: [{part.name}] is no version: write three numbers, such as 0.2.0")
            continue
        if part.day is None:
            problems.append(f"{where}: [{part.name}] has no day: write it as ## [{part.name}] - 2026-12-24")
        else:
            try:
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", part.day):
                    raise ValueError(part.day)
                datetime.date.fromisoformat(part.day)
            except ValueError:
                problems.append(f"{where}: {part.day} is no day: write it as 2026-12-24")
        if good and order(part.name) >= order(good[-1].name):
            problems.append(f"{where}: [{part.name}] stands under [{good[-1].name}], and is not below it: the newest version stands first")
        good.append(part)
    return good, problems, len(released)


def problems(root: Path = ROOT) -> list:
    """What keeps the version in the build file and the CHANGELOG from being one version."""
    code, name, found = build_version(root)
    released, more, count = versions(root)
    found += more
    newest = released[0].name if released else None
    if name is not None and name != newest:
        found.append(f"{BUILD}: versionName is {name}, and the newest version of the CHANGELOG is {newest or 'none'}: "
                     f"a version rises together with its section of the CHANGELOG")
    if code is not None and code != count:
        found.append(f"{BUILD}: versionCode is {code}, and the CHANGELOG has {count} versions: the code is their number, "
                     f"so that it rises by one with each version")
    if released and not re.search(r"(?m)^- \S", released[0].body):
        found.append(f"{CHANGELOG}:{released[0].line}: [{released[0].name}] has no entry: a release says what it changed")
    return found


def waiting(root: Path = ROOT) -> list:
    """What a release of this commit would not say: an entry of the CHANGELOG that no version holds yet."""
    found = sections((root / CHANGELOG).read_text(encoding="utf-8"))[0]
    if found and found[0].name == UNRELEASED and re.search(r"(?m)^- \S", found[0].body):
        return [f"{CHANGELOG}:{found[0].line}: [{UNRELEASED}] has an entry, so this commit changed more than its release would say: "
                f"raise the version in a pull request, with every entry in the version's section"]
    return []


def notes(root: Path = ROOT, repository: str = "") -> str:
    """The newest version's section of the CHANGELOG, as the notes of its release.

    `repository` is the repository's address on GitHub. A link into the repository is written whole,
    to the file as the release's tag has it.
    """
    newest = versions(root)[0][0]
    base = f"{repository.rstrip('/')}/blob/v{newest.name}/"
    return INSIDE.sub(lambda link: f"]({base}{link.group(1)})", newest.body.strip()) + "\n"


def checked(answer: object, commit: str) -> list:
    """What keeps the checks from having passed on a commit, by GitHub's list of the commit's workflow runs."""
    runs = answer.get("workflow_runs") if isinstance(answer, dict) else None
    if not isinstance(runs, list):
        return ["GitHub's answer holds no list of workflow runs, so nothing says that the checks passed"]
    if isinstance(answer.get("total_count"), int) and answer["total_count"] > len(runs):
        return [f"GitHub's answer holds {len(runs)} of the commit's {answer['total_count']} workflow runs, so a later run may be missing"]
    short = commit[:7]
    found = []
    for path in CHECKS:
        # A run for a pull request, or on another branch, says nothing of the commit that main has.
        mine = [run for run in runs if isinstance(run, dict) and run.get("path") == path and run.get("head_sha") == commit
                and run.get("event") == "push" and run.get("head_branch") == BRANCH]
        if not mine:
            found.append(f"{path} has not run for a push of {short} to {BRANCH}: a release is made from a commit that the checks passed on")
            continue
        last = max(mine, key=lambda run: (run.get("run_number") or 0, run.get("run_attempt") or 0))
        if last.get("status") != "completed":
            found.append(f"{path} has not finished on {short}: wait for it, and start the release again")
        elif last.get("conclusion") != "success":
            found.append(f"{path} did not pass on {short}: its result is {last.get('conclusion')}")
    return found


def released(tags: str, name: str) -> list:
    """What keeps a version from being a new release, by the repository's tags, one `refs/tags/…` to a line."""
    have = sorted({tag for tag in re.findall(r"(?m)(?:^|\s)refs/tags/v(\S+?)(?:\^\{\})?\s*$", tags) if VERSION.fullmatch(tag)}, key=order)
    if name in have:
        return [f"version {name} has a release already: raise versionCode and versionName in {BUILD}, with the version's section of the "
                f"CHANGELOG, in a pull request"]
    if have and order(have[-1]) > order(name):
        return [f"version {name} is below {have[-1]}, which is released: a version only rises"]
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=None, help="repository root (default: this script's repository)")
    parser.add_argument("--commit", help="the commit to release: with --runs")
    parser.add_argument("--runs", help="a file with GitHub's list of the commit's workflow runs, as JSON")
    parser.add_argument("--tags", help="a file with the repository's tags, one refs/tags/… to a line")
    parser.add_argument("--notes", help="write the version's section of the CHANGELOG to this file")
    parser.add_argument("--repository", help="the repository's address on GitHub, for the links of the notes: with --notes")
    args = parser.parse_args(argv)
    if (args.runs is None) != (args.commit is None):
        parser.error("--runs and --commit go together")
    if (args.notes is None) != (args.repository is None):
        parser.error("--notes and --repository go together")
    root = Path(args.root).resolve() if args.root else ROOT

    found = problems(root)
    code, name, _ = build_version(root)
    if args.runs is not None:
        try:
            answer = json.loads(Path(args.runs).read_text(encoding="utf-8"))
        except ValueError:
            answer = None
        found += checked(answer, args.commit)
        found += waiting(root)
    if args.tags is not None and name is not None:
        found += released(Path(args.tags).read_text(encoding="utf-8"), name)
    if found:
        # On GitHub's machine a line with this mark stands at the top of the run's page, where the owner sees it without opening a log.
        mark = "::error::" if os.environ.get("GITHUB_ACTIONS") == "true" else ""
        for problem in found:
            print(f"{mark}{problem}", file=sys.stderr)
        return 1
    if args.notes is not None:
        Path(args.notes).write_text(notes(root, args.repository), encoding="utf-8")
    print(f"version={name}")
    print(f"code={code}")
    print(f"prerelease={'true' if prerelease(name) else 'false'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
