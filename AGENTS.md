# Agent instructions

This repository holds its owner's recipes and builds the website they are read on: in Swedish, Finnish, English and Russian, with a shopping list for the recipes a reader picks. The site is public, and the repository is treated as public whether or not it is private ([ADR 0005](docs/adr/0005-publish-from-a-public-repository-to-a-public.md)). So it must never hold source material or anything else that is not the owner's to publish ([ADR 0010](docs/adr/0010-source-material-is-never-committed-web-recipes-are.md)).

This file holds the rules every coding agent follows. Claude Code reads it through [CLAUDE.md](CLAUDE.md); other agents read it directly. Facts live in [docs/](docs/README.md). This file points at them and never copies them: read the page you touch.

## Map

| Path | What |
|---|---|
| `recipes/`, `catalogue/`, `site.toml` | The recipe files, the catalogue (ingredients with their figures, store sections, units, tags, food tables, and stores with their shelves) and the site settings. Their format is [recipe-format](docs/reference/recipe-format.md). |
| `site/` | The site's own texts, the page templates and the static files ([build-script](docs/components/build-script.md)): the scripts of the [shopping list](docs/components/shopping-list.md) and the [search](docs/components/search.md), and the [service worker](docs/components/offline.md). |
| `docs/` | The documentation. [docs/README.md](docs/README.md) is the map, and every file there is listed in it. |
| `docs/adr/` | Decision records: why things are as they are. |
| `docs/reference/` | Contract pages. Code cites their ids (`P-1`, `RF-3`, `AD-3`), never their section numbers. |
| `docs/backlog/` | Open work, one file per item. |
| `docs/roadmap/status.md` | The status of planned tasks. It is the only place status lives. |
| `plans/` | Plans, logs and reviews of planned tasks ([plans/README.md](plans/README.md)). |
| `tools/` | `docs_check.py` (the docs checker), `recipe_check.py` (the recipe checker), `build_site.py` (builds the site into `_site/` and, when asked, the [application's data](docs/reference/application-data.md) into `_app/`), `release_check.py` (says whether a commit can be [released](docs/components/releases.md)) and `scaffold.py` (creates numbered records). |
| `tests/` | Tests of the tools, the hooks and the files of the application's build, in `tests/js/` the Node tests of the shopping list's and the search's scripts, and the [tables of cases](docs/components/shopping-list.md#the-tables-of-cases) that those tests and the application's read. |
| `android/` | The Android [application](docs/components/application.md)'s Gradle project: the rules that exist twice, written again in Kotlin, and the application's own part. |
| `.claude/`, `.github/` | Agent tooling, among it the `add-recipe` skill, CI, the Pages workflow, the application's workflow, the release workflow and the PR template. |

The full layout is in [docs/architecture.md](docs/architecture.md#repo-layout).

## Checks

- `python3 tools/docs_check.py --strict`: every docs rule below that a machine can check. The output is `file:line: message`.
- `python3 tools/recipe_check.py`: the settings, the catalogue and every recipe file against the [recipe format](docs/reference/recipe-format.md). Each message ends with the rule's id.
- `python3 -m unittest discover -s tests`: the tests of the tools, the hooks and the files of the application's build. They build the site from the repository's recipes, so a broken build fails here.
- `node --test tests/js/*.test.js`: the tests of the shopping list's and the search's scripts. They need Node 22 or later, and install nothing ([ADR 0008](docs/adr/0008-the-shopping-list-lives-in-the-browser-with.md), [ADR 0012](docs/adr/0012-the-search-runs-in-the-browser-and-sends.md)).

CI runs the same commands ([.github/workflows/docs.yml](.github/workflows/docs.yml)). A change is ready when they pass and the [Definition of Done](CONTRIBUTING.md#definition-of-done) holds.

The application has a check of its own, which is none of these four: `./gradlew build` in `android/` builds it and runs its tests, after `python3 tools/build_site.py --app` wrote the data it packs. It needs the Android SDK and downloads its libraries, so the application's workflow runs it on each pull request, and never the Stop hook. A change to `android/`, to a table of cases that the Kotlin reads, or to what a [picture of a screen](docs/components/application.md#the-pictures-of-the-screens) shows must pass it too: a session [sets the SDK up](docs/guides/set-up-the-android-build.md) and runs it before it pushes ([ADR 0021](docs/adr/0021-a-native-android-application-packs-the-recipes-and.md)).

## Invariants

Each invariant is a principle in [docs/reference/principles.md](docs/reference/principles.md). Changing one needs an ADR that supersedes the one it names.

- **Docs change in the same commit as the code.** If the code has to deviate from the docs, fix the docs. If the deviation changes a decision, write an ADR (P-2, [ADR 0002](docs/adr/0002-documentation-system.md)).
- **One home per fact.** Before you write a fact, find its home in [Which page owns what](CONTRIBUTING.md#which-page-owns-what). Anywhere else, link to it (P-1).
- **Accepted ADRs are not rewritten.** A changed decision gets a new ADR that supersedes the old one. Only an old ADR's Status line changes (P-3, [ADR 0001](docs/adr/0001-record-architecture-decisions.md)).
- **Agent files hold rules and pointers, not status or history.** This file stays within 120 lines and `CLAUDE.md` within 60 (P-4, [ADR 0003](docs/adr/0003-agent-instructions.md)).
- **Durable files never cite process records.**
  - Code, comments and docs cite ADRs, contract ids and docs pages.
  - They never cite a file in `plans/` or in the audits folder.
  - No committed file links to an ignored path (P-5).
- **Cite stable ids, not section numbers.** That means ADR numbers, `P-n`, `DOD-n`, `RF-n`, `AD-n` and backlog item numbers. The checker fails on an id that does not exist (P-5).

## Change together

- **New top-level file or folder:** add a row to [Repo layout](docs/architecture.md#repo-layout).
- **New tool in `tools/`:** name it in [docs/architecture.md](docs/architecture.md) and give it a docs page if it has settings.
- **New docs checker setting:** describe it in [docs/components/docs-checker.md](docs/components/docs-checker.md).
- **New hook or skill:** add it to the tables in [.claude/README.md](.claude/README.md).
- **New status value:** update [status.md](docs/roadmap/status.md#status-values), `tools/docs_check.toml`, the session-start hook and the skills that set the value.
- **The recipe format:** [recipe-format](docs/reference/recipe-format.md), `tools/recipe_check.py` and its tests, `tools/build_site.py` with the application's data, every recipe file, and the `add-recipe` skill, which writes one ([ADR 0007](docs/adr/0007-one-recipe-file-holds-every-language-ingredients-have.md), [ADR 0009](docs/adr/0009-recipes-are-added-by-the-add-recipe-skill.md)).
- **A step's times:** RF-39 in the [recipe format](docs/reference/recipe-format.md#the-recipe-file), `STEP_TIMES` and `times` in `tools/recipe_check.py` and its tests, `Site.app_recipe` in `tools/build_site.py`, which writes them into the application's data (AD-13), and the `add-recipe` skill and its guide. No page of the site shows one, which a test of the build holds ([ADR 0021](docs/adr/0021-a-native-android-application-packs-the-recipes-and.md)).
- **New recipe:** follow [Add a recipe](docs/guides/add-a-recipe.md): the recipe file, the catalogue entries it needs, and a pull request (ADR 0009).
- **What may be committed:** a new ADR, [SECURITY.md](SECURITY.md), the `add-recipe` skill and its guide (ADR 0010).
- **What may be committed of a store:** a new ADR that supersedes [ADR 0020](docs/adr/0020-the-list-follows-a-chosen-store-s-shelves.md), SECURITY.md, RF-36 in the [recipe format](docs/reference/recipe-format.md#stores), the header of `catalogue/stores.toml`, the `add-recipe` skill and its guide and, for shelves from a store's site, the [LICENSE](LICENSE) and the README.
- **Which amounts change dimension when a recipe is written down:** a new ADR that supersedes [ADR 0015](docs/adr/0015-a-tin-or-a-packet-is-written-by.md), the `add-recipe` skill and its guide. The sizes of the units and the rounding are the skill's own.
- **New site text:** add it to `site/texts.toml` in every site language, to `TEXT_KEYS` in `tools/build_site.py`, and to the table in [build-script](docs/components/build-script.md#the-sites-own-texts). It is then in the application's data, unless `APP_WRITTEN` or `SITE_ONLY` and AD-7 name it. A text of the application alone has a key that starts with `app_`, and no page shows it.
- **A template, the stylesheet or a script no test runs** (`language.js`, `shopping-list-page.js`, `search-page.js`, `offline.js`, the service worker): build the site and look at it in a browser ([Preview the site](docs/guides/preview-the-site.md)). No check can tell whether a page looks right.
- **A rule of the shopping list's or the search's script:** its table of cases in `tests/` first, then the script, the Kotlin in `android/rules/` where the application [has the rule](docs/components/application.md#the-rules-in-kotlin), and the rule's home. A case in a test file alone holds one implementation only. A new table is read by a Node test and by a Kotlin test, or is named in `NOT_YET` of `tests/test_tables.py`, and is named on the script's page ([tables of cases](docs/components/shopping-list.md#the-tables-of-cases), ADR 0021).
- **What a search finds a recipe by:** `Site.found_by` and `Site.index` in `tools/build_site.py`, `site/static/search.js`, `Search.kt` in `android/rules/`, `tests/search.json`, [search](docs/components/search.md) and AD-10 (ADR 0012). The application's index asks the rule, and `IndexSearchTest` holds its screen to the table.
- **What is kept for offline use, or how the copy is renewed:** `site/templates/sw.js`, `site/templates/not-kept.html`, `Site.worker` in `tools/build_site.py`, `site/static/offline.js` and [offline](docs/components/offline.md). Keeping another set of pages, or every photo, needs an ADR that supersedes ADR 0014.
- **A file the built site gains:** it must be written before `Site.worker` runs, or it is not kept for [offline use](docs/components/offline.md#pitfalls) ([ADR 0014](docs/adr/0014-keep-one-language-at-a-time-offline-and.md)).
- **The site's address:** `address` in `site.toml`, the places the [build script](docs/components/build-script.md#pitfalls)'s page lists (ADR 0005), and the application's data, which holds it and each list's page (AD-3, AD-17).
- **Which lines the shopping list leaves off:** `Site.left_off` in `tools/build_site.py`, which a recipe's estimate leaves out by too (ADR 0023), `totals` in `site/static/shopping-list.js` and `tests/list-added-up.json`, the site text `list_off_hint`, [Adding up](docs/components/shopping-list.md#adding-up), how the list differs in the [recipe format](docs/reference/recipe-format.md#how-an-ingredient-is-shown), and the [guide](docs/guides/use-the-shopping-list.md). Another kind of line needs an ADR beside [ADR 0016](docs/adr/0016-the-shopping-list-leaves-off-what-a-cook.md).
- **How the shopping list follows a chosen store, or what it says of one:** `Site.store` in `tools/build_site.py`, `storeOf`, `named`, `dateText`, `addUp` and `asText` in `site/static/shopping-list.js` and their tables of cases, `fillStores` and `drawStore` in `site/static/shopping-list-page.js`, the store's parts in `site/templates/list.html` with the site texts `list_store_…` and `list_shelf`, [A chosen store](docs/components/shopping-list.md#a-chosen-store) with [the page's part](docs/components/shopping-list.md#the-store-on-the-lists-page), the [guide](docs/guides/use-the-shopping-list.md#5-follow-a-stores-shelves) and how the list differs in the [recipe format](docs/reference/recipe-format.md#how-an-ingredient-is-shown). Another arrangement needs an ADR that supersedes ADR 0020.
- **The shopping list's data file:** `Site.data` and `Site.store` in `tools/build_site.py`, `site/static/shopping-list.js`, [The data file](docs/components/build-script.md#the-data-file) and AD-17, by which the application's data holds the file whole (ADR 0008, ADR 0020).
- **How a number is written:** `number` and `hundredths` in `tools/recipe_check.py`, which the build writes by and the check judges a quantity by, `number` in `site/static/shopping-list.js` and in `Written.kt` of `android/rules/`, `tests/numbers.json`, which the tests of all three read, and RF-15 and RF-21 in the [recipe format](docs/reference/recipe-format.md).
- **What a recipe page's amounts, or its estimate's figures of the whole recipe, are scaled from:** `Site.ingredient`, `Site.recipe`, `Site.estimate`, `Site.figure_rows`, `Site.figure_lines` and `scales_from` in `tools/build_site.py`, with `Site.app_line` and `Site.app_estimate` for the application's data (AD-12, AD-15), `site/templates/recipe.html`, `scaled` and `scaledFigure` in `site/static/shopping-list.js` and in `Scaled.kt` of `android/rules/`, with `tests/scaled-amounts.json` and `tests/scaled-figures.json`, `site/static/shopping-list-page.js` and [What the script scales from](docs/components/build-script.md#what-the-script-scales-from).
- **The stored shopping list or its link:** raise `VERSION` in `site/static/shopping-list.js`, and update every list in the tables of cases and the places [shopping-list](docs/components/shopping-list.md#changing-a-format) names.
- **The output folder:** `OUT` in `tools/build_site.py`, `.gitignore` and the Pages workflow ([ADR 0006](docs/adr/0006-build-the-site-with-a-standard-library-python.md)).
- **The form of the application's data:** the `Site.app…` functions in `tools/build_site.py`, `tests/test_app_data.py`, the rule with its example on the [contract page](docs/reference/application-data.md), and `Data.kt` in `android/app/`, which reads it. A change that breaks what reads it raises `APP_VERSION`, the page's version and `DATA_VERSION`. Its folder is `APP_OUT` and `.gitignore`, and no workflow of the site writes it (AD-1, ADR 0021).
- **New unit:** add it to `catalogue/units.toml` and to the [Units](docs/reference/recipe-format.md#units) table.
- **New store, or a store's shelves:** its entry in `catalogue/stores.toml`, as [Write down a store's shelves](docs/guides/add-a-recipe.md#write-down-a-stores-shelves) says. A `walk` is never sorted by its labels, and a store's id is never used again (RF-2, RF-37).
- **A store's date:** `checked` moves only with the whole of the store's `walk` and `shelves`, in one pull request. One changed shelf leaves it alone (RF-35, ADR 0020).
- **New food table:** read its licence on its own site first. Then `catalogue/food-tables.toml`, the [Food tables](docs/reference/recipe-format.md#food-tables) table, the [guide](docs/guides/add-a-recipe.md#look-up-an-ingredients-figures) and the [LICENSE](LICENSE) ([ADR 0017](docs/adr/0017-nutrient-figures-come-from-open-food-tables-a.md)).
- **The list of figures, or how far they may stray:** `FIGURES` and the margins in `tools/recipe_check.py` and its tests, the [Figures](docs/reference/recipe-format.md#figures) table, every ingredient that has figures, the guide, and the foods that the [recipe checker](docs/components/recipe-checker.md#pitfalls)'s page and troubleshooting say fail. A figure also needs its name and its unit among the site texts, and its place in what [nutrients](docs/components/nutrients.md#settings) lists.
- **How a figure is written:** `figure` in `tools/build_site.py`, `figure` in `site/static/shopping-list.js` and in `Written.kt` of `android/rules/`, `tests/figures.json`, which the tests of all three read, and [How a figure is written](docs/components/nutrients.md#how-a-figure-is-written).
- **Which lines a recipe's estimate counts:** `Site.sum`, `Site.left_off` and `Site.left_out` in `tools/build_site.py` and their tests, the notice's site texts `estimate_…`, [nutrients](docs/components/nutrients.md#the-estimate-on-a-recipe-page), the [guide](docs/guides/use-the-site.md#9-see-what-a-serving-holds) and troubleshooting. A line that is left out is named or has its sentence in the notice. Another rule needs an ADR that supersedes [ADR 0023](docs/adr/0023-the-estimate-counts-what-every-cook-needs-on.md).
- **How a line is weighed, or which measures have a weight:** `WEIGHTS` and `WEIGHED_BY` in `tools/recipe_check.py` and its tests, `MEASURES`, `weight_of` and `Site.grams` in `tools/build_site.py`, the site texts `nutrition_weight_…` and `nutrition_from_…`, RF-32 and RF-33 in the [recipe format](docs/reference/recipe-format.md#weights), [nutrients](docs/components/nutrients.md#the-estimate-on-a-recipe-page) and the [guide](docs/guides/add-a-recipe.md#write-the-weights). A weight that converts an amount needs an ADR that supersedes ADR 0017.
- **What the site says of how a recipe's figures are estimated:** the notice's site texts `estimate_…`, and `nutrition_how_sum`, `nutrition_how_left_out` and `nutrition_how_estimate`, in every site language (ADR 0023).
- **Where a figure is shown:** the food tables' credits must be on the page or a link away ([nutrients](docs/components/nutrients.md#pitfalls), ADR 0017). A recipe's figures never stand without the notice, and the recipe data, the search and the shopping list hold none (ADR 0023). In the application's data they stand in an estimate with its notice or among the ingredients' figures, and nowhere else (AD-15, AD-16, AD-19). The application draws a recipe's figures by `EstimateBox` alone, with the notice, and names the food tables on the screen of the ingredients' figures.
- **A food table's new edition:** its `edition` and `credit`, the figures taken from it, and its line in the LICENSE.
- **New site language:** add it to `site.toml`, then to every text the recipe check and the build name. The application gains its name and its recipes in it by itself, and needs a picture of a recipe in it.
- **A screen of the application:** its test in `android/app/src/test/`, its [pictures](docs/components/application.md#the-pictures-of-the-screens), taken anew and looked at, and the [application](docs/components/application.md#the-screens)'s page. No session can run the application, so the pull request says what the owner looks at [on a phone](docs/components/application.md#try-a-change-on-a-phone). A colour of the site changes in `site/static/site.css` and in `Theme.kt` together.
- **What a phone lets the application do:** its manifest, the written list in `BuiltFileTest`, `tests/test_android.py`, the [application](docs/components/application.md#what-a-phone-lets-it-do)'s page and [SECURITY.md](SECURITY.md). A new permission is one that ADR 0021 names, or a new ADR, as [ADR 0025](docs/adr/0025-the-built-file-keeps-the-permission-that-androidx.md) is for the one that AndroidX adds. The network is never one.
- **A version that the application's build pins, or a library it uses:** `android/gradle/libs.versions.toml`, or the wrapper's settings with `gradle-wrapper.jar` for Gradle itself, in a pull request ([application](docs/components/application.md#pitfalls)). A packed library also has its maker in `makerOf` of `Licences.kt` and in the [LICENSE](LICENSE). One that is neither Google's AndroidX nor Kotlin's makers', nor one of the two of [ADR 0024](docs/adr/0024-the-application-also-packs-the-two-small-libraries.md), needs an ADR beside ADR 0021.
- **A release of the application:** `versionCode` and `versionName` in `android/app/build.gradle.kts` with the version's section of the [CHANGELOG](CHANGELOG.md), in one pull request. `tools/release_check.py` holds them together, and the owner then starts the workflow ([Make a release](docs/guides/make-a-release.md), [ADR 0022](docs/adr/0022-releases-of-this-repository-carry-the-application-signed.md)).
- **The release workflow, what it asks before it builds, or the name of a secret:** `.github/workflows/release.yml`, `tools/release_check.py`, `tests/test_release.py`, [releases](docs/components/releases.md), the guide, troubleshooting and [SECURITY.md](SECURITY.md#the-signing-key). Only its job `sign` names the environment, and each action is pinned to a commit (ADR 0022).
- **A store's shelves that are taken away:** its entry in `catalogue/stores.toml`, then a release without them, and the older releases' files deleted ([guide](docs/guides/make-a-release.md#when-a-stores-shelves-are-taken-away)). The pages that promise it: the LICENSE, SECURITY.md, RF-36, the guide to adding a recipe and the header of `catalogue/stores.toml`.
- **What the application's build downloads from:** the repositories in `android/settings.gradle.kts`, `tests/test_android.py`, the [application](docs/components/application.md#settings)'s Settings, the [guide](docs/guides/set-up-the-android-build.md), troubleshooting and [SECURITY.md](SECURITY.md).
- **New decision:** add an ADR with `python3 tools/scaffold.py adr "Title"`, and supersede the old ADR if there is one.

## Docs and ADRs

- The writing rules are in [doc-style](docs/conventions/doc-style.md), and the words to use are in the [glossary](docs/glossary.md).
- Write an ADR when you choose between real alternatives and later changes must respect the choice. The list of cases is in [the ADR README](docs/adr/README.md#when-to-write-one).
- Status moves in [status.md](docs/roadmap/status.md). History goes in the task's `log.md`, the ADRs and the [CHANGELOG](CHANGELOG.md). It never goes in this file.
- In your final message, say which docs pages and ADRs you changed, or why none were needed.

## Style

- Commits follow the [commit message rule](docs/conventions/commit-messages.md).
- Comments explain why (what broke, the trade-off), not what the next line does.
- Never commit secrets, real personal data, source material or build output ([SECURITY.md](SECURITY.md)).
- No session makes a release of the Android application, starts the workflow that makes one, or is given its signing key ([ADR 0022](docs/adr/0022-releases-of-this-repository-carry-the-application-signed.md)).
