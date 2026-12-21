<!-- last_reviewed: 2026-12-21; review_every: 180 -->
# Architecture

How the parts of the repository fit together. The parts are the documentation system with its checks, the recipes with theirs, and the build script that turns the recipes into the published site. The shopping list and the `add-recipe` skill are decided and not built: [Not built yet](#not-built-yet) lists them.

## Components

| Component | What it does | Page |
|---|---|---|
| The docs tree | Holds every fact once. Its map is [docs/README.md](README.md). | [ADR 0002](adr/0002-documentation-system.md) |
| The docs checker | Holds the docs to the rules a machine can check. | [docs-checker](components/docs-checker.md) |
| The scaffolder | Creates numbered records from their templates and registers them. | [docs-checker](components/docs-checker.md#the-scaffolder) |
| Recipe files and the catalogue | Hold each recipe once, in every site language, with ingredients named by catalogue id. | [recipe-format](reference/recipe-format.md) |
| The recipe checker | Refuses a setting, a catalogue entry or a recipe file that breaks the recipe format. | [recipe-checker](components/recipe-checker.md) |
| The build script | Writes the site from the recipe files: a start page, and an index and a page per recipe in each site language. | [build-script](components/build-script.md) |
| The Pages workflow | Runs the build script on every push to `main` and publishes the result with GitHub Pages. | [build-script](components/build-script.md#files) |
| Agent files | Give every coding agent the rules and pointers it needs each session. | [ADR 0003](adr/0003-agent-instructions.md) |
| Claude Code tooling | Runs the checkers at the right moments and guards against risky commands. | [.claude/README.md](../.claude/README.md) |
| CI | Runs the same checks on every push and pull request. | [.github/workflows/docs.yml](../.github/workflows/docs.yml) |

The tools in `tools/`:

- `tools/docs_check.py` checks the docs. Its settings are in `tools/docs_check.toml`.
- `tools/scaffold.py` creates ADRs, backlog items and planned tasks.
- `tools/recipe_check.py` checks the site settings, the catalogue and the recipe files.
- `tools/build_site.py` builds the site into `_site/`. It reads the recipes through the recipe checker, and its own texts and templates from `site/`.

## Data flow

A change to the repository is checked four times, each time more completely:

```text
edit a page ──► after-edit hook: docs_check --files <page>        (seconds, that page only)
     │
     ▼
end of turn ──► Stop hook: docs_check --strict + recipe_check + tests, if the tree changed since the last green run
     │
     ▼
pull request ─► CI: docs_check --strict + recipe_check + tests + "no tracked ignored files"
     │
     ▼
review ───────► a person (or the review skill) reads the page against the code: no checker can
```

The docs checker cannot tell whether the words are still true, and the recipe checker cannot tell whether a translation is right. The last step stays human.

The tests build the site from the repository's own recipes, so a change that breaks the build fails the Stop hook and CI.

A merged change reaches a reader like this:

```text
main ──► Pages workflow: build_site.py ──► _site/ ──► GitHub Pages ──► reader's browser
              │
              ├─ recipe check fails, or a site text lacks a language: nothing is built
              └─ a link would break under the site's path: nothing is built
```

A build that fails deploys nothing, and the published site stays as it was.

## Repo layout

Every tracked top-level entry has a row here. `docs_check.py` fails on an entry that is missing and on a row for an entry that does not exist.

| Path | What |
|---|---|
| `.claude/` | Claude Code hooks, rules, skills and agents ([.claude/README.md](../.claude/README.md)) |
| `.editorconfig` | Editor settings: UTF-8, LF, final newline |
| `.gitattributes` | LF line endings for every text file |
| `.github/` | The CI workflow, the Pages workflow, the PR template and the issue templates |
| `.gitignore` | Build output, such as `_site/`, and local files. Committed docs never link into ignored paths. |
| `AGENTS.md` | Rules and pointers for every coding agent |
| `CHANGELOG.md` | What each release changed, for its users |
| `CLAUDE.md` | Imports `AGENTS.md` and adds what is specific to Claude Code |
| `CONTRIBUTING.md` | Workflow, which page owns what, and the Definition of Done |
| `LICENSE` | The licence: all rights reserved |
| `README.md` | What the repository is, and where to start |
| `SECURITY.md` | Reporting, and what must never be committed |
| `catalogue/` | The ingredient catalogue, the store sections, the units and the tags ([recipe-format](reference/recipe-format.md#the-catalogue)) |
| `docs/` | The documentation ([map](README.md)) |
| `plans/` | Plans, logs and reviews of planned tasks ([plans/README.md](../plans/README.md)) |
| `recipes/` | One folder per recipe: its recipe file and its photos ([recipe-format](reference/recipe-format.md#the-recipe-file)) |
| `site/` | What the build script makes pages from, beside the recipes: the site's own texts, the page templates and the static files ([build-script](components/build-script.md#files)) |
| `site.toml` | The site settings: the site languages and the photo limit |
| `tests/` | Tests of the tools and the hooks |
| `tools/` | The docs checker, its settings, the scaffolder, the recipe checker and the build script |

## Not built yet

Two parts of the site. Each is described in the ADR beside it, and gets its row under Components when it exists.

| Part | What it will do | ADR |
|---|---|---|
| The shopping list | Adds up the ingredients of the recipes a reader picks, in the browser. The build script already writes its [data file](components/build-script.md#the-data-file). | [ADR 0008](adr/0008-the-shopping-list-lives-in-the-browser-with.md) |
| The `add-recipe` skill | Turns a photo, a note or a link into a recipe file and a pull request | [ADR 0009](adr/0009-recipes-are-added-by-the-add-recipe-skill.md) |

How a recipe will get in, once the skill exists:

```text
photo, note or link ──► add-recipe skill ──► recipe file + catalogue entries ──► pull request ──► review, merge ──► main
```

Also not built:

- A generator for indexes. The ADR and backlog indexes are written by hand, through `scaffold.py`, and the checker holds them to the files.
- A check that a page's words match the code. That stays with review.
