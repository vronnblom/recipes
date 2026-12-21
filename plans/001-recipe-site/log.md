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
