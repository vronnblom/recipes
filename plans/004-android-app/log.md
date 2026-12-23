# Task 004 log: Offer the recipes as an Android application

Append-only: add one entry per workstage at the end, and never edit an earlier one. A correction is a new entry that refers back.

## WS 1: Tables of cases for the rules that will exist twice (2026-12-23)

- **PR:** [#41](https://github.com/vronnblom/recipes/pull/41)
- **Landed:**
  - **Twelve new tables in `tests/`,** beside `numbers.json` and `figures.json`, which are as they were:
    - `scaled-amounts.json` (28 rows) and `scaled-figures.json` (23 rows): an amount and a figure of a recipe page at other servings;
    - `search.json`: six cards, 12 cases of what a search finds with 46 rows, and rows for folding, for a search that is none and for choosing a tag;
    - `list-data.json`: 17 data files as the build writes them. Four are whole, in English, Swedish, Finnish and Russian. The rest are one of them with a change;
    - `list-changes.json` (38 cases): picking, dropping, a tick, the cross, the button under the list and the choice of a store;
    - `list-added-up.json` (59 cases): each holds all that `addUp()` gives;
    - `list-tidied.json` (15 cases);
    - `list-stored.json`: a new list, 3 lists as they are written and 37 stored texts as they are read, of versions 1 to 4;
    - `list-links.json`: 7 links as written, 20 as read, 47 that are refused, 7 fragments that hold no list, and 7 pairs of lists that are the same or not;
    - `list-link-answers.json` (25 cases);
    - `list-as-text.json`: 11 capitals and 14 texts;
    - `store-dates.json` (67 rows): every month in each site language, and text that is no day.
  - **The Node tests read them.** `tests/js/shopping-list.test.js` went from 1141 lines to 442, and `tests/js/search.test.js` from 146 to 119. `node --test tests/js/*.test.js` runs 264 tests where it ran 82: a case with a name is a test of its own.
  - **What the test files keep:** a slug, an id and a store called `constructor`, a store or servings of a type that JSON can't write, the time zone of the machine, and the search's choice in an address.
  - **A row that no test reads fails.** The Node tests refuse a key that they do not read, a part of a table that they do not know, a table with no row, and a list that is not written whole with the current version.
  - **`tests/test_tables.py`** is the Node side of D-14. It fails on a JSON file in `tests/` that no file matching `tests/js/*.test.js` reads, on a Node test that reads a table that is not there, and on a table that neither the shopping list's page nor the search's names. Its own two planted faults pass.
  - **Names with å, ä, ö, ё and й** are in the data files, in the cards and in the capitals. The cases hold the order in each site language: å, ä and ö after z in Swedish and Finnish, w after v in Finnish, ё with е and й after и in Russian, and "corn flour" before "cornflakes". A test fails when a letter has no case.
  - **A browser agrees with the tables.** Chromium 159 ran the script on the 67 days and the 11 capitals, and ordered the Swedish, the Finnish and the Russian names and the two-word names of the data files: no row differed, and the orders are the tables'. The tables were written with Node 22.24.0, whose ICU is 78.3 with CLDR 48.
  - **Faults were planted in the scripts,** 67 of them, one at a time, and the old test files and the new were both run on each. The old tests caught 57, and the new catch each of those and 9 more. A case of every table failed for at least one fault: 16 faults failed a case of `list-added-up.json`, 16 of `list-as-text.json`, 10 of `list-links.json`, 8 each of `list-link-answers.json` and `search.json`, 6 of `list-changes.json`, 5 each of `list-stored.json` and `list-tidied.json`, 3 each of `scaled-amounts.json` and `store-dates.json`, 2 of `scaled-figures.json`, and 1 each of `numbers.json` and `figures.json`. `list-data.json` holds no case.
  - **The citations of ADR 0018** in the comments of `tools/build_site.py`, `tests/test_build_site.py`, `site/texts.toml` and `site/static/site.css` are of ADR 0023: 18 lines.
  - **The docs:** "The tables of cases" on the shopping list's page, with the form of each table, and "The table of cases" on the search's. The Files tables and the pitfalls of both, the nutrients and the build script's Files tables, the glossary (`table of cases`), three entries in troubleshooting, the row for `tests/` in architecture.md, and `AGENTS.md`: the Map, a new row for a rule of a script, and six rows that named a script's tests or its table. It is 100 lines long.
  - **The checks:** the docs check, the recipe check, 163 tests and 264 Node tests pass.
- **Deviations:**
  - **The plan's approval was recorded first,** in a commit of its own: the status went to Planned and the plan names #40. The owner asked for both in this pull request. The status then goes to In progress with this entry, as WS 1 of the earlier tasks did while in review.
  - **The cases were not moved one group at a time.** A script, which is not committed, wrote all twelve tables from the cases of the old test files, with what the site's script gives for each. The Node tests passed before, 82 of them, and after. What the plan's steps were to show was shown by the planted faults instead, on the old tests and the new together. Each of the old tests' cases was then read against its table by hand.
  - **An expected result is what the script gives today.** Where the old tests named one item or one amount of a list, the table holds the whole list. The site is the first of the two implementations (ADR 0021), so that is the reference. The lists that the old tests compared with each other are the same in the table: a list with no store chosen, in a data file with stores and in one without, and the items of a list with each store.
  - **Four loops over every servings from 1 to 99 became chosen rows.** A count that is rounded up, a sum that is never 0 and a page that is scaled only at other servings are each held by the rows that a fault changes, found by a search. The loop of the old test for a count never met a sum that the arithmetic leaves a little above a whole number. `en-thirds` now has 15 eggs for 3 servings: at 25 servings the float is 125.00000000000001, and the list says 125.
  - **Two loops stay in the test file:** an amount of `numbers.json` and a figure of `figures.json` at the recipe's own servings, for each servings. They read a table, and the application's tests can do the same.
  - **The search's choice in an address is in no table.** `toFragment()`, `fromFragment()`, `carries()` and `tagsOnly()` of `search.js` serve a page's address, and the application has none. ADR 0021 names what a search finds among the rules that exist twice, and not its address.
  - **`list-data.json` is a table that holds no case.** The alternative was a whole data file in each case. A file with `like` and `but` needs a merge of a few lines in each implementation's tests.
  - **Cases that the old tests did not have,** each a case of a rule that they did test:
    - the names in Swedish, Finnish and Russian, and the two-word name;
    - an amount and a figure that come out wrong when the quotient is worked out before the product, and at the recipe's own servings when the arithmetic is done at all;
    - every month of a store's day in each site language, a leap day, and six more texts that are no day;
    - a tick, an addition and a removal that are made twice, a drop of a recipe that is not picked, and servings of 2.5 and below 0;
    - stored servings of 0, 100 and 2.5, a stored entry that is no object, and stored text that is JSON's `null` or a text in quotes;
    - links that are cut after `&`, after `r=` and after `t=`, a version of `3.0`, an id that is there twice, and `+` in an id.
  - **One planted fault is caught by neither.** `value >= 10` in place of `Number(text) >= 10` in `figure()` writes the same text for every float, so it is no fault.
  - **The site changes by two files of 56.** The two comments in `site/static/site.css` are part of the published file, and the service worker's version is worked out from every file. The session built the site from the commit before this branch and from this one: `static/site.css` differs by those two lines and `sw.js` by its version. A reader's browser fetches the site once more.
  - **A Finnish day of a store has no month in letters.** `dateText()` asks the browser for a short month, and for Finnish a browser writes `20.12.2026`. The shopping list's page and a step of the preview guide said "with the month in letters" for every language, and now say what is written. The comment above `dateText()` in the script still says it: the script is out of this workstage's scope.
  - **Backlog item 022 gained a sentence.** It is open, and closing it changes rows of `scaled-figures.json`, so it now says that the table changes first.
- **Notes for the next workstage:**
  - **WS 2 and WS 3 touch no table.** These notes are for WS 4 and WS 8.
  - **The forms of the tables** are in "The tables of cases" on the shopping list's page and "The table of cases" on the search's. The Kotlin tests need the same three things as the Node tests: the merge of `like` and `but`, a list written whole, and a test that fails on a key it does not read.
  - **`tests/test_tables.py` is where the Kotlin side joins.** `problems()` takes the pattern of the Node tests and how a test reads a table. WS 4 adds the same for the Kotlin tests. It reads `numbers.json`, `figures.json`, the two `scaled-` tables and `search.json`, and the `list-` tables and `store-dates.json` wait for WS 8: the test needs a list of the tables that one side does not read yet, which WS 8 empties.
  - **An amount is the number its float holds.** `scaled()` works out `quantity * servings / own` in that order, in floats, and `number()` rounds the float's own value, an exact tie up. A decimal type that is given `0.75 * 1 / 10` writes 0.08 where the site writes `0.07`. In Kotlin that is a `Double`, and a `BigDecimal` made from the double itself for the rounding.
  - **The order of names is ICU's for the language.** A JVM's own `Collator` may differ from it: it may pass over a space, and it has rules of its own for ё, й and w. A phone has ICU. The cases of `list-added-up.json` in `sv`, `fi`, `ru` and `en-names` show which is used.
  - **A store's day is what a browser writes for the language,** and no browser writes one form for ever. A phone with an older Android may write a Finnish day with its month in letters. The 48 rows of the months are enough to write the day from a table of the application's own.
  - **A link is read as `URLSearchParams` reads it:** `%2E` and `%2C` are a dot and a comma, `+` is a space, an escape that is none stays as it is, an empty pair after `&` is passed over, and a key with no `=` has an empty value. Each is a row of `list-links.json`.
  - **A stored `text` may be `null`,** which is nothing stored, and a stored `store` may be any JSON value.
  - **`pick` is given servings that are no whole number** in `list-changes.json`: 2.4 is 2, and 2.5 is 3.
  - **The name of a case is the name of its Node test,** after the table's name. A case's name is unique in its table, and the Node tests fail on two of the same name.
- **Follow-ups:** none opened. Backlog item 022 names the table that its change starts with.

## WS 2: A step's times in the recipe format (2026-12-23)

- **PR:** [#42](https://github.com/vronnblom/recipes/pull/42)
- **Landed:**
  - **The field is `minutes`,** beside a step's text in each site language: a list of at least one whole number above zero (RF-39). It is a list also where there is one time, in the order the words name them. The same time may stand twice.
  - **`tools/recipe_check.py`** checks its form. `STEP_TIMES` holds the key's name. Anywhere but on a step, the key is refused as before: as no site language in a text (RF-3), and as an unknown key on the recipe (RF-17).
  - **The times of 17 steps in the seven recipes.** The pull request lists each step's words beside its times. The four languages were read against each other, and name the same time in each of the 17.
  - **The build is unchanged.** It reads a step by its language, so it never meets the times. A test builds the small collection with and without them and compares every file. The repository's own site was built before and after the change: all 56 files are the same.
  - **The tests:** 15 planted faults, a step with one time, with several and with none, and the example on the contract page. Those that need the rule failed before it was written.
  - **The docs:** the recipe format with its example and Versioning, the recipe checker's and the build script's pages, two entries in troubleshooting, the guide to adding a recipe, the `add-recipe` skill within its 80 lines, a row in `AGENTS.md`, and the CHANGELOG.
  - **The checks:** the docs check, the recipe check, 166 tests and 264 Node tests pass.
- **Deviations:**
  - **`tools/build_site.py` is not changed,** though the plan names it "where it reads a step". It needed nothing.
  - **The row in `AGENTS.md` names what exists today.** The application's data and the application join it with WS 3 and WS 11.
  - **A commit body miscounts.** `recipes: state the times of a step` says 16 steps. It is 17, and a pushed commit is not rewritten.
- **Notes for the next workstage:**
  - **A step in the parsed recipe is a table of its languages, and `minutes` where it has times.** Code that walks over a step's keys as languages would take `minutes` for one. Read `step[language]` and `step.get("minutes", [])`.
  - **`test_the_times_of_a_step_change_no_file` compares every file of the output folder.** The application's data goes to a folder of its own, so the test holds as it stands. `files()` in `tests/test_build_site.py` gives every file of a built site, for the same comparison with and without the application's data. `timed()` in `tests/test_recipe_check.py` gives the small collection its times.
  - **For WS 11, what a time counts from is in the words alone.** In `purjolokssoppa` step 3 the 10 minutes run from when the cheese goes in, inside the 20 of step 2. In `focaccia` step 10 the 15 minutes run from when the oven is hot, and in step 8 the time is for one of three toppings.
  - **For WS 11, times run from 5 to 720 minutes.** No step has two times today, though the format allows it.
- **Follow-ups:** none opened.
