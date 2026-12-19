# Doc style

- **Standard:** the voice, structure and markers below, for every Markdown file in the repository.
- **Older forms:** none yet.
- **Lives in:** `tools/docs_check.py` (hygiene, links, vocabulary, ids) and review for the rest.
- **Adopted:** 2026-11-06, ADR 0002.

## Voice

- Write plainly and concretely, in the second person, in short sentences. Aim for under 25 words per sentence. Split a sentence that carries two rules.
- Leave out marketing words: no "powerful", "seamless", "robust" or "simply".
- State limits plainly. "The checker can't tell whether the words are still true" is better than silence.
- Use the [glossary](../glossary.md) terms exactly. The checker fails on the words in its Never say column, such as "ticket" for a backlog item. This page and the glossary are exempt, so they can name them.

## What goes where

- **One home per fact.** Before you write a fact, find its home in [Which page owns what](../../CONTRIBUTING.md#which-page-owns-what). Anywhere else, write one sentence and a link.
- **Why goes in an ADR.** Other pages state the rule and link the ADR, and they don't argue the decision again.
- **History goes in the CHANGELOG, the ADRs and `log.md`.** Normative text says what is true now. It carries no "since task 12" or "(was X before review R-3)". The current page plus the superseding ADR are the record.
- **Gotchas go in the component page's Pitfalls section, or better, in a test.** They don't go in an agent file.

## Structure

- Use exactly one H1, then H2 and H3. Avoid H4: a page that needs H4 wants splitting.
- Use tables for reference (settings, files, statuses) and prose or lists for reasons.
- A table cell holds a fact, not a story. A cell longer than two sentences belongs on a page that the cell links.
- A page that gets out of date when the code moves starts with `<!-- last_reviewed: YYYY-MM-DD; review_every: N -->`. The checker warns when it is older than N days. Re-read the page against the code, then update the date.

## Headings and links

- **Headings are link targets.** Name a heading for what the section holds, and keep the name stable. Before you rename one, search for its `#slug`.
- **Use relative links between repository files.** Link the first mention of a page on each page.
- **Cite stable ids, not section numbers.** Write "P-3" or "ADR 0002", never "CLAUDE.md §4" ([stable-ids](stable-ids.md)).
- **Never link a process record from durable docs or code.** A process record is a file in `plans/` or an audit. Cite the ADR or the docs page that holds the outcome.

## Code blocks

- Every fence names a language. Use `text` for plain text and diagrams, and `bash` for commands.
- One command per `bash` block, so each one can be copied on its own.
- Draw diagrams as ASCII in `text` blocks, so they diff and render everywhere.

## Contract pages

- A contract page starts with `**Status: Draft | Stable | Deprecated.**` under its H1.
- On a contract page, MUST, MUST NOT, SHOULD, SHOULD NOT and MAY have their RFC 2119 meaning, in capitals. A sentence without one of them is informative.
- Requirements that code cites get stable ids, such as `P-1` in [principles.md](../reference/principles.md).

## Agent files

- `AGENTS.md` holds rules and pointers: a map, the checks, the invariants with their ADRs, what to change together, and style.
- `CLAUDE.md` holds only what is particular to Claude Code.
- Neither holds status, progress or history. The checker refuses those headings and holds both files to their line budgets ([ADR 0003](../adr/0003-agent-instructions.md)).
