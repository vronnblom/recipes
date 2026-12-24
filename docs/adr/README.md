# Architecture decision records

An ADR records one decision: what forced it, what we chose, and what follows. ADRs are the home of every why. Other pages state the rule and link the ADR.

## When to write one

Write an ADR when you choose between real alternatives and later changes must respect the choice. For example:
- a new component, dependency or external tool;
- a format, interface or contract that others rely on;
- a new secret, user, port or trust boundary;
- a change to an invariant in [AGENTS.md](../../AGENTS.md#invariants) or a principle, or an exception to one;
- reversing or narrowing an earlier ADR.

A bug fix, a refactor or a new field does not need one. A decision about one backlog item stays in that item.

## How to write one

1. Run `python3 tools/scaffold.py adr "The decision, in a few words"`. It copies [template.md](template.md) with the next number and the status Proposed, and adds a row to the index below. The `/adr` skill does the same.
2. Write the Context, Decision and Consequences. Name the alternatives and why they fall short. In Consequences, say what a later change could accidentally break.
3. Commit the ADR with the change it records. An ADR stays Proposed until its Deciders accept it. Only they change it to Accepted.

## Rules

- **Numbers** run from 0001 without gaps and are never reused. A rejected ADR becomes Withdrawn and keeps its number.
- **Status** is one of:
  - `Proposed`;
  - `Accepted`;
  - `Withdrawn`;
  - `Superseded by [NNNN](NNNN-title.md)`.

  The index row shows the same text.
- **Never rewritten.** Once an ADR is Accepted, only two kinds of edit are allowed:
  - changing its Status line;
  - fixing a typo or a broken link.
- **A changed decision gets a new ADR.** The new ADR lists the old one under Supersedes. Once the new one is Accepted, the old one's Status becomes `Superseded by [NNNN](…)`. To change part of a decision, the new ADR supersedes the old one and restates the parts that still hold. There is no "amended by": a reader should never have to replay a chain.
- **A clarification** that changes nothing decided is a dated `## Addendum YYYY-MM-DD` section at the end. If you aren't sure whether a change counts as a clarification, it doesn't: write a new ADR.
- **The title** says what was decided in at most 80 characters, not the topic in general.

`tools/docs_check.py` checks all of these except the content.

## Index

| ADR | Title | Status |
|---|---|---|
| [0001](0001-record-architecture-decisions.md) | Record decisions as short, immutable, numbered ADRs | Accepted |
| [0002](0002-documentation-system.md) | One home per fact, checked by a stdlib docs checker | Accepted |
| [0003](0003-agent-instructions.md) | Agent rules in AGENTS.md, imported by a short CLAUDE.md | Accepted |
| [0004](0004-work-tiers.md) | Three tiers of process, with status in one table | Accepted |
| [0005](0005-publish-from-a-public-repository-to-a-public.md) | Publish from a public repository to a public GitHub Pages site | Accepted |
| [0006](0006-build-the-site-with-a-standard-library-python.md) | Build the site with a standard-library Python script | Accepted |
| [0007](0007-one-recipe-file-holds-every-language-ingredients-have.md) | One recipe file holds every language; ingredients have catalogue ids | Accepted |
| [0008](0008-the-shopping-list-lives-in-the-browser-with.md) | The shopping list lives in the browser, with no server | Accepted |
| [0009](0009-recipes-are-added-by-the-add-recipe-skill.md) | Recipes are added by the add-recipe skill and reviewed in a pull request | Accepted |
| [0010](0010-source-material-is-never-committed-web-recipes-are.md) | Source material is never committed; web recipes are rewritten and linked | Accepted |
| [0011](0011-keep-every-page-offline-from-the-first-visit.md) | Keep every page offline from the first visit, and a photo once it is shown | Superseded by [0014](0014-keep-one-language-at-a-time-offline-and.md) |
| [0012](0012-the-search-runs-in-the-browser-and-sends.md) | The search runs in the browser and sends nothing a reader types | Accepted |
| [0013](0013-only-us-butter-is-converted-from-volume-to.md) | Only US butter is converted from volume to mass when a recipe is written down | Superseded by [0015](0015-a-tin-or-a-packet-is-written-by.md) |
| [0014](0014-keep-one-language-at-a-time-offline-and.md) | Keep one language at a time offline, and a photo once it is shown | Accepted |
| [0015](0015-a-tin-or-a-packet-is-written-by.md) | A tin or a packet is written by weight or volume; only US butter is converted | Accepted |
| [0016](0016-the-shopping-list-leaves-off-what-a-cook.md) | The shopping list leaves off what a cook may do without, until it is added | Accepted |
| [0017](0017-nutrient-figures-come-from-open-food-tables-a.md) | Nutrient figures come from open food tables; a weight serves the estimate only | Accepted |
| [0018](0018-a-recipe-s-nutrient-sum-counts-what-every.md) | A recipe's nutrient sum counts what every cook needs, and says it is an estimate | Superseded by [0023](0023-the-estimate-counts-what-every-cook-needs-on.md) |
| [0019](0019-the-shopping-list-follows-a-chosen-store-s.md) | The shopping list follows a chosen store's shelves, kept in the catalogue | Superseded by [0020](0020-the-list-follows-a-chosen-store-s-shelves.md) |
| [0020](0020-the-list-follows-a-chosen-store-s-shelves.md) | The list follows a chosen store's shelves; its site serves if no terms forbid | Accepted |
| [0021](0021-a-native-android-application-packs-the-recipes-and.md) | A native Android application packs the recipes and asks no host for anything | Accepted |
| [0022](0022-releases-of-this-repository-carry-the-application-signed.md) | Releases of this repository carry the application, signed by a key in a secret | Accepted |
| [0023](0023-the-estimate-counts-what-every-cook-needs-on.md) | The estimate counts what every cook needs, on the site and in the application | Accepted |
| [0024](0024-the-application-also-packs-the-two-small-libraries.md) | The application also packs the two small libraries that AndroidX itself needs | Accepted |
| [0025](0025-the-built-file-keeps-the-permission-that-androidx.md) | The built file keeps the permission that AndroidX adds for its own receivers | Accepted |
