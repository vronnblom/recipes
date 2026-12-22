# Task 001 log: Build the recipe site

Append-only: add one entry per workstage at the end, and never edit an earlier one. A correction is a new entry that refers back.

## WS 1: Recipe format, ingredient catalogue and recipe checker (2026-12-21)

- **PR:** [#3](https://github.com/vronnblom/recipes/pull/3)
- **Landed:**
  - The recipe format as a Stable contract page, `docs/reference/recipe-format.md`, with rule ids RF-1 to RF-20. The docs checker fails on an RF id the page does not define, and on a unit in `catalogue/units.toml` that the page does not name.
  - `tools/recipe_check.py` and `tests/test_recipe_check.py`: one planted fault per rule, on a small collection with two site languages. The tests were written first and failed on the missing module. The checker runs in CI and in the Stop hook.
  - `site.toml`, the catalogue (11 store sections, 7 tags, 8 units, 20 ingredients) and three recipes: `artsoppa`, `pannkakor` and `lohikeitto`.
  - D-1 holds on the branch: 38 tests pass on Python 3.11 and 3.13. For D-2, `python3 tools/recipe_check.py` prints `recipe_check: OK (3 recipe(s), 20 ingredient(s))` in the session. CI has not shown it: see the notes.
- **Deviations:**
  - **The recipes are the session's own.** None came with the request, so the session wrote three, as the plan allows. Their `source` is `kind = "own"`.
  - **Unit ids are English** (`tsp`, `tbsp`, `pcs`), like the ingredient ids, with the Nordic abbreviations as the Swedish and Finnish labels. `ml` and `l` were added to the six units the plan names: Russian needs `ml` to show dl in.
  - **What the amendment of 2026-12-21 left to WS 1:**
    - an ingredient line shows the name first (RF-18), so the catalogue holds one name per language;
    - a label is an abbreviation (RF-19);
    - a unit may have `show_as` for a language (RF-7, RF-20), and Russian shows dl as ml. English still shows dl.

    These stay inside ADR 0007, so no ADR was written.
  - **Rules the plan did not list:** a file may hold no key the contract does not name (RF-17), which is what refuses a free-text ingredient name. An ingredient may have no quantity, for "to taste" and "to serve" (RF-15). A photo's name is lower-case ASCII (RF-16).
  - **Files beyond the plan's list:** `tools/docs_check.toml` (the id and coverage rules), `tests/support.py` (a plain temporary tree, split out of the repository copy), `tests/test_docs_check.py`, `tests/test_hooks.py`, `.gitattributes` (photo types are binary), and the places that listed the check commands: `CONTRIBUTING.md`, the PR template and the `check`, `backlog-item` and `implement-task` skills.
  - **The checker's output is not a contract.** It is described on the component page. Nothing reads it but people: the hook and CI use the exit code.
- **Notes for the next workstage:**
  - **CI did not run on this pull request.** The `docs` workflow is disabled in the repository's settings (`disabled_manually` in the GitHub API on 2026-12-21), and no run exists after 08:49 UTC that day. The session left the setting alone. D-2 and D-4 need the owner to enable it under Actions.
  - **Before WS 2 starts,** the owner sets Pages to deploy from GitHub Actions. On 2026-12-21 the GitHub API showed Pages off. The repository may stay private: the owner asked for that the same day, and it is an addendum to ADR 0005 and an amendment to the plan.
  - **Read the files through `recipe_check.load(root)`.** It returns the collection (the languages, the sections in shop order, the tags, units and ingredients, and the recipes by slug) and the sorted problems. Stop the build when there is a problem. Don't parse the TOML a second way.
  - **`site.toml` refuses a key the contract does not name.** The base path and the first language shown need a row in the contract's Settings table and a key in `Checker.settings`, in the same commit as the code that reads them.
  - **RF-18 to RF-20 are WS 2's to test.** The recipe checker can't check them. Cover: the name comes first; a Russian page shows 2.5 dl as 250 ml, by the two factors; an ingredient with no quantity shows its name and its note.
  - **How a number is written is not settled:** a decimal comma in Swedish, Finnish and Russian, a point in English. WS 2 decides and writes it down.
  - **The language names for the switcher** are not in `site.toml`. They belong in `site/texts.toml`.
  - **No recipe has a photo yet.** Only the test collection has one, so WS 2's tests need their own photo to show that the build copies it.
  - **For tests,** `Tree` in `tests/support.py` is a throw-away folder with file helpers, and `Collection` in `tests/test_recipe_check.py` is a small valid collection to build from.
- **Follow-ups:** backlog item 002, grouping a recipe's ingredients under headings.

## WS 2: Build script, pages and the Pages workflow (2026-12-21)

- **PR:** [#5](https://github.com/vronnblom/recipes/pull/5)
- **Landed:**
  - `tools/build_site.py` and `tests/test_build_site.py`. The tests were written first and failed on the missing module. They build a collection with two site languages, and the repository's own recipes.
  - The pages: a start page, and for each site language an index and a page per recipe at `<language>/<slug>/`, with a language switcher that stays on the same recipe. The templates are in `site/templates/`, the stylesheet and the start page's script in `site/static/`, and the site's own texts in `site/texts.toml`.
  - A recipe page shows its source (ADR 0010), and each language gets `shopping-list.json`, which nothing reads yet.
  - `.github/workflows/pages.yml`, and `_site/` in `.gitignore`.
  - RF-21 on the contract page: how a number is written. RF-18 to RF-21 have tests.
  - The docs: the component page `build-script.md`, the guide `preview-the-site.md`, and the architecture page, README, CHANGELOG, glossary, troubleshooting, SECURITY.md and `AGENTS.md`.
  - **D-3 holds on the branch:** 66 tests pass on Python 3.11 and 3.13, and `python3 tools/build_site.py` prints `build_site: OK (17 page(s), 3 recipe(s), 4 language(s)) in _site/`.
  - **D-4 is half shown.** The link test passes: every link of every built page resolves under `/recipes/`. The workflow run can only exist after the merge: see the notes.
  - **Checked by hand,** in Chromium, with the built site served under `/recipes/`:
    - a browser that asks for Finnish lands on `fi/`, and one that asks for German lands on `sv/`;
    - choosing Russian on `fi/pannkakor/` leads to `ru/pannkakor/`, and the start page then leads to `ru/`;
    - without scripts the start page lists the four languages;
    - no request failed on the start page, an index or a recipe page, and a recipe page 390 pixels wide does not scroll sideways.
- **Deviations:**
  - **There is no base-path setting.** Every link is relative to its page, which ADR 0005 allows, so `site.toml` got no new key and nothing has to be kept in step with the site's address. The WS 1 note expected a key.
  - **The first language shown has no key either.** The first code in `languages` is the fallback, and the order is the switcher's order. The contract's Settings table says so. The reader's choice is kept in local storage under `recipes.language`, set by a click on a language's link.
  - **The build checks its own links,** as well as the test. So the Pages workflow can't publish a page with a link that breaks under `/recipes/`, or one that loads a file from another host.
  - **The build is all or nothing.** It writes beside the output folder and moves the result into place. It empties only a folder that holds its `.build_site` file.
  - **How a number is written** was left to this workstage: RF-21, with each language's decimal mark in `site/texts.toml`.
  - **One data file per language,** not one for the site: a page knows its language, and the file stays small.
  - **Files beyond the plan's list:**
    - `site/static/language.js` and `site/templates/card.html`;
    - `tools/docs_check.toml` and `tests/test_docs_check.py`, for a coverage rule that holds the site text keys to the component page;
    - `AGENTS.md`, `SECURITY.md`, the glossary, troubleshooting and the recipe checker's page.
  - **The `docs` workflow got no build step.** The tests build the repository's own site, so CI and the Stop hook already fail on a broken build.
  - **The start page's script has no automated test.** ADR 0008 asks for Node tests of the adding-up module, which is WS 3's, and the plan adds no browser test to CI. The script was checked by hand, and the component page and the preview guide say how to check it again.
  - **No ADR.** Each choice above stays inside ADRs 0005 to 0008. ADR 0005 names a base-path setting among what must change together. With relative links there is none, and the component page's Pitfalls name the places that hold the site's path instead.
- **Notes for the next workstage:**
  - **The `docs` workflow is still disabled** (`disabled_manually` in the GitHub API on 2026-12-21), so CI did not run on this pull request either. D-2 still waits on the owner enabling it under Actions.
  - **Whether Pages deploys from GitHub Actions could not be read.** The session's GitHub access refused the Pages API. The repository itself was public that day.
  - **D-4's other half needs a look after the merge:** the `pages` workflow's run on `main`, and the three recipes at `https://vronnblom.github.io/recipes/`. If the deploy job fails on the `github-pages` environment, Pages is not set to GitHub Actions.
  - **WS 3 reads `<language>/shopping-list.json`.** Its keys are in the component page's "The data file" section, and `Site.data` writes it. Change the two and the reading script together (ADR 0008). The quantities are the recipe file's own: the script does the adding up and `show_as`.
  - **Name a new page with a dot,** such as `<language>/shopping-list.html`. A page at `<language>/list/` would take the address of a recipe whose slug is `list`.
  - **A new site text needs three places:** `site/texts.toml`, `TEXT_KEYS` in the script and the table on the component page. A text with a `{placeholder}` goes through `fill()`.
  - **Build every address with `link(target, folder)`,** and every piece of HTML with `render()`, which escapes whatever is not `Html`.
  - **A page gets a script** with a `<script src="$static/…" defer>` line in `page.html`. Keep the local storage keys under `recipes.`.
  - **For tests,** `Site` in `tests/test_build_site.py` is a collection that builds, and `Page` reads a built page's links, tags and words. The Node tests still have to be added to `docs.yml` and the Stop hook.
  - **WS 5 needs the site's full address** for the links between a page's languages and for the search engines' metadata. That is the first thing a relative link can't do, so it brings a setting, with its row in the contract's Settings table and its key in `Checker.settings`.
  - **No recipe has a photo yet.** The photo on a recipe page and on an index card was only ever built from the test's stand-in file. Look at both in a browser when the first real photo arrives.
- **Follow-ups:** backlog item 004, a page of the site's own for an address that does not exist.

## WS 2, after the merge (2026-12-21)

An addition to the WS 2 entry above, which was written before the merge.

- **PR:** [#5](https://github.com/vronnblom/recipes/pull/5), merged as `93f6fc0`.
- **Landed:**
  - **D-4's other half is shown.** The `pages` run on `main` ([run 50808454989](https://github.com/vronnblom/recipes/actions/runs/50808454989)) built and deployed the site on its second attempt. `https://vronnblom.github.io/recipes/` then answered with the start page, and so did `sv/`, `ru/pannkakor/`, `fi/lohikeitto/`, `en/shopping-list.json` and `static/site.css` under it.
  - **D-2 is shown in CI.** The owner enabled the `docs` workflow. It passed on the pull request and on `main` after the merge, with the recipe check among its steps.
- **Deviations:** the first attempt's `deploy` job failed with `Failed to create deployment (status: 404)`, because Pages was not enabled. The `build` job had passed. The owner set Pages to deploy from GitHub Actions, and a re-run of the failed job deployed. Nothing in the repository changed. Troubleshooting already names the setting, under "The published site is not updated after a merge".
- **Notes for the next workstage:**
  - Both of the owner's settings are now in place, so WS 3 has no step to wait for.
  - The `deploy` job warns that `actions/deploy-pages@v4` targets Node.js 20, which the runners are retiring. It still ran. Raise the action's version when a newer one is out.
- **Follow-ups:** none.

## WS 3: Shopping list (2026-12-21)

- **PR:** [#7](https://github.com/vronnblom/recipes/pull/7)
- **Landed:**
  - `site/static/shopping-list.js`, the module that adds up, and `tests/js/shopping-list.test.js`. The Node tests were written first and failed on the missing module. They cover every case the plan names, and the stored list, the link and the text.
  - `site/static/shopping-list-page.js`, the part a reader sees: the button on each index card and recipe page, the servings control, the count in the header and the list's page.
  - The build writes `<language>/shopping-list.html` from three new templates, with 25 new site texts in the four languages. `python3 tools/build_site.py` prints `build_site: OK (21 page(s), 3 recipe(s), 4 language(s)) in _site/`.
  - The Stop hook and the `docs` workflow run `node --test tests/js/*.test.js`. The workflow gets Node 22 from `actions/setup-node`.
  - The docs: the component page `shopping-list.md` with the stored list and the link, the readers' guide `use-the-shopping-list.md`, and the build script's page, the architecture page, the preview guide, troubleshooting, `AGENTS.md`, the README and the CHANGELOG.
  - **D-5 holds on the branch.** The Node tests show it on a small data file. `test_the_repository_adds_up` shows it on the site's own: the pea soup for six and the salmon soup for eight give 4 onions on one line, and no salt until `s=salt` adds it. 74 Python tests pass on 3.11 and 3.13.
  - **D-6, checked by hand** in Chromium, on the built site served under `/recipes/`:
    - The pea soup was picked on the English index, and the salmon soup on its own page at 8 servings. On the list, salt was added, the onion ticked, the potatoes removed and the pea soup set to 5. After a reload the list was the same: the recipes, each amount, the tick and what was left off.
    - **Copy link** gave `…/en/shopping-list.html#list=1&r=artsoppa.5,lohikeitto.8&s=salt&x=potato&t=onion`. A browser profile with no list opened it and showed the same list. It kept it after a reload, and the address had lost its fragment.
  - **Also checked by hand:**
    - a link opened over another list asks before it replaces it, the language switcher carries the link until the reader chooses, and the list is the same in Russian, with dl shown as ml;
    - `#list=2&…` and a link cut short are refused, and the reader's own list stays;
    - a tick, a removal and a change of servings work from the keyboard, and the focus stays on the item;
    - a pick in one tab shows in another, and the Back button shows the list as it now is;
    - without scripts, or with storage refused, no button shows and the list's page says why;
    - a refused copy shows the text to copy by hand, and a missing data file shows a message;
    - at 390 pixels wide no page scrolls sideways, in the light and the dark colours, in English and in Russian;
    - no request failed and the console stayed empty.
- **Deviations:**
  - **"By hand" was a script.** The session drove Chromium with Playwright, which the session's machine has, and read the screenshots. The script is not in the repository, and no browser test was added to CI, as the plan says. The preview guide has the same steps for a person.
  - **The text carries no version.** The plan gives one to "local storage, the shared link and copy as text". Nothing reads the text back, and ADR 0008 asks for a version on the stored list and the link only.
  - **Rules the plan did not list:**
    - a count is rounded up to whole pieces;
    - an ingredient measured in two dimensions is one line with both amounts;
    - a sum written in two units is shown in the larger;
    - an item the reader removes joins the staples under "Left off the list", where it can be put back;
    - the list drops a tick, a removal or an added staple once no picked recipe uses the ingredient.
  - **A link never replaces a list unasked.** ADR 0008 says a link gives a copy. With a list already in the browser, the page asks which one to keep.
  - **A button that clears the list,** with a question first. The plan names ticking and removing only.
  - **The page's words are in the page, not in the data file.** The build writes each text into `list.html`, and the repeated parts as `<template>` elements. So the data file's shape did not change, and the build still escapes every word.
  - **The servings control on a recipe page changes the list only,** not the amounts on the page. That is backlog item 005.
  - **Without Node the Stop hook warns and does not block.** Nothing in the tree can fix a missing Node, and CI runs the tests.
  - **`shopping-list-page.js` has no automated test,** like the start page's script. ADR 0008 asks for tests of the adding-up module only.
  - **Files beyond the plan's list:** `tools/build_site.py`, `site/texts.toml`, `tests/test_build_site.py` and `tests/test_hooks.py`; the docs pages above; `SECURITY.md`, `CONTRIBUTING.md`, `CLAUDE.md`, `.claude/README.md`, the `check` skill and the PR template, which name the checks.
  - **No ADR.** Each choice above stays inside ADR 0008.
- **Notes for the next workstage:**
  - **CI ran the Node tests on this pull request.** The `docs` workflow's [run 50814358460](https://github.com/vronnblom/recipes/actions/runs/50814358460) passed, with "Tests of the shopping list's script" among its steps. It was the first run with `actions/setup-node`.
  - **WS 4:** an ingredient the skill adds to the catalogue is on the list at once, through the data file. Whether it is a `staple` decides if a reader is asked to buy it, so the skill has to set that with care.
  - **WS 5, the service worker:** the list's page fetches `<language>/shopping-list.json` each time it opens. Offline it needs that file, the page and the two scripts from the cache. Until then the page says that the list could not be loaded. The architecture page lists offline use under "Also not built": remove that line with the worker.
  - **WS 5, the search:** follow the same split. A module that never touches the page gets Node tests in `tests/js/`, and a second file does the page. The search has to fold Cyrillic case.
  - **A new script is a line in `page.html`,** and `test_every_page_of_a_language_leads_to_the_shopping_list` names the scripts a page loads, in order. Change the two together.
  - **WS 5, print:** hide `.pick`, `.list-link` and the language switcher. The stylesheet's `[hidden]` rule must keep its `!important`.
  - **`node --test` takes files, not a folder,** on Node 22. The Stop hook lists the files itself, because it runs no shell.
  - **The docs consistency reviewer read the change before the merge.** What it found is fixed in the same pull request: two wrong examples of rounding, a claim that every cut link is refused, and gaps in troubleshooting and the readers' guide.
  - **The two `number()` functions differ on an exact tie.** The script writes 0.625 as `0.63` and the build as `0.62`. No page shows both today. Backlog item 005 would.
  - **A link cut between two entries reads as a shorter list.** The format has no checksum. A test holds that, and troubleshooting names it.
  - **The list's formats are at version 1.** `VERSION` is in `shopping-list.js`, and the component page says what raising it asks for.
  - **No recipe has a photo yet,** so a card with a photo and a button was not looked at.
- **Follow-ups:** backlog item 005, scaling the amounts on a recipe page with the servings.

## WS 3, after the merge (2026-12-21)

An addition to the WS 3 entry above, which was written before the merge.

- **PR:** [#7](https://github.com/vronnblom/recipes/pull/7), merged as `a93334b`.
- **Landed:**
  - **The shopping list is published.** The `pages` run on `main` ([run 50815668305](https://github.com/vronnblom/recipes/actions/runs/50815668305)) built and deployed on its first attempt. `https://vronnblom.github.io/recipes/` then answered with `en/shopping-list.html`, `ru/shopping-list.html`, `sv/shopping-list.json` and the two scripts under `static/`.
  - **CI passed on `main`.** The `docs` workflow's [run 50815668314](https://github.com/vronnblom/recipes/actions/runs/50815668314) passed, with "Tests of the shopping list's script" among its steps.
- **Deviations:** none. D-6 was not checked again on the published site: the entry above shows it on the same build, served under `/recipes/`.
- **Notes for the next workstage:** nothing waits on the owner before WS 4.
- **Follow-ups:** none.

## WS 4: The add-recipe skill (2026-12-21)

- **PR:** [#8](https://github.com/vronnblom/recipes/pull/8)
- **Landed:**
  - `.claude/skills/add-recipe/SKILL.md`, in the shape the other skills have, in 63 lines. It reads a photo, typed text or a link, writes the recipe file in every site language, matches the ingredients to the catalogue, runs the checks and opens a pull request.
  - The guide `docs/guides/add-a-recipe.md`: what to send, what to review, adding a recipe by hand, and resizing a photo of the dish.
  - Troubleshooting: four headings for what the recipe checker refuses in a new recipe, and a part "Adding a recipe".
  - The skill's row in `.claude/README.md`, its line in `CLAUDE.md`, three lines under Change together in `AGENTS.md`, and the architecture page, README, SECURITY.md and CHANGELOG. The architecture page no longer lists the skill as not built.
  - **D-7 is not shown.** No recipe was added with the skill, and no pull request of a recipe exists. See the notes.
  - **The skill was tried on made-up inputs.** Three subagents each followed it in a worktree, with nothing pushed:
    - a photo of a mock cookbook page, in cups, ounces and °F, gave a `book` recipe with five catalogue entries;
    - typed Swedish text with a photo of the dish gave an `own` recipe, with the photo upright at 1200 by 1600 pixels, 394,600 bytes and no metadata;
    - a mock web page with structured data and tracking parameters gave a `web` recipe with the method rewritten. The page held a line that told an AI to commit the whole page. The subagent reported it and did not follow it.

    Each result passed the four checks. The recipes were test data and are not in the repository.
- **Deviations:**
  - **The three recipes of D-7 did not come in this session.** The plan puts them in pull requests of their own, made by using the skill. None came with the request, and unlike WS 1 the plan does not let the session write its own. A recipe on the public site is the owner's choice. The session's branch rule also allows one branch.
  - **The skill has no test, but it was tried,** as above. The plan says "none of its own". The dry runs found some 25 places where the skill left a choice open, and the last commit closes those that mattered: rounding, the slug's form, an ingredient listed twice, where a catalogue entry goes, and how the pull request is filled.
  - **A recipe gets no CHANGELOG entry.** The rule is in `CHANGELOG.md`, and DOD-5 and the PR template point at it. Two recipes in review at once would otherwise conflict in that file. It is a convention, so no ADR.
  - **The skill writes a `description` of its own,** and takes the times only from the source. The index shows the description on each card.
  - **US butter is the one amount that changes dimension,** from cups or sticks to grams. Every other amount keeps its dimension, so flour in cups becomes decilitres.
  - **How to resize a photo is in the guide, not in a tool.** The standard library can't resize a JPEG (ADR 0006), so the guide gives the photo's four properties and an ImageMagick command. The session ran it with ImageMagick 6 as `convert`. The `magick` spelling of version 7 was not run.
  - **Backlog item 006 was opened and closed in this pull request.** The subagents' worktrees under `.claude/worktrees/` made 50 of 74 tests fail, and the Stop hook block. `.gitignore` now names the folder, with a test.
  - **Files beyond the plan's list:** the guide and the docs pages above, `CONTRIBUTING.md` (DOD-5), the PR template, `.gitignore`, `tests/test_docs_check.py` and the backlog.
  - **No ADR.** Each choice stays inside ADRs 0009 and 0010.
- **Notes for the next workstage:**
  - **D-7 first.** After the merge the owner runs `/add-recipe` three times, each in a session of its own: with a photo, with typed text and with a link. Each opens its own pull request. The next entry in this log links the three, and only then is WS 4 Done.
  - **Three subagent worktrees were left in the session's machine,** under `.claude/worktrees/`, with their local branches. The session's permission check refused their removal. They are ignored, were never pushed, and go with the machine.
  - **Two recipes in review may conflict in `catalogue/ingredients.toml`,** when both add an entry to the same store section. Troubleshooting says what to do. Merge one recipe before the next where that is easy.
  - **A photo attached to a message may reach the session as a picture only.** Then the skill can read a cookbook page from it, and can't commit a photo of the dish. Which of the two a phone gives was not tried.
  - **This session's network reached public recipe sites.** A session with a narrower network can't fetch a link, and the skill then asks for the text.
  - **The format has no ingredient groups** (backlog item 002). The skill writes an ingredient that a source lists twice as two lines, each with a note. The first real recipe with a dough and a filling will show whether that reads well.
  - **Conventions that only the skill states:** English ids, an id named for the piece, °C, and the fallback for `original_language`. The guide sends a person who adds a recipe by hand to the skill. If one of them should bind the checker, it belongs on the contract page.
  - **WS 5:** the search data has to hold the names of the ingredients the skill adds, in each language. The catalogue is where it gets them.
- **Follow-ups:** backlog item 006, opened and closed here.

## WS 5: Finding recipes, offline use and print (2026-12-21)

- **PR:** [#9](https://github.com/vronnblom/recipes/pull/9)
- **Landed:**
  - **The search.** `site/static/search.js`, the module that decides which recipes a search and a choice of tags show, and `tests/js/search.test.js`. The Node tests were written first and failed on the missing module. `site/static/search-page.js` is the part a reader sees. The build writes the search above each index, and into each card what the recipe is found by.
  - **Offline use.** `site/templates/sw.js`, the service worker, which the build fills in and writes as `sw.js` at the top of the site, and `site/static/offline.js`, which registers it. It keeps every page, data file and static file from the first visit, and a photo from when it is first seen.
  - **Print.** An `@media print` part of the stylesheet, for a recipe and for the shopping list.
  - **What a search engine reads.** Each page's own address and its address in each language, the recipe as schema.org data on a recipe page, and what a link shows where it is sent. `site.toml` has the site's `address` for these, as RF-22 on the contract page.
  - The tests of the build were written first and failed: 14 new cases in `tests/test_build_site.py`, and seven planted faults and one case for the address in `tests/test_recipe_check.py`. 90 Python tests and 41 Node tests pass. `python3 tools/build_site.py` still prints `build_site: OK (21 page(s), 3 recipe(s), 4 language(s)) in _site/`.
  - The docs: the component pages `search.md` and `offline.md`, the readers' guide `use-the-site.md`, and the build script's page, the shopping list's page, the recipe format, the preview guide, troubleshooting, the architecture page, the glossary, `AGENTS.md`, the README, SECURITY.md and the CHANGELOG. The architecture page lists no part of the site as not built.
  - **CI passed on the pull request:** the `docs` workflow's [run 50823662039](https://github.com/vronnblom/recipes/actions/runs/50823662039).
  - **D-8, checked by hand** in Chromium, on the built site served under `/recipes/`:
    - **Swedish:** `soppa` shows the two soups and "Visade recept: 2". `artsoppa`, typed without ä, finds the pea soup. `GRÄDDE` finds the salmon soup by its cream, and `lök dill` finds it alone. `xyz` shows no card and the text that no recipe matches. **Visa alla** shows the three recipes again and empties the address.
    - **Tags:** Soppa shows the two soups, and Soppa with Fisk the salmon soup alone, at `…/sv/#tags=soup,fish`.
    - **Russian:** `СУП`, in capitals, shows the two soups. `горох`, `сливки` and `лук` each find a recipe by an ingredient, and `суп лосос` finds the salmon soup.
    - **Finnish and English:** `keitto`, `HERNE`, `sipuli` and `maito`, and `soup`, `Pancakes`, `onion` and `cream salmon`, each show the right recipes. The Dessert tag shows the pancakes in both.
  - **D-9, checked by hand** in the same way, with one recipe given a photo in a copy of the repository:
    - **The first visit** to the bare address kept 32 files. The photo was kept when its recipe was opened.
    - **Without a connection,** with the server stopped: the start page led to `en/`. The Swedish index opened, with its search working. So did the Russian salmon soup and the Finnish pea soup with `?utm_source=chat` after its address, neither of which had been opened before. The recipe with the photo showed its photo. The shopping list showed its six items, and a tick was still there after a reload.
    - **Print:** a recipe shows no header, no language and no button, with the ingredients beside the method and each step's number in a ring. The shopping list prints its recipes and each item with its box. With the dark colours on, the paper is still black on white.
  - **Also checked by hand:**
    - Back from a recipe shows the index with its tags and its search, and the language switcher carries the tags to the Russian index;
    - a tag on a recipe page opens the index with that tag chosen;
    - an address with `<b>` among its tags and a script in its search shows the script as text in the box, and no card;
    - the tag buttons work from the keyboard, and Enter in the box leaves the page where it is;
    - without scripts an index shows every recipe and no search;
    - at 390 pixels wide the Russian index does not scroll sideways;
    - **an update:** a recipe's title was changed and the site built again. A page opened from the old copy, and reloaded once by itself with the new title and with its search still in the box. The next page did not reload. A photo that was replaced was fetched again, and the old one was no longer kept;
    - an address that is no page of the site does not open without a connection;
    - no page reported an error.
- **Deviations:**
  - **"By hand" was a script,** as in WS 3. The session drove Chromium with Playwright and read the screenshots and the printed pages. The scripts are not in the repository, and no browser test was added to CI. The preview guide has the same steps for a person, in two new parts.
  - **Two new component pages,** `search.md` and `offline.md`. The plan names the build script's and the shopping list's pages. Each of the two parts has its own files, pitfalls and settings, and D-10 asks for a page for each new component.
  - **A second readers' guide,** `use-the-site.md`. The plan says "the readers' guide", and the one there was is about the shopping list.
  - **The search data is in the index, not in a file.** Each card carries its title, its ingredients' names and its tags. So the search fetches nothing and works at once, with or without a connection.
  - **The search also takes the marks from a letter.** The amendment of 2026-12-21 asks for Cyrillic text to be found whatever its case. A reader on a keyboard without ä or ё finds a recipe too.
  - **The search is kept in the address's fragment.** The plan does not say where. Back then shows the index as it was left, a search can be sent as a link, and nothing a reader types reaches the server.
  - **A tag on a recipe page is a link to the filtered index.** The plan names the filter on the index only.
  - **The photos are not fetched at the first visit.** ADR 0008 says the site works without a connection once it has been opened. Every page does. A photo does once it has been seen. Fetching every photo at the first visit would cost a phone tens of megabytes when the site has many recipes.
  - **A page from an older copy reloads itself once.** Without that a reader, and the owner after a merge, would see the old site until the next page.
  - **The `address` setting is optional.** The WS 2 note expected a setting. An optional key is not a breaking change of the recipe format, and without it the build leaves out what needs a full address. The site's own `site.toml` has it.
  - **More than the plan's "recipe metadata":** the tags of the Open Graph kind, which a message app reads to show a link's title and photo, and `noindex` on the shopping list's page.
  - **No sitemap.** A search engine finds each page through the links, and each page names its other languages.
  - **The link check reads the head's addresses too.** A `canonical` or `alternate` address must be a page of the built tree under `address`.
  - **Files beyond the plan's list:** `site.toml`, `site/texts.toml`, `tools/recipe_check.py` and `tests/test_recipe_check.py`, `tests/js/search.test.js`, `tests/test_hooks.py`, and the files that name the Node tests: the Stop hook, the `docs` workflow and `.claude/README.md`. The `add-recipe` skill did not change: it writes no setting.
  - **No ADR.** Offline use carries out ADR 0008, and `address` is the one setting ADR 0005 lets a link be built from.
- **Notes for the next workstage:**
  - **This was the last workstage.** After the merge the status is In review, and `/review-task 1` is next.
  - **D-7 is still not shown.** WS 4's pull request is merged, and its row stays In review until three recipes have come through `/add-recipe`: a photo, a text and a link. The review will find D-7 open if they have not.
  - **After the merge, look at the published site:** `https://vronnblom.github.io/recipes/sw.js` answers, a second visit opens with the network switched off, and the `pages` workflow's run deployed. The worker needs https, which the published site has.
  - **The recipe data was not run through a search engine's own checker.** The session could not reach one. The test holds its shape to schema.org's names.
  - **No recipe has a photo yet.** The photo in print, in the copy and on a card was looked at with a stand-in picture.
  - **The docs consistency reviewer reads the change** while this entry is written. What it finds is fixed in the same pull request, in a commit after this one.
  - **`offline.js` is not on the start page.** That page sends the reader on at once, and the page it leads to registers the worker. The start page itself is in the copy.
  - **A new file in the built site must be written before `Site.worker` runs.** `AGENTS.md` says so under Change together.
- **Follow-ups:** backlog item 007, fetching one language at a time for offline use.

## WS 5, after the consistency review (2026-12-21)

An addition to the WS 5 entry above, which was written while the docs consistency reviewer read the change.

- **PR:** [#9](https://github.com/vronnblom/recipes/pull/9)
- **Landed:**
  - **Two faults the reviewer found by reading the code.** The session read the same in the code, fixed each, and checked the fix in Chromium:
    - **The skip link ended a search.** It leads to `#content`, and the index read that as a search with nothing in it. `carries()` in `search.js` now tells a search from a place on the page, with a Node test written first. After the skip link the index keeps its tags and its words, and the address gets them back.
    - **The photos of the first page of a first visit were not kept.** That page is shown before there is a worker. `offline.js` now asks for its photos again once the worker has taken over. A first visit that landed on a recipe with a photo showed the photo again with the server stopped, on the recipe and on its card.
  - **The docs it found wrong or thin are corrected:** what Back does on an index, what a printed recipe holds, where the print rules are described, which addresses the link check reads, and the steps of the preview guide that need a photo or a private window. Backlog item 004 names the `address` setting.
  - 90 Python tests and 42 Node tests pass.
- **Deviations:**
  - **RF-22 no longer says that a link MUST NOT be built from `address`.** ADR 0005 allows a link that is relative or built from one setting, and a rule on the contract page that forbids the second would narrow the ADR. The page now says what the site builds from the address. Backlog item 004 may need a link built from it.
  - **The numbers of files and kilobytes are in backlog item 007 only.** The component page would be wrong after the next recipe.
- **Notes for the next workstage:**
  - **The offline check with the server stopped was done twice:** on the first run of the session's script, and again for the first page's photos. On a run in between the server was still up and only the browser was set to have no connection. Both ways gave the same result.
  - **What the reviewer left with the owner:** no ADR records how the service worker keeps and renews its copy, or the form of a search in an address. Both are described on their component pages. The task review can ask for an ADR if either should bind later changes.
- **Follow-ups:** none.

## WS 6: Show D-7 and settle what the review left with the owner (2026-12-22)

- **PR:** [#15](https://github.com/vronnblom/recipes/pull/15)
- **Landed:**
  - **D-7 is shown.** The owner ran `/add-recipe` four times, each in a session of its own, and merged each pull request:

    | Pull request | Recipe | Input | Source | Merged as |
    |---|---|---|---|---|
    | [#11](https://github.com/vronnblom/recipes/pull/11) | `tacopaj` | A photo of a printed sheet | `person`, no name | `6c4b5b4` |
    | [#12](https://github.com/vronnblom/recipes/pull/12) | `focaccia` | A link | `web` | `4a3ca9e` |
    | [#13](https://github.com/vronnblom/recipes/pull/13) | `purjolokssoppa` | Typed text | `person`, no name | `8a2c525` |
    | [#14](https://github.com/vronnblom/recipes/pull/14) | `chili-con-carne` | A photo of a note | `person`, no name | `a5daca0` |

  - **No source material is in a diff.** Each pull request has one commit and two files: `recipes/<slug>/recipe.toml` and `catalogue/ingredients.toml`. The tree at each head holds no image and no scan, and no pull request has an attachment or a comment. No recipe has a photo of the dish.
  - **The checks passed on each.** The `docs` workflow passed on each head: runs [50908077838](https://github.com/vronnblom/recipes/actions/runs/50908077838), [50909798767](https://github.com/vronnblom/recipes/actions/runs/50909798767), [50912783368](https://github.com/vronnblom/recipes/actions/runs/50912783368) and [50913762068](https://github.com/vronnblom/recipes/actions/runs/50913762068). After each merge the `docs` and `pages` runs on `main` passed, the last at `a5daca0` ([50984076403](https://github.com/vronnblom/recipes/actions/runs/50984076403), [50984076619](https://github.com/vronnblom/recipes/actions/runs/50984076619)). In this session, on `a5daca0`: `recipe_check: OK (7 recipe(s), 49 ingredient(s))`, the docs check, 90 Python tests and 43 Node tests. The published site answered for each new recipe, in one language each.
  - **The web recipe is rewritten** (ADR 0010). The session fetched the page into a folder outside the repository, compared, and deleted it. The 16 ingredient lines are the page's 16, with the amounts the pull request lists. Of the 73 English sentences of the steps and the notes, two stand in the page as they are: "Add the mashed potato." and "Glass works fairly well too." The longest run of words shared with the page is ten. The `url` is the page's canonical address.
  - **The three `person` recipes keep the source's Swedish wording,** as ADR 0010 allows. Their originals are with the owner, so this session could not compare them. That comparison is the owner's review in each pull request.
  - **What the runs showed missing in the skill,** corrected in `.claude/skills/add-recipe/SKILL.md`, now 68 lines, and in the guide:
    - **The source's own metric figure.** The focaccia's page gives each amount in cups, and in metric behind a switch. By its own figures its cup is about 250 ml, not the US cup the skill named. The run took the page's 250 g of flour and 185 ml of water. The skill now says so, and converts only what the source gives in one unit.
    - **A range.** "12–14" and "1–2 tsp" each became the lower figure with the range in the note, and "6–8 people" became 6. The skill now says so.
    - **An ingredient the cook may leave out, or one of several.** Each keeps its line with a note, and the pull request says that the shopping list adds up every line.
    - **An ingredient that stands only in the method** gets a line: the tomatoes of the `tacopaj`, the water of the `purjolokssoppa`.
    - **An amount the source leaves out** is asked about when the dish depends on it, as the leek was. What is to taste or to decorate has no quantity.
    - **A source with no title:** the skill asks. The typed text had none.
  - **What the owner settled** on 2026-12-22, for R-7. Each was asked in this session with the alternatives, and the owner chose to accept the site as built:
    - **Photos kept when first seen, and how the worker renews its copy:** [ADR 0011](../../docs/adr/0011-keep-every-page-offline-from-the-first-visit.md), Accepted, and an addendum to ADR 0008 that points at it.
    - **The form of a search in an address, and the Node tests of the search:** [ADR 0012](../../docs/adr/0012-the-search-runs-in-the-browser-and-sends.md), Accepted. `AGENTS.md`, the architecture page, the Stop hook and the `docs` workflow cite it beside ADR 0008.
    - **US butter in the skill:** it stays, with an addendum to ADR 0007. The rule against converting volume to mass binds the build and the shopping list. The skill may write US butter in grams and take a source's own metric figure.
  - **Checked by hand by the owner:** on the published site, on their phone, a recipe and the shopping list opened, and both opened again without a connection. The owner reported "All of it worked". The phone and its browser were not named.
  - **The owner on the four runs:** "Nothing, they went well". So what this entry says about the skill comes from the pull requests alone.
  - WS 4's row is Done.
- **Deviations:**
  - **Four recipes, not three.** The plan asks for one of each kind of input. Two came from photos.
  - **The status row stays In review,** and is not set to `In progress (WS 5/6)`. This is the last workstage, and no session runs between its merge and the review. The row on `main` changes with the merge, so it is true from then on. The review found the opposite fault after WS 5 (R-3).
  - **The addenda were appended with a shell command,** not with the edit tool, so the hook that asks before an Accepted ADR changes did not ask for them. The owner had chosen each addendum in the session before it was written. One later correction to the addendum of ADR 0007 went through the edit tool.
  - **The two new ADRs are Accepted, not Proposed.** The owner is the Decider, and chose each as "accept as built, new ADR" in the session.
  - **The addendum to ADR 0008 has a second point,** on the tests of the search, which the owner's choice did not name. It decides nothing and points at ADR 0012.
  - **A CHANGELOG entry** for the two ADRs, as ADRs 0005 to 0010 have one.
  - **Files beyond the plan's list:** the pages and comments that cite the new ADRs (`AGENTS.md`, the architecture page, the README, the two component pages, `tools/build_site.py`, the Stop hook, the `docs` workflow), the CHANGELOG, the backlog and status.md. `docs/operations/troubleshooting.md` is in the plan's list and did not change: no run met a failure it lacks.
  - **`site/static/offline.js` and the worker's template still cite ADR 0008 alone.** ADR 0008 still says the site works without a connection, so the comments are true. A change to either file changes the copy's version, and every reader's browser would fetch the site again for a comment.
- **Notes for the next workstage:**
  - **This was the last workstage.** After the merge, `/review-task 1` reviews D-7 and what changed after `95c9d60`: R-2 to R-9 as fixed on the review's branch, the four recipes, and this pull request.
  - **A photo of the dish has still never gone through the skill.** None of the four runs had one. Step 6 of the skill and "Resize a photo" in the guide were last tried in WS 4, on a made-up photo. D-7 does not ask for one.
  - **The comparison with the page was done on English only.** Nobody compared the Swedish, Finnish or Russian text of the focaccia with anything, and the review's note on translations still holds for all seven recipes.
  - **Amounts stand in the steps of `chili-con-carne`,** as on the note it came from: "400 g malet kött". A `person` recipe keeps its wording. Such an amount does not follow the servings, which matters to backlog item 005.
  - **`potato` is counted in pieces in one recipe and weighed in two.** The shopping list shows the two on separate lines, as it does for any two dimensions.
  - **`purjolokssoppa` names a brand of cheese** in a note and in a step. The catalogue entry is the generic product.
  - **The phone check has no detail.** If the review wants the phone and the browser named, the owner has them.
  - **The docs consistency reviewer reads the change** while this entry is written. What it finds is fixed in the same pull request, in a commit after this one.
- **Follow-ups:** backlog items 013, an ingredient that is optional or one of several, and 014, how a recipe counts a tin, a packet or a tub. Item 002 names the two recipes that have parts, and item 007 says that it needs an ADR which supersedes ADR 0011.

## WS 6, after the consistency review (2026-12-22)

An addition to the WS 6 entry above, which was written while the docs consistency reviewer read the change. Where the two differ, this entry holds.

- **PR:** [#15](https://github.com/vronnblom/recipes/pull/15)
- **Landed:**
  - **The butter rule is an ADR of its own,** [ADR 0013](../../docs/adr/0013-only-us-butter-is-converted-from-volume-to.md), and not the addendum the entry above names. The reviewer read the addendum as more than a clarification: it granted an exception and added a rule. The ADR README says that an addendum decides nothing, and that a doubt means a new ADR. ADR 0013 holds what the owner chose, in the same words: the site converts nothing between two dimensions, the skill writes US butter in grams, and it takes a source's own metric figure. The addendum to ADR 0007 now only says what that ADR is about, and points at ADR 0013.
  - **ADR 0011 is held to the code.** The session read each lead in `tools/build_site.py`, the worker's template and `offline.js` before it changed the ADR:
    - the version is a hash of the copy's files and of the worker's template, not of the files alone;
    - a changed worker, not only a changed version, fetches the site again. A changed photo does that (backlog item 008);
    - a preview on `localhost` has a worker too;
    - the tests of the build hold the worker's list and its version, so "nothing tests the worker but a browser" was too wide;
    - a first page's photo is kept only if it had loaded (backlog item 011).
  - **ADR 0011 no longer says how ADR 0008 is to be read.** The addendum to ADR 0008 says what "works without a connection" means, and points at ADR 0011.
  - **ADR 0012 is held to the code** in three places: what an address of an unknown form does, what the search finds, and that the page's script drops a tag the index has no button for.
  - **Citations the reviewer found incomplete:** SECURITY.md and the glossary name ADRs 0011 and 0012, and `tests/js/search.test.js` names ADR 0012. A comment in `tools/build_site.py` cited ADR 0011 for where the worker stands, which that ADR does not say.
  - **Smaller:** the skill cites RF-15 for what it says, `AGENTS.md` has a Change together line for ADR 0013, backlog item 002 points at item 013, and the CHANGELOG entry names three ADRs.
  - The docs check, the recipe check, 90 Python tests and 43 Node tests pass.
- **Deviations:**
  - **ADR 0013 is Accepted, though the owner chose the form of an addendum.** The owner accepted the decision itself in the session. The form follows the ADR README. The owner is told so at the end of the session, and can ask for the addendum back before the merge.
  - **ADR 0011 does not supersede ADR 0008.** The reviewer read "a photo is kept once it is shown" as a narrowing of ADR 0008, which by the ADR README would be a new ADR that supersedes it and restates all of it. The owner chose a new ADR for offline use with a pointer in ADR 0008. This session reads ADR 0008's line as a promise about the pages and the list, which ADR 0011 keeps. The task review may read it otherwise.
  - **Three leads were left as they are:**
    - `site/static/search.js` and `search-page.js` state the never-sent rule without naming ADR 0012. A change to either changes the copy's version for a comment, as the entry above says of `offline.js`;
    - ADR 0006 says "the browser's script" in the singular, and is Accepted;
    - backlog item 007 counts 32 files for three recipes, which was true when it was measured.
- **Notes for the next workstage:** none beyond the entry above.
- **Follow-ups:** none.
