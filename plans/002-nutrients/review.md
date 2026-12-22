# Task 002 review: Show the energy and the nutrients of a recipe

- **Date:** 2026-12-22
- **Commits reviewed:** `37e3b44..6e93f42`
- **Verdict:** Passed with follow-ups

## Scope

The five workstages, from the merge of the plan ([#27](https://github.com/vronnblom/recipes/pull/27)) to the merge of WS 5 ([#32](https://github.com/vronnblom/recipes/pull/32)): 47 files. Among them are the recipe checker and the build script with their tests, the two scripts of the shopping list, four templates, the stylesheet, the site texts, the catalogue with its fifth file, the `add-recipe` skill, the component page for the estimate, and the docs pages that go with them.

Left out:

- **Browsers other than Chromium.** Firefox and Safari were not run. The estimate's table is laid out as a grid on a narrow screen, with a role named on each part, and what a screen reader makes of that on a phone was not heard.
- **The translations.** Nobody who reads Finnish or Russian as a first language read the notice or the page of the ingredients' figures for this review. The four languages say the same, sentence for sentence.
- **Which food stands for each ingredient.** That is the owner's judgement (ADR 0017). The review checked that each figure is the named food's, and that a food taken from a later food table is one the first lacks. No pull request of the task has a comment or a review by the owner.
- **The licences of Livsmedelsdatabasen and FoodData Central.** They were read on their sites on 2026-12-22, in the session that wrote ADR 0017, and not read again. Matvaretabellen's page for programs was fetched, and holds the credit as the catalogue has it.
- **The report that Matvaretabellen's weights come from.** That its piece is of what is eaten was read from the table itself: its page for the egg works a piece out as 55 g of the figures for 100 g, beside an eaten part of 88 %, and classifies the food as a whole egg without its shell.
- **FoodData Central's Foundation Foods.** No entry of the catalogue comes from it.
- **Paper.** The estimate is left off a printed recipe. The review saw that it is, and did not print.

## Method

- **The checks,** on `6e93f42` and again after the fixes: `docs_check.py --strict`, `recipe_check.py`, 145 Python tests on Python 3.13 and 63 Node tests on Node 22.
- **GitHub:** pull requests 27 to 32, each merged, with no comment and no review. The `docs` and `pages` runs on `main` at `6e93f42` passed ([51161676179](https://github.com/vronnblom/recipes/actions/runs/51161676179), [51161676178](https://github.com/vronnblom/recipes/actions/runs/51161676178)).
- **The published site:** nine addresses under `https://vronnblom.github.io/recipes/` answered, among them the page of the ingredients' figures, two recipe pages, the two scripts, the stylesheet, the worker and a data file. Each was the same bytes as a build of `6e93f42`.
- **Every figure, read again from the food tables.** The three food tables' data were fetched into a folder outside the repository, compared by a script and deleted:
  - **Matvaretabellen,** its file of 2,121 foods: all 42 entries have the 17 figures of the food they name, as the table rounds them, and every weight is one of the food's measures or 20 of its teaspoons;
  - **Livsmedelsdatabasen,** one food at a time: the four entries have the food's figures, each dated 2026-06-29;
  - **FoodData Central,** SR Legacy 2018-04: `pepperoni` has the food's figures, with the carbohydrate less the fibre and the salt from the sodium.
- **The estimates, worked out apart from the build.** A second script read the recipe files and the catalogue, and worked out all 17 figures of the seven recipes in fractions, for every number of servings from 1 to 99. It shares no code with the tools.
- **A browser.** A script drove Chromium with Playwright over a build of `6e93f42`, served under `/recipes/`: 860 checks, none failed. It compared what each of the 28 recipe pages shows with the second script's figures at eight numbers of servings. The estimate at 320 pixels in Russian and at 1280 pixels in English, and the page of the ingredients' figures on a phone, were read as pictures. None of the scripts is in the repository.
- **The tests against broken code.** In a copy of the repository, 17 changes each broke one guarantee of D-2 and D-4 to D-8: a rule not checked, an optional line counted, no notice, a figure in the data file and the like. Each made a named test fail, and two copies with nothing broken passed.
- **The recipe check against planted faults of the review's own:** 20 catalogues with a malformed figure, food or weight. One stopped the check (R-2), and one that passes stopped the build (R-3).
- **The checker's margins against the table.** `Checker.together` judged all 2,113 foods of Matvaretabellen that have the figures it reads: 22 fail, and each has alcohol in it, as the recipe checker's page says.
- **Read by hand:** ADRs 0017 and 0018, the diff of `tools/build_site.py`, `tools/recipe_check.py`, the two scripts and the templates, the site texts of the estimate and of the page of the ingredients' figures in the four languages, the skill and its guide, the plan and the log.
- **One agent.** The `docs-consistency-reviewer` read fifteen kinds of fact across the docs and the code. It found the food tables, the list of figures, the margins, the weights, what the estimate counts, how a figure is written, the 103 site texts and the indexes true to the code. Each lead recorded below was confirmed in the code or by a run first.
- **Leads read and left:**
  - **`pepperoni` has 19.2 g of protein, and its food 19.25 g.** The tie was rounded to the even digit, where the site's own rounding goes up. A page shows `19` either way.
  - **The log says that Matvaretabellen's teaspoon holds 5 ml in each of the 16 foods that have a teaspoon and a decilitre.** It does in 15, within the table's rounding to a gram. Its taco sauce has 6.7 ml. The log is append-only, and no entry of the catalogue goes by that food.
  - **The LICENSE names Livsmedelsverket more fully than the catalogue's `credit`.** Both name the table as it asks, and the site shows the catalogue's.
  - **ADR 0017 commits "no figure the site does not show", and RF-33 lets an entry hold a whole piece's weight with `eaten`,** of which the site shows only the product. No entry has `eaten`.
  - **ADR 0018 sends a reader to the recipe format and the build script's page for which figures are shown, and where.** The component page for the estimate is that home now, and the build script's page leads to it.
  - **The site says "each ingredient of the recipes",** and the page lists the catalogue. WS 3 left it: all 49 are in a recipe.

## Criteria verification

| Criterion | Evidence | Result |
|---|---|---|
| D-1 | The [ADR index](../../docs/adr/README.md#index) has ADRs 0017 and 0018 as Accepted. Read in this session: ADR 0017 names the three food tables in their order and how an amount becomes a weight, and ADR 0018 says what the sum counts and what a page says. | Met |
| D-2 | The recipe format has RF-28 to RF-33, for a food table's fields and an ingredient's `food`, `per_100g` and `weights`. `test_a_catalogue_with_figures_passes` passes, and `test_planted_faults` has 45 faults whose message ends in one of the six ids. With a rule taken out of the checker, for each of RF-28, RF-29, RF-31, RF-32 and RF-33 in turn, `test_planted_faults` fails. | Met |
| D-3 | `recipe_check: OK (7 recipe(s), 49 ingredient(s))`. 47 ingredients have figures, each from a named food table and food, and each figure is the food's (Method). The two without are `whole-allspice` and `italian-salad-seasoning`, with the reason in the log's entry for WS 2. 16 of the 19 ingredients that a recipe measures by volume have the weight of a decilitre, and 9 of the 13 that one counts have the weight of a piece. The seven that lack one are those the log names. "Not counted" on the seven built pages in English names what the log's entry for WS 4 lists, and what the second script leaves out. | Met |
| D-4 | `test_the_figures_page_is_in_its_language`, `test_the_figures_page_has_an_entry_for_every_ingredient`, `test_the_figures_page_credits_each_food_table_a_figure_comes_from` and `test_the_figures_page_is_kept_and_its_links_hold` pass, and the last two fail with the credits taken out. The built site has `nutrition.html` in four languages, each in the worker's list. In Chromium the English page has 49 entries and three credits. The page has an entry for each ingredient, as the plan's amendment says. | Met |
| D-5 | `test_a_recipe_page_shows_the_estimate_for_one_serving` works the sum out by hand in a comment and finds it in both languages. It fails when the sum is divided by another number. In Chromium, the 17 figures for one serving on each of the 28 pages are the second script's, with the decimal mark of the language. Without scripts each page has both energies and the notice. | Met |
| D-6 | `test_the_estimate_says_what_it_is_and_what_it_leaves_out`, `test_a_line_that_nothing_weighs_is_left_out_of_the_estimate_and_named`, `test_what_a_cook_may_do_without_is_left_out_of_the_estimate` and `test_a_recipe_with_no_counted_line_shows_no_figures` pass. Each of four breaks makes one of them fail: an optional line counted, a line left out and not named, no notice, and figures though no line is counted. All 28 built recipe pages that have an estimate have the notice and its link. No figure has a colour, a share of a daily intake or a claim beside it. | Met |
| D-7 | The Node tests `a figure is written as the build writes it`, `a scaled figure is written as the build writes an unscaled one` and `scaled to the recipe's own servings, a figure is what the build wrote` pass, and fail when the script rounds or scales otherwise. The log's entry for WS 5 records the check by hand. In Chromium, `lohikeitto` from 4 servings to 6: the whole recipe goes from 9848 kJ / 2367 kcal to 14772 kJ / 3550 kcal, the amounts change, the figures for one serving stay, and a reload keeps all of it. On all 28 pages, back at the recipe's own servings every figure is what the build wrote. Of 833 figures at other servings, four are a last digit off the exact sum (R-3). At 99 servings nothing is wider than a window of 320, 360 or 412 pixels. | Met |
| D-8 | `test_the_figures_change_nothing_but_the_estimate` and `test_the_repositorys_figures_change_no_amount_and_nothing_a_program_reads` pass, and both fail with a figure or a weight put into the data file, or a figure into the recipe data. In the built site the data file holds no figure and no weight, and a recipe's data has the ten keys it had. | Met |
| D-9 | Read against ADR 0017. The skill has an entry take every figure from one food of the first food table that has it, keeps the table's file outside the repository, takes a weight from the table or the owner and never a guess, converts no amount by one, and gives no figures where no table has the food. The guide's section "Look up an ingredient's figures" says how the food is found, which figure of each table is which, how a weight is taken, and what the pull request lists. | Met |
| D-10 | `docs_check: OK (0 warning(s))`. Each page that the criterion names exists and describes what was built: the recipe format, the build script's page with all 103 site texts, the component page for the estimate, the two guides, `architecture.md`, the Change together list, `SECURITY.md`, the LICENSE and the task's entries in the CHANGELOG. The consistency read found them true to the code but for R-4 and R-5. | Met |

## Findings

Each finding was fixed on the review's branch, or has the follow-up it names.

### R-1 (High): the status row said that WS 5 waits on its pull request

`docs/roadmap/status.md` still read `In progress (WS 4/5)` after [#32](https://github.com/vronnblom/recipes/pull/32) merged, and the plan's row for WS 5 said In review. So the session-start hook named `/implement-task` as the next skill, for a task with nothing left to implement. The review of task 001 found the same after its last workstage. The `implement-task` skill has a session set the row when the last workstage merges, and no session runs then. **Fixed here:** the row is Done, and WS 5 is Done. **Follow-up:** backlog item 024, so that a third task does not need it found.

### R-2 (Low): the recipe check stopped on a figure of 400 digits

`tools/recipe_check.py`, `is_figure()`. A whole number too large for a float, as any figure of `per_100g`, ended the check with an internal error that names no file. `is_number()` has answered that for a quantity since the review of task 001. **Fixed here:** `is_figure()` refuses it, and a planted fault that failed on the old code holds the message (RF-30).

### R-3 (Low): a scaled figure can be a last digit off, and one recipe shows it at one serving

`site/static/shopping-list.js`, `scaledFigure()`, and `scales_from()` in `tools/build_site.py`. The script scales a float, and the build adds up fractions. The component page's Pitfalls say that a figure at other servings can be a last digit off where the scaled sum ends on a tie. Two things are not said there:

- `purjolokssoppa` at one serving shows `5.4 g` of fibre for one serving beside `5.3 g` for the whole recipe. The sum is 21.4 g for 4 servings. The preview guide allows for it, and the log's check by hand was of `lohikeitto`, where the two columns agree.
- A sum above 2^53 stops the build with an internal error, on a catalogue that passes the recipe check. It takes a weight no real catalogue has, such as 1e300 g for a piece.

Nothing a reader is told is wrong by more than a last digit of an estimate. **Follow-up:** backlog item 022, for both.

### R-4 (Low): ADR 0017 says that Matvaretabellen lacks dried yellow peas

`docs/adr/0017-nutrient-figures-come-from-open-food-tables-a.md`, under Context. The table has them as food 06.029, the catalogue takes them from it, and the review read the food in the table's file. WS 2 found it, recorded it in the log and left the ADR alone, so a reader of the ADR still met the wrong fact. Nothing decided rests on it: the table lacks salt pork, red onion, plain processed cheese and allspice. **Fixed here:** a dated addendum to ADR 0017 that corrects the fact and says what stands.

### R-5 (Low): four small faults in the docs

- `docs/components/nutrients.md` said of both pages that the energy's two numbers may part. On the page of the ingredients' figures the stylesheet keeps a number whole.
- A comment in `site/texts.toml` said that every recipe page carries the notice. A recipe with no counted line has no estimate.
- `docs/reference/recipe-format.md` gave a piece of 170 g with 93 % eaten as 158 g. It is 158.1 g, which a page writes.
- `AGENTS.md` had no Change together line for how a line is weighed: `WEIGHTS` and `WEIGHED_BY` in the checker, `MEASURES`, `weight_of` and `Site.grams` in the build, the two families of site texts, RF-32 and RF-33.

**Fixed here.**

### R-6 (Low): six measures are still to weigh, and nothing durable said so

The status row's Notes cell held the six measures that wait for the owner's scale, and the cell is the review's to overwrite. The log's entry for WS 2 lists them, and no durable page did. Five more weights go by a teaspoon that Matvaretabellen gives in whole grams, so a teaspoon of dried thyme at 1 g is anything from 0.5 g to 1.5 g. Three counted lines use those today, of one teaspoon each. **Follow-up:** backlog item 023, with both lists.

## Verdict

**Passed with follow-ups.** All ten criteria are met with evidence from this session. Every one of the 47 ingredients' figures is the figure of the food it names, read again from the three food tables. The seven estimates are what a script that shares nothing with the build works out, on the page and at the servings a reader sets, and the site that is published is a build of `6e93f42`. The tests fail when a guarantee is broken. The review fixed R-1, R-2, R-4 and R-5 on its branch, and the built site is the same, file for file, after the fixes. It leaves backlog items 022, 023 and 024 for R-3, R-6 and R-1, beside items 019, 020 and 021 that the task opened. One question is still the owner's: whether a printed recipe keeps its estimate. It is left off today, as WS 4 built it and every page says, and the owner merged that without an answer. Three things nobody has yet done: a read of the notice by a first-language reader of Finnish and of Russian, a run on a browser other than Chromium, and the owner's word on which food stands for each ingredient.
