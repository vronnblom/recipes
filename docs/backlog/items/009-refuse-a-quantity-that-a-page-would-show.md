# 009. Refuse a quantity that a page would show as 0

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-21

A quantity above zero can be shown as `0`. RF-15 of the [recipe format](../../reference/recipe-format.md#the-recipe-file) accepts any number above zero, and RF-21 rounds what a page shows to two decimals. So `quantity = 0.004` passes `tools/recipe_check.py`, and `number()` in `tools/build_site.py` and in `site/static/shopping-list.js` both write it as `0`: a recipe page would read "salt 0 tsp". No recipe has such a quantity. It was found by running the two functions.

The same can happen on the shopping list to a sum, when a recipe is scaled down to few servings. That is a second case, and the rule may differ: a list could show the smallest amount it can write.

**What would close it:** the recipe check refuses a quantity that RF-21 would show as 0, with a planted fault in `tests/test_recipe_check.py` and the rule on the contract page, and the shopping list never shows `0` for an ingredient a recipe needs, with a Node test.
