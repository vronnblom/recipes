# 0018. A recipe's nutrient sum counts what every cook needs, and says it is an estimate

- **Status:** Superseded by [0023](0023-the-estimate-counts-what-every-cook-needs-on.md)
- **Date:** 2026-12-22
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

[ADR 0017](0017-nutrient-figures-come-from-open-food-tables-a.md) gives an ingredient of the catalogue its energy and its nutrients for 100 g, and a weight for a decilitre and for a piece. A recipe page is to show their sum (backlog item 016). A sum of every line of a recipe is wrong in several ways, and none of them shows on the page:

- **A line may have no quantity** (RF-15 in the [recipe format](../reference/recipe-format.md#the-recipe-file)), such as salt to taste.
- **A line may have no weight.** A small sachet stays a piece that nobody weighs ([ADR 0015](0015-a-tin-or-a-packet-is-written-by.md)), and an ingredient may lack a weight for the measure a recipe uses.
- **An ingredient may have no figures,** because no table has the food.
- **A cook may leave a line out** (RF-25), or choose one of several groups (RF-26). `focaccia` has three toppings and needs one.
- **Some of what is listed is not eaten,** such as the fat left in a pan.
- **The figures are for raw ingredients.** Cooking changes the weight of a dish and lowers some vitamins.

The alternatives were:
- **Count every line.** The sum of `focaccia` would hold all three toppings, which no cook makes.
- **Count the first alternative of a choice, and every optional line.** The page would then favour one topping, and say so in a sentence a reader has to find.
- **A key on a line that says it is not eaten.** It changes the recipe format, and the `add-recipe` skill would have to judge each line. No recipe has a brine or deep-frying today.
- **Show the figures with no notice,** as a food label does. A label is measured for one product. This is a sum of estimates, and a reader can't see that.
- **Leave salt out of the figures,** because salt to taste has no quantity in three of the seven recipes. The owner chose to show it, as a food label does, and to name what is not counted.

## Decision

**What the sum counts:**

- **A line is counted when all of these hold:**
  - every cook needs it: it is not optional (RF-25), and its group is not one of several to choose from (RF-26);
  - it has a quantity (RF-15);
  - its ingredient has figures in the catalogue;
  - its quantity is a mass, or the ingredient has a weight for the measure (ADR 0017).
- **Every other line is left out.** What a cook may do without is left out by the rule that leaves it off the shopping list ([ADR 0016](0016-the-shopping-list-leaves-off-what-a-cook.md)), so the sum and the list agree on what a cook may do without.
- **A counted line is counted whole,** whether or not all of it is eaten. Fat for frying is counted.
- **A staple is counted.** That an ingredient is a staple says what a reader buys, not what a dish holds.
- **The sum for one serving is the sum divided by the recipe's servings.**

**What a page says:**

- **A page never shows figures of a recipe without the notice.** The notice says that the figures are an estimate, that they are worked out from the raw ingredients, that cooking changes some of them, and that they are not dietary advice.
- **The notice names each ingredient of the recipe that is not counted** for lack of a quantity, a weight or figures. It says so in one sentence when the recipe has optional lines or a choice, which are not counted either.
- **A recipe with no counted line shows no figures.**
- **The site makes no claim from the figures.** It shows no share of a daily intake, calls no recipe healthy, light or low in anything, and marks no figure with a colour.
- **The figures stay on the site's own pages.** The recipe data that a search engine reads holds none: the notice could not travel with them. The search and the shopping list do not use them.

This ADR adds to ADR 0016 and changes nothing that it decides: the shopping list is as it was. So it supersedes none.

The words of the notice are site texts, and the [build script](../components/build-script.md#the-sites-own-texts)'s page is their home. Which figures are shown, and where, is not decided here: the recipe format and the build script's page hold both.

## Consequences

- **Easier:**
  - A reader knows what the figures are, and what is missing from them, on the page that shows them.
  - One rule says what a cook may do without, for the shopping list and for the sum.
  - The recipe format gains no key for this.
  - A recipe can be published before every ingredient has figures: the page names what is not counted.
- **Harder:**
  - The sum of `focaccia` is the bread with no topping. The page says that a choice is not counted, and not what a topping would add.
  - Salt to taste is not in the salt figure. The page names the salt, and the figure is still too low.
  - Fat for frying is counted whole, though some stays in the pan. A recipe that is fried in much fat gets too high a sum.
  - A recipe with many unweighed spices has a long list of what is not counted.
  - The figures are for raw ingredients, so the vitamins of a dish that is boiled are too high.
- **Must change together from now on:**
  - which lines are left out: this ADR, the build's sum, the notice's texts and the page that says how the figures are worked out;
  - what makes a line one a cook may do without: RF-25, RF-26, `Site.left_off` in `tools/build_site.py`, ADR 0016 and this ADR.
- **What a later change could accidentally break:**
  - Showing the figures in a new place with no notice, such as on an index card or in the recipe data.
  - Hiding the list of what is not counted "because it is long". The figures then read as the whole dish.
  - Counting an optional line or an alternative in the sum, while the shopping list leaves it off.
  - A badge such as "low fat", or a bar that compares a figure with a daily intake.
  - Leaving a line out of the sum and naming it nowhere. A second kind of line that is left out needs its words in the notice.
  - Dividing by the servings a reader set instead of the recipe's own, which changes the figures for one serving.
