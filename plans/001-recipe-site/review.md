# Task 001 review: Build the recipe site

- **Date:** 2026-12-21, and again on 2026-12-22
- **Commits reviewed:** `d662f0a..95c9d60`, then `95c9d60..5db8637`
- **Verdict:** Passed with follow-ups

The task was reviewed twice. The first review, of 2026-12-21, did not pass, and stands below as it was written. The [second review](#second-review-2026-12-22) follows it, and its verdict is the task's.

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

## Second review, 2026-12-22

- **Commits reviewed:** `95c9d60..5db8637`
- **Verdict:** Passed with follow-ups

### Scope

What changed after the first review, from the merge of WS 5 ([#9](https://github.com/vronnblom/recipes/pull/9)) to the merge of WS 6 ([#15](https://github.com/vronnblom/recipes/pull/15)): 49 files.

- **The first review's fixes** ([#10](https://github.com/vronnblom/recipes/pull/10)): R-2 to R-4, R-6, R-8 and R-9, and backlog items 008 to 012.
- **The four recipes the `add-recipe` skill added** ([#11](https://github.com/vronnblom/recipes/pull/11) to [#14](https://github.com/vronnblom/recipes/pull/14)): `tacopaj`, `focaccia`, `purjolokssoppa` and `chili-con-carne`, with 29 catalogue entries.
- **WS 6** (#15): ADRs 0011 to 0013, the addenda to ADRs 0007 and 0008, the skill and its guide, backlog items 013 and 014, and the pages that cite the new ADRs.

All ten criteria were verified again, because a criterion needs evidence from the session that reviews it.

Left out:

- **Browsers other than Chromium,** as in the first review. The owner opened the published site on their phone in WS 6 and reported that a recipe and the list opened, with and without a connection. The phone and its browser are not named, and this review could not repeat it.
- **The originals of the three `person` recipes.** They are with the owner, so the amounts could not be compared with them. That comparison was the owner's review of each pull request.
- **The translations.** Nobody who reads Finnish or Russian as a first language read the seven recipes for this review.
- **A real photo of a dish.** No recipe has one. The skill's photo step was last tried in WS 4, on a made-up photo. D-7 does not ask for one.
- **A search engine's own check of the recipe data,** as in the first review.

### Method

- **The checks,** on `5db8637` and again after the fixes: `docs_check.py --strict`, `recipe_check.py`, 90 Python tests on Python 3.13 and 43 Node tests on Node 22.
- **The first review's tests against the old code.** With `shopping-list.js` and `recipe_check.py` as they were at `95c9d60`, the Node test of R-2 fails, and so do seven planted faults of R-4 and R-8.
- **GitHub:** pull requests 10 to 15 with their files, bodies, comments and reviews, and the check runs on each head and on `main`.
- **The published site:** twelve addresses under `https://vronnblom.github.io/recipes/` answered, among them a page of each new recipe, `sw.js` and the list's data file. Each was the same bytes as a build of `5db8637`.
- **A browser.** A script drove Chromium with Playwright over a copy of the site, served under `/recipes/`, with a stand-in photo on one recipe: 107 checks. What each search and each choice of tags must show was worked out from the recipe files by a second script, not by the site's own. The printed recipe and list, and the index at a phone's and a desktop's width, were read as pictures. The run was repeated after the fixes below. The scripts are not in the repository.
- **The web recipe against its page.** The page was fetched into a folder outside the repository, compared and deleted.
- **Read by hand:** ADRs 0011 to 0013 and the two addenda, the skill, the guide, the diff of the tools, the scripts and their tests, backlog items 007, 008, 011, 013 and 014, the plan and the log.
- **One agent.** The `docs-consistency-reviewer` read twelve kinds of fact across the docs and the code. It found the offline page, the search page and both ADRs true to the code, and the indexes complete. Each lead recorded below was confirmed in the code or by a run first.
- **Leads read and left:**
  - **ADR 0011 does not supersede ADR 0008.** The agent read "a photo is kept once it is shown" as a narrowing of ADR 0008, which the ADR README answers with an ADR that supersedes the old one. The WS 6 log left the question to this review. The owner chose a new ADR with a pointer on 2026-12-22, and both ADRs lead a reader to the other. ADR 0008 decides the shopping list, and an ADR for offline use that restated all of it would be a worse home for it. The review reads ADR 0008's sentence as WS 6 did.
  - **Backlog item 007 counts 32 files for three recipes.** The sentence names the three recipes it was measured with. With seven the worker lists 48.
  - **Direct lookups in `shopping-list.js`,** beside the pitfall that says to use `own()`. Each is on a key that `own()` has already passed.

### Criteria verification

| Criterion | Evidence | Result |
|---|---|---|
| D-1 | `docs/reference/recipe-format.md` says `Status: Stable`. `test_planted_faults` passes, with the cases "missing translation", "unknown ingredient id", "unknown unit" and three for a slug that is not lower-case ASCII. | Met |
| D-2 | `recipe_check: OK (7 recipe(s), 49 ingredient(s))` in the session. The `docs` run on `main` at `5db8637` ([50988454160](https://github.com/vronnblom/recipes/actions/runs/50988454160)) passed. | Met |
| D-3 | `build_site: OK (37 page(s), 7 recipe(s), 4 language(s))`. `test_the_tree_has_every_page_for_every_language` and `test_the_language_switcher_stays_on_the_same_recipe` pass. | Met |
| D-4 | The `pages` run on `main` at `5db8637` ([50988454014](https://github.com/vronnblom/recipes/actions/runs/50988454014)) built and deployed. The published site answered and held the build of `5db8637`. `test_every_link_resolves_under_the_base_path` passes. | Met |
| D-5 | Node tests 16 to 21 pass, and `test_the_repository_adds_up`. In Chromium, the pea soup for 6 and the salmon soup raised to 8 gave "onion 4 pcs" once, seven store sections, and salt and water left off. | Met |
| D-6 | In Chromium: two recipes picked, a staple added, an item ticked, one removed, servings changed. After a reload the page and the stored list were the same. **Copy link** gave a link that a second profile with no list opened as the same list. It lost the fragment, and kept the list after a reload. A link to another list asked which one to keep, and `#list=2` was refused. | Met |
| D-7 | Four merged pull requests, each opened by a run of `/add-recipe`: #11 and #14 from a photo, #13 from typed text, #12 from a link. Each has one commit and two files, `recipes/<slug>/recipe.toml` and `catalogue/ingredients.toml`, no comment and no attachment. The `docs` workflow passed on each head (runs [50908077838](https://github.com/vronnblom/recipes/actions/runs/50908077838), [50909798767](https://github.com/vronnblom/recipes/actions/runs/50909798767), [50912783368](https://github.com/vronnblom/recipes/actions/runs/50912783368), [50913762068](https://github.com/vronnblom/recipes/actions/runs/50913762068)). The repository holds no image and no file beside `recipe.toml` in a recipe's folder. The focaccia's 16 ingredient lines are the page's 16. Of the 89 English sentences of its description, steps and notes, two short ones stand in the page as they are, and the longest run of shared words is ten. Its `url` is the page's canonical address. | Met |
| D-8 | In Chromium, 60 checks: 32 searches by title and by ingredient in the four languages, with capitals, without marks and in Cyrillic, and 8 choices of tags, each showed the recipes the recipe files say. Reset, Back from a recipe, the language switcher, a tag on a recipe page, the skip link, markup in an address and an index without scripts behaved as the docs say. | Met |
| D-9 | In Chromium, a first visit kept the 48 files of the worker's list, which is every built file but the worker and the photos. With the server stopped, the start page, another language's index with its search, two recipes never opened, one with `?utm_source=chat`, a photo that had been seen and the list with its ticks all opened, and an unknown address did not. In print, the header, the languages, the list's link and the buttons take no room, on a recipe and on the list. | Met |
| D-10 | `docs_check: OK (0 warning(s))`. The architecture page lists no part of the site as not built, each component has its page, `docs/guides/add-a-recipe.md` exists, and `AGENTS.md` names the four checks. The consistency read found the indexes, the layout table and the `.claude` inventory complete. | Met |

### Findings

The numbers go on from the first review's. Each finding was fixed on this review's branch.

#### R-14 (Medium): ADR 0013 says the shopping list shows two lines

`docs/adr/0013-only-us-butter-is-converted-from-volume-to.md`, under Consequences. An ingredient that two recipes give in two dimensions is one line with two amounts: `site/static/shopping-list.js` joins them, a Node test holds `2 tbsp + 50 g`, and in Chromium the leek soup and the salmon soup gave "potatoes 6 pcs + 600 g". The WS 6 log says "separate lines" of the same potatoes. The ADR also says that butter in grams adds up with the butter of other recipes, and all three recipes with butter give it by volume. Nothing decided is wrong. **Fixed here:** an addendum to ADR 0013 says what the list shows. The log is append-only and stays.

#### R-15 (Low): the agent files and the README were not held to the new ADRs

- `AGENTS.md` had no Change together line for what ADR 0011 says changes together: the worker's template, `Site.worker`, `offline.js` and the offline page.
- Its line for ADR 0013 asked for a new ADR for any change to how an amount is converted. The ADR leaves the sizes of the units and the rounding to the skill.
- The README's table of decisions had no row for ADR 0013, and the guide gave the rule without the ADR.

**Fixed here.**

#### R-16 (Low): four scripts cite ADR 0008, or none, for what ADRs 0011 and 0012 decide

`site/templates/sw.js`, `site/static/offline.js`, `site/static/search.js` and `search-page.js`. WS 6 left them, because a change to any of them makes every reader's browser fetch the site again. Every merge of a recipe does the same, so the cost is one more fetch of 48 small files. **Fixed here,** in comments only. The browser checks were run again on the changed files.

#### R-17 (Low): two sentences about the worker said more than the code does

- `docs/components/offline.md` said that `offline.js` asks again for the first page's photos. It asks only for those that had loaded, which is backlog item 011.
- Backlog item 008 said that `test_the_service_worker_changes_when_the_site_does` compares the versions only. The test holds that a changed photo changes `PHOTOS` and not the version, so closing the item changes the test.

**Fixed here.**

### Verdict

**Passed with follow-ups.** All ten criteria are met with evidence from this session. D-7, which the first review found open, is shown by four merged pull requests from the `add-recipe` skill: two from photos, one from typed text and one from a link, each with two files and no source material. The first review's fixes hold, and their tests fail on the old code. The site that is published is a build of `5db8637`. This review fixed R-14 to R-17 on its branch. It leaves backlog items 008 to 012 from the first review and 013 and 014 from WS 6, all open, and three things nobody has yet done: a read of the translations by a first-language reader, a run on a browser other than Chromium that names the browser, and a photo of a dish through the skill.
