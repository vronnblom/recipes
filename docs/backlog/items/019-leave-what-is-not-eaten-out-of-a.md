# 019. Leave what is not eaten out of a recipe's nutrient sum

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-22

A recipe's sum of energy and nutrients counts every line it counts whole ([ADR 0023](../../adr/0023-the-estimate-counts-what-every-cook-needs-on.md)). Some of what a recipe lists is not eaten: the fat left in a pan, the oil of a deep-fryer, a brine or a marinade that is poured off, the water that peas are soaked in. The owner chose on 2026-12-22 to count such a line and to say so, because no recipe of the seven has a brine or deep-frying, and a key for it would change the [recipe format](../../reference/recipe-format.md#the-recipe-file) for no recipe.

The first recipe that is fried in much fat, or that pours a brine off, gets a sum that is plainly too high. `pannkakor` has 2 tbsp of butter for frying, most of which is eaten, and is not such a recipe.

A line would need a way to say that it is not eaten, or how much of it is. That is a new key on an ingredient line: the format's page, the recipe check, the build and the `add-recipe` skill change together, and the skill has to judge each line of a source. The notice on a recipe page has to name such a line, as it names every line that is not counted (ADR 0023). ADR 0023 decides that a counted line is counted whole, so this needs a new ADR that supersedes it.

**What would close it:** a recipe file can say that a line is not eaten, with an id for the rule in the recipe format. The sum leaves the line out, and the page names it among what is not counted. A test in `tests/test_build_site.py` works out the sum of a recipe with such a line by hand. Or the owner decides that counting it stays, and the item is withdrawn.
