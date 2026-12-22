# 009. Refuse a quantity that a page would show as 0

- **Status:** Done
- **Closed:** 2026-12-22
- **Opened:** 2026-12-21

A quantity above zero can be shown as `0`. RF-15 of the [recipe format](../../reference/recipe-format.md#the-recipe-file) accepts any number above zero, and RF-21 rounds what a page shows to two decimals. So `quantity = 0.004` passes `tools/recipe_check.py`, and `number()` in `tools/build_site.py` and in `site/static/shopping-list.js` both write it as `0`: a recipe page would read "salt 0 tsp". No recipe has such a quantity. It was found by running the two functions.

The same can happen to a scaled amount, when a recipe is scaled down to few servings: on the shopping list to a sum, and on a recipe page to a single amount. 0.1 tsp for 24 servings is `0 tsp` for one. That is a second case, and the rule may differ: a page could show the smallest amount it can write. No recipe on the site shows a `0` at any number of servings from 1 to 99.

**What would close it:** the recipe check refuses a quantity that RF-21 would show as 0, with a planted fault in `tests/test_recipe_check.py` and the rule on the contract page, and neither the shopping list nor a scaled recipe page shows `0` for an ingredient a recipe needs, with a Node test for each.

**Done on 2026-12-22:** the recipe check refuses a quantity under 0.005, in the unit it is written in and in each unit a language shows it in (RF-15). Both `number()` functions write an amount above zero that would round to `0` as `0.01` (RF-21), so neither the shopping list nor a scaled recipe page shows `0`. The build's `number()` moved to `tools/recipe_check.py`, so the check and the build round by one function. Test: the planted faults `quantity a page would show as 0` and `quantity a language would show as 0 in its own unit` and `test_a_quantity_just_large_enough_to_show_passes` in `tests/test_recipe_check.py`, the rows of `tests/numbers.json`, and `the sum for a recipe scaled far down is never 0` and `an amount scaled far down is never 0 on a recipe page` in `tests/js/shopping-list.test.js`.
