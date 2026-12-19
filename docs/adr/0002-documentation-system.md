# 0002. One home per fact, checked by a stdlib docs checker

- **Status:** Accepted
- **Date:** 2026-11-06
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

Across the seven repositories the same failures recurred:

- **The same rule written in four or five places.** The agent file, CONTRIBUTING, the README and a principles page each restated it (rome, evidenceos). The copies drifted.
- **Committed files citing files that a fresh clone lacks.**
  - The design "source of truth" was in an ignored `plans/` folder, with about thirty links to it from committed files (gondor).
  - The architecture doc was an ignored `CLAUDE.md` (midas).
  - Code comments cited ignored audit and plan phases (rome, midas).
- **Citations by section number.** "CLAUDE.md §6", repeated hundreds of times in code, breaks silently on renumbering (rome).
- **No docs enforcement at all** (gondor, rome, midas). Status lines, links and indexes drifted.

What held up:
- **One home per fact**, made concrete by a "you change → update" table (hetzner-server).
- **A checked map of the docs folder, and rule files that separate the standard from its reason** (forensic-scripts).
- **A docs checker** tested with mutation fixtures and run by CI and a Stop hook (hetzner-server, evidenceos, forensic-scripts).
- **Contract pages with stable ids** (evidenceos, rome).

The checker was written in Bash in one repository (hetzner-server) and in Node in another (evidenceos). Python 3.11's standard library has `tomllib` for settings and runs everywhere the template will be used.

## Decision

- **Docs layout.** The docs live in `docs/`. `docs/README.md` maps every folder, and every file under `docs/` is linked from it or from its folder's index.
- **One home per fact.** Each kind of fact has one home, listed in CONTRIBUTING.md's [Which page owns what](../../CONTRIBUTING.md#which-page-owns-what) table. Elsewhere, a page links to the home.
- **Docs change in the same commit as the code** (P-2).
- **Process records stay in their folders.** Plans and audits are committed. Code, comments and durable docs cite ADRs, contract ids and pages, never a process record. No committed file links to an ignored path (P-5).
- **Stable ids.** Records others cite have numbers that never change, and citations use them ([stable-ids](../conventions/stable-ids.md)).
- **The checker.** `tools/docs_check.py` checks every rule above that a machine can check, using only Python 3.11's standard library. Its settings are in `tools/docs_check.toml`. It also checks:
  - the forms of ADRs, backlog items, status and plans;
  - glossary vocabulary;
  - the agent-file budgets;
  - the repo layout;
  - configurable coverage rules.

  Its output is a contract ([docs-check-output](../reference/docs-check-output.md)).
- **Where it runs.** The same checker runs in the after-edit and Stop hooks, in CI, and by hand.
- **Its tests.** Each check has a test that plants one fault in a copy of the repository and expects that check's message.
- **The CHANGELOG** is release notes for users. An entry is at most three lines, with a link for detail.

## Consequences

- **Easier:**
  - A reader finds each fact in one place.
  - A broken link, a missing index row or an undocumented setting fails in seconds, before review.
  - The checker needs nothing installed.
- **Harder:**
  - A fact cannot be repeated "for convenience", so pages link more.
  - A renamed heading breaks its anchors until every link is fixed.
- **Must change together from now on:** a new setting, tool, hook or skill and the page that names it (the coverage rules). A new top-level entry and the Repo layout table.
- **What a later change could accidentally break:**
  - Moving a fact without moving its row in Which page owns what.
  - Exempting a whole folder in `scan.exclude` to silence one finding.
  - Citing a process record from a code comment. The checker catches it, unless the file is excluded.
- **What no checker can catch:** whether the words are still true. Review reads the page against the code (P-6).
