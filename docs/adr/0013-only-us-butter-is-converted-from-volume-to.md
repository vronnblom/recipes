# 0013. Only US butter is converted from volume to mass when a recipe is written down

- **Status:** Superseded by [0015](0015-a-tin-or-a-packet-is-written-by.md)
- **Date:** 2026-12-22
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

[ADR 0007](0007-one-recipe-file-holds-every-language-ingredients-have.md) decides what a recipe file holds and what the site does with it: quantities are added within one dimension, and never converted between two. It does not say how an amount in a source becomes the amount in the file. The `add-recipe` skill does that ([ADR 0009](0009-recipes-are-added-by-the-add-recipe-skill.md)), and a person reviews the result in the pull request.

A source often measures in units the catalogue lacks, such as cups, ounces and sticks. Most keep their dimension: a cup becomes decilitres. Two cases do not fit that, and both came up before any ADR covered them:
- **US butter.** A US recipe measures butter in cups or sticks, and butter is sold by weight in the shops the site's readers use. The skill wrote it in grams from the start. A review of the site asked whether that is the conversion ADR 0007 warns against.
- **A source with two sets of units.** A web page gave each amount in cups and in metric, with the flour in grams. Its cup was not the US cup, so only the page knew its size.

The alternatives were:
- **Never change dimension, butter included.** A cup of butter becomes 2.4 dl, which nobody can buy or easily measure from a block.
- **Convert any ingredient by its density.** Flour, sugar and the like each need a density, which varies with how the cup was filled. A wrong one is a wrong recipe and a wrong shopping list, and no check can see it.
- **Always convert from the source's first unit,** and pass over its metric figure. That replaces what the author measured with a sum, and is wrong when the cup is not the one assumed.

## Decision

- **Where a source gives a metric figure of its own, the recipe file takes it,** whatever its dimension. The figure is the source's, and nothing is converted.
- **Every other amount keeps its dimension** when it is turned into a unit the catalogue has: a volume stays a volume, and a mass a mass.
- **US butter is the one exception.** Butter that a source measures in cups or sticks is written in grams, at 113 g a stick and 227 g a cup.
- **Another ingredient converted between two dimensions needs a new ADR.**
- **The site converts nothing between two dimensions.** ADR 0007 holds for the build and the shopping list as it stands.
- **The pull request lists** each amount that was converted or rounded, so the owner can compare it with the original.
- The sizes of the units and how an amount is rounded are in the skill, `.claude/skills/add-recipe/SKILL.md`, which is their home. A recipe added by hand follows it too ([Add a recipe](../guides/add-a-recipe.md)).

## Consequences

- **Easier:**
  - Butter is in the unit a shop sells it in, and adds up with the butter of other recipes.
  - A recipe from a page with metric figures has the author's own amounts.
- **Harder:**
  - The same ingredient can be in two dimensions in two recipes, such as flour in decilitres in one and in grams in another. The shopping list then shows two lines.
  - A source's two sets of units may disagree. The skill says so in the pull request, and the owner settles it.
- **Must change together from now on:** this ADR, the skill and its guide.
- **What a later change could accidentally break:**
  - A table of densities in the skill or in a tool, "to get one line on the shopping list".
  - Converting in the build or in the shopping list's script, which ADR 0007 rules out.
  - Reading a cup as the US cup when the source has its own metric figure.

## Addendum 2026-12-22

A review of the site read the Consequences against the shopping list's script. Two of them say more than the script does. Nothing decided changes.

- **"The shopping list then shows two lines."** It shows the ingredient once, with one amount for each dimension: `2 tbsp + 50 g` ([shopping list](../components/shopping-list.md#adding-up)). So does "one line on the shopping list" under what a later change could break: read it as one amount.
- **"Adds up with the butter of other recipes."** That holds for the recipes that give butter by weight. Butter that another recipe gives by volume stands beside it as a second amount.
