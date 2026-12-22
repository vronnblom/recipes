# 011. Keep a first page's photo that is still loading

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-21

A photo on the first page of a first visit is not kept when it is still loading at the moment the service worker takes over. `site/static/offline.js` asks again for the page's photos then, so that the worker keeps them, and it asks only for those that are `complete`. A large photo on a slow connection is not, and it was requested before there was a worker. The worker takes over early: it fetches the static files and the pages of no language first, and the reader's language after that. It is kept the next time a page shows it with a connection. It was found by reading the script: no browser run showed it.

**What would close it:** a first visit that lands on a recipe with a photo, on a connection slowed down so that the photo arrives after the worker, shows the photo again without a connection. The step is added to [Preview the site](../../guides/preview-the-site.md#7-check-offline-use-and-print).
