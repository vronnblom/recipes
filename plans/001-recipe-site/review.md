# Task 001 review: Build the recipe site

- **Date:** 2026-12-21
- **Commits reviewed:** `d662f0a..95c9d60`
- **Verdict:** Not passed

## Scope

The five workstages, from the merge of the plan ([#1](https://github.com/vronnblom/recipes/pull/1)) to the merge of WS 5 ([#9](https://github.com/vronnblom/recipes/pull/9)): 84 files, among them the two tools, the site's templates, scripts and stylesheet, the catalogue, three recipes, the `add-recipe` skill, the two workflows, and the docs pages and ADR addendum that go with them.

Left out:

- **Browsers other than Chromium.** Firefox and Safari were not run. The service worker, the copy button and print each depend on the browser, and a phone in a kitchen is often Safari.
- **A search engine's own check of the recipe data.** The session could not reach one. A test holds the data to schema.org's names.
- **A real photo.** No recipe has one, so every photo seen here was a stand-in picture in a copy of the repository.
- **The translations.** Nobody who reads Finnish or Russian as a first language read the three recipes for this review.
- `tools/docs_check.py` and `tools/scaffold.py`, which the task changed only through their settings and tests.

## Method

- **The checks,** on `95c9d60` and again after each fix: `docs_check.py --strict`, `recipe_check.py`, 90 Python tests on Python 3.13 and the Node tests on Node 22 (42 before the fixes, 43 after).
- **GitHub:** the nine pull requests, and the `docs` and `pages` runs on `main` at `95c9d60`.
- **The published site:** ten addresses under `https://vronnblom.github.io/recipes/` answered, and `sw.js`, `sv/index.html`, `static/search.js` and `static/offline.js` were the same bytes as a build of `95c9d60`.
- **A browser.** A script drove Chromium with Playwright over the built site, served under `/recipes/`: 61 checks for D-6, D-8, D-9 and an update of the site, and the printed pages and two screen sizes read as pictures. The same offline steps were run once on the published site. The script is not in the repository.
- **Read by hand:** `tools/build_site.py`, `site/static/shopping-list.js`, `shopping-list-page.js`, `search.js`, `search-page.js`, `offline.js`, `site/templates/sw.js`, the templates, both workflows, the `add-recipe` skill, the plan, the log and ADRs 0005 to 0010.
- **Two agents.** The `docs-consistency-reviewer` read thirteen kinds of fact across the docs and the code. A second agent read the tools and the scripts for faults, and ran what it suspected. Each lead below was confirmed in the code or by a run in this session before it was recorded.

## Criteria verification

| Criterion | Evidence | Result |
|---|---|---|
| D-1 | `docs/reference/recipe-format.md` says `Status: Stable`. `test_planted_faults` passes, with the cases "missing translation", "unknown ingredient id", "unknown unit" and three for a slug that is not lower-case ASCII. | Met |
| D-2 | `recipe_check: OK (3 recipe(s), 20 ingredient(s))` in the session. The `docs` run on `main` ([50829398416](https://github.com/vronnblom/recipes/actions/runs/50829398416)) passed, with "Recipe check" among its steps. | Met |
| D-3 | `build_site: OK (21 page(s), 3 recipe(s), 4 language(s))`. `test_the_tree_has_every_page_for_every_language` and `test_the_language_switcher_stays_on_the_same_recipe` pass. | Met |
| D-4 | The `pages` run on `main` ([50829398245](https://github.com/vronnblom/recipes/actions/runs/50829398245)) built and deployed. The published site answered and held the build of `95c9d60`. `test_every_link_resolves_under_the_base_path` passes. | Met |
| D-5 | Node tests 16 to 21 pass: one line for a shared ingredient, dl and tbsp added, tbsp and g apart, servings, store sections, staples. `test_the_repository_adds_up` passes. In Chromium, the pea soup for 6 and the salmon soup for 8 gave "Onion 4 pcs" once, seven store sections, and salt and water left off. | Met |
| D-6 | In Chromium: two recipes picked, one at 8 servings, a staple added, an item ticked, one removed, servings changed. After a reload the page and the stored list were the same. **Copy link** gave `…#list=1&r=artsoppa.5,lohikeitto.8&s=salt&x=potato&t=onion`. A second browser profile with no list showed the same list from it, lost the fragment, and kept the list after a reload. | Met |
| D-7 | No pull request from `/add-recipe` exists: the repository has pull requests 1 to 9, and none adds a recipe. The log says the same for WS 4. | Not met |
| D-8 | In Chromium, 33 checks: 19 searches by title and by ingredient in the four languages, with capitals, without marks and in Cyrillic, and 7 choices of tags, each showed the expected cards. Reset, the skip link, a tag on a recipe page, markup in an address and an index without scripts behaved as the docs say. Back from a recipe showed the index as it was left. | Met |
| D-9 | In Chromium, on a first visit that kept 32 files, with the server then stopped: the start page, another language's index with its search, a recipe never opened, an address with `?utm_source=chat`, a photo that had been seen, and the list with a tick kept over a reload all opened. An unknown address did not. The published site did the same with the browser set offline. In print, the header, the languages, the list's link and the buttons are not shown, on a recipe and on the list. | Met |
| D-10 | `docs_check: OK (0 warning(s))`. The architecture page's "Not built yet" lists two parts of the docs tooling and no part of the site. The six components each have a page. `docs/guides/add-a-recipe.md` exists. `AGENTS.md` names the four checks. The consistency read found the indexes and the layout table complete. | Met |

## Findings

Each finding was fixed on the review's branch, or has the follow-up it names.

### R-1 (High): D-7 is not shown

No recipe has come through `/add-recipe`. WS 4 tried the skill on made-up inputs in worktrees and pushed nothing, and the plan asks for three pull requests the skill opens: from a photo, from typed text and from a link. What a real phone photo, a real web page and the owner's own review show about the skill is still unknown. **Follow-up:** WS 6, added to the plan. The owner supplies the three inputs.

### R-2 (High): a link that names `constructor` as a recipe stopped the list for good

`site/static/shopping-list.js`, in `totals()`, `addUp()` and `tidy()`. `constructor` has the form of a slug, and the data file is an object, which answers to that name with a function. A reader with no list who opened `…/shopping-list.html#list=1&r=constructor.4` got that list as their own. The page then failed in `tidy()` every time it opened: no recipe, no item and no button to clear the list, until the browser's storage was emptied. The component page says the page drops a recipe the site no longer has. **Fixed here:** the module reads only a table's own keys, a Node test that failed on the old code holds the link, and the component page has a pitfall. In Chromium the link now reads as an empty list.

### R-3 (High): the status row said WS 5 waits on its pull request

`docs/roadmap/status.md` still read `In progress (WS 4/5)` after [#9](https://github.com/vronnblom/recipes/pull/9) merged, so the session-start hook sent the next session to `/implement-task`. The plan's row for WS 5 said In review. **Fixed here:** the row is In review, with what it waits on, and WS 5 is Done.

### R-4 (Medium): the recipe check passed an address the build stops on

`tools/recipe_check.py` held a web source's `url` to a pattern, and `tools/build_site.py` reads the host's name from it. `url = "http://[::1"` passed the check, and the build then stopped with an internal error that named no file. **Fixed here:** the check reads the address as the build does, with a planted fault, and RF-12 says the address names a host.

### R-5 (Medium): a changed photo makes every reader fetch the whole site again

`Site.worker` writes each photo's hash into `sw.js`. A build with one byte added to a photo gave a changed `sw.js` with the same version. A browser installs that as a new worker, whose `install` fetches every file again, and the open page reloads. The offline page and the docstring said the site is fetched again only when its version changes. **Follow-up:** backlog item 008. The page and the docstring now say what happens.

### R-6 (Medium): the docs said every link cut inside an entry is refused

`docs/components/shopping-list.md` and troubleshooting. `artsoppa.12` cut to `artsoppa.1`, and `t=egg` cut to `t=eg`, still have the form of an entry and read as a list. **Fixed here:** both pages say so, and a Node test holds what the script does.

### R-7 (Medium): four choices rest on an ADR that does not state them

- **Photos are kept when first seen.** ADR 0008 says the site works without a connection once it has been opened. The [ADR README](../../docs/adr/README.md#when-to-write-one) asks for an ADR when one is narrowed.
- **No ADR records how the worker renews its copy, or the form of a search in an address.** Both are on their component pages only. The WS 5 log left the question with the owner.
- **Three pages cite ADR 0008 for the Node tests of the search.** The ADR names the adding-up module.
- **The skill turns US butter from a volume into a mass.** ADR 0007 lists converting volume to mass among what a later change could break. The skill does it when a recipe is written down, not when amounts are added.

None is wrong in the code. Each is a decision only the owner can accept. **Follow-up:** WS 6 settles each with the owner: an addendum, a new ADR, or a line in the log that none is wanted.

### R-8 (Low): the recipe check stopped on a very large number, and passed an id that ends in a new line

A whole number of 400 digits gave an `OverflowError`, and one of 5000 a `ValueError` from the TOML reader, each as an internal error with no file. `$` in three patterns matched before a last new line, so `"soup\n"` passed as an id. **Fixed here,** with planted faults.

### R-9 (Low): seven small faults in the docs

The worker's version and `FILES` described loosely, backlog item 004 on what is built from the address, the recipe format's count of the shopping list's differences, a sentence of history in a pitfall, the `check` skill on its own copy of the commands, no glossary entry for "index", and the `recipes.probe` key. **Fixed here.**

### R-10 (Low): a quantity above zero can be shown as 0

`quantity = 0.004` passes RF-15 and is written as `0` by both `number()` functions. No recipe has one. **Follow-up:** backlog item 009.

### R-11 (Low): a link with an empty list asks to replace the reader's list

`readLink()` in `shopping-list-page.js`. **Follow-up:** backlog item 010.

### R-12 (Low): a first page's photo that is still loading is not kept

`offline.js` asks again only for photos that are complete. Found by reading, not seen in a run. **Follow-up:** backlog item 011.

### R-13 (Low): the search box's label is cut short on a phone

At 390 pixels wide the Russian label ends in "…". **Follow-up:** backlog item 012.

## Verdict

**Not passed.** Nine of the ten criteria are met with evidence from this session, and the site that was built is the site that is published. D-7 is not met: the `add-recipe` skill has never added a recipe, and showing that needs a photo, a text and a link from the owner. The review fixed R-2, R-3, R-4, R-6, R-8 and R-9 on its branch. It leaves WS 6 for R-1 and R-7, and backlog items 008 to 012 for R-5 and R-10 to R-13. The task is reviewed again after WS 6 merges, for D-7 and for what changed after `95c9d60`.
