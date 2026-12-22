# 009. Refuse a quantity that a page would show as 0

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-21

A quantity above zero can be shown as `0`. RF-15 of the [recipe format](../../reference/recipe-format.md#the-recipe-file) accepts any number above zero, and RF-21 rounds what a page shows to two decimals. So `quantity = 0.004` passes `tools/recipe_check.py`, and `number()` in `tools/build_site.py` and in `site/static/shopping-list.js` both write it as `0`: a recipe page would read "salt 0 tsp". No recipe has such a quantity. It was found by running the two functions.

The same can happen to a scaled amount, when a recipe is scaled down to few servings: on the shopping list to a sum, and on a recipe page to a single amount. 0.1 tsp for 24 servings is `0 tsp` for one. That is a second case, and the rule may differ: a page could show the smallest amount it can write. No recipe on the site shows a `0` at any number of servings from 1 to 99.

**What would close it:** the recipe check refuses a quantity that RF-21 would show as 0, with a planted fault in `tests/test_recipe_check.py` and the rule on the contract page, and neither the shopping list nor a scaled recipe page shows `0` for an ingredient a recipe needs, with a Node test for each.
