# 0015. A tin or a packet is written by weight or volume; only US butter is converted

- **Status:** Accepted
- **Date:** 2026-12-22
- **Deciders:** the repository's owner
- **Supersedes:** [0013](0013-only-us-butter-is-converted-from-volume-to.md)

## Context

[ADR 0013](0013-only-us-butter-is-converted-from-volume-to.md) decides how an amount in a source becomes the amount in the recipe file. It covers a source that measures in units the catalogue lacks, such as cups and sticks. It says nothing of a source that counts a container: a tin, a tub, a carton or a packet, often with no size.

The `add-recipe` skill said only that an ingredient counted in pieces is named for the piece. So the first recipes went two ways (backlog item 014). `tacopaj` has crème fraîche as 200 g, after the skill asked how large the tub is. `chili-con-carne` had `crushed-tomatoes-tin` and `baked-beans-tin`, each counted in pieces with no size.

Both pass the recipe check. Counting the tin falls short in two ways:
- **The next recipe needs a second catalogue entry.** One that asks for 400 g of crushed tomatoes can't use an entry that is a tin. The [shopping list](../components/shopping-list.md#adding-up) then has two items for what a shop sells as the same thing, and adds neither to the other.
- **A count of tins says nothing about their size,** which differs between shops and countries.

A tin written in grams changes dimension, from a count to a mass. ADR 0013 says that another ingredient converted between two dimensions needs a new ADR. This is that ADR. It restates what ADR 0013 decides, which all still holds, and adds the rule for a container.

The alternatives for a container were:
- **Count the container, in an entry named for it,** as `chili-con-carne` did. It falls short as said above.
- **Write the weight, and take a usual size where the source gives none,** such as 400 g for a tin of tomatoes. A usual size is a guess. A wrong one is a wrong recipe and a wrong shopping list, and no check can see it.
- **Count the container, with its size in the entry's name,** such as a 400 g tin. That needs an entry for each size, and still adds up with no recipe that gives the food by weight.
- **Write every packet by weight, a small sachet too.** Nobody weighs a sachet of seasoning that goes in whole, and a source seldom gives its weight.

The alternatives ADR 0013 weighed for the other amounts fall short as they did there:
- **Never change dimension, butter included.** A cup of butter becomes 2.4 dl, which nobody can buy or easily measure from a block.
- **Convert any ingredient by its density.** Flour, sugar and the like each need a density, which varies with how the cup was filled. A wrong one is a wrong recipe, and no check can see it.
- **Always convert from the source's first unit,** and pass over its metric figure. That replaces what the author measured with a sum, and is wrong when the cup is not the one assumed.

## Decision

**What ADR 0013 decided, which still holds:**

- **Where a source gives a metric figure of its own, the recipe file takes it,** whatever its dimension. The figure is the source's, and nothing is converted.
- **Every other amount keeps its dimension** when it is turned into a unit the catalogue has: a volume stays a volume, and a mass a mass. US butter is the one amount that is converted between two dimensions. A container is written by the size its package states, below.
- **US butter is the one conversion.** Butter that a source measures in cups or sticks is written in grams, at 113 g a stick and 227 g a cup.
- **The site converts nothing between two dimensions.** [ADR 0007](0007-one-recipe-file-holds-every-language-ingredients-have.md) holds for the build and the shopping list as it stands.
- **The pull request lists** each amount that was converted or rounded, so the owner can compare it with the original.
- The sizes of the units and how an amount is rounded are in the skill, `.claude/skills/add-recipe/SKILL.md`, which is their home. A recipe added by hand follows it too ([Add a recipe](../guides/add-a-recipe.md)).

**What is new:**

- **Food sold in a tin, a tub, a carton or a packet is written by weight or volume,** in a unit the catalogue has. Its catalogue entry is named for the food: crushed tomatoes in grams, not a tin of them. The ingredient's note says what the source said, such as "1 tin".
- **The size comes from the source, or from the owner.** When the source gives no size, the skill asks. It never guesses one, and never takes a usual size.
- **A small sachet that is used whole and that nobody weighs stays a piece,** named for the piece: `taco-seasoning-packet`.
- **Any other amount that changes dimension needs a new ADR** that supersedes this one.

## Consequences

- **Easier:**
  - Tinned and packed food is in the unit its package states, and adds up with the same food from a recipe that gives it in the same dimension.
  - A recipe says how much goes in, whatever size of tin the reader's shop sells.
  - Butter is in the unit a shop sells it in, and adds up with the butter of the recipes that give it by weight.
  - A recipe from a page with metric figures has the author's own amounts.
- **Harder:**
  - A source that only says "a tin" stops the skill until the owner has answered. A recipe added by hand needs the package read too.
  - The shopping list says 390 g and not one tin. The recipe page has the tin in the note, and the list has not.
  - A recipe scaled on its page shows an amount that is no whole number of tins, beside a note that still says "1 tin". A note is a text, and is not scaled ([the servings on a recipe page](../components/shopping-list.md#the-servings-on-a-recipe-page)).
  - Where to draw the line between a packet and a small sachet is a judgement. The owner sees it in the pull request, in the new entry's name.
  - The same ingredient can be in two dimensions in two recipes, such as flour in decilitres in one and in grams in another. The shopping list then shows the ingredient once, with one amount for each dimension: `2 tbsp + 50 g`.
  - A source's two sets of units may disagree. The skill says so in the pull request, and the owner settles it.
- **Must change together from now on:** this ADR, the skill and its guide.
- **What a later change could accidentally break:**
  - A table of usual sizes of tins, or of densities, in the skill or in a tool, "to save a question" or "to get one amount on the shopping list".
  - A new catalogue entry named for a tin, a tub or a carton. The skill matches a later recipe to it, and the count comes back.
  - Using the id of a removed entry again, such as `crushed-tomatoes-tin`. A saved shopping list may still name it (RF-2 of the [recipe format](../reference/recipe-format.md#ids-and-texts)).
  - Writing a sachet by a weight nobody measured, or a tin as a piece because it "is used whole".
  - Converting in the build or in the shopping list's script, which ADR 0007 rules out.
  - Reading a cup as the US cup when the source has its own metric figure.

## Addendum 2026-12-22

The owner asked on 2026-12-22 how this ADR stands beside the estimate of a recipe's nutrients, which works out a weight from a decilitre or a piece ([ADR 0017](0017-nutrient-figures-come-from-open-food-tables-a.md)).

- **This ADR is about amounts:** how an amount of a source is written into a recipe file, and that the site converts no amount between two dimensions. All of it holds as it stands.
- **The weights of ADR 0017 are no amounts.** They are in the catalogue for the estimate only. No recipe file, recipe page or shopping list shows an amount worked out from one.
- **The skill still asks, and never guesses.** It does not write a source's amount in grams by a weight from the catalogue, and takes no usual size of a tin from it.
