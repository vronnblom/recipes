# Task 002 plan: Show the energy and the nutrients of a recipe

- **Status row:** [status.md](../../docs/roadmap/status.md)
- **Created:** 2026-12-22
- **Approved:** 2026-12-22, by the merge of [#27](https://github.com/vronnblom/recipes/pull/27)

Frozen once merged. After merge, only the Workstages rows and the Amendments section change.

## Goal

A recipe page shows what the dish holds: the energy and the chosen nutrients for one serving and for the whole recipe, as an estimate that says what it leaves out. The figures of each ingredient can be read on a page of their own, with the food composition table they came from. The owner asked for it on 2026-12-22 (backlog item 016). The decisions are ADRs [0017](../../docs/adr/0017-nutrient-figures-come-from-open-food-tables-a.md) and [0018](../../docs/adr/0018-a-recipe-s-nutrient-sum-counts-what-every.md).

## Done when

- [ ] **D-1.** ADR 0017 names the source of the figures and how an amount becomes a weight, ADR 0018 says what the sum counts and what a page says, and both are Accepted. Shown by the [ADR index](../../docs/adr/README.md#index).
- [ ] **D-2.** The [recipe format](../../docs/reference/recipe-format.md) says which fields an ingredient of the catalogue carries for its figures, its table and its weights, and which fields a table carries, with an id for each rule. `tools/recipe_check.py` refuses a catalogue that breaks one. Shown by `tests/test_recipe_check.py`: one catalogue that passes, and one that fails for each new rule, with the rule's id in the message.
- [ ] **D-3.** Every ingredient of the catalogue has figures from a named table and food, and a weight of a decilitre or a piece where a recipe of the repository measures it so. Each one that has not is named in the task's log with the reason. Shown by the recipe check on the repository, by the log entry of WS 2, and by the task review reading "Not counted" on the seven built recipe pages.
- [ ] **D-4.** The figures of one ingredient can be read on the site: a page in each site language lists every ingredient of the catalogue with its figures for 100 g, its table and food, and its weights, and names each table as its licence asks. Shown by `tests/test_build_site.py`: the page exists in each language, holds a row per ingredient and the credit of each table a figure comes from, and is among the files the service worker keeps.
- [ ] **D-5.** A recipe page shows the energy in kilojoules and kilocalories and the chosen nutrients for one serving, in every site language, with no script. Shown by `tests/test_build_site.py`: the sum of one recipe is worked out by hand in the test and found on the built page, in the number form of each language.
- [ ] **D-6.** The page says that the figures are an estimate from raw ingredients and not dietary advice, and names what it leaves out. No page shows figures without that notice. Shown by `tests/test_build_site.py`: a line with no quantity, a line with no weight, an ingredient with no figures, an optional line and a choice are each left out of the hand-worked sum and said on the page, a recipe with no counted line shows no figures, and every built page that has figures has the notice.
- [ ] **D-7.** The figures for the whole recipe follow the servings a reader sets on the page, and without scripts they are for the recipe's own servings. Shown by a Node test in `tests/js/` that a scaled figure is written as the build writes an unscaled one, and by a check by hand in a browser, recorded in the log.
- [ ] **D-8.** No amount is converted: a recipe page, the shopping list, its data file and the recipe data hold each amount as before (ADR 0017), and the recipe data holds no figure (ADR 0018). Shown by `tests/test_build_site.py`: the data file and the recipe data of the repository's recipes are the same with and without the catalogue's figures.
- [ ] **D-9.** A new ingredient gets its figures when it is added: the `add-recipe` skill and its guide say how the food is looked up, what the pull request lists, and what happens when no table has it. Shown by the task review reading both against ADR 0017.
- [ ] **D-10.** The docs describe what was built: the recipe format, the build script's page with every new site text, a page for the estimate, the guides for readers and for adding a recipe, architecture.md, the Change together list of `AGENTS.md`, [SECURITY.md](../../SECURITY.md), the [LICENSE](../../LICENSE) and the CHANGELOG. Shown by the docs check and the task review.

## Decisions

The owner settled these on 2026-12-22, each from options with a recommendation. Those that bind later changes are in the two ADRs, which the owner accepted on 2026-12-22.

| Question | Decision | Where |
|---|---|---|
| Where the figures come from | Matvaretabellen first, then Livsmedelsdatabasen, then FoodData Central. Each licence was read on its site. Fineli's could not be read, and it is not on the list. | ADR 0017 |
| A food the first table lacks | The next table in that order. An entry names its table and the food's id there. | ADR 0017 |
| What is committed | The figures the site shows, the weights, the table and the food's id. No file of a table. | ADR 0017 |
| From an amount to a weight | A weight of a decilitre or a piece, from the table or else from the owner's scale, for the estimate only. | ADR 0017 |
| How it stands beside ADR 0007 and ADR 0015 | It adds to both and supersedes none. Each gets an addendum. | ADR 0017 |
| An optional ingredient and a choice | Neither is counted, as on the shopping list. | ADR 0018 |
| What is not eaten | It is counted, and the page says that the figures are an estimate. Backlog item 019 holds the key for a later recipe. | ADR 0018 |
| What the site claims | An estimate from raw ingredients, with what is not counted, and no dietary advice. | ADR 0018 |

Settled here, because they bind nothing after this task. The pages named are their homes once the workstage has written them.

- **The main figures** are those of a food label, in its order: energy in kJ and kcal, fat, saturated fat, carbohydrate, sugars, fibre, protein and salt. The owner chose to show salt, though salt to taste is not counted.
- **Eight vitamins and minerals** are shown: vitamins A, D, B12 and C, folate, calcium, iron and potassium. All three tables have them. On a recipe page they stand under the main figures, closed until a reader opens them.
- **A recipe page shows one serving and the whole recipe.** The build writes both for the recipe's own servings. The script rewrites the whole recipe when a reader sets other servings, as it rewrites the amounts.
- **The figures of one ingredient are on a page per language,** beside the recipes, with the credits and how the estimate is made. A recipe page links to it. The search does not list it.
- **Figures are optional in the format, and never partial.** An entry has every figure, a table and a food, or none of them. The recipe check refuses a partial or malformed set. A page names an ingredient without figures as not counted.
- **The notice in English,** as the owner chose it: "An estimate for one serving, worked out from the raw ingredients. Cooking changes some of the figures. Not counted: salt, fresh dill. This is not dietary advice." A link follows: "How the figures are worked out". The names are those of the recipe's own lines.
- **One more sentence in the notice,** only on a recipe that has optional lines or a choice: that these are not counted either (ADR 0018). Naming each such line would put olive oil among what `focaccia` does not count, while its dough's oil is counted.
- **Who checks the figures.** The owner judges which food stands for each ingredient and weighs what no table weighs. The recipe check refuses figures that can't be true together, and the task review reads every figure again from the tables.
- **Fineli is left out for now.** If a Finnish product needs it, the owner reads its licence on its site, and a pull request adds the table (ADR 0017). Nothing in this task waits on it.

Proposed in this plan, and not asked one by one. Approving the plan settles them. None binds beyond this task until a workstage writes it into its page.

- **The first sentence changes in WS 5,** when the page gains the whole recipe: it then says "An estimate", and the two columns say what each is for.
- **The names of the fields** are WS 1's to choose. The shape is: under an ingredient's entry, the table, the food's id, the figures for 100 g, and the weights of a decilitre and a piece, each with whether the table gave it or the owner weighed it. The tables are a fifth catalogue file.
- **A spoon needs no weight of its own.** Every volume follows from the weight of a decilitre by the unit's factor: a tablespoon is 0.15 of it.
- **The weight of a piece is of what is eaten of it** (ADR 0017): an onion without its skin, an egg without its shell. WS 1 reads what the table's weight of a piece includes, and writes into the format how an entry gets it from the table's weight and the table's part that is eaten. An amount by weight is counted as it is written (ADR 0018).
- **A check that catches a mistyped figure.** The recipe check refuses figures that can't be true together: energy in kJ and in kcal that disagree, energy far from what the fat, carbohydrate, protein and fibre give, saturated fat above fat, sugars above carbohydrate, a figure below zero. WS 1 sets the tolerances from the tables' own foods.
- **How a figure is written.** Energy as a whole number. Every other figure as a whole number from 10 up, and with one decimal below 10, with the decimal mark of the language. One function in the build writes it and one in the script, held together by a table of cases, as `number()` is.
- **The page's address** is `<language>/nutrition.html`. A page beside the recipes needs a dot in its name.
- **A link to the page stands on each index** from WS 3, so that the page can be found before a recipe page links to it.

## Workstages

Each workstage is one pull request that leaves the site publishable. No page shows a sum before WS 4, and WS 4 brings the sum and its notice together. D-1 is met when this plan is merged, and the task review shows the last part of D-3.

| WS | Title | Status | PR |
|---|---|---|---|
| 1 | The catalogue's fields for figures, tables and weights, and the recipe check | Done | [#28](https://github.com/vronnblom/recipes/pull/28) |
| 2 | The figures and the weights of every ingredient | Done | [#29](https://github.com/vronnblom/recipes/pull/29) |
| 3 | The page of the ingredients' figures | Done | [#30](https://github.com/vronnblom/recipes/pull/30) |
| 4 | The estimate for one serving on a recipe page | Done | [#31](https://github.com/vronnblom/recipes/pull/31) |
| 5 | The whole recipe, scaled with the servings | In review | [#32](https://github.com/vronnblom/recipes/pull/32) |

### WS 1: The catalogue's fields for figures, tables and weights, and the recipe check

- **Goal:** an ingredient's figures can be written down in their final form, and a wrong set is refused. The site shows nothing new.
- **Scope:**
  - the fields of an ingredient: its table, the food's id, the figures for 100 g, the weights of a decilitre and a piece and where each came from, and the part that is eaten;
  - the list of figures, which is closed: the nine main figures and the eight vitamins and minerals, each with its unit;
  - the tables as a fifth catalogue file: each table's name, its licence, how it is named, its address and the edition the figures are from, for the three tables of ADR 0017;
  - `tools/recipe_check.py`: each new rule, with its id;
  - the figures of three or four entries, enough for the example on the contract page, which a test checks against the repository's catalogue;
  - the `add-recipe` skill and its guide: how a food is looked up in the tables, in their order; that the table's file stays outside the repository; what the pull request lists for a new entry; what the skill does when no table has the food, or gives no weight;
  - the LICENSE, SECURITY.md and the catalogue's header: whose the figures are, and under which licence.

  **Out of scope:** the figures of the other entries (WS 2), and any page (WS 3 and WS 4).
- **Files:** `docs/reference/recipe-format.md`, `tools/recipe_check.py`, `tests/test_recipe_check.py`, `catalogue/`, `.claude/skills/add-recipe/SKILL.md`, `docs/guides/add-a-recipe.md`, `LICENSE`, `SECURITY.md`, `README.md`, `docs/architecture.md`.
- **Tests first:** a catalogue with figures that passes. Then one planted fault for each rule:
  - a set that lacks a figure, and one with a figure the format does not name;
  - figures with no table, a table the catalogue lacks, and no id of the food;
  - a figure that is not a number, and one below zero;
  - figures that can't be true together, as the Decisions list them;
  - a weight that is not above zero, a weight for a unit that has none, and a weight that does not say where it came from;
  - a table with no licence, and one with no way to be named;
  - a key in a place the format does not name (RF-17).

  The build's tests must pass as they are: the data file takes the fields it names, and no others.
- **Docs:**
  - the recipe format: the new fields and rules with their ids, the list of figures and the list of tables, the example, and Versioning;
  - the recipe checker's page, and troubleshooting for the new messages;
  - the guide to adding a recipe, and the skill, which must stay within its 80 lines: the long part goes in the guide;
  - the glossary, for the words the pages need. A food composition table needs a name that is not mistaken for a TOML table, which the format's page already calls a table;
  - the README and architecture.md, where they restate the licence and list the catalogue's files;
  - `AGENTS.md`: the Map row of `catalogue/`, and a Change together line for the list of tables (ADR 0017).
- **Done when:** D-2, and the skill's and the guide's part of D-9.

### WS 2: The figures and the weights of every ingredient

- **Goal:** every ingredient of the catalogue has figures and the weights the recipes need, or a stated reason why not.
- **Who enters them:** the session. It fetches each table's file into a temporary folder outside the repository, finds the food for each entry in the order of ADR 0017, and writes the entry. Nothing of a table is committed but the figures.
- **Who checks them:**
  - **the recipe check** refuses a set that can't be true together (WS 1);
  - **the owner** reads the pull request's list: for each ingredient the table, the food's id and its name in the table, each weight and whether the table gave it. Which food stands for an ingredient is a judgement, such as which mince is `minced-meat`, and it is the owner's;
  - **the owner weighs** what no table weighs. The session lists those measures first, such as a stock cube, a bay leaf and a teaspoon of dried marjoram, and the owner answers in the session or in the pull request;
  - **the task review** reads every figure again from the tables, apart from this session.
- **Scope:** the figures of the catalogue's entries, and the weight of a decilitre or of a piece for every ingredient that a recipe of the repository measures so: 19 by volume and 13 by the piece today. **Out of scope:** any change to the format, and any page.
- **What a page shows for an ingredient that has none yet:** no page shows a figure before WS 3. From WS 3 the ingredients' page has the ingredient's row and says that it has no figures. From WS 4 a recipe page names it among what is not counted. So a weight that the owner has not yet measured holds nothing up.
- **Files:** `catalogue/ingredients.toml`.
- **Tests first:** none of its own. The recipe check of WS 1 holds every entry, and the tests build the site from the catalogue.
- **Docs:** none, beyond the edition of each table in the catalogue. The pull request and the log entry list each entry that has no figures or lacks a weight, with the reason.
- **Done when:** D-3, but for the review's reading of the built pages.

### WS 3: The page of the ingredients' figures

- **Goal:** a reader can look up what an ingredient holds, and see where the figures come from. The page shows no sum.
- **Scope:**
  - `<language>/nutrition.html` in each site language: every ingredient of the catalogue by its name, with its figures for 100 g, its table and food, and its weights;
  - the credit of each table a figure comes from, as its licence asks, with a link to the table and to its licence, and that the figures were rounded and worked out from the tables' own;
  - how the estimate on a recipe page is worked out, and what it leaves out, in a few sentences. They are true from WS 4, and say nothing of a recipe page before it;
  - how a figure is written, in the build, with a table of cases for the script to share in WS 5;
  - the site texts: the page's title and headings, the name and the unit of each figure, the credits' words;
  - a link to the page on each index.

  **Out of scope:** anything on a recipe page.
- **Files:** `tools/build_site.py`, `site/templates/` (a template for the page), `site/texts.toml`, `site/static/site.css`, `tests/test_build_site.py`, a table of cases in `tests/`.
- **Tests first:**
  - the page exists in each language, and the language switcher leads to the same page;
  - it has a row for every ingredient, with the figures as the catalogue holds them, written with the language's decimal mark;
  - an ingredient with no figures has its row and says so;
  - the page credits each table that a figure comes from, and no table that none comes from;
  - it is in the service worker's list of its language, and every link on it resolves under the base path;
  - the cases of how a figure is written.
- **Checked by hand:** the page in a browser, on a narrow screen and on paper: a table of seventeen figures has to stay readable.
- **Docs:**
  - a component page for the estimate, with the page of the ingredients' figures, how a figure is written and the pitfalls;
  - the build script's page: the page among what the build writes, every new site text, the files;
  - offline use: the page among what is kept;
  - the guides for readers and for previewing the site, architecture.md with its list of what is not built, the README's list of what is decided, the Change together list of `AGENTS.md`, and the CHANGELOG.
- **Done when:** D-4.

### WS 4: The estimate for one serving on a recipe page

- **Goal:** a recipe page shows what one serving holds, and says what that figure is worth.
- **Scope:**
  - the sum, in the build: which lines are counted (ADR 0018), the weight of each, and the figures for one serving;
  - the recipe page: the main figures as a table, the vitamins and minerals under it, closed until opened, and the notice with the names of what is not counted and the link to the ingredients' page;
  - the notice's site texts, in every site language, for the owner to read in the pull request;
  - print: whether a recipe on paper keeps the figures, which the session settles with the owner in a browser.

  **Out of scope:** the whole recipe, and any change to a script (WS 5). The shopping list, the search and the recipe data.
- **Files:** `tools/build_site.py`, `site/templates/recipe.html`, `site/texts.toml`, `site/static/site.css`, `tests/test_build_site.py`.
- **Tests first:**
  - the sum of one recipe of the small collection, worked out by hand in the test from its catalogue's figures and weights, and found on the built page in both of its languages;
  - a line with no quantity, a line in a unit with no weight, and an ingredient with no figures are each left out of that sum and named on the page;
  - an optional line and the alternatives of a choice are left out, and the page says so in its one sentence;
  - a staple with a quantity is counted, and a line by weight needs no weight of a measure;
  - a recipe with no counted line shows no figures and no notice;
  - every built recipe page of the repository that has figures has the notice;
  - the data file and the recipe data are the same with and without the catalogue's figures.
- **Checked by hand:** each of the seven recipes in a browser, in one language: the figures, the notice and what is not counted. The session writes the seven lists of what is not counted into the log.
- **Docs:** the component page for the estimate (what is counted, the notice, the pitfalls), the build script's page (what a recipe page shows, the site texts), the guide for readers, the Change together list of `AGENTS.md` for what the sum leaves out, and the CHANGELOG.
- **Done when:** D-5, D-6, D-8.

### WS 5: The whole recipe, scaled with the servings

- **Goal:** the page also shows what the whole recipe holds, for the servings the reader set.
- **Scope:**
  - the build writes the figures of the whole recipe for the recipe's own servings, beside those of one serving, each with what the script scales from;
  - `shopping-list.js` writes a figure for other servings, as the build writes it, and `shopping-list-page.js` rewrites the whole recipe when the servings change;
  - the first sentence of the notice, which now covers both;
  - without scripts the page keeps the recipe's own figures.

  **Out of scope:** the figures for one serving, which never change. The stored list and the link, which hold no figure: `VERSION` stays.
- **Files:** `tools/build_site.py`, `site/templates/recipe.html`, `site/static/shopping-list.js`, `site/static/shopping-list-page.js`, `site/texts.toml`, `tests/js/shopping-list.test.js`, `tests/test_build_site.py`.
- **Tests first:**
  - a Node test that a scaled figure is written as the build writes an unscaled one, from the shared table of cases;
  - a figure for the recipe's own servings is what the build wrote;
  - the built page holds what the script scales from, and the figures for one serving carry none of it.
- **Checked by hand:** D-7 in a browser: the whole recipe follows the stepper, the figures for one serving stay, a reload keeps both, and a recipe at other servings prints as it shows. No test runs `shopping-list-page.js`.
- **Docs:** the shopping list's page (the servings on a recipe page), the build script's page (what the script scales from), the component page for the estimate, the guide for readers and the preview guide's steps, the Change together list of `AGENTS.md`, and the CHANGELOG.
- **Done when:** D-7, D-10.

## Amendments

Changes to the plan after it was approved, dated, each with its reason.

### 2026-12-22: The page has an entry for each ingredient, not a row of one table

- **Change:** where D-4 and WS 3 say "a row per ingredient" and "its row", read "an entry per ingredient" and "its entry". The page of the ingredients' figures gives each ingredient an entry of its own, with a line for each figure. Nothing else of D-4 changes: the page still lists every ingredient with its figures for 100 g, its food table and food, and its weights.
- **Reason:** WS 3 asks for the page to be checked on a narrow screen and on paper, where "a table of seventeen figures has to stay readable". One table with a row for each ingredient needs a column for each figure, and seventeen columns fit neither a screen of 320 pixels nor a sheet of A4. No decision changes: ADR 0017 asks that the figures be shown with their food table, and not how.
