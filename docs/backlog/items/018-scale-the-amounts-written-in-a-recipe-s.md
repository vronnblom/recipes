# 018. Scale the amounts written in a recipe's steps and notes

- **Status:** Done
- **Closed:** 2026-12-22
- **Opened:** 2026-12-22

Changing the servings on a [recipe page](../../components/shopping-list.md#the-servings-on-a-recipe-page) changes the ingredients' amounts and nothing else. A step and a note are texts (RF-13 of the [recipe format](../../reference/recipe-format.md#the-recipe-file)), so an amount in one stays that of the recipe's own servings. At 12 servings, `focaccia` lists 250 g of potato, and its first step still says to weigh out 125 g. An ingredient's note does the same: 24 cherry tomatoes, "up to 14". `chili-con-carne` has amounts in its steps too. The [guide for readers](../../guides/use-the-site.md#6-cook-for-more-or-fewer) warns of it, but the page does not. It was found while item 005 was looked at in a browser.

There are several ways out: write recipes with no amount in a step, mark an amount in a text so that the script can scale it, or say on a scaled page that the method is for the recipe's own servings. The second changes the recipe format, and needs an ADR.

**What would close it:** a reader who scales a recipe is not told two different amounts for the same thing without a word about it on the page. A test in `tests/` holds whichever way is chosen.

**Done on 2026-12-22:** the owner chose a notice on the page. While the servings a reader has chosen differ from the recipe's own, a notice above the method says that only the ingredients' amounts are changed, and that an amount in the method, in the notes or in a note on an ingredient is for the recipe's own servings, which it names. It is the site text `servings_notice`. The build writes it hidden, the page's script shows it by `isScaled()`, and a scaled recipe is printed with it ([shopping list](../../components/shopping-list.md#the-servings-on-a-recipe-page)). No recipe and nothing in the recipe format changes, so there is no ADR. Test: `test_a_recipe_page_says_which_servings_its_texts_are_written_for` and `test_the_repository_builds` in `tests/test_build_site.py`, the Node test "a recipe page is scaled only at other servings than the recipe's own", and by eye as [Preview the site](../../guides/preview-the-site.md#5-check-the-shopping-list) says.
