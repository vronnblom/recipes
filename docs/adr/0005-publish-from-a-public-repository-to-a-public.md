# 0005. Publish from a public repository to a public GitHub Pages site

- **Status:** Proposed
- **Date:** 2026-12-19
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

The recipes are to be read on a website served by GitHub Pages. GitHub Pages publishes from a private repository only on a paid plan, and the published site is public on every plan short of Enterprise.

The alternatives were:
- **A private repository with a public site.** It needs a paid plan. It would let source material sit in the repository, which is its only gain.
- **A private site.** GitHub Pages cannot serve one on a personal account. It needs another host with a login in front, which is a second service to set up and keep running.

Nothing in a recipe collection is secret, as long as what is committed is the owner's to publish.

## Decision

- The repository is public, and the site is public.
- GitHub Pages serves the site at `https://vronnblom.github.io/recipes/`. A GitHub Actions workflow builds it from the `main` branch and deploys it. No other host is used.
- Everything committed is public and stays in the history. The rules that follow from this are in [SECURITY.md](../../SECURITY.md#what-must-never-be-committed) and [ADR 0010](0010-source-material-is-never-committed-web-recipes-are.md).
- The site is served under the `/recipes/` path. Every link inside the site is relative, or is built from one base-path setting.
- The site sets no cookies and loads nothing from another host, so it collects no data about its readers.

## Consequences

- **Easier:**
  - Hosting is free, and there is no account or login to manage.
  - Anyone you send a link to can read a recipe.
- **Harder:**
  - Nothing private can be committed. A file committed by mistake stays in the public history even after it is deleted.
  - The site cannot be limited to the family.
- **Must change together from now on:** the base-path setting and the address the site is served at. A custom domain changes both.
- **What a later change could accidentally break:**
  - A link that starts with `/`, which works on a local preview and breaks under `/recipes/`.
  - Making the repository private on a free plan, which takes the site down.
  - Adding analytics or a font loaded from another host.
