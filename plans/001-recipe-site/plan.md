# Task 001 plan: Build the recipe site

- **Status row:** [status.md](../../docs/roadmap/status.md)
- **Created:** 2026-12-19
- **Approved:** 2026-12-21, by the merge of [#1](https://github.com/vronnblom/recipes/pull/1)

Frozen once merged. After merge, only the Workstages rows and the Amendments section change.

## Goal

Build the website the recipes are read on. It is published with GitHub Pages in Swedish, Finnish and English, and a reader can pick recipes and get one shopping list for them. Recipes arrive as photos, notes and links, and a skill turns each into a recipe file. The decisions are ADRs [0005](../../docs/adr/0005-publish-from-a-public-repository-to-a-public.md) to [0010](../../docs/adr/0010-source-material-is-never-committed-web-recipes-are.md).

## Done when

- [ ] **D-1.** The recipe format is a Stable contract page, and `tools/recipe_check.py` fails on a missing translation, an unknown ingredient id, an unknown unit and a slug that is not lower-case ASCII. Shown by a failing fixture for each in `tests/test_recipe_check.py`.
- [ ] **D-2.** Three recipes and their catalogue entries pass the recipe check. Shown by the check in CI.
- [ ] **D-3.** `python3 tools/build_site.py` writes an index and a page per recipe for each site language, and the language switcher stays on the same recipe. Shown by `tests/test_build_site.py`.
- [ ] **D-4.** A merge to `main` publishes the site at the address in ADR 0005, and no link inside it breaks under `/recipes/`. Shown by the workflow run and by a link test over the built pages.
- [ ] **D-5.** A reader picks two recipes, changes the servings of one, and gets one list. An ingredient both recipes use appears once with the amounts added, the list is grouped by store section, and staples are left off until added. Shown by the Node tests of the adding-up module.
- [ ] **D-6.** The list is still there after a reload, and a shared link opens the same list in another browser. Shown by a check by hand in a browser, recorded in the log.
- [ ] **D-7.** `/add-recipe` turns a photo, typed text and a link each into a recipe that passes the check, with a pull request and no source material in the diff. Shown by the three pull requests the skill opens, which come on top of the workstage's own and are linked in the log.
- [ ] **D-8.** Each language's index can be filtered by tag and searched by title and ingredient. Shown by a check by hand in a browser, recorded in the log.
- [ ] **D-9.** The site and the list work without a connection after the first visit, and a recipe prints without the navigation. Shown by a check by hand in a browser, recorded in the log.
- [ ] **D-10.** The docs describe what was built: [architecture.md](../../docs/architecture.md) lists no part of the site as not built, each new component has its page, a guide says how to add a recipe, and `AGENTS.md` names the new checks. Shown by the docs check and the task review.

## Decisions

Recorded as ADRs. On 2026-12-19 the owner chose among options for 0005, 0006, 0008 and 0009; 0007 and 0010 follow from those choices. The owner accepted all six on 2026-12-19.

| Question | Decision | ADR |
|---|---|---|
| Repository and site visibility | Public repository, public GitHub Pages site | 0005 |
| What builds the site | A Python script on the standard library | 0006 |
| How a recipe is stored | One file per recipe with every language; ingredients by catalogue id | 0007 |
| What the shopping list does | It lives in the browser, and is shared by link or as text | 0008 |
| How a recipe gets in | The `add-recipe` skill and a pull request | 0009 |
| What may be committed | Never the source material | 0010 |

Proposed in this plan, and not asked one by one. Approving the plan settles them. None binds beyond this task until WS 1 writes it into the contract page.

- **Units.** Metric, as a Nordic recipe writes them (dl, msk, tsk, g, kg, pieces), each with a label per language.
- **The first language shown.** The browser's language if it is a site language, otherwise Swedish. The reader's choice is remembered.
- **The slug.** The recipe's title in its original language, in lower-case ASCII (`artsoppa`).
- **Tags.** A closed list in the catalogue, with a name per language, so a tag filters the same recipes in every language.
- **The licence.** All rights reserved, as [LICENSE](../../LICENSE) says.

## Workstages

| WS | Title | Status | PR |
|---|---|---|---|
| 1 | Recipe format, ingredient catalogue and recipe checker | Done | [#3](https://github.com/vronnblom/recipes/pull/3) |
| 2 | Build script, pages and the Pages workflow | Done | [#5](https://github.com/vronnblom/recipes/pull/5) |
| 3 | Shopping list | Done | [#7](https://github.com/vronnblom/recipes/pull/7) |
| 4 | The add-recipe skill | Done | [#8](https://github.com/vronnblom/recipes/pull/8) |
| 5 | Finding recipes, offline use and print | Done | [#9](https://github.com/vronnblom/recipes/pull/9) |
| 6 | Show D-7 and settle what the review left with the owner | In review | [#15](https://github.com/vronnblom/recipes/pull/15) |

### WS 1: Recipe format, ingredient catalogue and recipe checker

- **Goal:** a recipe can be written down in its final form, and a wrong one is refused.
- **Scope:**
  - the settings file with the site languages;
  - the ingredient catalogue, the unit list and the tag list;
  - the recipe format, and `tools/recipe_check.py`;
  - three recipes. The owner supplies them at the start of the session, as text or links. Without them, the session writes three of its own.

  **Out of scope:** any HTML.
- **Files:** `site.toml`, `catalogue/`, `recipes/<slug>/recipe.toml`, `tools/recipe_check.py`, `tests/test_recipe_check.py`, `.github/workflows/docs.yml`, `.claude/hooks/stop_check.py`.
- **Tests first:** one failing fixture per rule in D-1, plus:
  - a quantity that is not a number, and a store section the catalogue does not know;
  - a recipe with no `source`. A recipe of your own says so with a value of its own;
  - a photo that is missing, and a photo over the size limit;
  - a file in a recipe's folder that is neither the recipe file nor one of its photos, which is how source material would get in.
- **Docs:**
  - a contract page for the recipe format in `docs/reference/`, with stable ids for its rules;
  - a component page for the recipe checker;
  - the rows in architecture.md, the Map and Checks in `AGENTS.md`, and the Stop hook's and CI's commands;
  - a coverage rule that holds the unit list to the contract page.
- **Done when:** D-1, D-2.

### WS 2: Build script, pages and the Pages workflow

- **Goal:** the three recipes can be read on the published site, in each language.
- **Scope:**
  - `tools/build_site.py`, the page templates, the stylesheet and the site's own texts in each language;
  - an index and a recipe page per language, the language switcher, and the start page that picks a language;
  - the recipe's source, shown on its page (ADR 0010);
  - the shopping list's data file, written but not yet used;
  - the Pages workflow, and `_site/` in `.gitignore`.

  **Out of scope:** the shopping list, search, offline use.
- **Files:** `tools/build_site.py`, `site/templates/`, `site/static/`, `site/texts.toml`, `tests/test_build_site.py`, `.github/workflows/pages.yml`, `.gitignore`.
- **Tests first:** the built tree has every page for every language; every internal link resolves under a base path; a text is escaped; a recipe page shows its source; a recipe that fails the check stops the build.
- **Docs:** a component page for the build script, a guide to previewing the site on your own machine, the site's address in the README, architecture.md and the CHANGELOG.
- **Before it starts:** the owner makes the repository public and sets Pages to deploy from GitHub Actions.
- **Done when:** D-3, D-4.

### WS 3: Shopping list

- **Goal:** a reader gets one list for the recipes they pick.
- **Scope:**
  - picking recipes on the index and on a recipe page, and setting servings;
  - the adding-up module and its Node tests;
  - the list page: grouped by store section, ticking off, removing, and staples left off until added;
  - local storage, the shared link and copy as text, each with a version number.

  **Out of scope:** offline use.
- **Files:** `site/static/` (the list's scripts and styles), `site/templates/`, `tests/js/`, `.github/workflows/docs.yml`, `.claude/hooks/stop_check.py`.
- **Tests first:** the same ingredient from two recipes adds up; dl and msk add up, dl and g stay apart; servings scale the amounts; the items come out grouped by store section; a staple is left off until added; a link made by one version is read or refused by the next.
- **Checked by hand:** D-6, in a browser during the session. No browser test is added to CI.
- **Docs:** a component page for the shopping list with its stored format, a guide for readers, the Node test command in `AGENTS.md`, and the CHANGELOG.
- **Done when:** D-5, D-6.

### WS 4: The add-recipe skill

- **Goal:** a recipe is added with one message.
- **Scope:**
  - `.claude/skills/add-recipe/SKILL.md`, in the shape the other skills have;
  - how it reads a photo, typed text and a link, and how it resizes a photo of the dish;
  - three recipes added with it, one from each kind of input.

  **Out of scope:** a GitHub issue form (ADR 0009 leaves it for a later decision).
- **Files:** `.claude/skills/add-recipe/SKILL.md`, `.claude/README.md`, `CLAUDE.md`. The three recipes come in pull requests of their own.
- **Tests first:** none of its own. The skill is a procedure, and the recipe check from WS 1 is what refuses a wrong result. D-7 is shown by using the skill.
- **Docs:** a guide to adding a recipe, the skill's row in `.claude/README.md`, and troubleshooting for a recipe the check refuses.
- **Done when:** D-7.

### WS 5: Finding recipes, offline use and print

- **Goal:** the site is pleasant to use with many recipes, in the kitchen and in the shop.
- **Scope:**
  - the tag filter and the search on each index;
  - a service worker that keeps the site and the list usable without a connection;
  - a print stylesheet for a recipe page;
  - recipe metadata for search engines, and the links between a page's languages.

  **Out of scope:** anything that needs a server.
- **Files:** `site/static/`, `site/templates/`, `tools/build_site.py`, `tests/test_build_site.py`.
- **Tests first:** the search data holds every title and ingredient name in each language; each page links its other languages; the service worker's file list matches the built tree.
- **Checked by hand:** D-8 and D-9, in a browser during the session.
- **Docs:** the build script's and shopping list's component pages, the readers' guide, and a last pass over architecture.md so that no part of the site is listed as not built.
- **Done when:** D-8, D-9, D-10.

## Amendments

Changes to the plan after it was approved, dated, each with its reason.

### 2026-12-21: Russian is a fourth site language

- **Change:** the site languages are `sv`, `fi`, `en` and `ru` from the start. Where the Goal names Swedish, Finnish and English, read it with Russian added.
  - WS 1: the settings file lists all four. The catalogue names, the unit labels, the tags and the three recipes carry Russian text.
  - WS 2: the site's own texts and the built pages include Russian, under `ru/`.
  - WS 5: the search finds Cyrillic text whatever its case.
- **Reason:** the owner asked for it on 2026-12-21, before WS 1 began. ADR 0007 provides for a language being added through the settings and the texts, so no decision changes.
- **What WS 1 settles because of it,** on the contract page:
  - **How an ingredient line is worded.** Russian and Finnish change a noun's form after an amount ("200 г муки", "2 dl maitoa"). Either a line is written name first ("Мука — 200 г"), or the catalogue holds a second form of each name.
  - **Unit labels are abbreviations,** which do not change with the number.
  - **Whether Russian shows dl as ml.** A Russian recipe rarely uses dl.

### 2026-12-21: The repository may stay private

- **Change:** WS 2's "Before it starts" reads: the owner sets Pages to deploy from GitHub Actions. The repository may stay private. Where the Decisions table says "Public repository", read it with the addendum to ADR 0005.
- **Reason:** the owner asked for it on 2026-12-21, during WS 1. The owner's GitHub plan publishes Pages from a private repository. The site and its address do not change, so D-4 stands.
- **What does not change:** source material is never committed (ADR 0010). The owner confirmed that on the same day.

### 2026-12-21: The task review adds WS 6

- **Change:** a sixth workstage, below. WS 5's row is Done. WS 4's row stays In review until WS 6 links the three pull requests.
- **Reason:** the review of 2026-12-21 did not pass ([review.md](review.md)). D-7 is not shown (R-1), and four choices rest on an ADR that does not state them (R-7). What else the review found is fixed on its branch, or is backlog items 008 to 012.

#### WS 6: Show D-7 and settle what the review left with the owner

- **Goal:** the `add-recipe` skill has added a recipe from each kind of input, and every choice the task made is one the owner has accepted.
- **Before it starts:** the owner runs `/add-recipe` three times, each in a session of its own: with a photo of a recipe, with typed text and with a link. Each session opens its own pull request.
- **Scope:**
  - a log entry that links the three pull requests, and says of each that its diff holds no source material and that the checks passed on it;
  - what the three runs showed wrong or missing in the skill, its guide or troubleshooting, corrected where it is small. The rest becomes backlog items;
  - with the owner, each point of R-7: photos kept when they are first seen, how the service worker renews its copy, the form of a search in an address, the Node tests of the search, and US butter in the skill. Each ends as an addendum to its ADR, a new ADR, or a line in the log that says the owner wants none;
  - WS 4's row set to Done.

  **Out of scope:** backlog items 008 to 012, and any change to the recipe format.
- **Files:** `plans/001-recipe-site/log.md`, `docs/adr/`, and where the runs ask for it `.claude/skills/add-recipe/SKILL.md`, `docs/guides/add-a-recipe.md` and `docs/operations/troubleshooting.md`.
- **Tests first:** none of its own, as in WS 4. A change to a tool comes with its test.
- **Checked by hand:** the owner opens the published site on the phone they cook with: a recipe, the shopping list, and both again without a connection. The review ran Chromium only. What they see goes in the log.
- **Docs:** the ADRs or addenda above, and the pages the corrections touch.
- **Done when:** D-7.

