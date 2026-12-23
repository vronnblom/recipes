# Task 003 review: Choose a store and show each item's shelf on the shopping list

- **Date:** 2026-12-23
- **Commits reviewed:** `d83dc01..8f437bf`
- **Verdict:** Passed with follow-ups

## Scope

The four workstages, from the merge of the plan ([#34](https://github.com/vronnblom/recipes/pull/34)) to the merge of WS 4 ([#38](https://github.com/vronnblom/recipes/pull/38)): 38 files. Among them are the recipe checker and the build script with their tests, the two scripts of the shopping list with the Node tests, the list's template, the stylesheet, the site texts, the catalogue with its sixth file and its first store, the `add-recipe` skill, ADR 0020, and the docs pages that go with them. The criteria are read against ADR 0020 where the plan names ADR 0019, as the plan's Amendments say.

Left out:

- **Whether the store's terms let the shelves be copied.** That reading is the owner's (ADR 0020), and the review is no legal advice either. The review checked that the terms are the ones the pull request names, and that they say what it quotes.
- **Whether the store's site is true to the store.** Nobody stood in front of a shelf. The site gives shelf `49` for the packed salmon fillet and for the tinned tomatoes, the olives and the beans alike. The entry follows the site there, and only a visit to the store can tell whether that is one place.
- **Most of the shelves on the store's site.** The review read 16 of the 47 again, one product each (Method). The rest stand as the pull request's table has them.
- **The order of the walk.** It came from a picture that is in no commit and no pull request, so the review can't read it. #38 asks the owner to say if they pass `50` and `25` otherwise.
- **Browsers other than Chromium.** Firefox and Safari were not run, and no screen reader was heard saying "Shelf 55".
- **The translations.** Nobody who reads Swedish, Finnish or Russian as a first language read the seven site texts for this review. #37 asks the owner to.
- **Paper.** The list was drawn with the print styles and read as a picture. It was not printed.
- **A shelf of 12 characters in a real store.** The store's longest label has three.

## Method

- **The checks,** on `8f437bf` and again after the fixes: `docs_check.py --strict`, `recipe_check.py`, 158 Python tests on Python 3.13 and 82 Node tests on Node 22.
- **GitHub:** pull requests 34 to 38, each merged, with no comment and no review. The `docs` and `pages` runs on `main` at `8f437bf` passed ([51293468232](https://github.com/vronnblom/recipes/actions/runs/51293468232), [51293468159](https://github.com/vronnblom/recipes/actions/runs/51293468159)).
- **The published site:** all 56 files of a build of `8f437bf` were fetched from `https://vronnblom.github.io/recipes/`. Each is the same bytes as the build.
- **The store's entry against the pull request.** A script read the table of #38 and `catalogue/stores.toml`: 49 rows, one for each ingredient of the catalogue, and every shelf is the one in the file. 47 ingredients have a shelf, `salt-pork` and `water` have none, every shelf is in the walk, and every shelf of the walk holds an ingredient.
- **The store's terms, read again on its site on 2026-12-23.** The footer of the store's page links "Palvelun käyttöehdot" to an address at `www.s-kanava.fi` that leads on to `https://s-etukortti.fi/digitaalisten-palveluiden-kayttoehdot`. That page says "Päivitetty 31.3.2026", and has the sentence #38 quotes, under "Omistusoikeus, tekijänoikeudet ja tavaramerkki". The review searched its text for words on copying, storing, automated reading and what is forbidden, and found no other sentence on them. The site's `robots.txt` allows every page.
- **Sixteen shelves, read again on the store's site.** The site's own sitemap gave the page of 16 products that #38 names, among them all five on shelf `49`. Each page, opened for this store as any visitor opens it, gives the shelf the entry has: `22B`, `25`, `26`, `27`, `28`, `47`, `49`, `50`, `51`, `52`, `54` and `55`. That was the sitemap's four files and 18 product pages, a second apart. The fetched files were outside the repository and are deleted.
- **The tests against broken code.** In a copy of the repository, 51 changes each broke one guarantee: 13 in the recipe check, 11 in the build and the list's template, and 27 in `shopping-list.js`. Each made a named test fail, and the copy with nothing broken passes. The first run against the recipe check was void: the review's own command could not load the tests, so every change looked caught. It was run again with the command that passes on the unbroken copy.
- **The recipe check against planted faults of the review's own:** 33 catalogues with a malformed store, such as a walk that is a text, a shelf that is a table or a number of 400 digits, a store that is a list, and an address that starts with `javascript:`. None stopped the check. The 27 that it refuses each have a message with the rule's id, and the 6 that pass were built.
- **A browser.** A script drove Chromium with Playwright over a build of `8f437bf`, served under `/recipes/`, 360 pixels wide: 40 checks, none failed. It compared the walk on the page with the catalogue, shelf for shelf. Three pictures were read: the walk, the list on paper, and a list with an item that has no shelf. A second run gave the page a data file with three made-up stores, for the words a store's terms ask for, markup in a name and a shelf, and an address that is no web address. A third reloaded the list without a connection. None of the scripts is in the repository.
- **Read by hand:** ADR 0020 and the Status line of ADR 0019, the diff of `tools/recipe_check.py`, `tools/build_site.py`, the two scripts, the template and the site texts in the four languages, every removed line of the Node tests, the skill and its guide, the Stores section of the recipe format, the plan, the log and the bodies of #37 and #38.
- **One agent.** The `docs-consistency-reviewer` read eleven kinds of fact across the docs and the code. It found the six catalogue files, RF-34 to RF-38, the rule of ADR 0020 on every page that states it, version 3, what `addUp()`, `tidy()` and `asText()` give, the data file, the seven site texts, the first store, the glossary's words, the Change together lines and every message of the check true to the code. Each lead recorded below was confirmed in the code or the file first.
- **Leads read and left:**
  - **Backlog item 017's closing note names ADR 0019 and its rule.** It is dated, and says what was decided that day. The link leads to an ADR whose Status line names ADR 0020.
  - **RF-36 and RF-37 do not say that the order of the walk is the owner's own for a store from its site.** ADR 0020, the header of the stores' file and the guide say it, and RF-36 links the guide.
  - **The example of the list as text on the shopping list's page** is of the recipe format's example store, not of the repository's recipes. The page says so.
  - **The log says the footer links the terms at `s-etukortti.fi`.** The footer's own address is at `www.s-kanava.fi` and leads there. The log is append-only, and the terms are the same page.
  - **An `address` that is a number is refused as "empty".** The check says the same of a food table's (RF-28).
  - **A link that holds a store and no recipe gets the notice that it carries no list,** as the log's entry for WS 2 records.

## Criteria verification

| Criterion | Evidence | Result |
|---|---|---|
| D-1 | The [ADR index](../../docs/adr/README.md#index) has ADR 0020 as Accepted and ADR 0019 as superseded by it. Read in this session: ADR 0020 says where the stores are kept, where a shelf comes from, what the list does with a store chosen, and what is kept and shared. The owner merged it with #38. | Met |
| D-2 | The recipe format names `stores.toml` and has RF-34 to RF-38 for `name`, `checked`, `from` with `address`, `terms_read` and `credit`, `walk` and `shelves`. `test_the_stores_of_the_small_collection_are_read` and `test_a_catalogue_with_no_store_passes` pass. `test_planted_faults` has 37 faults whose message ends in one of the five ids, among them an ingredient the catalogue lacks. With a rule taken out of the checker, 13 times in turn, `test_planted_faults` fails each time. | Met |
| D-3 | `test_the_data_file_holds_the_stores_as_the_catalogue_has_them`, `test_the_shopping_list_page_has_the_choice_of_a_store`, `test_the_shopping_list_page_has_each_part_the_script_fills_for_a_store` and `test_the_shopping_list_page_of_a_site_with_no_store_is_built_the_same` pass, and fail with the choice, a part or the stores taken out. In Chromium the choice offers "No store" and Prisma Sello. On a build of a copy with no store it is hidden, and the list is the same as with none chosen. | Met |
| D-4 | The Node test "with a store chosen, the items that have a shelf there come in the order of its walk" holds the order and the shelves against a walk of `B4`, `12`, `3`. It fails when the walk is sorted by its labels, by name alone, or backwards within a shelf, and when a line loses its shelf. In Chromium the 21 items of `lohikeitto` and `tacopaj` each show the catalogue's shelf, in the order of the store's walk, and by name on one shelf. | Met |
| D-5 | "an item with no shelf in the chosen store comes after the walk, under its store section" passes, and fails when such an item is dropped or the sections change their order. In Chromium, with `artsoppa` and `pannkakor`, the salted pork belly stands after the walk, under "No shelf noted" and Meat. | Met |
| D-6 | "with no store chosen the list is the same, whether or not the data file has stores" passes, and fails when the first store is followed unasked. Every removed line of the diff of the Node tests is in a test of the stored list or of the link, or in the file's first comment: no test of `addUp()` or `asText()` changed. In Chromium the list with none chosen is the list of a site with no store. | Met |
| D-7 | "the stored list holds the chosen store, and reads back the same" and "a link carries the chosen store" pass, and fail when either leaves the store out or the version stays 2. In Chromium the stored list is `"v":3` with `"store":"prisma-sello"`, the copied link ends in `&w=prisma-sello&t=onion`, and a reload and each of the other three languages keep the store. | Met |
| D-8 | The tests of a stored list and a link of versions 1 and 2 pass, with "a link made by another version is refused, not misread". They fail when version 1 or 2 is no longer read, when version 4 is, when a link of version 2 may hold `w`, and when a stored list of version 2 has its `store` read. In Chromium a link of version 1 and one of version 2 open with no store, and a link of version 4 and one of version 2 with `w` show the notice for a link that can't be read. | Met |
| D-9 | "a store the site no longer has is dropped, and nothing else is lost" and "a link with another store than the reader's asks which list to keep" pass, and fail when the store stays chosen or the ticks go with it. In Chromium a link with `w=no-such-store`, and a stored list that names a store that is gone, open with no store and no notice, and the stored list keeps its tick. | Met |
| D-10 | "nothing but the order and the shelves changes with the store" passes, and fails when a store puts a staple on the list, loses a tick or changes an amount. In Chromium the same 21 items with the same amounts, and the same two left off, with the store and with none. A tick stays in place, and an item removed from the walk comes back to its shelf. | Met |
| D-11 | "the list as text follows the chosen store: its name, the walk with the shelves, then the rest by section" holds the whole text for two stores. It fails with no walk in the text, with no colon after a shelf, and with a ticked item kept. In Chromium the copied text has "Prisma Sello", then each line of the walk as the page shows it, without the ticked onion. | Met |
| D-12 | `test_the_data_file_holds_the_stores_as_the_catalogue_has_them` finds the date, the source and the `credit`, and fails with any of the three taken out. In Chromium the page says "The shelves were last checked on Dec 23, 2026. They come from the store's own website.", and the second sentence links to the store's page with `rel="noopener noreferrer"`. The day reads `23 dec. 2026`, `23.12.2026` and `23 дек. 2026 г.` in the other languages. A made-up store with a `credit` shows its words after the link, as text. Prisma Sello has none: its terms ask for no words. | Met |
| D-13 | `recipe_check: OK (7 recipe(s), 49 ingredient(s))`. The entry has a shelf for 47 ingredients. #38 lists all 49 back to the owner, and the file is that table, shelf for shelf. The log's entry for WS 4 names the two with none. #38 records the terms' address, the day and their one sentence on rights, and the terms read so today. `test_the_repository_says_whose_the_shelves_from_a_site_are` fails when the LICENSE does not name the store. | Met |
| D-14 | Read against ADR 0020. The skill has the user give a new entry's shelf in each store, writes the answer or none, never guesses one and never moves `checked`. The guide's "Write down a store's shelves" says what the owner hands over for a walk and for a site, how the terms are read and whose choice it is, that the order is the owner's, what stays out of the repository, and what moves a store's date. | Met |
| D-15 | Both scripts were searched for everything that can load: the one `fetch` is of the page's own data file, as before the task. A store's `address` becomes the `href` of a link only when it starts with `http://` or `https://`, and a link loads nothing. In the browser run with the real store, which watched every request, no page asked another host for anything. | Met |
| D-16 | `docs_check: OK (0 warning(s))`. Each page the criterion names exists and describes what was built, and the CHANGELOG has the task's five entries. The consistency read found them true to the code but for R-2 and R-3. | Met |

## Findings

Each finding was fixed on the review's branch, or has the follow-up it names.

### R-1 (High): the status row said that WS 4 waits on its pull request

`docs/roadmap/status.md` still read `In progress (WS 3/4)` after [#38](https://github.com/vronnblom/recipes/pull/38) merged, and the plan's row for WS 4 said In review. So the session-start hook named `/implement-task` as the next skill, for a task with nothing left to implement. The reviews of tasks 001 and 002 found the same. **Fixed here:** the row is Done, and WS 4 is Done. **Follow-up:** backlog item 024, which is still open. This is the third task that needed it found.

### R-2 (Low): the recipe checker's page said that a store with no shelves at all passes

`docs/components/recipe-checker.md`, under Pitfalls. A store with no `shelves` table is refused with "no shelves (RF-38)", and a planted fault holds that. Only an empty table passes, as RF-38 says. **Fixed here:** the page says that the table may be empty and must be there.

### R-3 (Low): three small gaps in the docs and the skill

- `docs/architecture.md` said of the LICENSE that it names whose the figures of the food tables are. It names whose the shelves of a store from its site are too.
- `docs/components/shopping-list.md` did not say what the list as text leaves out of what the page shows of a store: the day, the source, the words a store's terms ask for, and the heading over the items with no shelf. ADR 0020 calls the text "what the page shows".
- The last line of the `add-recipe` skill's Done when named a new ingredient's food and weights, and not its shelf, which the steps above it ask for. The skill is still 80 lines long.

**Fixed here.**

### R-4 (Low): one line of the stores' header ran past the others

`catalogue/stores.toml`, the comment at the top: a sentence was added in the middle of a line. **Fixed here:** the comment is wrapped again. No word changed.

## Verdict

**Passed with follow-ups.** All sixteen criteria are met with evidence from this session. The store's entry is the table that the owner was shown, the terms read today as the pull request quotes them, and the sixteen shelves that the review read again on the store's site are the entry's. The tests fail when a guarantee is broken, the list in a browser follows the catalogue's walk shelf for shelf, and the site that is published is a build of `8f437bf`. The review fixed R-1 to R-4 on its branch, and the built site is the same, file for file, after the fixes. It leaves backlog item 024 for R-1.

Some things are still the owner's. #37 was merged with its defaults and no answer: whether paper keeps the shelves, where the choice stands, that emptying the list keeps the store, the day with its month in letters, and a reading of the site texts in Swedish, Finnish and Russian. #38 asks whether the walk passes `50` before `25`. And shelf `49` is worth a look on the next visit: the site puts the packed salmon and the tins there alike. Nobody has yet run a browser other than Chromium.
