# 0008. The shopping list lives in the browser, with no server

- **Status:** Accepted
- **Date:** 2026-12-19
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

A reader picks one or more recipes and wants the items to buy as one list. GitHub Pages serves files and runs no code ([ADR 0005](0005-publish-from-a-public-repository-to-a-public.md)).

The alternatives were:
- **Export only.** The site produces the list as text to paste into another app. Nothing is kept on the site, so there is no ticking off in the shop and no coming back to the list.
- **Live sync between people.** Several phones show the same list as it changes. It needs a backend, accounts and a host beyond GitHub Pages, and it would be the largest part of the project.

## Decision

- The shopping list runs in the browser, from a data file the build writes. It uses no server, no account and no service on another host.
- **What it does:**
  - the reader picks recipes and sets the servings of each;
  - the list adds up the ingredients by catalogue id, within one dimension, and groups them by store section ([ADR 0007](0007-one-recipe-file-holds-every-language-ingredients-have.md));
  - staples are left off the list at first, and the reader adds one when it is needed;
  - the reader ticks off what is bought, and removes items.
- **Where it is kept:** in the browser's local storage, on that device.
- **How it is shared:** as a link that carries the list in its fragment, and as plain text to copy. Opening the link on another device gives a copy of the list, not a shared one.
- **Offline:** the site works without a connection once it has been opened on the device.
- The format of the stored list and of the link carries a version number.
- **How it is tested:** the adding-up is a JavaScript module that never touches the page. Its tests run with Node's built-in test runner and install no package. CI needs Node for these tests only; the build does not ([ADR 0006](0006-build-the-site-with-a-standard-library-python.md)).

## Consequences

- **Easier:**
  - There is no service to run, pay for or secure.
  - The list never leaves the reader's device unless the reader shares it.
  - The list works in a shop with no signal.
- **Harder:**
  - Two people's lists do not stay in step. Each change means sending the link again.
  - Clearing the browser's data loses the list.
  - An old link must keep working, or fail with a clear message, when the format changes.
  - The checks need Node as well as Python.
- **Must change together from now on:**
  - the data file's shape, the build script and the shopping list's script;
  - the catalogue ids and the lists readers have saved.
- **What a later change could accidentally break:**
  - A call to a service on another host, which ends the no-server rule.
  - Changing the link's format without raising its version.
  - Putting the list in the query string instead of the fragment, which sends it to the server's logs.

## Addendum 2026-12-22

The owner accepted these two readings on 2026-12-22. A review of the site found that other pages leaned on this ADR for more than it says.

- **Offline.** "The site works without a connection once it has been opened" means every page and the shopping list. A photo is kept once a page has shown it. What is kept, and how a changed site reaches a reader, is decided in [ADR 0011](0011-keep-every-page-offline-from-the-first-visit.md).
- **The tests of the search.** This ADR names the adding-up module. The search has a module of the same kind, tested the same way, and [ADR 0012](0012-the-search-runs-in-the-browser-and-sends.md) is where that is decided.
