# 020. Give an ingredient with alcohol its energy and nutrients

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-22

An ingredient with alcohol in it can't have figures in the catalogue. The [recipe format](../../reference/recipe-format.md#figures) has a closed list of figures, and alcohol is not one of them: they are the figures of a food label and eight vitamins and minerals ([ADR 0017](../../adr/0017-nutrient-figures-come-from-open-food-tables-a.md)). The recipe check holds an ingredient's energy to what its fat, carbohydrate, fibre and protein give (RF-31), which is what catches a mistyped figure. Wine gets most of its energy from its alcohol, so its true figures fail that rule, and the entry has to stay without figures. A recipe's sum leaves out an ingredient with no figures, and names it as not counted ([ADR 0023](../../adr/0023-the-estimate-counts-what-every-cook-needs-on.md)). So the wine of a stew is missing from the stew's energy.

It was found while the margins of RF-31 were set from the three food tables' own foods, on 2026-12-22. Of the foods with a gram of alcohol or more in 100 g, 22 of 24 in Matvaretabellen fail the rule, and 29 of 32 in FoodData Central's SR Legacy. No recipe of the repository has such an ingredient today.

The same holds for a sweetener that gives no energy, and for a few foods of FoodData Central that are mostly fibre, such as cocoa powder and oat bran. The [recipe checker](../../components/recipe-checker.md#pitfalls)'s page names them. They are not this item's to solve.

The ways out are a figure for alcohol, at 29 kJ for a gram, or a rule that judges the energy from one side only. A figure for alcohol is a new figure: every ingredient that has figures gets it (RF-30), and the site either shows it or holds a figure it does not show, which ADR 0017 rules out. Much of the alcohol of a dish that is boiled is gone when it is eaten, which is ADR 0023's to say.

**What would close it:** an ingredient with alcohol in it, such as red wine, has figures in the catalogue that pass the recipe check, with a test in `tests/test_recipe_check.py` that such figures pass and that a mistyped fat is still refused. Or the owner decides that such an ingredient stays uncounted, and the item is withdrawn.
