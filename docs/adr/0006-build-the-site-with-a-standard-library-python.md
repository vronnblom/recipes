# 0006. Build the site with a standard-library Python script

- **Status:** Proposed
- **Date:** 2026-12-19
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

Something has to turn the recipe files into the pages GitHub Pages serves ([ADR 0005](0005-publish-from-a-public-repository-to-a-public.md)): a page per recipe in each language, an index per language, and a data file for the shopping list.

The repository already runs on Python 3.11's standard library alone: the docs checker, the scaffolder and their tests ([ADR 0002](0002-documentation-system.md)).

The alternatives were:
- **Astro.** It brings typed content, components and image optimisation. It also brings a Node toolchain and a dependency tree that needs updates, next to the Python checks.
- **Hugo.** It is one binary with multilingual sites and image processing built in. It works best with one Markdown file per language, which repeats every quantity in each language ([ADR 0007](0007-one-recipe-file-holds-every-language-ingredients-have.md)).
- **Jekyll.** GitHub Pages builds it without a workflow. It has the same file-per-language shape as Hugo, and adds Ruby.

The site is small and its shape is unusual: one source file per recipe, rendered once per language. A framework would be bent to fit it.

## Decision

- `tools/build_site.py` builds the site. It uses Python 3.11's standard library only. No step of the build installs a package.
- `tools/recipe_check.py` checks the recipe files. The build stops on a recipe that fails the check. CI and the hooks run the same check.
- The pages are plain HTML, CSS and JavaScript. There is no framework, no bundler and no script loaded from another host.
- The build writes to `_site/`, which git ignores. The Pages workflow builds it and uploads it. Build output is never committed.
- The build copies photos as they are. A photo is resized before it is committed ([ADR 0009](0009-recipes-are-added-by-the-add-recipe-skill.md)).
- The tools' tests are in `tests/` and run with `unittest`, like the docs checker's. The browser's script is tested as [ADR 0008](0008-the-shopping-list-lives-in-the-browser-with.md) says.

## Consequences

- **Easier:**
  - A fresh clone builds the site with Python alone.
  - There are no dependencies to update, and the build has one toolchain.
  - The build can be shaped around the recipe file instead of around a framework's content model.
- **Harder:**
  - The page templates and the CSS are written by hand.
  - There is no image pipeline. A photo committed at full size is served at full size.
  - What a framework gives for free, such as search or a feed, has to be written.
- **Must change together from now on:**
  - a new tool in `tools/` and its mention in [architecture.md](../architecture.md), which a coverage rule checks;
  - the output folder, `.gitignore` and the Pages workflow.
- **What a later change could accidentally break:**
  - Adding `pip install` to the workflow, which ends the no-dependency rule without a decision.
  - Loading a script or a stylesheet from a CDN.
  - Committing `_site/`.
