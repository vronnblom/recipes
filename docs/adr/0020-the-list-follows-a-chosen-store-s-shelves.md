# 0020. The list follows a chosen store's shelves; its site serves if no terms forbid

- **Status:** Accepted
- **Date:** 2026-12-23
- **Deciders:** the repository's owner
- **Supersedes:** [0019](0019-the-shopping-list-follows-a-chosen-store-s.md)

## Context

[ADR 0019](0019-the-shopping-list-follows-a-chosen-store-s.md) has the shopping list follow the shelves of a store that a reader chooses, and keeps the stores in the catalogue. It took a store's own website as a source of the shelves only where the site's terms allow copying them into a public repository. Terms that say nothing of it left the owner's walk.

The first store showed what that rule costs. Its site shows every visitor where each product stands in the store. The session read the terms that the site names as its own, on the site, on 2026-12-23. They keep the rights in the service with the chain, and say nothing of copying the place of a product. Under ADR 0019 the owner then walks the store for each of the catalogue's 49 ingredients, and walks it again when it is rearranged, to write down what the site already shows. The owner read the terms too, found nothing in them against it, and chose on 2026-12-23 to take the shelves from the site.

Two more things came up with that store:
- **A site gives a place and no order.** The walk is still the owner's. The owner showed it as a line drawn on a map of the store. ADR 0019 named a store's map among what is no source, and did not say what an owner may show the session.
- **A site gives the place of a product, not of a food.** The catalogue has ingredients, so someone chooses the products that stand for one.

The alternatives were:
- **Keep ADR 0019's rule.** No reading of a chain's terms could then be wrong. It costs a walk of the whole store for facts that the store shows every visitor.
- **Ask the chain for leave in writing first.** An answer may take weeks, or never come. Nothing stops the owner from asking, and a chain that refuses is heeded.
- **Take the shelves from any site, with no terms read.** Terms that forbid it must hold, and nobody knows what terms say without reading them.
- **Work the order of the walk out from the shelves' numbers.** ADR 0019 ruled that out, and its reason holds: a walk need not follow the numbers.

Where a product stands is a fact, and the list takes a few dozen such places of a store, names the store and links to its site. That is how the owner reads the terms. It is the owner's reading and choice, not the session's, and it is not legal advice.

This ADR supersedes ADR 0019 and restates all of it. It changes the rules under "Where a shelf comes from", and nothing else.

## Decision

**Where the stores are kept**

- **The stores are in the catalogue,** in a file of their own. The [recipe format](../reference/recipe-format.md) is the home of its fields.
- **A store has an id, as every entry of the catalogue has** (RF-2). It is never renamed, and never used again for another store, because a saved list and a link name it.
- **A store is named as it is,** with one name that is written once and not translated. The owner chose to publish which stores the shelves are of. The site and the repository then say where the owner shops, and the history keeps a store after it is removed. That is the owner's own to publish. It names no other person, and [SECURITY.md](../../SECURITY.md#what-must-never-be-committed) holds for everyone else's data as before.
- **A shelf is a short label that is written once and not translated,** such as `12` or `B4`.
- **An ingredient has at most one shelf in a store:** the one it is taken from. It may have none.
- **A store states its walk:** its shelves in the order a shopper passes them. Every shelf that an ingredient has there is in the walk. The order is never worked out from the shelves' labels.

**Where a shelf comes from**

