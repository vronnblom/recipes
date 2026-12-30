---
name: find-shelves
description: Look up which shelf ingredients stand on in a store of S Group (Prisma, S-market) that the catalogue has, on the store's own site, and put each new shelf where the owner passes it in the store's walk. Use for "find the shelves", "which shelf is this on in Prisma", "look the shelves up", ingredients with no shelf noted, a map with the owner's route on it, or a store that was rearranged. A new store is written as the guide says, and a new recipe is /add-recipe.
argument-hint: "[store] [ingredient ids, or all]"
---

# Find the shelves

Input: `$ARGUMENTS`. With no store, take each one in `catalogue/stores.toml` that the script can read. With no ingredient, take every one that has no shelf there. `all` means the whole store again.

Read first: [Look a shelf up on the store's site](../../../docs/guides/add-a-recipe.md#look-a-shelf-up-on-the-stores-site), [Stores](../../../docs/reference/recipe-format.md#stores) in the recipe format, and the Decision of [ADR 0020](../../../docs/adr/0020-the-list-follows-a-chosen-store-s-shelves.md).

## Procedure

1. **Settle what to look up.** `python3 tools/find_shelves.py missing <store>` lists the ingredients with no shelf. Leave out what no shop sells, such as water. For `all`, first read the site's terms again as [the guide](../../../docs/guides/add-a-recipe.md#use-the-stores-own-website) says, and tell the user what they say of copying: they decide.
2. **Find the products,** for each ingredient:
   - `find <words>` with the Finnish name lists the site's categories and products by their addresses. Try a shorter or another word where it finds nothing: the site does not always use the catalogue's name.
   - `category <store> <path>` lists what the store has in a category. Prefer it: `find` lists the products of every store.
   - Choose up to five that a reader would buy for the ingredient, as its recipes use it: the plain food, in the form the notes ask for. A frozen, dried, sliced or flavoured one often stands elsewhere.
3. **Read the shelves:** `shelves <store> <ingredient>=<number>,<number> …`, with several ingredients in one call. It says what follows for each:
   - **They agree on a shelf of the walk:** that is the shelf.
   - **They differ:** leave out a product of another food, and say so in the pull request. Where they still differ, the user says which shelf they take it from.
   - **The shelf is not in the walk:** step 4.
   - **The store has none of them:** try others, within the five. Then the ingredient gets no shelf.
4. **Place each new shelf in the walk.** Its place is where the owner passes it. Never work it out from the labels, also where the numbers seem to run on.
   - **Ask once, for all new shelves and all that differ together:** give the walk as it is, and ask which shelves come before and after each new one. Offer that they send a map of the store with their route drawn on it.
   - **On a map,** follow the line from its start to its arrow, and take a shelf where the line comes level with it. Take only the order: no shelf that the site did not give.
   - **Test the reading on the shelves that are in the walk already.** They must come out in the walk's order. Where they do not, don't use the reading: ask.
   - Two shelves that lie level on the two sides of the line are named to the user, with the order you took.
   - With no answer, the ingredient gets no shelf, and the walk stays.
5. **Write `catalogue/stores.toml`:** the shelf in quotes under the ingredient's id, among its neighbours in `ingredients.toml`, and each new shelf in `walk`.
   - `checked` and `terms_read` stay (RF-35). Only `all` moves them, and it replaces `walk`, `shelves` and both dates in one pull request.
   - A label of more than 12 characters is written shorter (RF-37). Ask how the user knows that shelf.
   - Never change a shelf that is there because the site now says another. Tell the user, and change it when they say so.
6. **Check** as [AGENTS.md](../../../AGENTS.md#checks) says. The map, a page of the site or a list of its products is never written into the repository or attached to the pull request.
7. **Commit** with the subject `recipes: add shelves at <store>`, and open a pull request from the template. It lists for each ingredient the shelf, how many products agreed, one of them by name, what was left out, and each new shelf with its neighbours in the walk and who said so. For `all` it also records the address of the terms, the day they were read and what they say of copying.

**When the site refuses a page,** or its pages have changed, stop and tell the user. Never send another program's name to get an answer, and never ask the site's search at `api.s-kaupat.fi`. A host that the session's network does not allow is the user's to allow: `www.s-kaupat.fi`, and no other.

## Done when

- [ ] Each ingredient asked for has a shelf that the site gave, or is named to the user with the reason it has none.
- [ ] Each new shelf is in the walk where the owner passes it, and the walk's other shelves kept their order.
- [ ] Every command under Checks in AGENTS.md passes, and the diff holds nothing of the site but shelves.
- [ ] The pull request is open and lists every shelf.
