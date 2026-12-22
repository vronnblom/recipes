# 0016. The shopping list leaves off what a cook may do without, until it is added

- **Status:** Accepted
- **Date:** 2026-12-22
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

A recipe file can now say that the cook may leave an ingredient out, and that a set of groups is one choice among several (RF-25 and RF-26 in the [recipe format](../reference/recipe-format.md#the-recipe-file), backlog item 013). `focaccia` has three toppings and needs one. `chili-con-carne` has two seasonings the cook adds only if they like.

[ADR 0008](0008-the-shopping-list-lives-in-the-browser-with.md) has the shopping list add up the ingredients of the picked recipes by catalogue id, and so far the list added up every line. So the list for `focaccia` held all three toppings, and a reader had to strike two of them. ADR 0008 names one kind of item that the list leaves off at first: a staple. It says nothing of a line that a recipe itself says the cook may do without.

This ADR adds to ADR 0008 and changes nothing that it decides. So it supersedes none.

The alternatives were:
- **Keep every line on the list.** The list then asks for more than any cook buys, and the reader removes the rest by hand each time.
- **Let the reader choose an alternative, by its group, on the recipe page or on the list.** The stored list and the link would have to name a group of one recipe. A group's key is local to its recipe file and may change, where a catalogue id never does (RF-2). The list shows one line for an ingredient from several recipes, and would need a second way to show a choice.
- **Make such an ingredient a staple.** A staple is a fact about the ingredient in every recipe. Olive oil is needed in the dough of `focaccia` and is part of one topping.

## Decision

- **A line is left off** when its ingredient is optional (RF-25), or when its group is one of several to choose from (RF-26).
- **The shopping list leaves such a line off until the reader adds its ingredient.** It shows the ingredient under the list, with its amount and a button that adds it, as it shows a staple.
- **Adding is by ingredient,** as for a staple. One addition puts every such line of the ingredient on the list, from every picked recipe.
- **An ingredient with lines of both kinds** is on the list with what the recipes need, and under it with the rest. Once the reader has added it, it is one line with the whole amount.
- **A staple stays as ADR 0008 has it:** all of it is under the list until the reader adds it.
- **The data file tells the script which lines are left off.** The build decides it from the recipe file, and the script reads only the mark ([build script](../components/build-script.md#the-data-file)).
- **The stored list and the link hold the ingredients the reader added,** where they held the staples the reader added. That changes what a value means, so the format's version is raised. The new version reads a list and a link of the version before it, so that no reader loses a list. The [shopping list](../components/shopping-list.md#the-stored-list) page is the home of the format.
- **Nothing else takes part.** A recipe page shows every line and says which the cook may do without. The recipe data, the search and the scaling of a page hold every line as before.

## Consequences

- **Easier:**
  - The list holds what every cook of the picked recipes must buy, and nothing a cook may do without.
  - One button adds an ingredient, whether it is a staple, optional or part of an alternative. The reader learns one thing.
  - The stored list and the link still name only slugs and catalogue ids, which never change.
- **Harder:**
  - A reader who chose a topping adds its ingredients one at a time, and reads the recipe to know which they are. The list does not show the alternatives as groups.
  - An ingredient in two alternatives of one choice is added with the amounts of both. `focaccia` has dried oregano in two toppings, and the list then asks for twice what one topping needs.
  - An ingredient that is optional in one picked recipe and in an alternative of another is added in both at once.
  - A list that a reader stored before this change is still there, and what is now left off has moved under it.
- **Must change together from now on:**
  - what makes a line left off: RF-25 and RF-26, `Site.left_off` in `tools/build_site.py`, and this ADR;
  - the data file's mark: `Site.data`, `totals` in `site/static/shopping-list.js`, and [The data file](../components/build-script.md#the-data-file);
  - what the list says is left off: the site text `list_off_hint`, the [guide](../guides/use-the-shopping-list.md) and the [shopping list](../components/shopping-list.md#adding-up) page.
- **What a later change could accidentally break:**
  - Adding up a marked line with the rest puts all three toppings back on every list. No error shows it.
  - Forgetting an addition for an ingredient that is no staple takes a topping off the list again the next time the page opens.
  - Dropping the reading of version 1 empties the list of every reader who has not opened the site since the change, and breaks the links in old messages.
  - A second kind of line that is left off needs its sentence in `list_off_hint`. Otherwise the list hides items and does not say why.
