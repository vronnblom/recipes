# 0019. The shopping list follows a chosen store's shelves, kept in the catalogue

- **Status:** Superseded by [0020](0020-the-list-follows-a-chosen-store-s-shelves.md)
- **Date:** 2026-12-23
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

The shopping list knows one shop, and it is no shop in particular. It groups the items by store section, in the one order of `catalogue/sections.toml`, and an ingredient of the catalogue names its section and nothing closer ([ADR 0008](0008-the-shopping-list-lives-in-the-browser-with.md), [recipe format](../reference/recipe-format.md#the-catalogue)). The owner asked on 2026-12-22 to choose the store on the list, and to see the shelf of each item there (backlog item 017).

Three things bind the answer. The repository and the site are public ([ADR 0005](0005-publish-from-a-public-repository-to-a-public.md)). Only what the owner may publish is committed ([ADR 0010](0010-source-material-is-never-committed-web-recipes-are.md)). The list runs in the browser and asks no other host for anything (ADR 0008).

The alternatives were:
- **Shelves that each reader writes down on their own device.** Nothing is published, and the recipe format stays as it is. Every reader, the owner too, then enters a shelf for each ingredient on each device, and clearing the browser's data loses them. The page would need an editor for stores and shelves, in the script that no test runs.
- **A store under a name that does not place it.** The site would publish a layout and no place. No other reader could tell which store it is. The owner chose the store's real name.
- **A walk sorted by the shelves' own labels.** `B4` and `12` do not sort by themselves, and a walk need not follow the numbers.
- **Store-section headings with a store chosen too.** The list would then follow `sections.toml` and not the walk.
- **A heading for each shelf.** A list of ten to twenty items would be mostly headings.
- **Shelves from the owner's walk only.** The owner asked that a store's own website may serve too.
- **Shelves from a store's website with nothing asked.** A chain's shelves are its own figures. They are the owner's to publish only where the chain's terms say so, as a food table's figures are ([ADR 0017](0017-nutrient-figures-come-from-open-food-tables-a.md)).
- **Asking the chain for a shelf while the reader shops.** That is a call to another host, which ADR 0008 rules out.

ADR 0008 says that the list groups the items by store section. That holds as it stands with no store chosen, and for every item that has no shelf in the chosen store. The walk is a second arrangement, which a reader chooses. So this ADR adds to ADR 0008, ADR 0010 and [ADR 0016](0016-the-shopping-list-leaves-off-what-a-cook.md), and changes nothing that they decide. It supersedes none. The owner chose that reading on 2026-12-23, knowing that the walk leaves the store sections' headings out for the items it holds.

The catalogue gains a file, as it did for the food tables, and [ADR 0007](0007-one-recipe-file-holds-every-language-ingredients-have.md) holds as it stands. A store's name and a shelf are facts in that ADR's sense, as a food table's name is: each is written once, and neither is a text with an entry for every site language.

## Decision

**Where the stores are kept**

- **The stores are in the catalogue,** in a file of their own. The [recipe format](../reference/recipe-format.md) is the home of its fields.
- **A store has an id, as every entry of the catalogue has** (RF-2). It is never renamed, and never used again for another store, because a saved list and a link name it.
- **A store is named as it is,** with one name that is written once and not translated. The owner chose to publish which stores the shelves are of. The site and the repository then say where the owner shops, and the history keeps a store after it is removed. That is the owner's own to publish. It names no other person, and [SECURITY.md](../../SECURITY.md#what-must-never-be-committed) holds for everyone else's data as before.
- **A shelf is a short label that is written once and not translated,** such as `12` or `B4`.
- **An ingredient has at most one shelf in a store:** the one it is taken from. It may have none.
- **A store states its walk:** its shelves in the order a shopper passes them. Every shelf that an ingredient has there is in the walk. The order is never worked out from the shelves' labels.

**Where a shelf comes from**

- **A shelf comes from the owner's own walk through the store.**
- **A store's own website is a source too, once its terms allow it.** The terms are read on the store's own site, and must allow copying its shelves into a public repository. The store's entry then says that its shelves are from the site, with the site's address and the day the terms were read. Where the terms ask for the store to be named in some way, the list names it so. Such shelves are the store's and not the owner's, and the [LICENSE](../../LICENSE) says so.
- **Terms that can't be read, that say nothing of it or that forbid it leave the walk.** No shelf is taken on a memory of a store's terms.
- **A chain's application is no source.** Nor is a store's map, a photo of its signs or a screenshot. None of them is committed, and of a store's site nothing is committed but the shelves.
- **The list asks no other host** (ADR 0008). The shelves reach it in the data file that the build writes. A link to a store's site loads nothing from it (ADR 0005).
- **A store has the date its shelves were last checked whole:** the last walk of the whole store, or the day they were last taken whole from its site. One shelf that is added or corrected leaves the date alone. The list shows the date beside the chosen store.
- **A rearranged store is checked again whole.** One pull request then replaces its shelves, its walk and its date.

**What the list does**

- **A reader chooses a store on the list's page,** from those the catalogue has, or chooses none.
- **With no store chosen the list is as ADR 0008 and ADR 0016 have it.**
- **With a store chosen, the items that have a shelf there come first,** as one run in the order of the walk, with no heading of a store section. Each line shows its shelf in front of the name. Items of one shelf come by name.
- **The items with no shelf there come after the walk,** under their store sections in the order of `sections.toml`, as with no store chosen.
- **Nothing else changes with the store.** The amounts, what is ticked, what is removed and what is left off (ADR 0016) are by ingredient. What is left off stays under the list.
- **The list as text is what the page shows:** the store's name, the walk with the shelves, then the items with no shelf by store section.

**What is kept and shared**

- **The stored list and the link hold the chosen store's id.** That adds a key, so the format's version is raised. The new version reads a list and a link of every earlier version, so that no reader loses a list. The [shopping list](../components/shopping-list.md#the-stored-list) page is the home of the format.
- **A list or a link that names a store the site no longer has** opens as a list with no store chosen. The page says nothing of it, as it says nothing of an ingredient that is gone.

**A new ingredient**

- **A shelf is never needed.** The recipe check refuses a store that names an ingredient the catalogue lacks, or a shelf that is not in the store's walk. It never asks for the shelf of an ingredient.
- **The `add-recipe` skill asks the user for a new ingredient's shelf in each store,** and writes what the user answers. With no answer it writes none. It never guesses a shelf, and never moves a store's date.

## Consequences

- **Easier:**
  - A reader in a store the catalogue has reads the list from the top as they walk, and sees where each item stands.
  - One walk serves every reader and every device, and a pull request shows each shelf before it is published.
  - The stored list and the link still name only slugs and catalogue ids.
  - A reader who chooses no store notices nothing.
- **Harder:**
  - The site says where the owner shops. That can't be taken back: the history keeps it.
  - Someone walks each store, and walks it again when it is rearranged. Until then the list shows shelves that are wrong, and only the date warns of it.
  - An ingredient the store keeps in two places has one shelf on the list.
  - A new ingredient costs the owner a question for each store, often when they are not in it.
  - A store's terms have to be read before its site is used, and most chains' terms can be expected to refuse. This is a cautious house rule, as ADR 0010 is. It is not legal advice.
  - Each language's data file carries every store, though a reader uses one.
  - The catalogue's files are six, and the recipe format, the recipe check and the build change with them.
- **Must change together from now on:**
  - the fields of a store: the recipe format, `tools/recipe_check.py` and its tests, the build's data file, `site/static/shopping-list.js` and the `add-recipe` skill, as for every change to the format ([ADR 0007](0007-one-recipe-file-holds-every-language-ingredients-have.md));
  - a store's shelves, its walk and its date;
  - what the stored list and the link hold: `VERSION`, the tests of each version, and the [shopping list](../components/shopping-list.md#changing-a-format) page;
  - what may be committed of a store: this ADR, [SECURITY.md](../../SECURITY.md), the `add-recipe` skill with its guide and, for shelves from a store's site, the LICENSE.
- **What a later change could accidentally break:**
  - Sorting the walk by the shelves' labels "because they are numbers" puts `B4` and `12` in an order no shopper walks.
  - Grouping by the walk with no store chosen, or leaving the items with no shelf off the list, changes the list for every reader who chose none.
  - Dropping the reading of an earlier version empties the lists that readers have stored, and breaks the links in old messages.
  - Using a removed store's id for another store shows a saved list the wrong shelves.
  - A shelf typed from a chain's application, or from a site whose terms were not read.
  - A script that fetches a shelf from a chain while the reader shops ends the no-server rule of ADR 0008.
  - Moving a store's date when one shelf changes tells a reader that an old walk is new.
  - A store's map or a photo of its signs committed "for the next walk".
