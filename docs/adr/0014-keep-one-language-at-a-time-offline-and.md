# 0014. Keep one language at a time offline, and a photo once it is shown

- **Status:** Accepted
- **Date:** 2026-12-22
- **Deciders:** the repository's owner
- **Supersedes:** [0011](0011-keep-every-page-offline-from-the-first-visit.md)

## Context

[ADR 0011](0011-keep-every-page-offline-from-the-first-visit.md) has the first visit keep every page of the site in every site language. A reader uses one language. With four, three quarters of what a first visit fetches is never read, and it is fetched again after every change to the site. That grows with the recipes times the languages: a few hundred recipes would be over a thousand requests on a phone's connection (backlog item 007).

A service worker keeps the copy. GitHub Pages serves files and runs no code ([ADR 0005](0005-publish-from-a-public-repository-to-a-public.md)), so the worker can only fetch what the build wrote.

**Which pages are kept.** The alternatives were:
- **Every language at the first visit,** as in ADR 0011. It costs what is said above.
- **Only the pages the reader has opened.** A recipe that was never opened is missing in the kitchen or the shop, which is where a connection fails.
- **A language the reader chooses to keep.** It is one more thing to read, to translate and to press, and a reader who does not press it has nothing.

**What a reader gets for a page that is not kept.** Once a language can be missing, a reader without a connection can meet a link that leads to nothing. The browser's own error does not say that the rest of the site is there, or how to keep the language.

**Photos, and how the copy is renewed.** The alternatives are those of ADR 0011, and they fall short for the same reasons:
- Every photo at the first visit costs a phone tens of megabytes, most of it for recipes the reader never opens.
- A new worker that waits until every page of the site is closed leaves a reader with the old site, because a phone seldom closes a page.
- Asking the network first makes every page wait for it, and a weak connection is slower than the copy.
- A notice that asks the reader to reload is one more thing to read, for a change they did not ask about.

## Decision

- **The first visit keeps the language the reader is reading:** every page of it and its data file. With it go the static files and the pages that belong to no language: the start page, the page for an address that does not exist, and the notice below. It fetches nothing of another language.
- **Another language is kept from the first time a page of it is opened with a connection:** then all of its pages and its data file.
- **A language counts as kept only once all of its files are.** One that was half fetched is fetched again.
- **From then on a page that is kept opens from the copy,** with or without a connection.
- **Without a connection, a page the copy lacks gets a notice** in place of the browser's own error. The notice belongs to no language. It says in every site language that the page is not kept on this device, and that a language is kept once a page of it has been opened with a connection. It links to each language's index.
- **A photo is kept when a page first shows it,** on a recipe's page or on an index. A photo that was never shown is missing without a connection.
- **The copy has one version,** whatever languages it holds: a hash of the files in every language, of those in none, and of the worker's own template. The build writes it into the worker, so a changed site is a changed worker.
- **A changed worker replaces the copy at the next page a reader opens.** It fetches the site again, in the languages the copy already holds and in no other, and takes over at once. A page that was shown from the older copy reloads itself once.
- **The reload must not lose what the reader was doing.** The shopping list is in local storage, and a search is in the address.
- **The worker answers only for addresses inside the site,** and asks no other host for anything (ADR 0005).
- **Without a worker the site works as before,** and every page needs a connection: without scripts, in a browser without service workers, or on a page that is served neither over https nor from `localhost`.
- **How ADR 0008 is read from now on.** The addendum to [ADR 0008](0008-the-shopping-list-lives-in-the-browser-with.md) reads "the site works without a connection once it has been opened on the device" as every page and the shopping list. It now means every page and the shopping list in each language the reader has opened a page of with a connection. What the addendum says of photos still holds.
- The files, the names of the caches and the pitfalls are on the [offline use](../components/offline.md) page, which is their home. This ADR fixes what is kept and when it is renewed.

## Consequences

- **Easier:**
  - A first visit, and each change to the site, costs a reader the languages they read. A new site language costs the others nothing.
  - A recipe the reader never opened is still there without a connection, in a language they have read.
  - A reader without a connection is told why a page is missing, and led to what is there.
  - A first visit stays small however many photos the site has, and a corrected recipe arrives at the next page with nothing to press.
- **Harder:**
  - A reader who changes language for the first time needs a connection.
  - A language once opened is fetched again after every change to the site, whether or not it is read again. A browser whose copy is from before this decision holds every language, and goes on doing so until its data is cleared.
  - A photo is missing without a connection until its page has been shown once.
  - A page can reload itself once while it is being read, after a change to the site.
  - A changed photo changes the worker too, so the pages are fetched again when only a photo changed (backlog item 008).
  - A photo on the first page of a first visit is kept only if it had loaded when the worker took over (backlog item 011).
  - Only a browser tests what the worker does. The tests of the build hold its lists of files and its version.
- **Must change together from now on:**
  - the worker's template, `Site.worker` in `tools/build_site.py`, `site/static/offline.js` and the offline use page;
  - a new file of the built site and the worker's lists of files.
- **What a later change could accidentally break:**
  - Fetching every photo, another language, or fewer pages than a whole language, without a new ADR. Each changes what a reader can count on without a connection, or what it costs.
  - A page that belongs to no language and links to a file of one. The file is not there for a reader of another language.
  - A worker that differs after every build, which makes every reader fetch the site again after every merge. A version that stays the same when a file changes leaves readers with the old site.
  - Something on a page that a reload loses, such as a field that is kept nowhere.
  - A page that depends on a file the worker's lists lack.

## Addendum 2026-12-22

The owner accepted this reading on 2026-12-22. A replaced photo changes the worker's file and leaves its version as it was, and this ADR did not say whether that is "a changed worker" (backlog item 008).

- **A changed worker.** "A changed worker replaces the copy at the next page a reader opens. It fetches the site again" means a worker with another version. A worker that differs only in a photo's hash keeps the copy and reloads no page.
