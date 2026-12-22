# 0017. Nutrient figures come from open food tables; a weight serves the estimate only

- **Status:** Accepted
- **Date:** 2026-12-22
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

The owner asked for the energy and the nutrients of each ingredient, and their sum for each recipe (backlog item 016). Two things have to be decided before a figure is entered.

**Where the figures come from.** They are someone else's measurements, from a food composition table. Only what the owner may publish is committed ([ADR 0010](0010-source-material-is-never-committed-web-recipes-are.md)), so a table's licence has to allow copying its figures into a public repository. The build installs nothing and fetches nothing ([ADR 0006](0006-build-the-site-with-a-standard-library-python.md)), and a page loads nothing from another host ([ADR 0005](0005-publish-from-a-public-repository-to-a-public.md)). So the figures live in the repository.

The licence of each table was read on the table's own site on 2026-12-22:

| Table | Its licence, as its site states it | How it asks to be named | Weights for a measure |
|---|---|---|---|
| Matvaretabellen, of the Norwegian Food Safety Authority ([its page](https://www.matvaretabellen.no/en/api/)) | Creative Commons Attribution 4.0 | "Matvaretabellen 2026. Norwegian Food Safety Authority.", with a link to `https://www.matvaretabellen.no` | For most foods: a decilitre, a spoon and a piece, and the part that is eaten |
| Livsmedelsdatabasen, of the Swedish Food Agency, Livsmedelsverket ([its page](https://www.livsmedelsverket.se/om-oss/psidata/livsmedelsdatabasen)) | Creative Commons Attribution 4.0 | Livsmedelsverket is stated as the source | None |
| FoodData Central, of the US Department of Agriculture ([its page](https://fdc.nal.usda.gov/)) | Public domain, published under CC0 1.0 | It asks to be listed as the source, and suggests a citation | For many foods, in US measures |
| Fineli, of the Finnish Institute for Health and Welfare | Not read: its site answered every request with a check for a browser | — | — |

No table has every ingredient of the catalogue. Matvaretabellen has most of them, and lacks dried yellow peas, salt pork and whole allspice.

The alternatives for the source were:
- **One table only.** `artsoppa` is mostly dried peas and salt pork, which the first table lacks. Its sum would leave out most of the dish.
- **The figures on a package's label.** They are exact for one product. A label has few figures, and nobody else can check an entry against it.
- **Fineli, by memory of its licence.** A licence that was not read is not a ground for publishing. The `add-recipe` skill could not read the site in a session either.
- **Fetching the figures when the site is built, or in the browser.** ADR 0006 and ADR 0005 rule both out.
- **Committing a table's whole file.** It is thousands of foods for the 49 ingredients the catalogue has, and every edition would be a large change nobody reads.

**From an amount to a weight.** A table gives its figures for 100 g. A recipe gives flour in decilitres and onions in pieces. [ADR 0007](0007-one-recipe-file-holds-every-language-ingredients-have.md) has quantities added within one dimension and never converted between two. [ADR 0015](0015-a-tin-or-a-packet-is-written-by.md) turns densities down for the amounts of a recipe, because a wrong one is a wrong recipe and a wrong shopping list. A sum of nutrients needs a weight all the same. Here a wrong weight is a wrong estimate, on a page that says it is one.

The alternatives for the weight were:
- **Count only what a recipe weighs.** `pannkakor` measures its flour and its milk in decilitres, its butter in tablespoons and its eggs in pieces. No line of it is weighed, and it would have no sum.
- **A general table of densities in a tool.** It is nobody's measurement of this ingredient, and it is the table ADR 0015 warns against.
- **Only weights the owner measured.** That is 32 weights for the seven recipes before the first sum can be shown, most of which a table already gives.
- **Only weights a table gives.** A spice or a stock cube that no table weighs would be left out of every sum for good.

## Decision

**The tables:**

- **A figure comes from a food composition table whose licence allows it.** The licence is read on the table's own site. It must allow copying figures into a public repository, and say how the table is named.
- **The tables are Matvaretabellen, Livsmedelsdatabasen and FoodData Central, in that order.** An ingredient takes its figures from the first of them that has the food. All the figures of one ingredient come from one food of one table.
- **Another table joins the list by a pull request** that records its licence as read on its site, the date and how it asks to be named. No table joins on a memory of its licence. Fineli is not on the list, and may join in that way.
- **The list of tables is in the catalogue,** and the [recipe format](../reference/recipe-format.md) is the home of its fields: each table's name, its licence, how it is named and the edition the figures were taken from.

**What is committed:**

- **A catalogue entry holds the figures the site shows,** for 100 g of the food, with the table and the table's own id of the food. So anyone can check a figure, and renew it from a later edition.
- **Nothing else of a table is committed:** no file of it, no figure the site does not show, and no text of its site but the words it asks to be named by. A session that looks a food up keeps the table's file outside the repository.
- **No tool fetches a table.** The recipe check and the build read the catalogue, and make no network call (ADR 0006, [SECURITY.md](../../SECURITY.md#what-the-tools-do)).
- **A figure may be rounded, and worked out from another figure of the same food** where a table lacks it, such as salt from sodium. The site says that the figures were rounded and worked out from the tables' own.
- **The site names each table it has figures from,** as that table asks, with its licence and a link to it. A link to a table loads nothing from it (ADR 0005).
- **The repository says whose the figures are.** The [LICENSE](../../LICENSE) reserves the owner's rights, and the figures are the tables'. The LICENSE and the catalogue say so, with each table's licence.

**From an amount to a weight:**

- **A catalogue entry may hold the weight in grams of a decilitre and of a piece of its ingredient.**
- **Every volume follows from the weight of a decilitre,** by the unit's factor: a tablespoon weighs 0.15 of it. A spoon has no weight of its own.
- **The weight of a piece is of what is eaten of it:** an onion without its skin, an egg without its shell. Where a table's weight of a piece includes them, the entry's weight is worked out from that weight and the table's part that is eaten.
- **A weight comes from the ingredient's table, where the table gives one. Otherwise the owner weighs it.** The entry says which. A weight is never a guess, and never a usual figure from memory.
- **A weight is used for the estimate of the nutrients only.** The build works out the weight of a line from it, adds up the figures, and shows the sum.
- **No amount is converted.** A recipe file, a recipe page, the shopping list, its data file and the recipe data hold and show each amount in the dimension the recipe gives it in. ADR 0007 holds for them as it stands: the shopping list still shows `2 tbsp + 50 g`.
- **A recipe is still written down as ADR 0015 says.** The `add-recipe` skill never turns an amount of a source into grams by a weight from the catalogue.
- **A line whose unit has no weight is left out of the sum.** [ADR 0018](0018-a-recipe-s-nutrient-sum-counts-what-every.md) says what a page then shows.

This ADR adds to ADR 0007, ADR 0010 and ADR 0015, and changes nothing that they decide. So it supersedes none. ADR 0007 and ADR 0015 each get an addendum that says so.

## Consequences

- **Easier:**
  - A reader sees what a dish holds, from measurements a food agency published.
  - A figure can be checked: the entry names the table and the food.
  - Most weights come with the figures, from the same food of the same table.
  - A Nordic product has figures from a Nordic table, and a food those lack still has some.
- **Harder:**
  - Every catalogue entry needs a food chosen for it, which is a judgement: `minced-meat` is one of several kinds of mince in a table. The owner sees the choice in the pull request.
  - A new ingredient takes longer to add. The skill looks the food up, and says so when no table has it.
  - The figures age. A table's new edition changes them, and nothing tells the repository.
  - The catalogue holds figures of three origins, and the site credits each.
  - A weight of a decilitre differs with how the measure is filled. The estimate is no better than its weights.
  - The owner weighs what no table weighs, such as a stock cube.
- **Must change together from now on:**
  - the list of tables: the catalogue, the recipe format, the credits on the site and the LICENSE;
  - the fields of an entry: the recipe format, `tools/recipe_check.py` and its tests, the build and the `add-recipe` skill, as for every change to the format (ADR 0007);
  - a table's edition and the figures taken from it.
- **What a later change could accidentally break:**
  - Showing an amount in grams "because the weight is there", on a recipe page or on the shopping list. ADR 0007 and ADR 0015 rule it out, and no check would see it.
  - Adding up `2 tbsp + 50 g` into one amount on the shopping list by a weight from the catalogue.
  - The skill writing a source's cup of flour in grams by the catalogue's weight of a decilitre.
  - A weight copied from a website that is not one of the tables, or typed from memory.
  - A table added because its licence "is known to be open".
  - A tool that downloads a table, or a table's file committed "for the next update".
  - Taking the energy of an ingredient from one table and its vitamins from another.
  - Dropping a table's credit from the site while a figure of it is still shown.

## Addendum 2026-12-22

The Context says that Matvaretabellen lacks dried yellow peas. It has them, as food 06.029, and the catalogue's `dried-yellow-peas` takes its figures from it. This was found when the figures were entered, and nothing decided changes.

- **The reason for more than one table stands.** Matvaretabellen has no salt pork, no red onion, no plain processed cheese and no allspice, and its pepperoni and its stock powder each lack a figure that the recipe format names. The catalogue takes four ingredients from Livsmedelsdatabasen and one from FoodData Central.
- **The sum of `artsoppa` would still lack its salt pork with one table only,** and no longer its peas.
- **The order of the tables, and everything else under Decision, is as it was.**
