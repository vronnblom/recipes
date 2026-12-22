# 016. Show the energy and the nutrients of an ingredient and of a recipe

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-22

The site says nothing about what a dish holds. A recipe page shows the ingredients, the amounts and the steps, and no energy, no protein, fat or carbohydrate, and no vitamins or minerals. An entry of the ingredient catalogue has an id, a name, a store section and whether it is a staple, and no field for any of this ([recipe format](../../reference/recipe-format.md#the-catalogue)). The owner asked for it on 2026-12-22: the energy and the nutrients of each ingredient, and the sum for each recipe, with the larger and the smaller nutrients shown.

Four things stand between the catalogue and a sum, and each needs settling:

- **Where the figures come from.** They are someone else's measurements, from a food composition table. Only what the owner may publish is committed ([ADR 0010](../../adr/0010-source-material-is-never-committed-web-recipes-are.md)), so the table's licence has to allow copying its figures into a public repository, and the site has to name it. The figures live in the repository: the build installs nothing ([ADR 0006](../../adr/0006-build-the-site-with-a-standard-library-python.md)), and a page loads nothing from another host ([ADR 0005](../../adr/0005-publish-from-a-public-repository-to-a-public.md)).
- **From an amount to a weight.** A table gives its figures for 100 g. A recipe gives flour in decilitres and onions in pieces, and nothing is converted between two dimensions ([ADR 0007](../../adr/0007-one-recipe-file-holds-every-language-ingredients-have.md), RF-20). A sum needs a weight for a decilitre and for a piece of each such ingredient. [ADR 0013](../../adr/0013-only-us-butter-is-converted-from-volume-to.md) turned densities down for the amounts of a recipe, because a wrong one is a wrong recipe. Here a wrong one is a wrong estimate, which is a smaller harm, but it is still a new conversion and needs an ADR.
- **What can't be counted.** An ingredient may have no quantity at all (RF-15), such as a little salt. A tin or a packet has no size yet: backlog item 014. Some of what a recipe lists is not eaten, such as the oil left in a pan or a brine that is poured off. The page has to say that the sum is an estimate, and say so when an ingredient is left out of it.
- **Which figures, and where.** The energy in kilocalories and kilojoules, then protein, carbohydrate, fat and fibre, are a short table. Vitamins and minerals are a long one, and which of them the page shows has to be chosen. Each name is a new site text in every site language. The figures of one ingredient need a place too: beside its line on the recipe page, or a table below the list.

The sum for one serving does not change with the servings a reader sets, so the build can write it and no script is needed. The sum for the whole recipe would change, and has to be [scaled by the script](../../components/shopping-list.md#the-servings-on-a-recipe-page) as the amounts are.

The catalogue gains fields, so this is a change to the recipe format: the format's page, the recipe check and its tests, the build and the `add-recipe` skill change together. That is more than one session's work, and it becomes a task when it is planned.

**What would close it:** an ADR that names the source of the figures and how an amount becomes a weight is accepted. The recipe format says which fields an ingredient of the catalogue carries, with an id for each rule, and the recipe check refuses a figure that breaks one. A recipe page shows the energy and the chosen nutrients for one serving, in every site language, and says that they are an estimate and which ingredients they leave out. The figures of one ingredient can be read on the site. `tests/test_recipe_check.py` has a catalogue that passes and one that fails, and `tests/test_build_site.py` works out the sum of one recipe by hand and finds it on the built page.
