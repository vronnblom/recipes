<!-- last_reviewed: 2026-12-22; review_every: 180 -->
# Nutrients

The site shows what an ingredient holds: its energy and its nutrients for 100 g, on a page in each site language. The figures are the catalogue's, which takes them from food tables ([ADR 0017](../adr/0017-nutrient-figures-come-from-open-food-tables-a.md)). The [build script](build-script.md) writes the page whole: it loads the scripts that every page of a language loads, and none of them writes or changes what it shows. The page must never show a figure of a food table without that food table's credit. It makes no claim from a figure: no share of a daily intake, no word such as "healthy", and no colour on a number ([ADR 0018](../adr/0018-a-recipe-s-nutrient-sum-counts-what-every.md)).

A recipe page shows no figures: the estimate for a recipe is [not built yet](../architecture.md#not-built-yet).

## How it works

```text
catalogue/ingredients.toml ──┐
catalogue/food-tables.toml ──┴─► recipe_check.load ──► Site.nutrition ──► <language>/nutrition.html
site/texts.toml ───────────────► the name and the unit of each figure ──┘
```

The page of the ingredients' figures has three parts, in this order:

- **How the figures of a recipe are estimated,** in three paragraphs: how an amount becomes a weight, what is left out of the sum, and that the result is an estimate and not dietary advice. The words are the site texts `nutrition_how_sum`, `nutrition_how_left_out` and `nutrition_how_estimate`, and they say what ADR 0018 decides.
- **Where the figures come from:** each food table that a figure of the catalogue comes from, in the order of `catalogue/food-tables.toml`. A food table has its name as a link to its address, the words it asks to be named by, its edition, and its licence as a link to the licence's text. All of these are the catalogue's, as the [recipe format](../reference/recipe-format.md#food-tables) describes them, and are the same in every language. A sentence above them says that the figures were rounded and worked out from the food tables' own. A food table that no figure comes from is not named, and a catalogue with no figures has no such part.
- **The ingredients:** a list of every ingredient's name, each a link to its entry, and then the entries, under the site text `ingredients` as their heading. Both are in the order of the names in the language. An ingredient that no recipe names has its entry too.

An entry is one ingredient of the catalogue:

- **Its name,** as the catalogue writes it, with a capital first letter.
- **Its figures for 100 g,** each on a line: the name of the figure, then the number and its unit. The first lines are those of a food label, in a label's order. The energy is one line, in kilojoules and in kilocalories. Saturated fat stands under fat, and sugars under carbohydrate, each set in from the margin. The vitamins and the minerals follow under a heavier rule. The list of figures and their order are the recipe format's ([Figures](../reference/recipe-format.md#figures)).
- **Its food:** the food table's name, as a link to that food table's credit on the page, and the food's id there.
- **Its weights,** where the catalogue has them: what a decilitre and a piece weigh, each with where the weight came from. A piece is shown at the weight of what is eaten of it (RF-33).
- **An ingredient with no figures** says so in place of them. It still shows a weight that the catalogue gives it.

Each index has a link to the page, under its recipes. The [search](search.md) does not list the page. The page is one of its language's files, so the service worker keeps it [for use without a connection](offline.md#what-is-kept). Its head names its other languages, as a recipe page's does ([What a search engine reads](build-script.md#what-a-search-engine-reads)).

## How a figure is written

`figure()` in `tools/build_site.py` writes a figure of energy or of a nutrient:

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
- **The number and its unit stand together:** the space between them is one that no line breaks at.

`tests/figures.json` holds the cases, and `test_a_figure_is_written_as_the_language_writes_it` reads them.

A weight is not a figure. It is written by `number()`, as a quantity is, with at most two decimals (RF-21).

## Settings

The page has no setting of its own. What it shows comes from these:

| What | Where it is set |
|---|---|
| Which figures an ingredient has, and their units | `FIGURES` in `tools/recipe_check.py`, which holds the list of the [recipe format](../reference/recipe-format.md#figures) |
| Which of them are a food label's, and stand first | `LABEL_FIGURES` in `tools/build_site.py` |
| Which figure stands under another as a part of it | `PART_OF` in `tools/build_site.py` |
| Which figures share the energy's line, and are whole numbers | `ENERGY` in `tools/build_site.py` |
| Which site text holds a unit | `UNIT_TEXTS` in `tools/build_site.py` |
| The name and the unit of a figure in each language | The site texts `figure_…` and `unit_…` ([The site's own texts](build-script.md#the-sites-own-texts)) |
| A food table's name, credit, edition and licence | `catalogue/food-tables.toml` |

## Files

| Path | What |
|---|---|
| `tools/build_site.py` | `Site.nutrition` writes the page, `Site.food` an entry, `Site.figures` its lines, and `Site.credits` the food tables. `figure()` writes a figure, and `weight_of()` gives the weight of a measure. |
| `site/templates/nutrition.html` | The page |
| `site/templates/food.html` | One ingredient's entry |
| `site/templates/index.html` | The link to the page, under an index's recipes |
| `site/texts.toml` | The page's words: `nutrition_…`, `figure_…` and `unit_…`, and `ingredients` for the heading above the entries |
| `site/static/site.css` | How the page looks, on a screen and on paper |
| `tests/figures.json` | Figures and how a page writes them |
| `tests/test_build_site.py` | The page in each language, its entries, its credits, its links, and the cases of how a figure is written |

## Pitfalls

- **A credit follows its figures.** ADR 0017 has the site name each food table it shows a figure of. `Site.credits` reads which food tables the catalogue's entries name, so a new food table gets its credit with its first figure. `test_the_figures_page_credits_each_food_table_a_figure_comes_from` holds the credit to the figures, both ways.
- **A new place that shows a figure needs the credits within reach.** A page that shows figures and does not lead to the credits breaks ADR 0017, and no test sees it.
- **A link to a food table must stay an `<a>`.** A page loads nothing from another host ([ADR 0005](../adr/0005-publish-from-a-public-repository-to-a-public.md)). The build's link check refuses anything else that names one.
- **A figure the format gains needs its words first.** `TEXT_KEYS` asks for a site text that names each figure in `FIGURES`, where the two energies share one, and for one for each unit. So the build stops on a figure with no name. A unit that is new also needs its line in `UNIT_TEXTS`. `test_every_figure_has_its_name_and_its_unit_among_the_site_texts` holds both, and holds `LABEL_FIGURES` to the format's order.
- **"Of which" needs the line above it.** The texts `figure_saturated_fat` and `figure_sugars` name a part, and make sense only under fat and under carbohydrate. `PART_OF` says which is under which, and the same test holds each part below its whole.
- **`figure()` is not `number()`.** A quantity is never written as `0`, and has up to two decimals. A figure has one decimal at most, and a trace of a nutrient is `0`. Add a case to `tests/figures.json` when you change `figure()`.
- **The page has no table with a column for each figure.** Seventeen figures across fit neither a phone nor a sheet of paper. So each ingredient is an entry of its own, with a line for each figure, and no line sets the width of another. Where a name and its number do not fit on a line, the number goes to a line of its own: the Russian energy does on a phone.
- **A weight is shown, and converts nothing.** The page says what a decilitre and a piece weigh, so that a reader can see what an estimate goes by. No amount of a recipe is shown in grams by it, on any page: ADR 0017 rules that out, and no check would see it.
- **The Russian weight of a decilitre is for 100 ml.** A Russian page shows `dl` as `ml` (`show_as` in `catalogue/units.toml`), so the site text `nutrition_weight_dl` names the same measure in millilitres. The text and the catalogue do not follow each other: change them together.
- **The words on how a recipe's figures are estimated are ADR 0018's.** They name what a sum counts and what it leaves out. A change to either needs an ADR, and then these texts.
- **An entry's id starts with `ingredient-`, and a credit's with `table-`.** An ingredient may be called `content`, which is the id of the page's main part.
- **The link check reads no fragment.** A link to `#ingredient-…` or `#table-…` that names no id opens the page and goes nowhere. `test_the_figures_page_is_kept_and_its_links_hold` holds each one to an id on the page.
- **The entries are sorted by letter code, not by a language's alphabet,** as an index sorts its recipes ([build script](build-script.md#pitfalls)).
- **No test can tell how the page looks.** Look at it in a browser, on a narrow screen and in the print preview, when you change its templates or the stylesheet: [Preview the site](../guides/preview-the-site.md#8-check-the-ingredients-figures).
