# 0010. Source material is never committed; web recipes are rewritten and linked

- **Status:** Accepted
- **Date:** 2026-12-19
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

The repository and the site are public ([ADR 0005](0005-publish-from-a-public-repository-to-a-public.md)). Recipes come from cookbooks, websites and other people's notes ([ADR 0009](0009-recipes-are-added-by-the-add-recipe-skill.md)).

A list of ingredients and amounts is a set of facts. The wording of a method and the photos beside it are somebody's work. A photo of a cookbook page or a screenshot of a website is a copy of that work. A handwritten note may also carry a person's name or handwriting they never agreed to publish.

The alternatives were:
- **Keeping source material in a private repository.** That was turned down with ADR 0005.
- **Keeping it in an ignored folder.** The next clone lacks it, pages start pointing at it (P-5), and one forced `git add` publishes it.
- **Copying a web recipe's text with a credit.** A credit does not make a copy the owner's to publish.

This is a cautious house rule. It is not legal advice.

## Decision

- **Source material** is the photo, scan, screenshot, note or page a recipe was made from. It is never committed, in any folder, and never attached to an issue or a pull request.
- **A recipe from a book or a website:**
  - keeps the ingredients and the amounts;
  - has its method written in your own words;
  - names where it came from in its `source` field, with the link or the book's title and author, and the published page shows it.
- **A recipe of your own, or one a person gave you,** may keep its wording. It names that person only with a name they agreed to.
- **Photos** on the site are ones you took, or ones you have permission to publish. No image is copied or linked from a source's website.
- [SECURITY.md](../../SECURITY.md#what-must-never-be-committed) states the rule for everyone who commits.

## Consequences

- **Easier:**
  - The repository can be public.
  - Every published recipe says where it came from.
- **Harder:**
  - The original is not in the repository, so a recipe cannot be checked against it later. Keep the original yourself.
  - Rewriting a method takes effort, and a rewrite can add a mistake. The review in the pull request has to catch it.
- **Must change together from now on:** this rule, SECURITY.md and the `add-recipe` skill.
- **What a later change could accidentally break:**
  - An `inbox/` folder for dropping photos into, which commits source material.
  - Pasting a website's text "for now", which stays in the history.
  - An image tag that points at the source's website.
