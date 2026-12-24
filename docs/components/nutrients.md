<!-- last_reviewed: 2026-12-23; review_every: 180 -->
# Nutrients

The site shows the energy and the nutrients of food in two places:

- **A recipe page** shows an estimate of what one serving holds and of what the whole recipe holds, with a notice that says what the figures are and what they leave out ([ADR 0023](../adr/0023-the-estimate-counts-what-every-cook-needs-on.md)).
- **The page of the ingredients' figures,** in each site language, shows what 100 g of each ingredient holds. The figures are the catalogue's, which takes them from food tables ([ADR 0017](../adr/0017-nutrient-figures-come-from-open-food-tables-a.md)).

The [build script](build-script.md) writes both whole. One script changes a figure: on a recipe page, the shopping list's script writes the whole recipe's figures again for the servings a reader sets ([below](#the-whole-recipe-at-other-servings)). Three rules hold wherever a figure is shown:

- **No figure of a food table without that food table's credit,** on the page or a link away (ADR 0017).
- **No figures of a recipe without the notice** (ADR 0023).
- **No claim from a figure:** no share of a daily intake, no word such as "healthy", and no colour on a number (ADR 0023).

## How it works

```text
catalogue/ingredients.toml ──┐
catalogue/food-tables.toml ──┴─► recipe_check.load ──┬─► Site.nutrition ───────────► <language>/nutrition.html
recipes/<slug>/recipe.toml ────► recipe_check.load ──┴─► Site.sum ─► Site.estimate ─► <language>/<slug>/index.html
site/texts.toml ───────────────► the name and the unit of each figure, and the notice's words
                                 shopping-list-page.js ─► the whole recipe's figures, at other servings
```

The page of the ingredients' figures has three parts, in this order:

- **How the figures of a recipe are estimated,** in three paragraphs: how an amount becomes a weight, what is left out of the sum, and that the result is an estimate and not dietary advice. The words are the site texts `nutrition_how_sum`, `nutrition_how_left_out` and `nutrition_how_estimate`, and they say what ADR 0023 decides.
- **Where the figures come from:** each food table that a figure of the catalogue comes from, in the order of `catalogue/food-tables.toml`. A food table has its name as a link to its address, the words it asks to be named by, its edition, and its licence as a link to the licence's text. All of these are the catalogue's, as the [recipe format](../reference/recipe-format.md#food-tables) describes them, and are the same in every language. A sentence above them says that the figures were rounded and worked out from the food tables' own. A food table that no figure comes from is not named, and a catalogue with no figures has no such part.
- **The ingredients:** a list of every ingredient's name, each a link to its entry, and then the entries, under the site text `ingredients` as their heading. Both are in the order of the names in the language. An ingredient that no recipe names has its entry too.

An entry is one ingredient of the catalogue:

- **Its name,** as the catalogue writes it, with a capital first letter.
- **Its figures for 100 g,** each on a line: the name of the figure, then the number and its unit. The first lines are those of a food label, in a label's order. The energy is one line, in kilojoules and in kilocalories. Saturated fat stands under fat, and sugars under carbohydrate, each set in from the margin. The vitamins and the minerals follow under a heavier rule. The list of figures and their order are the recipe format's ([Figures](../reference/recipe-format.md#figures)).
- **Its food:** the food table's name, as a link to that food table's credit on the page, and the food's id there.
- **Its weights,** where the catalogue has them: what a decilitre and a piece weigh, each with where the weight came from. A piece is shown at the weight of what is eaten of it (RF-33).
- **An ingredient with no figures** says so in place of them. It still shows a weight that the catalogue gives it.

Each index has a link to the page, under its recipes. The [search](search.md) does not list the page. The page is one of its language's files, so the service worker keeps it [for use without a connection](offline.md#what-is-kept). Its head names its other languages, as a recipe page's does ([What a search engine reads](build-script.md#what-a-search-engine-reads)).

## The estimate on a recipe page

`Site.sum` adds up what a recipe holds, and `Site.estimate` writes it for one serving and for the whole recipe. The estimate stands under the recipe, above its source.

A line of the recipe is counted when all of these hold (ADR 0023):

- **Every cook needs it.** `Site.left_off` says which lines a cook may do without: an optional one (RF-25), and one in a group that is one of several (RF-26). It is the rule that leaves a line off the [shopping list](shopping-list.md#adding-up).
- **It has a quantity** (RF-15).
- **Its ingredient has figures** in the catalogue.
- **The catalogue can weigh it:** its quantity is a mass, or the ingredient has a [weight](../reference/recipe-format.md#weights) for its measure.

`Site.grams` gives the weight of a line:

| The quantity is | The line weighs | Such as |
|---|---|---|
| A mass | The quantity, in grams by the unit's `factor` | `0.5 kg` weighs 500 g |
| A volume | Its millilitres / 100 × the weight of a decilitre | 2 tbsp of a butter that weighs 90 g a decilitre: 30 / 100 × 90 = 27 g |
| A count | Its pieces × the weight of a piece, which is of what is eaten of it (RF-33) | 3 eggs of 55 g: 165 g |

- **A counted line gives its weight / 100 × each figure** of its ingredient. The sum is what the whole recipe holds, and the sum divided by the recipe's own servings is what one serving holds.
- **A staple is counted,** and a counted line is counted whole, whether or not all of it is eaten.
- **The sum is worked out in fractions,** from the numbers as the files write them (`exact()`). It is the sum a person works out on paper: no float decides which way a tie is rounded.
- **No weight of a line is shown.** The weight serves the estimate, and every amount on the page stays as the recipe writes it (ADR 0017).

What the page shows, as `site/templates/estimate.html` lays it out:

- **The figures of a food label,** as a table, in a label's order: the energy in kilojoules and in kilocalories, saturated fat under fat, and sugars under carbohydrate.
- **Two columns of numbers,** each with a heading that says what it is for: one serving, and the whole recipe.
- **The vitamins and the minerals,** as a second table with the same two columns, which is closed until a reader opens it. It is a `<details>` element, so it needs no script.
- **On a phone,** a window under 30rem wide, each figure's name on a line of its own, and its two numbers under it. A name and two numbers do not fit on one line there in every language.
- **The notice,** under them.
- **Nothing at all for a recipe with no counted line:** no heading, no figures and no notice.

The notice has up to four parts, in this order. The [build script](build-script.md#the-sites-own-texts)'s page says what each site text holds:

| Site text | Shown |
|---|---|
| `estimate_notice` | Always |
| `estimate_not_counted` | When a line is left out for lack of a quantity, of figures or of a weight. It names that line's ingredient, each one once, in the recipe's order. |
| `estimate_do_without` | When the recipe has an optional line or a choice. It names none of those lines. |
| `estimate_no_advice`, then `estimate_how` | Always. The second is the link that ends the notice. |

The link leads to the page of the ingredients' figures: to how the figures are worked out, and to the credits of the food tables.

On the site, the estimate is on the recipe's own page only. The recipe data, the search, and the shopping list with its data file hold no figure of a recipe (ADR 0023). The [application's data](../reference/application-data.md#a-recipe) holds a recipe's estimate as one object with every paragraph of its notice (AD-15), and the ingredients' figures with the food tables' credits (AD-16). Both are written from what the pages are written from, and a figure stands nowhere else in it (AD-19). The [application](application.md#the-screens) shows the estimate on a recipe's screen, drawn with its notice by one function, and the ingredients' figures on a screen of their own, which names the food tables. It shows a figure nowhere else, and works out no sum. On paper a recipe is printed without its estimate: with it, a recipe that fits one sheet needs a second.

### The whole recipe at other servings

The build writes the whole recipe's figures for the recipe's own servings, and a page without scripts keeps them. When a reader sets other servings with the [control on the page](shopping-list.md#the-servings-on-a-recipe-page), the shopping list's script writes them again:

- **Each number of the whole recipe stands in an element of its own,** with the sum it is scaled from: [What the script scales from](build-script.md#what-the-script-scales-from).
- **`scaledFigure()` in `site/static/shopping-list.js` writes the number** for the servings the page shows: the sum × the servings / the recipe's own servings, written as [a figure is](#how-a-figure-is-written).
- **For the recipe's own servings the number is what the build wrote.** `scales_from()` in the build gives the script a float that is written as the sum is.
- **The figures for one serving are never written again.** A serving holds the same at any servings, and those figures carry nothing for a script.
- **Nothing is stored for it.** The page's servings are kept as [the shopping list's page](shopping-list.md#the-servings-on-a-recipe-page) says, and the figures follow them.

## How a figure is written

`figure()` in `tools/build_site.py` writes a figure of energy or of a nutrient, on both pages. `figure()` in `site/static/shopping-list.js` writes the same for the whole recipe's figures at other servings:

| The figure | Is written | Such as |
|---|---|---|
| An energy | As a whole number | `3059.5` as `3060` |
| Any other figure below 10 | With one decimal, and with none where that is 0 | `0.48` as `0.5`, `4` as `4` |
| Any other figure from 10 up | As a whole number | `10.7` as `11`, `2340` as `2340` |

- **The decimal mark** is the language's, from the site text `decimal_mark` (RF-21).
- **An exact tie goes up:** `0.25` is `0.3`, and `12.5` is `13`.
- **A figure that rounds to 10 has no decimal:** `9.96` is `10`.
- **A trace is `0`:** `0.04` is `0`. A figure is not an amount that a cook measures out, so it is not written as the smallest amount there is, as [a quantity is](build-script.md#pitfalls).
- **The catalogue keeps a figure as its food table rounds it.** Only a page rounds further.
- **A float is rounded as the number it holds,** in each function, and never twice: `12.46` is `12`, though its one decimal is `12.5`. That is seldom the number it was written as: the float `1.45` holds a little less than 1.45, and is `1.4`. The build's sums are fractions, which hold what they say.
- **The number and its unit stand together:** the space between them is one that no line breaks at. On a recipe page the energy's two numbers may part, and the stroke between them stays with the first. On the page of the ingredients' figures they never part: a number that does not fit beside its name goes whole to a line of its own.

`tests/figures.json` holds the cases. `test_a_figure_is_written_as_the_language_writes_it` reads them for the build, and `a figure is written as the build writes it` in `tests/js/shopping-list.test.js` for the script. The [application](application.md#the-rules-in-kotlin) has a third `figure()`, in Kotlin, and its tests read the same table.

A weight is not a figure. It is written by `number()`, as a quantity is, with at most two decimals (RF-21).

## Settings

Neither page has a setting of its own. What they show comes from these:

| What | Where it is set |
|---|---|
| Which figures an ingredient has, and their units | `FIGURES` in `tools/recipe_check.py`, which holds the list of the [recipe format](../reference/recipe-format.md#figures) |
| Which of them are a food label's, and stand first | `LABEL_FIGURES` in `tools/build_site.py` |
| Which figure stands under another as a part of it | `PART_OF` in `tools/build_site.py` |
| Which figures share the energy's line, and are whole numbers | `ENERGY` in `tools/build_site.py` |
| Which site text holds a unit | `UNIT_TEXTS` in `tools/build_site.py` |
| Which measure weighs a line by volume or by the piece, and how large it is | `MEASURES` in `tools/build_site.py` |
| The words of the estimate and of its notice | The site texts `estimate_…` |
| The name and the unit of a figure in each language | The site texts `figure_…` and `unit_…` ([The site's own texts](build-script.md#the-sites-own-texts)) |
| A food table's name, credit, edition and licence | `catalogue/food-tables.toml` |

## Files

| Path | What |
|---|---|
| `tools/build_site.py` | `Site.nutrition`, `Site.food`, `Site.figures` and `Site.credits` write the page of the ingredients' figures, and `Site.sum`, `Site.grams` and `Site.estimate` a recipe's estimate. `Site.figure_rows` gives the rows of figures for both, and `Site.figure_lines` their markup. `Site.left_out` gives the notice's sentences on what is not counted, `Site.weights` an ingredient's weights and `Site.tables` the food tables to credit. `figure()` writes one figure, `scales_from()` gives what a script scales a figure from, `weight_of()` gives the weight of a measure, and `exact()` reads a number as it is written. `Site.app_estimate` and `Site.app_food` write the same into the application's data. |
| `site/static/shopping-list.js` | `figure()` and `scaledFigure()`, which write a figure of the whole recipe for other servings |
| `site/static/shopping-list-page.js` | Writes the whole recipe's figures again when the page's servings change |
| `site/templates/estimate.html` | The estimate on a recipe page, with its notice |
| `site/templates/recipe.html` | Where the estimate stands on a recipe page |
| `site/templates/nutrition.html` | The page of the ingredients' figures |
| `site/templates/food.html` | One ingredient's entry |
| `site/templates/index.html` | The link to the page, under an index's recipes |
| `site/texts.toml` | The words: `estimate_…` for a recipe page, `nutrition_…` for the page of the ingredients' figures, `figure_…` and `unit_…` for both, and `ingredients` for the heading above the entries |
| `site/static/site.css` | How both look on a screen, how the estimate is laid out on a phone, how the page of the ingredients' figures looks on paper, and the rule that leaves the estimate off paper |
| `tests/figures.json` | Figures and how a page writes them, for the tests of the build, of the script, and of the application's rules and its recipe screen |
| `tests/test_build_site.py` | The estimate of a small recipe, worked out by hand for one serving and for the whole recipe, with what it leaves out, its notice and what the script scales from. The page of the ingredients' figures with its entries, credits and links, and the cases of how a figure is written. |
| `tests/test_app_data.py` | A recipe's estimate and the ingredients' figures in the application's data, held to the two pages of the same build (AD-15, AD-16, AD-19) |
| `tests/js/shopping-list.test.js` | The same cases for the script's `figure()` |
| `tests/scaled-figures.json` | A figure of the whole recipe at other servings, for the tests of the script and of the application's rules ([tables of cases](shopping-list.md#the-tables-of-cases)) |

## Pitfalls

- **The figures and the notice are one template.** `estimate.html` holds both, so a page can't get the one without the other. In the application's data they are one object for the same reason, and the notice's texts are not among its `texts`. The application draws both with one function, `EstimateBox`. A new place that shows a recipe's figures needs the notice too, and ADR 0023 keeps them out of the recipe data, the search and the shopping list.
- **A line that is left out must be named, or covered by a sentence.** `Site.sum` gives every line that is not counted either to `left_out`, which the notice names, or to `do_without`, which it has a sentence for. A new reason to leave a line out needs its words in the notice (ADR 0023).
- **A line a cook may do without is not named.** The notice would otherwise put olive oil among what `focaccia` does not count, for its toppings, while the dough's olive oil is counted.
- **An ingredient can be named though one of its lines is counted.** A recipe with salt by the teaspoon in one line, and salt to taste in another, names the salt.
- **A recipe with no line that can be counted has no estimate,** and may be published so (ADR 0023). The repository's tests hold the notice to the recipes that have one, and ask only that the same recipes have one in every language.
- **"For one serving" is by the recipe's own servings.** The servings a reader sets on the page change the amounts and the whole recipe's figures, and never these. Dividing by the reader's servings would change what one serving holds (ADR 0023).
- **`figure()` stands in `tools/build_site.py` and in `site/static/shopping-list.js`,** and a recipe page shows both. The application has a third, in `Written.kt`. Each rounds the number a float holds, and an exact tie goes up. Change them together, and add a case to `tests/figures.json`, which the tests of all three read.
- **What the script scales from is not always the float nearest to the sum.** A sum that ends exactly on a tie may have its nearest float on the other side of it: 1.45 g is written `1.5`, and the float `1.45` as `1.4`. `scales_from()` then takes the next float, so that opening a page changes no figure on it. `test_the_script_writes_for_the_recipes_own_servings_what_the_build_wrote` holds the case, and `test_the_script_writes_the_repositorys_figures_as_the_build_did` runs the script on every figure of the repository's recipes.
- **A figure at other servings can be a last digit off the build's.** The script scales a float, and a build of the recipe at those servings would add up fractions. The two differ only where the scaled sum ends on a tie.
- **No test runs `shopping-list-page.js`.** Check in a browser that the whole recipe follows the servings and that one serving stays: [Preview the site](../guides/preview-the-site.md#9-check-a-recipes-estimate).
- **The estimate's table names the role of each part,** with `role` on the table, its rows and its cells. On a phone the stylesheet lays a row out as a grid, and some browsers then forget that it is a table's row. Keep the roles when you change the template or the row in `Site.estimate`.
- **A new weight or new figures in the catalogue change the estimates of the recipes.** That is what they are for. The tests work their sums out on a small collection of their own, so they hold when the catalogue changes.
- **The estimate needs the link to the credits.** The page of the ingredients' figures names the food tables, and the notice's link is what puts them a link away (ADR 0017). `test_the_estimate_says_what_it_is_and_what_it_leaves_out` holds the link.
- **The estimate is left off paper by one rule of the stylesheet.** If a recipe on paper is to show its figures, the notice must print with them, and the closed table prints closed.
- **The sum is not worked out in floats.** `1.2 × 10.3` is not 12.36 in a float, and a figure that ends on a tie could then round either way. `exact()` reads each number as it is written.
- **A credit follows its figures.** ADR 0017 has the site name each food table it shows a figure of. `Site.tables` reads which food tables the catalogue's entries name, for `Site.credits` and for the application's data, so a new food table gets its credit with its first figure. `test_the_figures_page_credits_each_food_table_a_figure_comes_from` holds the credit to the figures, both ways.
- **A new place that shows a figure needs the credits within reach.** A page that shows figures and does not lead to the credits breaks ADR 0017, and no test sees it.
- **A file that packs the figures passes them on.** The [application](application.md#the-screens) packs every ingredient's figures, so its screen of licences names the food tables with their credits (AD-16), as its screen of the ingredients' figures does.
- **A link to a food table must stay an `<a>`.** A page loads nothing from another host ([ADR 0005](../adr/0005-publish-from-a-public-repository-to-a-public.md)). The build's link check refuses anything else that names one.
- **A figure the format gains needs its words first.** `TEXT_KEYS` asks for a site text that names each figure in `FIGURES`, where the two energies share one, and for one for each unit. So the build stops on a figure with no name. A unit that is new also needs its line in `UNIT_TEXTS`. `test_every_figure_has_its_name_and_its_unit_among_the_site_texts` holds both, and holds `LABEL_FIGURES` to the format's order.
- **"Of which" needs the line above it.** The texts `figure_saturated_fat` and `figure_sugars` name a part, and make sense only under fat and under carbohydrate. `PART_OF` says which is under which, and the same test holds each part below its whole.
- **The page of the ingredients' figures gives `figure()` the catalogue's floats.** A figure that the catalogue writes as `0.15` would be shown as `0.1`. The application's data gets the same number, from the same rows. No figure of the catalogue is such a one today, and backlog item 021 is about it.
- **`figure()` is not `number()`.** A quantity is never written as `0`, and has up to two decimals. A figure has one decimal at most, and a trace of a nutrient is `0`. Add a case to `tests/figures.json` when you change a `figure()`.
- **The page of the ingredients' figures has no table with a column for each figure.** Seventeen figures across fit neither a phone nor a sheet of paper. So each ingredient is an entry of its own, with a line for each figure, and no line sets the width of another. Where a name and its number do not fit on a line, the number goes to a line of its own: the Russian energy does on a phone.
- **A weight is shown, and converts nothing.** The page of the ingredients' figures says what a decilitre and a piece weigh, so that a reader can see what an estimate goes by. No amount of a recipe is shown in grams by it, on any page: ADR 0017 rules that out, and no check would see it.
- **The Russian weight of a decilitre is for 100 ml.** A Russian page shows `dl` as `ml` (`show_as` in `catalogue/units.toml`), so the site text `nutrition_weight_dl` names the same measure in millilitres. The text and the catalogue do not follow each other: change them together.
- **The words on how a recipe's figures are estimated are ADR 0023's.** They name what a sum counts and what it leaves out. A change to either needs an ADR, and then these texts.
- **An entry's id starts with `ingredient-`, and a credit's with `table-`.** An ingredient may be called `content`, which is the id of the page's main part.
- **The link check reads no fragment.** A link to `#ingredient-…` or `#table-…` that names no id opens the page and goes nowhere. `test_the_figures_page_is_kept_and_its_links_hold` holds each one to an id on the page.
- **The entries are sorted by letter code, not by a language's alphabet,** as an index sorts its recipes ([build script](build-script.md#pitfalls)).
- **No test can tell how either looks.** Look at the page of the ingredients' figures and at a recipe's estimate in a browser, on a narrow screen and in the print preview, when you change their templates or the stylesheet. The estimate has two layouts, one on each side of 30rem. [Preview the site](../guides/preview-the-site.md#8-check-the-ingredients-figures) has the steps for the page, and for [the estimate](../guides/preview-the-site.md#9-check-a-recipes-estimate).
