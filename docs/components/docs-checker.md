# Docs checker

`tools/docs_check.py` holds the repository's documentation to every rule a machine can check. It reads files and runs `git`, and it never edits anything. It needs only Python 3.11 or later, so it runs the same way in CI, in the Claude Code hooks and on a bare machine. Its output and exit codes are a contract: [docs-check-output](../reference/docs-check-output.md).

## How it works

```text
docs_check.toml ──► Repo: tracked + untracked-not-ignored files (git ls-files), or a walk without git
                       │
         per file ─────┼──► Markdown hygiene, links, vocabulary, freshness     (.md files)
                       │    docs pointers, process citations, id citations     (every scanned file)
                       │
     whole repo ───────┴──► map coverage, ADRs, backlog, status, plans, budgets, layout, coverage
                                   │
                                   ▼
                       file:line: message   (sorted; warnings marked)
```

`--files PATH…` runs only the per-file checks on the pages given. The after-edit hook uses it. Without `--files`, every check runs.

## Checks

| Group | What fails |
|---|---|
| Hygiene | A page without exactly one H1, an unclosed code fence, or a fence with no language |
| Links | A relative link to a missing file; an `#anchor` with no matching heading (GitHub's slugs, with `-1` for a repeated heading); an anchor into a non-Markdown file; a link that leaves the repository; a link to an ignored path |
| Docs pointers | A `docs/….md` named in a non-Markdown file that does not exist |
| Map coverage | A file under `docs/` that `docs/README.md` or an index in its folder does not link |
| ADRs | A file name not `NNNN-kebab.md`; an H1 that is not `# NNNN. Title`; a title over the limit; a missing field; a status outside the list; sections not starting Context, Decision, Consequences; a gap in the numbers; supersession that is not mutual; an index row missing, mismatched or orphaned |
| Backlog | An item file name, H1, Status or Closed field out of form; a gap in the numbers; an index row missing, mismatched or orphaned |
| Status | A Status cell in the Tasks table of `status.md` that is not a status value; a Notes cell over the limit |
| Plans | A task folder that is not `NNN-slug`, or lacks `plan.md` or `log.md`; a plan without a `## Workstages` table, or with a workstage status outside the list |
| Vocabulary | A term in the glossary's Never say column used in prose. Code spans and fences don't count. |
| Agent files | An agent file over its line budget; an agent file with a heading from `banned_headings` (Status, Progress, History, Changelog, Recent changes) |
| Process citations | A file outside the process folders that cites a specific plan or audit file |
| Ids | A citation of an ADR, backlog item, principle, Definition of Done item, recipe format rule or application data rule that is not defined |
| Layout | A tracked top-level entry with no row in [Repo layout](../architecture.md#repo-layout), or a row for an entry that does not exist |
| Coverage | An item that a coverage rule finds (a file, or a regex match in a file) and its page does not name |
| Freshness (warning) | A page whose `<!-- last_reviewed: YYYY-MM-DD; review_every: N -->` line is older than N days. A date that does not exist, such as 2026-02-30, is an error. |

## Settings

The settings are in `tools/docs_check.toml`. A coverage rule holds this page to the tables in that file, so a new table that is not described here fails the check.

| Table or key | Meaning |
|---|---|
| `scan` | `exclude`: globs that the content scans (pointers, process citations, ids) skip. Tests build broken fixtures on purpose. |
| `templates` | Globs of template files. Their placeholder links and ids are not checked. |
| `frozen` | Globs of frozen records. A broken link there is a warning, because the record is never edited. |
| `hygiene` | `no_h1_ok`: globs of pages with no H1 by design, such as GitHub templates |
| `map` | `root`, the docs folder; `index_names`, the file names that count as an index |
| `adr` | `dir`; `max_title`, the longest allowed title (80) |
| `backlog` | `dir`, `index`, `statuses`, and `open_statuses` (the ones with `Closed: none`) |
| `status` | `file`; `section`, the H2 that holds the task table; `values`, the regex of status values; `max_notes`, the longest allowed Notes cell (200) |
| `plans` | `dir`; `workstage_values`, the regex of workstage statuses |
| `vocabulary` | `glossary`, the page with the Never say column; `exempt`, the pages that may use those words |
| `agent_files` | `files`, the files whose headings are checked; `banned_headings` |
| `agent_files.max_lines` | A line budget for each glob |
| `process` | `may_cite`, the folders whose files may cite plans and audits; `allowed_targets`, the process paths anyone may cite; `placeholders`, tokens that mark a path as a pattern (`plans/NNN-slug/`) rather than a record |
| `layout` | `page` and `section` of the Repo layout table |
| `freshness` | `review_every`, the default number of days for a page with a `last_reviewed` line |
| `ids` | One entry per kind of stable id: `name`; `cite`, a regex with the number in group 1; `define_file` and `define`, the regex of its definitions |
| `coverage` | One entry per rule: `name`; `glob`, the files to look at; `pattern`, an optional regex whose group 1 is the item (without one, the item is the file's path, or its name with `item = "basename"`); `page`, the page that must name every item |

To add a coverage rule, follow [Add a check](../guides/add-a-check.md).

## The scaffolder

`tools/scaffold.py` creates a numbered record and registers it, so the record passes the checker as soon as it exists:

- `adr "Title"`: the next ADR from `docs/adr/template.md`, status Proposed, with a row in the ADR index.
- `backlog "Title"`: the next item from `docs/backlog/template.md`, status Open, with a row in [backlog.md](../backlog/backlog.md).
- `task <slug> "Title"`: `plans/NNN-slug/` with `plan.md` and `log.md` from `plans/templates/`, and a row in [status.md](../roadmap/status.md) with the status Not started.

`--today` sets the date, and `--root` sets another repository root (the tests use both).

## Files

| Path | What |
|---|---|
| `tools/docs_check.py` | The checker |
| `tools/docs_check.toml` | Its settings |
| `tools/scaffold.py` | The scaffolder |
| `tests/test_docs_check.py` | Each check exercised with one planted fault on a copy of this repository |
| `tests/test_hooks.py` | The hooks, fed hook input on stdin |

## Pitfalls

- **Renaming a heading breaks every anchor to it.** Before you rename one, search for `#<slug>`. The checker finds the breakage, but only after the rename.
- **The checker reads untracked files too.** A scratch Markdown file in the tree is checked as if it were committed. Keep scratch files outside the repository, or in an ignored folder.
- **A Never-say word inside a link's text still counts.** Only code spans and fences are exempt.
- **Without git, the ignored-path check is skipped.** Everything else still runs. CI always has git.
