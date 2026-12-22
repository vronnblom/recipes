# 0012. The search runs in the browser and sends nothing a reader types

- **Status:** Accepted
- **Date:** 2026-12-22
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

Each language's index can be searched by a word of a title or of an ingredient, and filtered by tag. GitHub Pages serves files and runs no code ([ADR 0005](0005-publish-from-a-public-repository-to-a-public.md)), and the site must work without a connection ([ADR 0011](0011-keep-every-page-offline-from-the-first-visit.md)). How the search does that was chosen when it was built, and a review of that work found that no ADR states it. The agent files and the architecture page cited [ADR 0008](0008-the-shopping-list-lives-in-the-browser-with.md) for the search's tests, and that ADR names the shopping list's module only.

**Where the search runs.** The alternatives were:
- **A search service on another host.** It ends the rule that a page loads nothing from another host (ADR 0005), sends what a reader types to a third party, and does not work without a connection.
- **A search index in a file of its own,** fetched when the reader first types. It is one more file to keep in step with the pages, and the first search waits for it.

**Where the reader's choice is kept.** The alternatives were:
- **Nowhere.** Back from a recipe then shows the whole index again, and the reader starts over.
- **In the query string.** A browser sends the query to the server, so what a reader types would reach the server's logs. ADR 0008 keeps the shopping list out of the query string for the same reason.
- **In local storage.** A search would then come back at the next visit, when nobody asked for it, and could not be sent as a link.

## Decision

- **The search runs in the reader's browser, on what the build wrote into the index.** It fetches nothing and calls no service.
- **What a reader types is never sent anywhere.** The choice is kept in the fragment of the index's address, which a browser does not send to the server. It is never put in the query string, and never stored.
- **A recipe is found by its title and its ingredients' names,** in the language of the page. The names are the catalogue's ([ADR 0007](0007-one-recipe-file-holds-every-language-ingredients-have.md)). A tag is chosen by its id, so a choice of tags is the same recipes in every language.
- **The form of a search in an address carries no version, and may change.** Nothing stores it. An address of a form the page does not know is not read as a search. So a link with a search in it is a convenience, not a contract, unlike the shopping list's link (ADR 0008).
- **Reading an address never fails, and never adds markup to the page.** An address is typed, cut and passed on.
- **Without scripts there is no search,** and the index lists every recipe.
- **How it is tested:** as ADR 0008 tests the adding-up. Whatever decides which recipes match is a JavaScript module that never touches the page, and Node's built-in test runner tests it with no package installed. This holds for every such module the site gains.
- What is compared and how, the keys in an address and the pitfalls are on the [search](../components/search.md) page, which is their home.

## Consequences

- **Easier:**
  - The search works at once, and without a connection.
  - Nothing a reader types leaves the device.
  - Back from a recipe shows the index as it was left, and a search can be sent as a link.
  - The address's form can be improved without a version or a migration.
- **Harder:**
  - Each index carries the search data of every recipe, so the page grows with the collection.
  - The search finds only a title and the ingredients' names, which the build writes into each card for it. A description, a step and a note are not searched.
  - A link with a search in it may show every recipe after the form changes.
  - The part of the search a reader sees is tested by nothing but a browser. That part also drops a tag the index has no button for.
- **Must change together from now on:**
  - `Site.index` in `tools/build_site.py`, `site/static/search.js` with its tests, and the search page;
  - a script's module and its Node tests.
- **What a later change could accidentally break:**
  - A call to a search service, or a font or script from another host on the index.
  - Putting the search in the query string, which sends it to the server's logs.
  - Storing a search, or giving its form a reader's data to keep, without a version.
  - Logic that decides a match written into the script that touches the page, where no test runs it.
