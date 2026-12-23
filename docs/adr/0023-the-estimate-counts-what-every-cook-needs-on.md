# 0023. The estimate counts what every cook needs, on the site and in the application

- **Status:** Accepted
- **Date:** 2026-12-23
- **Deciders:** the repository's owner
- **Supersedes:** [0018](0018-a-recipe-s-nutrient-sum-counts-what-every.md)

## Context

[ADR 0018](0018-a-recipe-s-nutrient-sum-counts-what-every.md) says what a recipe's sum of energy and nutrients counts, and what a page says of it. One of its rules is that the figures stay on the site's own pages. The recipes are now also an Android application ([ADR 0021](0021-a-native-android-application-packs-the-recipes-and.md)), and the owner chose on 2026-12-23 that the application shows a recipe's estimate and the ingredients' figures too. That changes the rule, so ADR 0018 is superseded and not amended.

The reason for the rule holds. A figure of a recipe must never stand without the notice that says what it is. The recipe data that a search engine reads holds no figure because the notice could not travel with it. In the application the notice travels with the figures: the build writes both into the application's data, and a screen shows both.

What forced ADR 0018 holds as well. [ADR 0017](0017-nutrient-figures-come-from-open-food-tables-a.md) gives an ingredient of the catalogue its energy and its nutrients for 100 g, and a weight for a decilitre and for a piece. A sum of every line of a recipe is wrong in several ways, and none of them shows where the sum is shown:

- **A line may have no quantity** (RF-15 in the [recipe format](../reference/recipe-format.md#the-recipe-file)), such as salt to taste.
- **A line may have no weight.** A small sachet stays a piece that nobody weighs ([ADR 0015](0015-a-tin-or-a-packet-is-written-by.md)), and an ingredient may lack a weight for the measure a recipe uses.
- **An ingredient may have no figures,** because no food table has the food.
- **A cook may leave a line out** (RF-25), or choose one of several groups (RF-26). `focaccia` has three toppings and needs one.
- **Some of what is listed is not eaten,** such as the fat left in a pan.
- **The figures are for raw ingredients.** Cooking changes the weight of a dish and lowers some vitamins.

The alternatives of ADR 0018 fall short as they did:
- **Count every line.** The sum of `focaccia` would hold all three toppings, which no cook makes.
- **Count the first alternative of a choice, and every optional line.** The estimate would then favour one topping, and say so in a sentence a reader has to find.
- **A key on a line that says it is not eaten.** It changes the recipe format, and the `add-recipe` skill would have to judge each line.
- **Show the figures with no notice,** as a food label does. A label is measured for one product. This is a sum of estimates, and a reader can't see that.
- **Leave salt out of the figures,** because salt to taste has no quantity in some recipes. The owner chose to show it, as a food label does, and to name what is not counted.

For the application there were two more:
- **Leave the estimate out of the application.** ADR 0018 would then stand. A reader would go back to the site for it, with a connection, and the owner chose that the application has what the site has.
- **Let the application work the sum out itself.** The rules below would then exist twice, in Python and in Kotlin, and a difference between them would show two sums for one recipe.

This ADR supersedes ADR 0018 and restates all of it. It changes where the figures may be shown, says who works the sum out, and changes nothing else.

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

**Who works the sum out:**

- **The build script works the sum out, once.** The site's pages and the application's data hold what it worked out.
- **The application works out no sum.** It shows the build's figures, and writes the whole recipe's figures again for the servings a reader sets, as the site's page does.

**What a page and a screen say:**

- **A page of the site and a screen of the application never show figures of a recipe without the notice.** The notice says that the figures are an estimate, that they are worked out from the raw ingredients, that cooking changes some of them, and that they are not dietary advice.
- **The notice names each ingredient of the recipe that is not counted** for lack of a quantity, a weight or figures. It says so in one sentence when the recipe has optional lines or a choice, which are not counted either.
- **A recipe with no counted line shows no figures.**
- **Neither the site nor the application makes a claim from the figures.** They show no share of a daily intake, call no recipe healthy, light or low in anything, and mark no figure with a colour.

**Where the figures are:**

- **The figures stay on the site's own pages and on the application's own screens.** In both, the notice is beside a recipe's figures, and the food tables' credits are on the same page or screen or one step away (ADR 0017).
- **The application's data holds a recipe's figures only together with what its notice names.** The two are written by the build and read together.
- **The recipe data that a search engine reads holds none:** the notice could not travel with them.
- **The search and the shopping list do not use them,** on the site or in the application. The application's widget shows none.

This ADR adds to ADR 0016 and changes nothing that it decides: the shopping list is as it was. So it supersedes ADR 0018 alone.

The words of the notice are site texts, and the [build script](../components/build-script.md#the-sites-own-texts)'s page is their home. Which figures are shown is not decided here: the recipe format holds the list.

## Consequences

- **Easier:**
  - A reader knows what the figures are, and what is missing from them, where they are shown, on the site and in the application.
  - One rule says what a cook may do without, for the shopping list and for the sum.
  - One program adds up. The site and the application can't show two sums for one recipe.
  - The recipe format gains no key for this.
  - A recipe can be published before every ingredient has figures: the notice names what is not counted.
- **Harder:**
  - The sum of `focaccia` is the bread with no topping. The notice says that a choice is not counted, and not what a topping would add.
  - Salt to taste is not in the salt figure. The notice names the salt, and the figure is still too low.
  - Fat for frying is counted whole, though some stays in the pan. A recipe that is fried in much fat gets too high a sum.
  - A recipe with many unweighed spices has a long list of what is not counted.
  - The figures are for raw ingredients, so the vitamins of a dish that is boiled are too high.
  - The figures on a phone are those of the release it has. A corrected figure reaches the site with a merge, and the application with the next release that a reader installs.
  - The application's data must carry every part of the notice, in every site language. A part that is missing there is missing on every phone.
- **Must change together from now on:**
  - which lines are left out: this ADR, the build's sum, the notice's texts and the page that says how the figures are worked out;
  - what makes a line one a cook may do without: RF-25, RF-26, `Site.left_off` in `tools/build_site.py`, ADR 0016 and this ADR;
  - what the notice says, and the figures it stands beside: the site's page, the application's data and the application's screen.
- **What a later change could accidentally break:**
  - Showing the figures in a new place with no notice, such as on an index card, in the recipe data, on the application's widget or in a notification.
  - Hiding the list of what is not counted "because it is long", on a page or on a small screen. The figures then read as the whole dish.
  - Counting an optional line or an alternative in the sum, while the shopping list leaves it off.
  - A badge such as "low fat", or a bar that compares a figure with a daily intake.
  - Leaving a line out of the sum and naming it nowhere. A second kind of line that is left out needs its words in the notice.
  - Dividing by the servings a reader set instead of the recipe's own, which changes the figures for one serving.
  - A sum worked out in the application "to save space in its data". It is then a second implementation of the rules above, which no table of cases holds.
  - Putting a recipe's figures into the application's data without the parts of its notice.
