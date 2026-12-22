# 0007. One recipe file holds every language; ingredients have catalogue ids

- **Status:** Accepted
- **Date:** 2026-12-19
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

The site is read in Swedish, Finnish and English, and more languages may follow. Readers pick recipes and get one shopping list for all of them ([ADR 0008](0008-the-shopping-list-lives-in-the-browser-with.md)).

Two things go wrong with the usual shape, one Markdown file per recipe per language:
- **Quantities repeat.** A corrected amount has to be changed in three files, and the translations drift apart. That breaks P-1.
- **Ingredients are free text.** "2 dl mjölk" in one recipe and "maitoa 5 dl" in another cannot be added up or shown in a third language without guessing.

The alternatives were:
- **One file per language.** It has both faults above.
- **Free-text ingredient lines, parsed by the build.** The parser guesses, and a wrong guess shows up as a wrong shopping list.
- **Translating in the browser.** The text would come from a service nobody reviewed, and the site would depend on that service.

## Decision

- **One recipe is one TOML file,** `recipes/<slug>/recipe.toml`, with its photos beside it. The slug is the same in every language.
- **Facts are written once.** Servings, times, tags, the source, and each ingredient's quantity, unit and catalogue id have no language.
- **Text is written once per language.** Every text a reader sees (the title, the description, each step, each note) has one entry per site language. The file records which language the recipe was first written in.
- **The site languages are listed in one settings file.** The list starts as `sv`, `fi` and `en`. The checker fails on a text that lacks one of them, so a recipe is published in every language or not at all.
- **Ingredients come from a catalogue.** Each entry has a stable id, a name per language, a store section and a staple flag. A recipe names an ingredient by its id, never by a free-text name.
- **Units come from a closed list** of metric units. Each has a dimension (volume, mass or count) and a label per language. Quantities are added within one dimension and never converted between two.
- **Each language has its own folder** on the site (`sv/`, `fi/`, `en/`, under the base path of [ADR 0005](0005-publish-from-a-public-repository-to-a-public.md)), so a recipe's address differs only in that part.
- **The exact fields** are the business of a contract page in [docs/reference/](../reference/README.md), which is their home. This ADR fixes the shape.

## Consequences

- **Easier:**
  - A quantity is corrected in one place.
  - A missing translation is a failed check, not a gap someone finds later.
  - The shopping list adds up by id and shows each ingredient in the reader's language.
  - A fourth language is one line of settings plus the texts.
- **Harder:**
  - A new ingredient needs a catalogue entry in every language before a recipe can use it.
  - TOML is less pleasant than Markdown for long steps.
  - A recipe cannot go out in one language first.
- **Must change together from now on:**
  - the recipe format, its contract page, the recipe checker, the build script and the `add-recipe` skill;
  - a new language, with the catalogue names, the unit labels, the site's own texts and every recipe.
- **What a later change could accidentally break:**
  - Renaming or reusing a catalogue id, which breaks every recipe that names it and every saved shopping list.
  - Allowing a free-text ingredient "just for this one".
  - Adding a unit without a dimension, or converting volume to mass.

## Addendum 2026-12-22

A review of the site asked whether the `add-recipe` skill breaks this ADR when it writes US butter in grams.

- **This ADR is about the recipe file and the site.** The build and the shopping list add quantities within one dimension, and never convert a quantity between two.
- **It does not say how an amount in a source is written down.** That is decided in [ADR 0013](0013-only-us-butter-is-converted-from-volume-to.md).

The owner also asked on 2026-12-22 how this ADR stands beside the estimate of a recipe's nutrients, which works out a weight from a decilitre or a piece ([ADR 0017](0017-nutrient-figures-come-from-open-food-tables-a.md)).

- **This ADR is about quantities:** what a recipe file holds, what a page shows, and what the shopping list adds up. A quantity is still added within one dimension, and never converted between two.
- **The weights of ADR 0017 are for the estimate only.** The build works out a weight to add up figures of nutrients, and shows the figures. It shows no quantity worked out from a weight.
