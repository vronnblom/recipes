# 025. Keep a corrected recipe from failing the application's workflow

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-24

The pictures of the application's screens show four of the repository's own recipes: `chili-con-carne`, `purjolokssoppa`, `tacopaj` and `focaccia`, which `PicturesTest` in `android/app/src/test/` names ([the pictures of the screens](../../components/application.md#the-pictures-of-the-screens)). A test fails when a screen no longer looks like its picture. So a pull request that corrects a word of one of those recipes, renames a tag or changes a site text fails the application's workflow, though it touches nothing of `android/`. The pictures also show the estimates of `purjolokssoppa` and `focaccia`, the figures of three named ingredients and the food tables. So a pull request that gives an ingredient of those two recipes figures or a weight, or changes a food table's credit or edition, fails it too.

Such a pull request is made by a session that has no Android SDK, as every recipe's is ([Add a recipe](../../guides/add-a-recipe.md)). It can't take the pictures anew, and the four checks do not tell it that it must. It was seen when the pictures were written, on 2026-12-24: the docs reviewer found pages that named `android/` and the tables of cases as all that the application's check is for. A new recipe changes no picture, because the pictures name theirs.

A recipe's pull request can fail the application's workflow in one more way, and then for cause. A test adds up the repository's own recipes with the site's script and with the application's rules, and fails when the two differ ([comparison](../../components/application.md#the-comparison-on-the-repositorys-own-recipes)). An ingredient whose name has a letter that the application's order of names lacks does that. Whatever closes this item leaves that failure standing, and tells the session what it must do.

The alternatives are a matter of what a picture is for:

- **Recipes of the tests' own,** written in each site language and kept beside the tests. No recipe of the repository then changes a picture. The pictures show a made-up recipe, and a tag's name or a site text still changes them.
- **The workflow takes the pictures anew and offers them,** as an artifact or a commit, when only what they show has changed.
- **Leave it,** and have the `add-recipe` skill and its guide say which recipes a session can't correct without the SDK.

**What would close it:** a pull request that corrects a step of `purjolokssoppa`, and touches nothing else, passes the application's workflow, or is told by one of the four checks what it must do. A test in `tests/test_android.py` holds whichever rule is chosen.
