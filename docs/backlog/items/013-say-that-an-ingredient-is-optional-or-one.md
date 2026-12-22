# 013. Say that an ingredient is optional or one of several to choose from

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-22

A recipe file can't say that an ingredient may be left out, or that the cook chooses one of several ([recipe format](../../reference/recipe-format.md#the-recipe-file)). Each such ingredient is a line like any other, with a note that says so. The [shopping list](../../components/shopping-list.md) adds up every line, so a reader has to strike what they skip. It was found when the first recipes came through the `add-recipe` skill: `focaccia` has three toppings to choose one from, and its list holds all three; `chili-con-carne` has a seasoning the note offers "if you like".

It is close to backlog item 002, which grouped ingredients under headings (RF-23): a group could be one of several. A group holds only its `heading` so far, and a key that says so could stand beside it. An optional ingredient could be left off the list as a staple is, until the reader adds it.

**What would close it:** a recipe file can mark an ingredient as optional, or a set of ingredients as one choice among several, and the recipe format says how. The recipe page shows it, and the shopping list leaves such an ingredient off until the reader adds it. `tests/test_recipe_check.py` has a recipe that passes and one that fails, and a Node test in `tests/js/` holds what the list does. A new optional key is not a breaking change to the format. What the list does with it may need an ADR, since [ADR 0008](../../adr/0008-the-shopping-list-lives-in-the-browser-with.md) says what is left off.
