# 0011. Keep every page offline from the first visit, and a photo once it is shown

- **Status:** Superseded by [0014](0014-keep-one-language-at-a-time-offline-and.md)
- **Date:** 2026-12-22
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

[ADR 0008](0008-the-shopping-list-lives-in-the-browser-with.md) says that the site works without a connection once it has been opened on the device. It does not say what a browser keeps for that, or how a reader gets the site as it is after a change. Both were chosen when offline use was built, and a review of that work found that no ADR states them.

A service worker keeps the copy. GitHub Pages serves files and runs no code ([ADR 0005](0005-publish-from-a-public-repository-to-a-public.md)), so the worker can only fetch what the build wrote.

**What is kept.** The alternatives were:
- **Everything at the first visit, photos too.** A photo is up to `photos.max_kb` in size, and each recipe may have several. With many recipes a first visit would cost a phone tens of megabytes, most of it for recipes the reader never opens.
- **Only what the reader has opened.** A recipe that was never opened is missing in the kitchen or the shop, which is where a connection fails.

**How the copy is renewed.** The alternatives were:
- **The new site at the next visit.** A browser's own rule is that a new worker waits until every page of the site is closed. A reader, and the owner after a merge, would see the old site until then, and a phone seldom closes a page.
- **The network first, the copy only without a connection.** Every page then waits for the network, and on a weak connection that is slower than the copy.
- **A notice that asks the reader to reload.** It is one more thing to read and to translate, for a change the reader did not ask about.

## Decision

- **The first visit keeps every page of the site,** in every site language, with each language's data file and the static files. From then on a page opens from the copy, with or without a connection.
- **A photo is kept when a page first shows it,** on a recipe's page or on an index. A photo that was never shown is missing without a connection.
- **The copy has a version:** a hash of the files in it and of the worker's own template. The build writes it into the worker, so a changed site is a changed worker.
- **A changed worker replaces the copy at the next page a reader opens.** It fetches the site again and takes over at once. A page that was shown from the older copy reloads itself once.
- **The reload must not lose what the reader was doing.** The shopping list is in local storage, and a search is in the address.
- **The worker answers only for addresses inside the site,** and asks no other host for anything (ADR 0005).
- **Without a worker the site works as before,** and every page needs a connection: without scripts, in a browser without service workers, or on a page that is served neither over https nor from `localhost`.
- The files, the names of the caches and the pitfalls are on the [offline use](../components/offline.md) page, which is their home. This ADR fixes what is kept and when it is renewed.

## Consequences

- **Easier:**
  - A recipe the reader never opened is there without a connection, in every language.
  - A first visit stays small however many photos the site has.
  - A reader sees a corrected recipe at the next page they open, with nothing to press.
- **Harder:**
  - A photo is missing without a connection until its page has been shown once.
  - A first visit fetches the pages of every language, and a reader uses one. That grows with the recipes times the languages (backlog item 007).
  - A page can reload itself once while it is being read, after a change to the site.
  - A changed photo changes the worker too, so the pages are fetched again when only a photo changed (backlog item 008).
  - A photo on the first page of a first visit is kept only if it had loaded when the worker took over (backlog item 011).
  - Only a browser tests what the worker does. The tests of the build hold its list of files and its version.
- **Must change together from now on:**
  - the worker's template, `Site.worker` in `tools/build_site.py`, `site/static/offline.js` and the offline use page;
  - a new file of the built site and the worker's list of files.
- **What a later change could accidentally break:**
  - Fetching every photo at the first visit, or fewer pages than every page, without a new ADR. Either changes what a reader can count on without a connection.
  - A worker that differs after every build, which makes every reader fetch the site again after every merge. A version that stays the same when a file changes leaves readers with the old site.
  - Something on a page that a reload loses, such as a field that is kept nowhere.
  - A page that depends on a file the worker's list lacks.
