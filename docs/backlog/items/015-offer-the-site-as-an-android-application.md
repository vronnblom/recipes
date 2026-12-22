# 015. Offer the site as an Android application

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-22

The recipes are read in a browser and nowhere else. The site has no web app manifest and no icon: `site/templates/` and `site/static/` hold neither, and the [build script](../../components/build-script.md) writes none. So an Android phone has nothing to install. A reader opens the site in a browser tab, with the address bar above it, and finds no entry for it among the phone's applications. The owner asked for an Android application on 2026-12-22.

There are three ways, and each costs more than the one before:

- **A site that installs.** The build writes a manifest and the icons, and every page links the manifest. A browser then offers to install the site, and it opens in a window of its own. The service worker already keeps every page and the [shopping list](../../components/shopping-list.md), in the languages the reader has opened, for [offline use](../../components/offline.md). Nothing is published anywhere but the site ([ADR 0005](../../adr/0005-publish-from-a-public-repository-to-a-public.md)).
- **The site wrapped as an application in a store.** It needs the first way, and then a developer account, a signing key and a file at the top of the host, `/.well-known/assetlinks.json`. The signing key is a secret and is never committed ([SECURITY.md](../../../SECURITY.md#what-must-never-be-committed)). The site is served under `/recipes/`, so the top of the host is outside this repository.
- **An application with code of its own.** It reads the recipes and holds its own shopping list. That is a second implementation of the adding-up and of the [search](../../components/search.md), and a build that needs more than Python and Node ([ADR 0006](../../adr/0006-build-the-site-with-a-standard-library-python.md)). A list that a reader keeps in a browser does not move to it.

Which way to take is a decision that later changes must respect, so it needs an ADR. It is not yet said what the application should do that the site can't. If there is such a thing, it decides between the first two ways and the third.

**What would close it:** an ADR that names the way is accepted. A reader on an Android phone can install the recipes, open them from the phone's applications with no address bar, and read a recipe and the shopping list with and without a connection. For a site that installs, a test in `tests/test_build_site.py` shows that the built site holds the manifest and its icons, that every page links the manifest, and that the service worker's list of shared files holds them ([pitfalls](../../components/offline.md#pitfalls)). No check can tell whether a phone offers to install it, so it is also tried on a phone.