- **A shelf comes from the owner's own walk through the store, or from the store's own website.**
- **A store's own website is a source once its terms were read and the owner found nothing in them against it.** The session reads the terms on the store's own site, on that day, and tells the owner what they say of copying. The owner reads them too, and the choice is the owner's. The pull request records the address of the terms, the day they were read and what they say of it.
- **Terms that forbid copying the shelves, or that can't be read, leave the walk.** No shelf is taken on a memory of a store's terms.
- **A store that asks for its shelves to be taken away has them taken away,** from the catalogue and so from the site.
- **The entry of such a store says that its shelves are from the site,** with the site's address and the day the terms were read. Where the terms ask for the store to be named in some way, the list names it so. Such shelves are the store's and not the owner's, and the [LICENSE](../../LICENSE) says so.
- **Of a site the session reads what every visitor is shown:** the page of a product, with its place in the store. It may use the site's own search to find the products that the store has. It reads nothing that needs an account, and asks for a few products for each ingredient and no more.
- **An ingredient's shelf is the place the site gives for products of that food in that store.** Where they stand in more than one place, the owner says which one they take it from. With no answer the ingredient gets no shelf. The pull request lists every shelf for the owner to read.
- **The order of the walk is the owner's own, wherever the shelves come from.** A site gives none. The owner tells it in words, or as a line drawn on a map of the store. Only the order is taken from such a picture.
- **A chain's application is no source of a shelf.** Nor is a store's map, a photo of its signs or a screenshot. None of them is committed or attached to a pull request, a map with the owner's route among them, and of a store's site nothing is committed but the shelves.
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
  - A store whose site shows its shelves is entered in one session, and taken again whole when it is rearranged. The owner walks only a store that has no such site, or whose terms forbid it.
  - The stored list and the link still name only slugs and catalogue ids.
  - A reader who chooses no store notices nothing.
- **Harder:**
  - The site says where the owner shops. That can't be taken back: the history keeps it.
  - A chain may read its own terms otherwise than the owner did. The shelves are then taken away, and the history still holds them. The reading is the owner's, and this ADR is no legal advice.
  - A store's terms have to be read on its site each time its shelves are taken whole. Terms change.
  - A site's place is only as good as the site. Nobody stood in front of the shelf, and only the date and the source on the list say so.
  - The session chooses the products that stand for an ingredient. A product of another kind, such as a frozen one, stands elsewhere, so the pull request's list is the owner's to read.
  - A store that has no such site is walked, and walked again when it is rearranged. Until then the list shows shelves that are wrong, and only the date warns of it.
  - An ingredient the store keeps in two places has one shelf on the list.
  - A new ingredient costs the owner a question for each store, often when they are not in it.
  - Each language's data file carries every store, though a reader uses one.
  - The catalogue's files are six, and the recipe format, the recipe check and the build change with them.
- **Must change together from now on:**
  - the fields of a store: the recipe format, `tools/recipe_check.py` and its tests, the build's data file, `site/static/shopping-list.js` and the `add-recipe` skill, as for every change to the format ([ADR 0007](0007-one-recipe-file-holds-every-language-ingredients-have.md));
  - a store's shelves, its walk and its date;
  - what the stored list and the link hold: `VERSION`, the tests of each version, and the [shopping list](../components/shopping-list.md#changing-a-format) page;
  - what may be committed of a store, and where a shelf may come from: this ADR, [SECURITY.md](../../SECURITY.md), the recipe format, the header of the stores' file, the `add-recipe` skill with its guide and, for shelves from a store's site, the LICENSE and the README.
- **What a later change could accidentally break:**
  - Sorting the walk by the shelves' labels "because they are numbers" puts `B4` and `12` in an order no shopper walks.
  - Grouping by the walk with no store chosen, or leaving the items with no shelf off the list, changes the list for every reader who chose none.
  - Dropping the reading of an earlier version empties the lists that readers have stored, and breaks the links in old messages.
  - Using a removed store's id for another store shows a saved list the wrong shelves.
  - A shelf typed from a chain's application, or from a site whose terms were not read on the day.
  - Taking a site's shelves "because the last store's terms were fine". Each store's terms are read on its own site, and the owner chooses each time.
  - Reading a site's whole range of products, or what an account shows, where a few products for each ingredient were meant.
  - A script that fetches a shelf from a chain while the reader shops ends the no-server rule of ADR 0008.
  - Moving a store's date when one shelf changes tells a reader that an old walk is new.
  - A store's map, the owner's route on it or a photo of its signs committed "for the next walk".
