# 002. Group the ingredients of a recipe under headings

- **Status:** Done
- **Closed:** 2026-12-22
- **Opened:** 2026-12-21

A recipe file lists its ingredients as one flat list ([recipe format](../../reference/recipe-format.md#the-recipe-file)). A recipe with parts, such as a dough and a filling, or a cake and its icing, cannot say which ingredient belongs to which part. The steps have to carry that instead. It was found while the format was written: the first three recipes have no parts, so nothing forced the question. Two later recipes have parts: `tacopaj` has a crust, a filling and a topping, and its first steps name what goes into each; `focaccia` lists olive oil three times and dried oregano twice, each with a note that says which part it is for. Backlog item 013, an ingredient that is one of several to choose from, may be the same change.

A group needs a heading in every site language, so it is a text, and it must not be repeated on each ingredient (P-1). The shopping list is not affected: it adds up by catalogue id whatever the group.

**What would close it:** a recipe file can name groups of ingredients, each with a heading that is a text, and the recipe format says how. `tests/test_recipe_check.py` has a recipe with two groups that passes, and one whose heading lacks a site language that fails. A new optional key is not a breaking change to the format, so it needs no ADR.

**Done on 2026-12-22:** a recipe file may have `groups`, each with a `heading` that is a text, and an ingredient names its group with `group` (RF-23). A recipe page shows each heading above its group's lines (RF-24), and `tacopaj` and `focaccia` have groups. The shopping list, the search and the recipe data are as they were. Test: `test_a_recipe_with_two_groups_passes` and the "group heading without a language" case of `test_planted_faults` in `tests/test_recipe_check.py`, and `test_a_group_heading_stands_above_its_own_lines` in `tests/test_build_site.py`.
