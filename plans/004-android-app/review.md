# Task 004 review: Offer the recipes as an Android application

- **Date:** 2026-12-25
- **Commits reviewed:** `2af404d..12f2e75`
- **Verdict:** Not passed

## Scope

The twelve workstages, from the merge of the plan ([#40](https://github.com/vronnblom/recipes/pull/40)) to the merge of WS 12 ([#52](https://github.com/vronnblom/recipes/pull/52)), with the two pull requests that the first release needed ([#53](https://github.com/vronnblom/recipes/pull/53), [#54](https://github.com/vronnblom/recipes/pull/54)): 211 files. Among them are `android/`, the application's data in the build script with its contract page, the tables of cases, the workflows `android` and `release`, `tools/release_check.py`, the site's link to the application, ADR 0024 and ADR 0025, and the docs pages that go with them. The file of release 1.0.0 was reviewed too.

Left out:

- **What a phone does.** No session has one. What is said of it here is the owner's report of 2026-12-25, as the log has it. The owner's words for most steps were "everything worked".
- **GitHub's settings.** The session may not read the environment `release` or the names of the repository's secrets. That only `main` may use the environment, and that the key is no secret of the repository, is the owner's to look at by the [guide](../../docs/guides/make-a-release.md#4-make-the-environment-on-github).
- **Where the key was made and is kept.** Nothing in the repository or its history can show it.
- **The translations.** Nobody who reads Swedish, Finnish or Russian as a first language read the application's own site texts for this review.
- **Google's developer verification.** Its pages were last read on 2026-12-24, in WS 12.

## Method

- **The checks,** on `12f2e75` and again after the fixes: `docs_check.py --strict`, `recipe_check.py`, the Python tests (274) on Python 3.13, the Node tests (289) on Node 22, and `./gradlew build` with 184 tests of `app` and 363 of `rules`, among them the 25 pictures. The machine had no Android SDK until the review installed one by the [guide](../../docs/guides/set-up-the-android-build.md).
- **GitHub:** pull requests 40 to 54, each merged, with no comment and no review. The `docs`, `pages` and `android` runs on `main` at `12f2e75` passed ([51760572598](https://github.com/vronnblom/recipes/actions/runs/51760572598), [51760572595](https://github.com/vronnblom/recipes/actions/runs/51760572595), [51760572604](https://github.com/vronnblom/recipes/actions/runs/51760572604)). The release's run is [51692091880](https://github.com/vronnblom/recipes/actions/runs/51692091880), started by the owner, and its log was read.
- **The released file.** `recipes-1.0.0.apk` was downloaded from the release and read with the SDK's `apksigner` and `aapt2`: its certificate, permissions, manifest, names and packed libraries. Its packed data was compared with a build of the release's commit.
- **The site before and after.** The site was built from `2af404d` and from `12f2e75`, with the application's data and without, and every file compared. Chromium opened the four indexes 320 and 390 pixels wide.
- **The published site:** all 56 files of a build of `12f2e75` were fetched from `https://vronnblom.github.io/recipes/`. Each is the same bytes as the build.
- **The two implementations on random lists.** In a copy, the comparison was given 1,000 more lists for each language, with random recipes, servings, ticks, removals, additions and stores: 4,160 lists in all. The site's script and the Kotlin gave the same for each.
- **The tests against broken code.** In a copy, 52 changes each broke one guarantee: 21 in the release workflow, the scripts, the manifest and the tables, 23 in the Kotlin of the rules, and 8 in that of the application. A named test failed on 51 of them, and the copy with nothing broken passes. The one that no test caught is R-6. The first run on the rules was void: it said that a build failed, and not which test did. It was run again with a script that reads the tests' results.
- **Read by hand:** all the Kotlin of `rules` and `app` but `Theme.kt`, `IngredientFigures.kt` and the screen of licences, beside `site/static/shopping-list.js`; the manifest; the release workflow and its script against ADR 0022; `BuiltFileTest`; the plan and the log; ADR 0021, ADR 0022 and ADR 0024; the guides to installing, to using and to making a release; and ten of the pictures.
- **One agent.** The `docs-consistency-reviewer` read eleven kinds of fact across the docs and the code. It found no contradiction in the permissions, the makers, the widget, the link, the release workflow, the data's contract or the tables. Its ten leads were each confirmed in the files, and are R-4, R-5 and a comment of `TimerBell.kt`.
- **Leads read and left:**
  - **GitHub lists the release workflow's fourth run alone.** The log tells of three that failed before it. They are not to be read any more.
  - **The comment above `dateText()` in the site's script** still says that every language has the month in letters. The log of WS 1 has it. A changed comment there changes a published file, so it waits for a change to that script.
  - **A timer whose kind of notification a reader has silenced** does not ring, and the application does not say so: it looks at whether the phone shows its notifications at all. The phone's settings are the reader's own choice.

## Criteria verification

| Criterion | Evidence | Result |
|---|---|---|
| D-1 | The [ADR index](../../docs/adr/README.md#index) has ADR 0021, ADR 0022 and ADR 0023 as Accepted, and each decides what the criterion names. | Met |
| D-2 | The log's entry on the trial: a Samsung with Android 16 that had never had the application, release 1.0.0, each step with a connection and in flight mode. The plan's second amendment moved the record there from WS 12. The guide lacked Auto Blocker, and has it since #54. | Met |
| D-3 | The four data files packed in the released file are, byte for byte, the build's for its commit. `tests/test_app_data.py` holds them to the collection, photos too, and `IndexTest` and `LanguageTest` that the application lists each recipe. On the phone, in flight mode, a recipe not opened before and another language were there. That was not straight after the install. It shows the same: the file has no permission to use the network, so nothing can have come later. | Met |
| D-4 | `aapt2` reads from the released file the three names of the timers' two permissions and AndroidX's own (ADR 0025), and no network. `BuiltFileTest` holds the same list and the backup, and `tests/test_android.py` fails when the manifest asks for the network or lets the backup in. The packed list names AndroidX, JetBrains's libraries, and of other makers `listenablefuture` and `jspecify` alone, as ADR 0024 has it. The only native code is AndroidX's. | Met |
| D-5 | [Application data](../../docs/reference/application-data.md) is Stable at version 1, with AD-1 to AD-19. `test_every_rule_of_the_contract_has_a_case_here` passes. The site built here with `--app` and without is the same, file for file. | Met |
| D-6 | `RecipeTest` compares each of the seven recipes with the data in each language, and fails when an optional ingredient no longer says so. The pictures of `pannkakor` in four languages, and of the choice in `focaccia`, show the parts that the criterion names. | Met |
| D-7 | `numbers.json` and `scaled-amounts.json` are read by both sides, which `tests/test_tables.py` holds. The Kotlin fails its tests when a tie is rounded another way or the quotient comes before the product. | Met |
| D-8 | `search.json` is read by both, and `IndexSearchTest` narrows the screen by its rows. The rules' tests fail when one word or one tag is enough. | Met |
| D-9 | The tables of the list are read by both, `ListTablesTest` draws each case on the screen, and `OwnRecipesTest` compares the repository's own recipes. The random lists above agree too. | Met |
| D-10 | The tables of stored lists and links pass, and fail when version 1 or 2 is misread or a changed link is taken. On the phone a list went to the browser and came back by the button that reads a copied link. A link in a text with styles was lost on its way through the share menu: R-2, fixed here. | Met |
| D-11 | `EstimateTest` fails when a paragraph of the notice is left out, `DataTest` holds that figures with no notice are refused, and both read `figures.json`. The credits are on the screen that the notice leads to. | Met |
| D-12 | `WidgetTablesTest`, `ListWidgetTest` and `WidgetAndWindowTest` pass, and fail when a tick is not kept. On the phone the widget showed what is still to buy, and lost an item ticked on it and one ticked in the application. | Met |
| D-13 | RF-39's faults are refused, and `TimersTest` and `TimerBellTest` hold a timer's start, end and name. On the phone a timer rang with the screen locked. The record does not say that one rang with another application open: R-3. On a phone that is set to vibrate it only vibrates, which is backlog item 027. | Not met: with another application open |
| D-14 | `tests/test_tables.py` fails when the Node tests or the Kotlin tests stop reading a table, tried here for each side. The comparison runs in the application's workflow. | Met |
| D-15 | Of the site's 56 files six differ: the four indexes by one line, the link; the stylesheet by the link's rule and comments; and the service worker by its version. The four checks passed here before any SDK was on the machine. `pages.yml` names nothing of `android/`, and a test fails when it does. The link fits a window of 320 pixels in each language, and no page asked another host for anything. | Met |
| D-16 | The workflow is as ADR 0022 has it: started by hand, two jobs, the environment in the second alone, no checkout there, the action pinned. Release 1.0.0 was made so, and its file has the certificate that the run's log names. No commit of any branch holds a key file. No second release exists, so none has been installed over the first: R-1. | Not met: the second release |
| D-17 | The released file is `io.github.vronnblom.recipes`, runs from Android 10 (`minSdkVersion` 29), and is named by the site's title in each language. `BuiltFileTest` reads the same from the unsigned release. The log of WS 5 has the owner's yes to the icon. | Met |
| D-18 | `docs_check: OK (0 warning(s))`. Each page that the criterion names exists and describes what was built, but for R-4 and R-5, which are fixed here. `AGENTS.md` has 116 lines. | Met |

## Findings

### R-1 (Medium): no second release has been installed over the first

D-16 ends on the owner's phone: a second release installs over the first and keeps the list. Release 1.0.0 is the only one. The tests hold that a kept list is read back, and that a file signed with another key is refused, but only a phone shows an update. **Follow-up:** WS 13 of the [plan](plan.md#amendments). This review's pull request raises the version to `1.0.1`, so the second release is ready to be made once it is merged.

### R-2 (High): a link in a text with styles was shared with the application, and nothing happened

`android/app/src/main/kotlin/io/github/vronnblom/recipes/MainActivity.kt`, in `onCreate()`. Android hands a shared text over as a `CharSequence`, which may carry links and bold, as text that is selected on a page or in a message can. The window asked for a `String`, and Android then gives nothing. The application opened at its first screen, read no list and said nothing. ADR 0021 has it read a link from the share menu, and the guide says that it answers when a text holds none. A link that is shared as plain text was read, which the tests hold. No trial has shared one on a phone. **Fixed here:** the text is read whatever its styles. `a text that is shared with its styles is read as any other` failed on the released code and passes now. It reaches a phone with `1.0.1`.

### R-3 (Medium): the trial does not say that a timer rang with another application open

D-13 asks for it on the owner's phone. The log has a timer that rang with the screen locked, and names neither a trial with another application open nor its absence among what was not tried. The phone's own alarm rings a timer whatever is in front, and the workflow's emulator shows it with no window of the application open, so the review expects it to hold. **Follow-up:** a step of WS 13.

### R-4 (Low): four pages still waited for the first full release

The build script's page said that the site's link "leads nowhere until the owner has made one", the preview guide that it shows "Not Found", troubleshooting gave the missing release as a cause of that, and the releases' page spoke of it as still to come. Release 1.0.0 exists since 2026-12-25. **Fixed here.**

### R-5 (Low): five small gaps in the docs

- The guide to adding a recipe said that the merge publishes it, and not that the application has it only with its next release.
- `AGENTS.md` named the food tables' credits on one screen of the application, where AD-16 asks for them on two.
- `docs/architecture.md` left the packed libraries out of what the LICENSE holds.
- The recipe format said that the site alone shows a weight.
- Troubleshooting said that all its causes of a failed install come from Android's rules, above the one that the owner met. The first comment of `TimerBell.kt` said without a condition that a timer sounds as an alarm does.

**Fixed here.**

### R-6 (Low): no test held that the signing step does not print the key's file

`tests/test_release.py` refused a line that prints one of the two secrets, and passed when the review added `cat "$key"` to the step. GitHub hides a secret's own text in a log, and not what is decoded from it. The workflow itself never did this. **Fixed here:** the test names the four lines that may use the file, and fails on any other.

### R-7 (Low): a refused download fails the application's workflows

The `android` check of this review's own pull request failed on its first run: Maven Central answered "Too Many Requests" to GitHub's machine, before a test ran. The log has the same of #51 and of #52, and a download that failed in the release's third run. A run that is started again passes, but the release workflow refuses a commit whose `android` run on `main` did not pass. **Follow-up:** backlog item 028.

## Verdict

**Not passed.** Sixteen of the eighteen criteria are met with evidence from this session. The released file holds the build's data and asks for no network, the site is as it was but for its link, the two implementations agree on 4,160 lists, and the owner used the application on a phone without a connection. Two criteria end on that phone and are not shown whole: a second release over the first (D-16), and a timer that rings with another application open (D-13). WS 13 has both, and needs no code beyond this review's pull request. After it, `/review-task 4` records what the owner saw and reviews the two again.

Backlog item 027 is the owner's to decide: whether the application may ask for one more permission, so that a timer sounds on a phone that is set to vibrate. No criterion waits for it. Backlog items 025 and 026 stay open from the workstages, and the review adds 028 for R-7.
