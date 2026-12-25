# Task 004 plan: Offer the recipes as an Android application

- **Status row:** [status.md](../../docs/roadmap/status.md)
- **Created:** 2026-12-23
- **Approved:** 2026-12-23, by the merge of [#40](https://github.com/vronnblom/recipes/pull/40)

Frozen once merged. After merge, only the Workstages rows and the Amendments section change.

## Goal

The recipes become an Android application as well as a site. It is written natively, holds every recipe, language and photo from the moment it is installed, puts the shopping list on the phone's home screen as a widget, and rings a timer that a reader starts from a recipe's step. It asks no host for anything. The owner asked for an application on 2026-12-22 (backlog item 015) and chose this way on 2026-12-23. The decisions are in [ADR 0021](../../docs/adr/0021-a-native-android-application-packs-the-recipes-and.md), [ADR 0022](../../docs/adr/0022-releases-of-this-repository-carry-the-application-signed.md) and [ADR 0023](../../docs/adr/0023-the-estimate-counts-what-every-cook-needs-on.md).

## What was checked

Each claim was read against the code or tried on 2026-12-23:

- **Backlog item 015 holds.** `site/templates/` and `site/static/` hold no manifest and no icon, and the build writes none.
- **The item says that a browser's list does not move to an application.** It can: the list's link carries all of it, and an application that reads the link takes a copy ([shopping list](../../docs/components/shopping-list.md#the-link)).
- **The rules that follow from what a reader does are in two modules.** `site/static/shopping-list.js` gives 28 functions and constants, and `site/static/search.js` gives 12. Each is written again in Kotlin.
- **A recipe's sum of energy and nutrients is not among them.** `Site.sum` in `tools/build_site.py` works it out in fractions. The script only writes the whole recipe's figures again for other servings (`scaledFigure`).
- **The Node tests hold their cases in the test files.** `tests/js/shopping-list.test.js` has 67 tests and `tests/js/search.test.js` has 15. Only `tests/numbers.json` and `tests/figures.json` are tables that a second implementation can read.
- **Three things rest on the browser's own knowledge of a language:** the order of names on the list (`localeCompare`), a capital first letter (`toLocaleUpperCase`) and the day a store was checked (`toLocaleDateString`). Kotlin on a JVM and Kotlin on a phone may each answer differently. The tables must hold names with å, ä, ö, ё and й.
- **The site's link is the page's own address.** `shopping-list-page.js` builds it from `window.location.href`. The application builds it from `address` in `site.toml`, the language and `shopping-list.html`.
- **A step is a text in each site language, and nothing else** (RF-13). The steps of today's recipes name times in words: twelve hours and an hour and a half in `artsoppa`, and several in `focaccia`, some as a range.
- **A recipe page holds what its amounts are scaled from** as `data-quantity`, not rounded ([build script](../../docs/components/build-script.md#what-the-script-scales-from)). The application's data needs the same numbers.
- **No recipe has a photo today.** The tests' own collection has one, so a test can hold the photos, and only that.
- **The `add-recipe` skill is 80 lines of the 80 it may have.** What it gains about a step's times replaces a line, or goes in the guide.
- **`AGENTS.md` is 98 lines of the 120 it may have.**
- **ADR 0018 was cited in the durable docs and in comments** of `tools/build_site.py`, `tests/test_build_site.py`, `site/texts.toml` and `site/static/site.css`. The docs name ADR 0023 from this plan's pull request on. The comments wait for WS 1, because the session of the plan wrote no code.
- **The repository is public, has no release, and the site is served.** A release's file can be downloaded only while the repository is public.

## What a session can do

Tried in the session of 2026-12-23, on a session's own machine, with nothing committed:

- **The Android SDK installs.** The command-line tools, a platform, the build tools and the platform tools came from `dl.google.com` in about three minutes. Java 21 and Gradle 8.14 are on the machine.
- **Google's tool reports its use to Google** unless it is run with `--no-metrics`. A session runs it so.
- **A build needs these hosts:** `dl.google.com` for the SDK and Google's libraries, `repo.maven.apache.org` and `repo1.maven.org` for Maven Central, `plugins.gradle.org`, and `services.gradle.org` for Gradle itself.
- **Maven Central answered "too many requests" to the session's machine,** again and again. Google's copy of it, `maven-central.storage-download.googleapis.com`, answered every time. A session points Gradle and the test library at the copy, in its own settings and in no committed file.
- **A throwaway application was built, tested and linted** in about 40 seconds: an installable file, a JVM test and Android's lint.
- **A test on a plain JVM pressed a box on a Compose screen and saved a picture of the screen,** in 24 seconds, with Robolectric and Roborazzi. So a session can test what a screen does and show what it looks like.
- **These were tried with older versions** than the newest of 2026-12-23: the Android Gradle plugin 8.13, Kotlin 2.2 and the Compose libraries of 2025-09. The newest pair is untried here.
- **No emulator runs.** The machine has no hardware virtualisation. Forced to do without, the emulator started Android in eight and a half minutes, its system services kept restarting, an installed application did not stay, and the screen stayed black.
- **A session can't read a workflow's run.** GitHub's Actions paths are refused to it. It learns a check's result from the pull request's events.

Read on GitHub's own pages on 2026-12-23, and not tried:

- **CI's Linux runner has the Android SDK and Java 17 and 21,** and supports hardware virtualisation once a workflow step allows it, on a public and on a private repository. So CI can build and test, and may be able to run an emulator. WS 5 tries it.

What follows for every workstage:

- **A rule is shown by a table of cases** that both implementations read.
- **A screen is shown by a JVM test and by pictures that the pull request holds,** so GitHub shows a changed screen beside the old one.
- **What only a phone shows is shown on the owner's phone:** the widget on a home screen, a timer that rings with the screen off, an install, an update. Each workstage that builds part of the application says what the owner installs and looks at.

## Done when

- [ ] **D-1.** ADR 0021 names the way and what the application is, ADR 0022 how it is released and where its key is kept, and ADR 0023 what the estimate is in both. Each is Accepted. Shown by the [ADR index](../../docs/adr/README.md#index).
- [ ] **D-2.** A reader installs the application on an Android phone from a release of this repository, opens it from the phone's applications, where it has no address bar, and reads a recipe and the shopping list with and without a connection. Shown on the owner's phone: the log of WS 12 records the phone's Android, the release, and each step with a connection and in flight mode.
- [ ] **D-3.** Everything is on the phone from the install: every recipe in every site language, with every photo. Shown by a test of the build that holds the application's data to the collection, for each recipe, language and photo; by a JVM test that the application lists each; and on the owner's phone, in flight mode straight after the install.
- [ ] **D-4.** The application asks no host for anything. Shown by a test in CI that reads the permissions of the built file and fails on any outside a written list, which lacks the network; by the same test for Android's backup; and by the task review reading what the application packs for a library of another maker. A library that only a test or the build uses is not packed.
- [ ] **D-5.** The application's data is a contract. Shown by its page in `docs/reference/` with an id for each rule and a version, by tests of the build for each rule, and by a test that the folder Pages serves and the service worker's lists are the same with and without it.
- [ ] **D-6.** A recipe reads as on the site: its facts, each ingredient line (RF-18 to RF-21), the groups, an optional ingredient and a choice (RF-23 to RF-27), the steps, the notes and the source ([ADR 0010](../../docs/adr/0010-source-material-is-never-committed-web-recipes-are.md)). Shown by JVM tests on the repository's own recipes, and by pictures of one recipe in each site language.
- [ ] **D-7.** The servings scale a recipe's amounts as the site does. Shown by the tables of numbers and of scaled amounts, which the Node tests and the Kotlin tests both read.
- [ ] **D-8.** The search and the tags find what the site finds ([ADR 0012](../../docs/adr/0012-the-search-runs-in-the-browser-and-sends.md)). Shown by a table that both read, and by a JVM test of the screen.
- [ ] **D-9.** The shopping list is the site's: what it adds up, what it leaves off ([ADR 0016](../../docs/adr/0016-the-shopping-list-leaves-off-what-a-cook.md)), how it follows a chosen store ([ADR 0020](../../docs/adr/0020-the-list-follows-a-chosen-store-s-shelves.md)), what a tick, a removal and an addition do, and how it is tidied. Shown by tables that both read, and by a test that adds up the repository's own recipes with both and compares.
- [ ] **D-10.** A list moves between a browser and the application. The application keeps the list in the form of the site's stored list, reads a link of every version the site reads, refuses what the site refuses, and writes a link to the published site. Shown by tables that both read, and on the owner's phone: a list goes from a browser to the application and back.
- [ ] **D-11.** A recipe's estimate and the ingredients' figures are as ADR 0023 and [ADR 0017](../../docs/adr/0017-nutrient-figures-come-from-open-food-tables-a.md) have them. Shown by JVM tests: a recipe's figures never stand without the notice, a recipe with no counted line shows none, the food tables' credits are one step away, and a figure is written as `tests/figures.json` has it.
- [ ] **D-12.** The widget shows what is still to buy in the list's order, and an item is ticked on it. Shown by JVM tests of what the widget is given, and on the owner's phone.
- [ ] **D-13.** A recipe file states a step's times, and a timer started from a step rings with the screen off and with another application open. Shown by the recipe check's tests for the new rules, by JVM tests of a timer's start, its end and its name, and on the owner's phone.
- [ ] **D-14.** The two implementations are held to each other. Shown by a test that fails when a table of cases is read by one side only, and by the comparison on the repository's own recipes.
- [ ] **D-15.** The site is as it was, but for its link to where the application is (ADR 0022). Shown by the four checks passing on a machine with no Android SDK, by the Pages workflow naming nothing of `android/`, and by tests that WS 2 and WS 3 each leave the built site's files as they were.
- [ ] **D-16.** A release is made by the owner starting a workflow, signed with a key that no commit and no session has held, in a job that runs no code of the build. Shown by the task review reading the workflow against ADR 0022, by a release on GitHub, and on the owner's phone: a second release installs over the first and keeps the list.
- [ ] **D-17.** The application has the identifier `io.github.vronnblom.recipes`, the site's title as its name in each site language, an icon in the site's colours that the owner saw before it was committed, and runs on Android 10. Shown by a test that reads the release build before it is signed, and by the log of WS 5, which records the owner's yes to the icon.
- [ ] **D-18.** The docs describe what was built: a page for the application and one for its data, guides to installing it, to using it and to making a release, troubleshooting, the glossary, architecture.md with a row for `android/`, the README, [SECURITY.md](../../SECURITY.md), the [LICENSE](../../LICENSE) for what the application packs, the CHANGELOG, and the Map, the Checks and the Change together list of `AGENTS.md` within its 120 lines. Shown by the docs check and the task review.

## Decisions

The owner settled these on 2026-12-23. Each binds later changes, so each is in an ADR:

| Question | Decision | Where |
|---|---|---|
| What the application does that the site can't | Everything is on the phone from the install, the shopping list is a widget on the home screen, and a timer from a recipe's step rings. A site that installs does none of them. | ADR 0021 |
| How much is written a second time | All of it: native throughout. The owner chose it over the session's recommendation, which was to show the built site inside the application, and knew the cost. | ADR 0021 |
| Which parts of the site it has | Every one: the recipes in every site language, the photos, the search and the tags, the servings, the list with what it leaves off and a chosen store, the estimate and the ingredients' figures. Printing is left out. | ADR 0021, ADR 0023 |
| Where the recipes come from | Packed when the application is built. A new recipe needs a new release. | ADR 0021 |
| The reader's shopping list | The application reads and writes the site's link, with one format and one version. A link that is tapped in a message still opens in the browser. | ADR 0021 |
| Where the code lives | In this repository, in `android/`. ADR 0006 and ADR 0008 hold for the site as they stand. | ADR 0021 |
| How a reader gets it | A file from this repository's releases. Not Google Play. | ADR 0022 |
| The signing key | In the secrets of a GitHub environment, with a copy of the owner's own. The owner starts the workflow that makes a release. | ADR 0022 |
| Its name, its identifier and the oldest Android | The site's title in the phone's language, `io.github.vronnblom.recipes`, and Android 10. | ADR 0021 |
| What it sends | Nothing. It does not ask for the permission to use the network. | ADR 0021 |
| How the two implementations are kept true | Tables of cases that both read, and a test that adds up the repository's own recipes with both. | ADR 0021 |
| What it is written with | Kotlin with Jetpack Compose. | ADR 0021 |
| Where a timer's time comes from | The recipe file states it on the step, a range as its shorter end, and a step may have several. The site's pages do not show it. | ADR 0021 |
| What the widget does | It shows what is still to buy, and an item is ticked on it. | ADR 0021 |
| The estimate in the application | The application shows it, so ADR 0018 is superseded. The build works the sum out, and the application works out none. | ADR 0023 |

Two rules of ADR 0021 follow from an answer and were not asked one by one. The owner was told of both and accepted them with the ADR:

- **The reader's list is kept out of Android's backup to a Google account.** The owner chose that the application sends nothing, and that backup would send the list to another host.
- **The application packs only libraries of Google's AndroidX and of Kotlin's makers.** Compose is Google's, and a library of anyone else is a new decision.

Left to a workstage, and listed under [Decisions pending](../../docs/roadmap/status.md#decisions-pending):

- **Whether the owner registers with Google's developer verification.** ADR 0022 says that the owner chooses when the rule reaches a downloaded file where the readers are. WS 12 reads Google's pages on its day and asks, or says that the day has not come.

Proposed in this plan, and not asked one by one. Approving the plan settles them. None binds beyond this task until a workstage writes it into its page.

- **The names** of the tables, of the fields of the application's data, of a step's field and of the secrets are their workstage's to choose.
- **The application's data is written by `tools/build_site.py`** when it is asked for, into a folder of its own that git ignores, beside `_site/`. It holds, for each site language, what the application shows: the site texts it uses, the recipes, what a search finds each by, what the list adds up from, the stores, each recipe's estimate with the parts of its notice, and the ingredients' figures with the food tables' credits. It also holds the photos, the site's address and its own version.
- **The Kotlin is in two parts.** One holds the rules and touches nothing of Android, so a JVM runs its tests alone. The other holds the screens, the widget and the timers.
- **Gradle is fetched by its wrapper,** which the repository holds with a small file of Gradle's own. CI checks that file against Gradle's published checksum.
- **The versions are the newest stable ones on the day of WS 4,** read from Google's and Maven's own lists and pinned exactly. On 2026-12-23 those were the Android Gradle plugin 9.5.3, Kotlin 2.5.0, the Compose libraries of 2026-12, Robolectric 4.18.1 and Roborazzi 1.82.0.
- **The pictures of the screens are committed** beside their tests, as what a test expects. They are not build output. If a picture differs between a session's machine and CI, WS 5 says how they are then compared.
- **The application's language** is the first of the phone's languages that is a site language, else the first site language, as the site's start page chooses. A reader may choose another in the application, and it is kept on the phone.
- **The application follows the phone's light or dark setting,** in the site's own colours for each.
- **A build that is no release** has `.debug` after the identifier and says so in its name, so it stands beside the released application on a phone. A new one installs only after the old one is uninstalled, because each is signed with a key that is thrown away.
- **The first release is a pre-release,** and every release is one until WS 12.
- **A running timer** outlives the application being closed. Whether it outlives a restart of the phone is WS 11's to settle with the owner, with the phone in hand.
- **A list's link reaches the application** through Android's share menu, and through a button that reads what was copied.
- **The licences of what the application packs** are shown in the application, and the LICENSE names them.
- **When a store's shelves are taken away** (ADR 0020), the owner makes a release without them and deletes the files of the older releases. A phone that does not install the new release keeps them, and the pages that promise a store its shelves are taken away say so.

## What every later change to the site now costs

The rows below are what the Change together list of `AGENTS.md` will need. Each workstage adds the rows of what it builds, and the file stays within its 120 lines.

New rows:

| Row | Names |
|---|---|
| The form of the application's data | The build script and its tests, the page of the contract with its version, and the Kotlin that reads it (ADR 0021). |
| A rule that exists twice | The site's script and its Node tests, the Kotlin and its tests, the table of cases in `tests/`, and the rule's home. The table changes first (ADR 0021). |
| A screen of the application | Its JVM test and its pictures. No session can run the application, so the pull request says what the owner looks at on a phone. |
| What the application may do on a phone | Its permissions, the test that lists them, ADR 0021 and SECURITY.md. |
| A library the application packs, or its version | The pinned version, the licences the application shows, and ADR 0021 for a library of another maker. |
| A step's times | The recipe format, the recipe check and its tests, the `add-recipe` skill and its guide, the application's data and the application. |
| A release of the application | Its version, the CHANGELOG, and the workflow that the owner starts. No session makes one (ADR 0022). |
| The release workflow, or a secret's name | The workflow, the guide to making a release, SECURITY.md and ADR 0022. |
| The widget, or a timer | What it is given, its JVM tests, and a look on a phone (ADR 0021, ADR 0023 for what the widget never shows). |

Rows that exist today and gain the application:

| Row today | Gains |
|---|---|
| New site text | The application's data and the screen, when the application shows the text. |
| New site language | The application's name in that language, and its data. |
| The recipe format | The application's data and the Kotlin that reads it. |
| New recipe | It reaches a phone with the next release. |
| Which lines the shopping list leaves off | The table of cases and the Kotlin. The mark is the build's, in the application's data too. |
| How the shopping list follows a chosen store | The table and the Kotlin, with the screen and the widget. |
| The shopping list's data file | The same content in the application's data. |
| How a number is written, and how a figure is written | The Kotlin of each. `tests/numbers.json` and `tests/figures.json` already serve. |
| What a recipe page's amounts are scaled from | The application's data and the Kotlin. |
| The stored shopping list or its link | The version in the application, and the tables of every version. |
| What a search finds a recipe by | The table, the Kotlin and the application's data. |
| Which lines a recipe's estimate counts, what the site says of it, and where a figure is shown | The application's data and its screen. |
| The site's address | The links that the application writes. |
| New unit, new store, a store's shelves or date, new food table, a food table's edition, the list of figures | Each reaches a phone with the next release. A store whose shelves are taken away is also taken out of the older releases, as proposed above. |

## Workstages

Each workstage is one pull request that leaves the site publishable. WS 1 to WS 4 produce no application. WS 5 produces the first one, and the owner can install it. The owner accepted the three ADRs on 2026-12-23, in the session of the plan, which meets D-1.

From WS 5 on, each workstage's pull request builds a file that is no release. The owner gets it on the phone from the pull request's page on GitHub, signed in: the checks, then the application's workflow, then its artifacts. The file comes in a zip. The phone asks once to let the browser install applications. From WS 6 on, the owner can also make a pre-release after a merge, which installs over the last one and keeps the list.

| WS | Title | Status | PR |
|---|---|---|---|
| 1 | Tables of cases for the rules that will exist twice | Done | [#41](https://github.com/vronnblom/recipes/pull/41) |
| 2 | A step's times in the recipe format | Done | [#42](https://github.com/vronnblom/recipes/pull/42) |
| 3 | The application's data | Done | [#43](https://github.com/vronnblom/recipes/pull/43) |
| 4 | The Android project, its workflow, and the small rules in Kotlin | Done | [#44](https://github.com/vronnblom/recipes/pull/44) |
| 5 | The first application: the index, a recipe and its servings | Done | [#45](https://github.com/vronnblom/recipes/pull/45) |
| 6 | Releases and the signing key | Done | [#46](https://github.com/vronnblom/recipes/pull/46) |
| 7 | The search, the tags, the estimate and the ingredients' figures | Done | [#47](https://github.com/vronnblom/recipes/pull/47) |
| 8 | The shopping list's rules in Kotlin | Done | [#48](https://github.com/vronnblom/recipes/pull/48) |
| 9 | The shopping list's screen, and its link | Done | [#49](https://github.com/vronnblom/recipes/pull/49) |
| 10 | The widget | Done | [#50](https://github.com/vronnblom/recipes/pull/50) |
| 11 | The timers | Done | [#51](https://github.com/vronnblom/recipes/pull/51) |
| 12 | The guides, the trial on a phone, and the first full release | Done | [#52](https://github.com/vronnblom/recipes/pull/52) |
| 13 | The second release, installed over the first | Done | [#56](https://github.com/vronnblom/recipes/pull/56) |

### WS 1: Tables of cases for the rules that will exist twice

- **Goal:** every rule that the application will write again has its cases in a file that a second implementation can read. The site does not change.
- **Scope:**
  - tables in `tests/` for the adding-up with what it leaves off and a chosen store, for a tick, a removal and an addition, for tidying, for the stored list and the link of each version, for the list as text, for the day a store was checked, for a scaled amount and a scaled figure, and for what a search finds and how its text is folded;
  - the Node tests read the tables, and keep in their own files only what tests JavaScript itself, such as a slug called `constructor`;
  - names with å, ä, ö, ё and й in the cases that hold an order or a capital letter;
  - the citations of ADR 0018 in the comments of `tools/build_site.py`, `tests/test_build_site.py`, `site/texts.toml` and `site/static/site.css` become ADR 0023. The session of the plan wrote no code, so they wait for this workstage.

  **Out of scope:** any Kotlin, and any change to what a script does.
- **Files:** `tests/`, `tests/js/shopping-list.test.js`, `tests/js/search.test.js`, and the four files with a comment to change.
- **Tests first:** move one group of cases at a time, and see the Node tests pass before and after. Then plant a fault in the script for each table and see a case of that table fail. A test lists the tables and fails when the Node tests read none of one.
- **Docs:** the Files tables and the pitfalls of the [shopping list](../../docs/components/shopping-list.md) and the [search](../../docs/components/search.md) pages, and the rows of `AGENTS.md` that name `tests/numbers.json` or `tests/figures.json`.
- **What the owner looks at:** nothing on a phone. The pull request shows the tables.
- **Done when:** the Node side of D-14.

### WS 2: A step's times in the recipe format

- **Goal:** a recipe file can state the times of a step, the recipe check holds them, and the seven recipes state theirs. No page of the site changes.
- **Scope:**
  - the field on a step, with its rules and their ids: a whole number of minutes above zero, several allowed, and none needed;
  - `tools/recipe_check.py` and its tests;
  - the times of every step of the seven recipes that names one, a range as its shorter end. The pull request lists each step's words beside its times for the owner to read;
  - the `add-recipe` skill, within its 80 lines, and its guide;
  - the build reads a step's text as before, and writes no time into a page.

  **Out of scope:** the application's data (WS 3) and the timers (WS 11).
- **Files:** `docs/reference/recipe-format.md`, `tools/recipe_check.py`, `tests/test_recipe_check.py`, `tools/build_site.py` where it reads a step, `recipes/`, `.claude/skills/add-recipe/SKILL.md`, `docs/guides/add-a-recipe.md`.
- **Tests first:** a step with one time and with two that passes, and a step with none. Then a planted fault for each rule: a time that is zero, a fraction, a text, and a key where the format names none. A test builds the site with and without the times and compares every file.
- **Docs:** the recipe format with an example and Versioning, the recipe checker's page, troubleshooting, the guide, and the row of `AGENTS.md` for a step's times.
- **What the owner looks at:** the list of steps and times in the pull request.
- **Done when:** the format's part of D-13, and the first half of D-15.

### WS 3: The application's data

- **Goal:** the build writes everything the application will show, as a contract with a page and a version. Nothing reads it yet.
- **Scope:**
  - the output and how it is asked for, in a folder of its own that git ignores;
  - for each site language: the site texts the application shows, the index with what a search finds each recipe by, each recipe with its facts, its lines as a page shows them and as numbers to scale, its groups, optional lines and choices, its steps with their times, its notes, its source and its tags, its estimate with every part of its notice, the ingredients' figures with the food tables' credits, and what the list adds up from with the stores;
  - the photos, the site's address and the version of the form. `address` in `site.toml` is optional for the site (RF-22), and the application's links need it, so the build refuses to write the application's data without it;
  - the page of the contract in `docs/reference/`, with an id for each rule and a new family of ids in `tools/docs_check.toml`.

  **Out of scope:** any Kotlin. The published site is unchanged.
- **Files:** `tools/build_site.py`, `tests/test_build_site.py`, `docs/reference/`, `tools/docs_check.toml`, `.gitignore`.
- **Tests first:** for the small collection and for the repository's own recipes: every recipe, language and photo is there; a line that the list leaves off is marked as in the list's data file; a recipe's figures stand with the parts of its notice, and a recipe with no counted line has neither; the number a line is scaled from is the page's `data-quantity`; a step carries its times. A test builds the site with and without the application's data and compares the folder Pages serves and the service worker's lists.
- **Docs:** the new contract page and the index of `docs/reference/`, the [build script](../../docs/components/build-script.md)'s page, the docs checker's page for the new ids, architecture.md, and the rows of `AGENTS.md` for the application's data.
- **What the owner looks at:** nothing on a phone. The pull request shows one recipe's data.
- **Done when:** D-5, the build's part of D-3, and the second half of D-15.

### WS 4: The Android project, its workflow, and the small rules in Kotlin

- **Goal:** `android/` builds and tests in CI and in a session, and the rules with tables from before this task are written in Kotlin. There is no application yet.
- **Scope:**
  - the Gradle project with its two parts, every version pinned, and the wrapper;
  - how a number and a figure are written, how an amount and a figure are scaled, and what a search finds, each against its table;
  - a workflow of its own for `android/`, which builds the application's data with Python, and then builds and tests with Gradle. The docs workflow and the Pages workflow do not change;
  - a page that tells a session how to install the SDK and where to point Gradle when Maven Central refuses it;
  - `.gitignore` for what Gradle writes, and the row for `android/` in the repo layout.

  **Out of scope:** any screen.
- **Files:** `android/`, `.github/workflows/`, `.gitignore`, `docs/`, `.claude/`.
- **Tests first:** Kotlin tests that read `tests/numbers.json`, `tests/figures.json` and the tables of WS 1 for scaling and searching, each failing before its rule is written. The test of WS 1 that lists the tables now also fails when the Kotlin tests read none of one.
- **Docs:** a component page for the application with how to build and test it, architecture.md, the Checks of `AGENTS.md` with the Gradle command and where it runs, a rule in `.claude/rules/` for `android/`, and `.claude/README.md`.
- **What the owner looks at:** nothing on a phone. The pull request's checks show the new workflow.
- **Done when:** the rules' part of D-7 and D-8, and D-14 for these tables.

### WS 5: The first application: the index, a recipe and its servings

- **Goal:** an application that the owner can install: it lists the recipes, shows one, and scales it.
- **Scope:**
  - reading the application's data, packed when the application is built;
  - the index, a recipe's screen with everything D-6 names, the servings, and the choice of a language;
  - the identifier, the name in each site language, Android 10 as the oldest, the light and the dark colours;
  - the icon. The session draws it in the site's colours and shows it to the owner. It is committed only after the owner's yes;
  - the manifest with no permission, and the test that reads the built file's permissions, its identifier and its setting for Android's backup;
  - JVM tests of the screens with their pictures, and a try at one test on CI's emulator. If the emulator does not serve, the log says so and no later workstage counts on it.

  **Out of scope:** the search, the estimate, the list, the widget, the timers, and a release.
- **Files:** `android/`, the application's workflow, `LICENSE`.
- **Tests first:** JVM tests that the index lists every recipe of the repository in each language, that a recipe's screen shows each line as the data has it, that an optional line and a choice say so, and that the servings change every amount and no step.
- **Docs:** the application's page, the glossary for the application's data and for the rows that speak of the site alone today (estimate, index, shopping list), SECURITY.md for what the application may do, and the rows of `AGENTS.md` for a screen and for the permissions.
- **What the owner installs and looks at:** the pull request's file. The icon and the name among the phone's applications; the index in the phone's language; one recipe in each site language; a recipe at twice its servings; all of it again in flight mode.
- **Done when:** D-6, D-17, the screen's part of D-3 and D-7, and D-4 for an application with no permission. WS 11 adds the timers' permissions to the list, and the task review closes D-4.

### WS 6: Releases and the signing key

- **Goal:** the owner makes a release by starting a workflow, and the file it attaches installs over the last release.
- **Scope:**
  - the guide to making the key on the owner's own computer, to putting it into the environment's secrets, and to keeping the owner's copy;
  - the release workflow as ADR 0022 has it: started by hand, from `main`, one job that builds with no secret and one that signs and runs no code of the build, with its actions pinned to a commit;
  - the version of the application, how it rises, and how the CHANGELOG's Unreleased section becomes a release's;
  - the workflow refuses a commit that the checks did not pass on;
  - what happens when a store's shelves are taken away, in the guide and on the pages that promise it: the LICENSE, SECURITY.md, the recipe format, the guide to adding a recipe and the header of `catalogue/stores.toml`;
  - SECURITY.md: the first secret, where it is, and what must never happen to it.

  **Out of scope:** the first full release (WS 12).
- **Files:** `.github/workflows/`, `android/`, `docs/guides/`, `SECURITY.md`, `CHANGELOG.md`.
- **Tests first:** a test that reads the release workflow: only it names the environment, it starts by hand alone, it asks for the checks' result before it builds, and its signing job has no step that builds. A test that a build that is no release has the other identifier.
- **Docs:** the guide to making a release, the application's page, SECURITY.md, the CHANGELOG, and the rows of `AGENTS.md` for a release and for the workflow.
- **What the owner does and looks at:** makes the key and the environment by the guide, with no session watching. Starts the workflow, and installs the pre-release. After the next merge, starts it again and installs over the first: the application opens as before.
- **Done when:** D-16, but for the list that an update keeps, which WS 9 shows.

### WS 7: The search, the tags, the estimate and the ingredients' figures

- **Goal:** a reader finds a recipe as on the site, and sees what a serving holds, with the notice.
- **Scope:**
  - the search box and the tags on the index, with the rule of WS 4;
  - the estimate on a recipe's screen: both columns, the vitamins and the minerals closed at first, the notice with each of its parts, and the whole recipe's figures at the servings a reader sets;
  - the screen of the ingredients' figures, with how the figures are estimated and the food tables' credits;
  - the links to a food table, which open in the phone's browser.

  **Out of scope:** any sum worked out in the application (ADR 0023).
- **Files:** `android/`.
- **Tests first:** JVM tests that a search and a tag narrow the index as the table says; that a recipe's figures never show without the notice; that the notice names what the data names; that a recipe with no counted line shows nothing; that no figure has a colour of its own; and that every figure reads as `tests/figures.json` has it.
- **Docs:** the application's page, and [nutrients](../../docs/components/nutrients.md) where it says where a figure is shown.
- **What the owner installs and looks at:** a search for a word with å or ё typed without its mark; two tags together; the estimate of `focaccia`, whose notice names a choice; the same recipe at other servings; the ingredients' figures and a food table's link.
- **Done when:** D-8 and D-11.

### WS 8: The shopping list's rules in Kotlin

- **Goal:** the list exists in Kotlin with no screen, and is held to the site's.
- **Scope:**
  - picking and dropping a recipe, its servings, a tick, a removal, an addition and the choice of a store;
  - the adding-up, what is left off, the walk and the store sections, and tidying;
  - the stored list of each version, the link of each version, what a link's answer is, and the list as text;
  - the comparison on the repository's own recipes: the site's script and the Kotlin each add up the same picks, and a test compares what they give. It runs in the application's workflow, which has Node for it. The four checks stay as they are.

  **Out of scope:** the screen (WS 9).
- **Files:** `android/`, `tests/`, the application's workflow.
- **Tests first:** the Kotlin tests read every table of WS 1 that is left, each failing before its rule is written. The comparison is written before the adding-up, and fails.
- **Docs:** the application's page, and the [shopping list](../../docs/components/shopping-list.md#changing-a-format)'s page where it says what changes with a format.
- **What the owner looks at:** nothing on a phone.
- **Done when:** the rules' part of D-9 and D-10, and D-14.

### WS 9: The shopping list's screen, and its link

- **Goal:** a reader picks recipes, shops by the list, and moves a list to and from a browser.
- **Scope:**
  - the button that picks a recipe, on the index and on a recipe, and the count of picked recipes;
  - the list's screen: the picked recipes with their servings, the items by store section, what is left off with its button, the choice of a store with its walk, its shelves, the day it was checked and where its shelves come from;
  - the list kept on the phone, and out of Android's backup;
  - copying the list as text and as a link to the published site;
  - reading a link from Android's share menu and from what was copied, with the site's answers: taken, asked about, empty, or not readable.

  **Out of scope:** the widget (WS 10), and a link that is tapped in a message.
- **Files:** `android/`.
- **Tests first:** JVM tests of the screen for each state: empty, with a store and with none, with something left off, with a link that asks. A test that a list written and read back is the same list.
- **Docs:** the application's page, the guide to using the application, and [Use the shopping list](../../docs/guides/use-the-shopping-list.md) for a list that moves.
- **What the owner installs and looks at:** picks two recipes; ticks, removes and adds; chooses the store and reads the walk; copies the link, opens it in a browser, and sends a browser's link back through the share menu; installs the next pre-release over this one and finds the list.
- **Done when:** D-9, D-10, and the rest of D-16.

### WS 10: The widget

- **Goal:** the list is on the home screen, and an item is ticked there.
- **Scope:**
  - what the widget is given: the items still to buy, in the list's order, each with its amount and its shelf;
  - the widget itself, its sizes, and what it shows with no list;
  - a tick on the widget, which the list's screen then shows, and a tick on the screen, which the widget then shows;
  - the heading, which opens the list.

  **Out of scope:** any figure on the widget (ADR 0023).
- **Files:** `android/`.
- **Tests first:** tests of what the widget is given, against the tables of the list: the order with a store and with none, a ticked item gone, what is left off absent. A JVM test of a tick that reaches the stored list.
- **Docs:** the application's page, the guide to using the application, and the row of `AGENTS.md` for the widget.
- **What the owner installs and looks at:** puts the widget on a home screen; ticks an item there and finds it ticked in the application; ticks one in the application and sees it leave the widget; restarts the phone and finds the widget as it was.
- **Done when:** D-12.

### WS 11: The timers

- **Goal:** a timer started from a step rings when the phone is in a pocket.
- **Scope:**
  - a button for each time on its step;
  - a timer named after its recipe, several at once, with what is left shown in a notification;
  - ringing with the screen off and with another application open, and stopping it;
  - the permissions it needs and no other, with the list of the test of WS 5;
  - whether a timer outlives a restart of the phone, settled with the owner.

  **Out of scope:** a timer of a length that a reader types, and a time on the site's pages.
- **Files:** `android/`, `SECURITY.md`.
- **Tests first:** JVM tests of a timer's start, its end, its name and two at once, with a clock that the test sets. A test that the servings change no time.
- **Docs:** the application's page, the guide to using the application, troubleshooting for a phone that silences it, and SECURITY.md for the permissions.
- **What the owner installs and looks at:** starts the shortest timer of a recipe, locks the phone and waits for it to ring; starts two; opens another application meanwhile; denies the notification when the phone asks and reads what the application then says.
- **Done when:** D-13, and D-4's list of permissions.

### WS 12: The guides, the trial on a phone, and the first full release

- **Goal:** a reader who has never seen the repository installs the application and uses it, and the docs say what was built.
- **Scope:**
  - the guide to installing the application: where it is, what the phone asks, that it does not update itself, and what to do before a new key;
  - the guide to using it, the README, and a link on the site to where the application is, which is a new site text in every site language;
  - Google's developer verification, read on Google's pages on that day, and the owner's choice or the note that the day has not come;
  - every doc that D-18 names, read against what was built;
  - the trial of D-2 on the owner's phone, from a release, with a connection and in flight mode;
  - the first release that is no pre-release.

  **Out of scope:** Google Play, and anything a trial finds that is not small. That becomes a backlog item.
- **Files:** `docs/`, `README.md`, `CHANGELOG.md`, `AGENTS.md`, `site/texts.toml`, `site/templates/`, `tools/build_site.py`.
- **Tests first:** a test of the build for the site's link to the application, as for every site text.
- **Docs:** all of D-18.
- **What the owner installs and looks at:** the release, on a phone that has never had the application, by the guide alone. The log records each step of D-2.
- **Done when:** D-2, D-18, and whatever of D-3 only a phone shows.

## Amendments

Changes to the plan after it was approved, dated, each with its reason.

- **2026-12-24, from WS 6: each later workstage raises the application's version in its own pull request.** WS 6 has the owner start the release workflow again "after the next merge", and WS 9 has the owner install "the next pre-release", and neither says where the new version comes from. The workflow that WS 6 built refuses a version that has a release already. A version rises in a pull request, with its section of the CHANGELOG, because ADR 0022 has each release say what it changed and names the CHANGELOG as the home of that. So WS 7 to WS 12 each end with that raise, and the owner can make a pre-release after any of their merges. WS 12 raises it to `1.0.0`, the first version that is no pre-release.
- **2026-12-24, from WS 12: the trial on the owner's phone follows the merge of WS 12, and the task review records it.** The plan has the log of WS 12 record the trial of D-2: from a release, on a phone that has never had the application, by the guide alone. No release existed when WS 12 began, and no build had been on a phone. The release that the trial needs is `1.0.0`, which is made from `main` once WS 12 is merged, and the guide is on `main` only then. The owner chose on 2026-12-24 to merge first, make the release and try it by the guide. So the task review asks the owner for the phone's Android, the release, and each step of D-2 with a connection and in flight mode, and records them in `review.md`, with what only a phone shows of D-3, D-10, D-12 and D-13. D-16's second release that installs over the first and keeps the list is the release after `1.0.0`. A small fault that the trial finds is fixed in `1.0.1`, and any other becomes a backlog item.
- **2026-12-25, from the task review: a workstage 13, below.** The review did not pass ([review.md](review.md)). D-16 asks that a second release installs over the first and keeps the list, and no second release exists (R-1). D-13 asks that a timer rings with another application open, shown on the owner's phone, and the trial's record does not say that it was tried (R-3). Both are the owner's to do and to see. The code of the second release is the review's own pull request, which corrects a fault (R-2) and raises the version to `1.0.1`.

### WS 13: The second release, installed over the first

- **Goal:** the owner's phone shows what is left of D-13 and D-16.
- **Before it starts:** the owner merges the review's pull request, waits until `docs` and `android` have passed on `main`, starts the release workflow by the [guide](../../docs/guides/make-a-release.md#6-start-the-workflow), and does the steps below on the phone that has 1.0.0.
- **What the owner installs and looks at:**
  1. In 1.0.0, a list with two recipes and a tick, and a language that is not the phone's own.
  2. The file of 1.0.1, opened over it, with no uninstall. The phone asks to update. The list, its tick and the language are as they were, and the widget still shows the list.
  3. A short timer, with the phone's sound on and another application open in front when it ends. It rings.
  4. If they like, a message that holds a list's link, shared with the application from the phone's share menu. It opens at the list and answers the link. No trial has used that way in.
- **Scope:** an entry in the log with what the owner reports, the release and the phone's Android. The session that runs the next `/review-task 4` asks for it, writes it, sets this row to Done, and reviews D-13 and D-16 again with whatever changed since.

  **Out of scope:** backlog item 027, and any other fault that the steps find and that is not small.
- **Files:** `plans/004-android-app/`, `docs/roadmap/status.md`, and a page that the steps show to be wrong.
- **Tests first:** none. A change to the application comes with its test, as ever.
- **Docs:** the guide to installing, where the phone asks something else than it says of an update.
- **Done when:** D-16, and what is left of D-13.
