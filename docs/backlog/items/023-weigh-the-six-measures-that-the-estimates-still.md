# 023. Weigh the six measures that the estimates still lack

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-22

Six measures that the repository's recipes use have no weight in `catalogue/ingredients.toml`, so the estimates of four recipes leave their lines out and name the ingredients as not counted:

| Ingredient | The measure to weigh | The recipe that uses it |
|---|---|---|
| `instant-yeast` | a level teaspoon | `focaccia` |
| `sea-salt-flakes` | a level teaspoon | `focaccia` |
| `dried-marjoram` | a level teaspoon | `artsoppa` |
| `bay-leaf` | one leaf | `lohikeitto` |
| `vegetable-stock-cube` | one cube | `purjolokssoppa` |
| `kalamata-olive` | one pitted olive | `focaccia`, in a topping that the estimate does not count |

No food table weighs them as the recipes measure them. Matvaretabellen weighs no decilitre and no teaspoon of the yeast or the marjoram, its decilitre of sea salt is of fine salt, and it weighs a small olive and a large one. A weight is the food table's or the owner's, and never a guess ([ADR 0017](../../adr/0017-nutrient-figures-come-from-open-food-tables-a.md)). So the owner weighs them: [Write the weights](../../guides/add-a-recipe.md#write-the-weights) says how, and that a decilitre is 20 level teaspoons.

Five more weights of a decilitre are worked out from Matvaretabellen's teaspoon, which it gives in whole grams: `dried-thyme`, `dried-oregano` and `fresh-rosemary` at 1 g a teaspoon, `chili-powder` at 3 g and `baking-powder` at 6 g. A teaspoon of 1 g may weigh anything from 0.5 g to 1.5 g. Three counted lines go by these today, each of one teaspoon, so the estimates hardly move. The owner may weigh these too while the scale is out.

`whole-allspice` has no weight of a piece either. It has no figures, so a weight would change nothing.

**What would close it:** each of the six has its weight in the catalogue with `from = "scale"`, or the item says which ones the owner chose to leave. The recipe check passes, and the built pages of `focaccia`, `artsoppa`, `lohikeitto` and `purjolokssoppa` no longer name an ingredient that now has its weight.
