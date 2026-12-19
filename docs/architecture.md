<!-- last_reviewed: 2026-12-19; review_every: 180 -->
# Architecture

How the parts of the repository fit together. So far the parts are the documentation system and its checks. The recipe site is proposed in ADRs 0005 to 0010 and not built. [Not built yet](#not-built-yet) lists its parts.

## Components

| Component | What it does | Page |
|---|---|---|
| The docs tree | Holds every fact once. Its map is [docs/README.md](README.md). | [ADR 0002](adr/0002-documentation-system.md) |
| The docs checker | Holds the docs to the rules a machine can check. | [docs-checker](components/docs-checker.md) |
| The scaffolder | Creates numbered records from their templates and registers them. | [docs-checker](components/docs-checker.md#the-scaffolder) |
| Agent files | Give every coding agent the rules and pointers it needs each session. | [ADR 0003](adr/0003-agent-instructions.md) |
| Claude Code tooling | Runs the checker at the right moments and guards against risky commands. | [.claude/README.md](../.claude/README.md) |
| CI | Runs the same checks on every push and pull request. | [.github/workflows/docs.yml](../.github/workflows/docs.yml) |

The tools in `tools/`:

- `tools/docs_check.py` checks the docs. Its settings are in `tools/docs_check.toml`.
- `tools/scaffold.py` creates ADRs, backlog items and planned tasks.

## Data flow

A change to the repository is checked four times, each time more completely:

```text
edit a page ──► after-edit hook: docs_check --files <page>        (seconds, that page only)
     │
     ▼
end of turn ──► Stop hook: docs_check --strict + tests, if the tree changed since the last green run
     │
     ▼
pull request ─► CI: docs_check --strict + tests + "no tracked ignored files"
     │
     ▼
review ───────► a person (or the review skill) reads the page against the code: no checker can
```

The checker cannot tell whether the words are still true. The last step stays human.

## Repo layout

Every tracked top-level entry has a row here. `docs_check.py` fails on an entry that is missing and on a row for an entry that does not exist.

| Path | What |
|---|---|
| `.claude/` | Claude Code hooks, rules, skills and agents ([.claude/README.md](../.claude/README.md)) |
| `.editorconfig` | Editor settings: UTF-8, LF, final newline |
| `.gitattributes` | LF line endings for every text file |
| `.github/` | The CI workflow, the PR template and the issue templates |
| `.gitignore` | Build output and local files. Committed docs never link into ignored paths. |
| `AGENTS.md` | Rules and pointers for every coding agent |
| `CHANGELOG.md` | What each release changed, for its users |
| `CLAUDE.md` | Imports `AGENTS.md` and adds what is specific to Claude Code |
| `CONTRIBUTING.md` | Workflow, which page owns what, and the Definition of Done |
| `LICENSE` | The licence: all rights reserved |
| `README.md` | What the repository is, and where to start |
| `SECURITY.md` | Reporting, and what must never be committed |
| `docs/` | The documentation ([map](README.md)) |
| `plans/` | Plans, logs and reviews of planned tasks ([plans/README.md](../plans/README.md)) |
| `tests/` | Tests of the tools and the hooks |
| `tools/` | The docs checker, its settings, and the scaffolder |

## Not built yet

The recipe site. Each part is described in the ADR beside it, and gets its row under Components when it exists.

| Part | What it will do | ADR |
|---|---|---|
| Recipe files and the ingredient catalogue | Hold each recipe once, in every site language, with ingredients named by id | [ADR 0007](adr/0007-one-recipe-file-holds-every-language-ingredients-have.md) |
| The recipe checker, `tools/recipe_check.py` | Fails on a missing translation, an unknown ingredient or an unknown unit | [ADR 0006](adr/0006-build-the-site-with-a-standard-library-python.md) |
| The build script, `tools/build_site.py` | Writes the pages for each language and the shopping list's data file | [ADR 0006](adr/0006-build-the-site-with-a-standard-library-python.md) |
| The Pages workflow | Builds the site from `main` and deploys it to GitHub Pages | [ADR 0005](adr/0005-publish-from-a-public-repository-to-a-public.md) |
| The shopping list | Adds up the ingredients of the recipes a reader picks, in the browser | [ADR 0008](adr/0008-the-shopping-list-lives-in-the-browser-with.md) |
| The `add-recipe` skill | Turns a photo, a note or a link into a recipe file and a pull request | [ADR 0009](adr/0009-recipes-are-added-by-the-add-recipe-skill.md) |

The planned flow, once they exist:

```text
photo, note or link ──► add-recipe skill ──► recipe file + catalogue entries ──► pull request
                                                                                      │ review, merge
                                                                                      ▼
reader's browser ◄── GitHub Pages ◄── Pages workflow: recipe check, then build ◄──── main
```

Also not built:

- A generator for indexes. The ADR and backlog indexes are written by hand, through `scaffold.py`, and the checker holds them to the files.
- A check that a page's words match the code. That stays with review.
