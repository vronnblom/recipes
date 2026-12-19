# 0009. Recipes are added by the add-recipe skill and reviewed in a pull request

- **Status:** Accepted
- **Date:** 2026-12-19
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

Recipes arrive as photos, handwritten notes, web links and typed text. Each one has to become a recipe file with every text in every site language and every ingredient tied to the catalogue ([ADR 0007](0007-one-recipe-file-holds-every-language-ingredients-have.md)).

The alternatives were:
- **By hand.** Writing the file and two translations for each recipe is slow enough that recipes would stop being added.
- **A GitHub issue form with an automated run.** Pasting into a form is convenient. It needs an API key or an app as a repository secret, and it is a second way in to keep working. It can be added later, through a new ADR.
- **A form on the site.** It needs a backend, which the site does not have ([ADR 0008](0008-the-shopping-list-lives-in-the-browser-with.md)).

## Decision

- A recipe is added in a Claude Code session with the `add-recipe` skill in `.claude/skills/`. You give it a photo, text or a link.
- **The skill:**
  - writes the recipe file with every text in every site language, and records the original language and the source;
  - adds the catalogue entries the recipe needs;
  - resizes your own photos of the dish before they are committed;
  - follows the source rule in [ADR 0010](0010-source-material-is-never-committed-web-recipes-are.md);
  - runs the checks and opens a pull request.
- **You review** every language in the pull request. Merging it publishes the recipe.
- A recipe written or changed by hand goes the same way: the same checks, and a pull request.
- Translations are written when the recipe is added, and they are committed. Nothing is translated in the browser.

## Consequences

- **Easier:**
  - Adding a recipe is one message with a photo or a link, also from a phone.
  - Every recipe is read by a person before it is published.
- **Harder:**
  - Adding a recipe needs a Claude Code session.
  - A translation into a language you do not read well is hard to review. A mistake in it stays until a reader reports it.
- **Must change together from now on:** the recipe format and the skill, which writes it.
- **What a later change could accidentally break:**
  - Letting the skill push to `main`, which skips the review.
  - A second way in that does not run the recipe checker.
  - A skill that keeps the source material in the repository "for reference".
