<!-- last_reviewed: 2026-12-23; review_every: 180 -->
# Architecture

How the parts of the repository fit together. The parts are the documentation system with its checks, the recipes with theirs, the `add-recipe` skill that writes a recipe, the build script that turns the recipes into the published site with the estimate of what a serving and the whole recipe hold and the page of the ingredients' figures, and what runs in a reader's browser: the shopping list, the search and the service worker. The build script also writes the data of the Android application. That application has a build of its own in `android/`, with its rules, its screens, its widget and its timers, and is released by a workflow that the owner starts. [Not built yet](#not-built-yet) lists what is decided and has no code.

## Components

| Component | What it does | Page |
|---|---|---|
| The docs tree | Holds every fact once. Its map is [docs/README.md](README.md). | [ADR 0002](adr/0002-documentation-system.md) |
| The docs checker | Holds the docs to the rules a machine can check. | [docs-checker](components/docs-checker.md) |
| The scaffolder | Creates numbered records from their templates and registers them. | [docs-checker](components/docs-checker.md#the-scaffolder) |
| Recipe files and the catalogue | Hold each recipe once, in every site language, with ingredients named by catalogue id. The catalogue also holds the figures of an ingredient's food, with the food table they come from, and the stores with their shelves. | [recipe-format](reference/recipe-format.md) |
| The recipe checker | Refuses a setting, a catalogue entry or a recipe file that breaks the recipe format. | [recipe-checker](components/recipe-checker.md) |
| The `add-recipe` skill | Turns a photo, typed text or a link into a recipe file, its catalogue entries and a pull request. It is a procedure a Claude Code session follows, not a tool. | [add-a-recipe](guides/add-a-recipe.md) |
| The `find-shelves` skill | Looks up the shelves of ingredients on the site of a store that the catalogue has, with `tools/find_shelves.py`, and places a new shelf in the store's walk as the owner says. | [add-a-recipe](guides/add-a-recipe.md#look-a-shelf-up-on-the-stores-site) |
| The build script | Writes the site from the recipe files: a start page, a page for an address that does not exist, a notice for a page that is not kept offline, and an index, a page per recipe, the shopping list's page and the page of the ingredients' figures in each site language. A recipe page has an estimate of the energy and the nutrients of one serving and of the whole recipe. | [build-script](components/build-script.md) |
| The application's data | Everything the site shows, written a second time as data for the Android application to pack: the recipes in each site language, the photos, what a search finds, what the shopping list adds up from, each recipe's estimate with its notice, the ingredients' figures, and the times of a recipe's steps, which no page shows. The build script writes it only when asked, outside the folder that is published ([ADR 0021](adr/0021-a-native-android-application-packs-the-recipes-and.md)). | [application-data](reference/application-data.md) |
| The application | The Android application's Gradle project in `android/`: the rules that follow from what a reader does, written a second time in Kotlin and held to the site's tables of cases, with the rules of its timers, and the application's own part with its screens. It packs the application's data, and has the site's search, servings, shopping list, estimate and ingredients' figures, with a widget for the shopping list and timers for a recipe's steps. Its page says what it does. | [application](components/application.md) |
| The nutrients | An estimate on each recipe page of what one serving and the whole recipe hold, with a notice that names what it leaves out. The whole recipe's figures follow the servings a reader sets. A page in each site language shows the energy and the nutrients of 100 g of each ingredient, with the food table they come from and its credit. | [nutrients](components/nutrients.md) |
| The shopping list | Adds up the ingredients of the recipes a reader picks, in the browser, from the data file the build script writes. Follows the walk of the store a reader chooses, with each item's shelf ([ADR 0020](adr/0020-the-list-follows-a-chosen-store-s-shelves.md)). Also scales the amounts on a recipe page, and the whole recipe's figures in its estimate. | [shopping-list](components/shopping-list.md) |
| The search | Finds a recipe on an index by a word of its title or of an ingredient, and by tag, in the browser. | [search](components/search.md) |
| The service worker | Keeps a copy of the site in a reader's browser, in the languages the reader has opened, so that these work without a connection. | [offline](components/offline.md) |
| The Pages workflow | Runs the build script on every push to `main` and publishes the result with GitHub Pages. | [build-script](components/build-script.md#files) |
| Agent files | Give every coding agent the rules and pointers it needs each session. | [ADR 0003](adr/0003-agent-instructions.md) |
| Claude Code tooling | Runs the checkers at the right moments and guards against risky commands. | [.claude/README.md](../.claude/README.md) |
| CI | Runs the same checks on every push and pull request. | [.github/workflows/docs.yml](../.github/workflows/docs.yml) |
| The application's workflow | Writes the application's data, then builds and tests `android/` with Gradle, on every pull request and every push to `main`. One of its tests adds up the repository's own recipes with the site's script and with the Kotlin, and compares the two. It keeps the build that is no release, for the owner's phone, and runs the application on an emulator. The site's checks and the Pages workflow never wait for it. | [application](components/application.md#build-and-test-it) |
| The release workflow | Makes a release of the application when the owner starts it by hand, from `main`: one job asks whether the commit may be released and builds the file with no secret, and a second signs it and attaches it to a release ([ADR 0022](adr/0022-releases-of-this-repository-carry-the-application-signed.md)). | [releases](components/releases.md) |

The tools in `tools/`:

- `tools/docs_check.py` checks the docs. Its settings are in `tools/docs_check.toml`.
- `tools/scaffold.py` creates ADRs, backlog items and planned tasks.
- `tools/recipe_check.py` checks the site settings, the catalogue and the recipe files.
- `tools/build_site.py` builds the site into `_site/`. It reads the recipes through the recipe checker, and its own texts and templates from `site/`. With `--app` it also writes the application's data into `_app/`.
- `tools/release_check.py` says whether a commit can be released: its version is the CHANGELOG's newest, the checks passed on it, and the version has no release yet. The release workflow runs it before it builds.
- `tools/find_shelves.py` reads the shelves of ingredients off the website of a store of S Group, for the `find-shelves` skill. It writes nothing. It is the only tool here that asks another host for anything, and no check, hook or workflow runs it.

The shopping list and the search are not tools: their scripts are in `site/static/`, and the build copies them into the site. The service worker is a template in `site/templates/`, which the build fills with the lists of the site's files. The application is built by Gradle, in `android/`, with what Gradle downloads. No tool here runs Gradle, and no hook does.

## Data flow

A change to the repository is checked four times, each time more completely:

```text
edit a page ──► after-edit hook: docs_check --files <page>        (seconds, that page only)
     │
     ▼
end of turn ──► Stop hook: docs_check --strict + recipe_check + tests + Node tests, if the tree changed since the last green run
     │
     ▼
pull request ─► CI: docs_check --strict + recipe_check + tests + Node tests + "no tracked ignored files"
     │
     ▼
review ───────► a person (or the review skill) reads the page against the code: no checker can
```

The docs checker cannot tell whether the words are still true, and the recipe checker cannot tell whether a translation is right. The last step stays human.

A change to `android/`, to a table of cases that the Kotlin reads, to the shopping list's script, or to what a picture of a screen shows is also checked by the application's workflow on its pull request. No hook runs Gradle: a session that changes `android/` runs it itself ([application](components/application.md#build-and-test-it)).

The tests build the site from the repository's own recipes, so a change that breaks the build fails the Stop hook and CI. The Node tests are those of the shopping list's and the search's scripts: they need Node and install nothing ([ADR 0008](adr/0008-the-shopping-list-lives-in-the-browser-with.md), [ADR 0012](adr/0012-the-search-runs-in-the-browser-and-sends.md)). The site's build needs only Python.

A recipe gets in through the `add-recipe` skill and a review ([ADR 0009](adr/0009-recipes-are-added-by-the-add-recipe-skill.md)). The source material stops at the session ([ADR 0010](adr/0010-source-material-is-never-committed-web-recipes-are.md)):

```text
photo, text or link ──► add-recipe skill ──► recipe file + catalogue entries ──► pull request ──► review, merge ──► main
        │
        └─ never written into the repository
```

A merged change reaches a reader like this:

```text
main ──► Pages workflow: build_site.py ──► _site/ ──► GitHub Pages ──► reader's browser
              │
              ├─ recipe check fails, or a site text lacks a language: nothing is built
              └─ a link would break under the site's path: nothing is built
```

A build that fails deploys nothing, and the published site stays as it was.

The application's data takes another way, and never reaches GitHub Pages. The application's workflow writes it, and the application's build packs it. The release workflow does the same for the file of a [release](components/releases.md#how-it-works), which is how the application reaches a phone:

```text
a checkout ──► build_site.py --app ──► _site/, as above
                    │
                    └────────────────► _app/ ──► the Android application's build, which packs it
```

A reader finds the newest release by the link under the recipes of each index, whose address is `application` in `site.toml` (RF-40), and installs its file by the [guide](guides/install-the-application.md).

A reader's shopping list never reaches the repository or any server:

```text
reader's browser: picks ──► local storage ──► the list's page: data file + script ──► the list
                                  ▲                                                      │
                                  └── another browser opens the link ◄── a shared link ◄─┘
```

The Android application keeps a list of its own on the phone, in the same form, and the same link carries a copy between a browser and the application ([application](components/application.md#the-shopping-lists-screen)).

Neither does what a reader searches for: the search compares it with the index in the browser, and keeps it in the address's fragment.

Once a language has been opened, its pages come from the browser's own copy of the site:

```text
first page of a language ──► the service worker fetches all of that language ──► the copy
later pages ───────────────► from the copy, with or without a connection
                                 └─ a page or a static file changed: the worker fetches the
                                    languages it holds again, and the page reloads once
```

## Repo layout

Every tracked top-level entry has a row here. `docs_check.py` fails on an entry that is missing and on a row for an entry that does not exist.

| Path | What |
|---|---|
| `.claude/` | Claude Code hooks, rules, skills and agents, among them the `add-recipe` and `find-shelves` skills ([.claude/README.md](../.claude/README.md)) |
| `.editorconfig` | Editor settings: UTF-8, LF, final newline |
| `.gitattributes` | LF line endings for every text file but Gradle's script for Windows, and the files that are no text |
| `.github/` | The CI workflow, the Pages workflow, the application's workflow, the release workflow, the PR template and the issue templates |
| `.gitignore` | Build output, such as `_site/`, `_app/` and what Gradle writes in `android/`, and local files. Committed docs never link into ignored paths. |
| `AGENTS.md` | Rules and pointers for every coding agent |
| `CHANGELOG.md` | What each release changed, for its users |
| `CLAUDE.md` | Imports `AGENTS.md` and adds what is specific to Claude Code |
| `CONTRIBUTING.md` | Workflow, which page owns what, and the Definition of Done |
| `LICENSE` | The licence: all rights reserved, whose the figures of the food tables are, whose the shelves of a store from its site are, and whose Gradle's wrapper and the libraries that the application packs are |
| `README.md` | What the repository is, and where to start |
| `SECURITY.md` | Reporting, what must never be committed, the signing key, and what the tools do |
| `android/` | The Android application's Gradle project: its rules in Kotlin with their tests, the application's own part with its screens, its widget and its timers, their tests and their pictures, and Gradle's wrapper ([application](components/application.md)) |
| `catalogue/` | The ingredient catalogue, the store sections, the units, the tags, the food tables and the stores ([recipe-format](reference/recipe-format.md#the-catalogue)) |
| `docs/` | The documentation ([map](README.md)) |
| `plans/` | Plans, logs and reviews of planned tasks ([plans/README.md](../plans/README.md)) |
| `recipes/` | One folder per recipe: its recipe file and its photos ([recipe-format](reference/recipe-format.md#the-recipe-file)) |
| `site/` | What the build script makes pages from, beside the recipes: the site's own texts, the page templates with the service worker's, and the static files, among them the shopping list's and the search's scripts ([build-script](components/build-script.md#files)) |
| `site.toml` | The site settings: the site languages, the site's address, the address where the application is, and the photo limit |
| `tests/` | Tests of the tools, the hooks and the files of the application's build, in `tests/js/` the Node tests of the shopping list's and the search's scripts with the site's side of the application's [comparison](components/application.md#the-comparison-on-the-repositorys-own-recipes), and the [tables of cases](components/shopping-list.md#the-tables-of-cases) that those tests and the application's read |
| `tools/` | The docs checker, its settings, the scaffolder, the recipe checker, the build script, the release check and the script that reads a store's shelves off its site |

## Not built yet

Each part gets its row under Components when it exists.

- A generator for indexes. The ADR and backlog indexes are written by hand, through `scaffold.py`, and the checker holds them to the files.
- A check that a page's words match the code. That stays with review.
