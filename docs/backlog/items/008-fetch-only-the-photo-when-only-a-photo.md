# 008. Fetch only the photo when only a photo changes

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-21

When only a photo is replaced, a reader's browser fetches every page it keeps again and reloads the page that is open. `Site.worker` in `tools/build_site.py` writes each photo's hash into `sw.js`, so the file changes with the photo, while its `VERSION` stays the same. A browser installs a changed `sw.js` as a new worker. Its `install` in `site/templates/sw.js` then fetches every file in `SHARED`, and in `LANGUAGES` those of each language the copy holds, again into the copy it already has, and [`offline.js`](../../components/offline.md#how-it-works) reloads the page when the new worker takes over. The [offline use](../../components/offline.md) page says that a replaced photo is fetched again and the others stay, which holds for the photos and not for the pages. A build with one byte added to a photo showed it: the two `sw.js` files differ in `PHOTOS` alone. `test_the_service_worker_changes_when_the_site_does` holds exactly that: a changed photo changes `PHOTOS` and leaves the version as it was. No test holds what a browser then fetches.

One way is for `install` to fetch nothing when the copy of that version already holds every file in `SHARED` and the languages the older copy held, and for `offline.js` to reload only when the version changed. Another is to keep the photos' hashes in a file of their own, which the worker fetches.

**What would close it:** after a build that changes one photo and nothing else, a browser that has the copy asks the server for `sw.js` and that photo and for no page, and the open page does not reload. The steps are in [Preview the site](../../guides/preview-the-site.md#7-check-offline-use-and-print), and a test of the build holds whatever the worker reads to tell the two cases apart.
