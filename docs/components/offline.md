<!-- last_reviewed: 2026-12-21; review_every: 180 -->
# Offline use

A service worker keeps a copy of the site in the reader's browser, so that the recipes and the [shopping list](shopping-list.md) work without a connection after the first visit ([ADR 0008](../adr/0008-the-shopping-list-lives-in-the-browser-with.md)). What is kept, and how a changed site reaches a reader, was decided in [ADR 0011](../adr/0011-keep-every-page-offline-from-the-first-visit.md). The [build script](build-script.md) writes the worker with a list of the site's files. The worker answers only for addresses inside the site, and must never ask another host for anything ([ADR 0005](../adr/0005-publish-from-a-public-repository-to-a-public.md)).

## How it works

```text
a page of a language ──► offline.js registers sw.js, which stands at the top of the site
                                   │
                                   ▼
install:   fetch every page, data file and static file ──► the copy, named for its version
activate:  delete the older copy, and the kept photos the site no longer has
                                   │
                                   ▼
each request inside the site:
    a page or a file ──► from the copy; from the network only if the copy lacks it
    a photo ──────────► from the kept photos; else from the network, and then kept
```

- **The first visit fetches the whole site but its photos:** every page in every site language, each language's data file, and the static files. From then on a page opens from the copy, with or without a connection.
- **A photo is kept when a page first shows it,** on a recipe's page or on an index. So the first visit does not fetch every photo, and a photo that was never shown is missing without a connection. The first page of the first visit is shown before there is a worker, so `offline.js` asks again, once the worker has taken over, for those of that page's photos that had loaded by then. One that was still loading is not kept until a page shows it again: backlog item 011.
- **The copy has a version:** a hash of every file in it and of the worker's template. The build writes the version into `sw.js`, so a changed site is a changed worker.
- **A browser asks for `sw.js` when a page of the site opens.** When it has changed, the browser installs the new worker, which fetches the whole site again and then takes over at once.
- **A page that was shown from the older copy reloads itself once** when the new worker takes over. A reader sees the site as it was for a moment, and then as it is. What they had typed in the search is in the address, their list is in local storage, and the servings they set on a recipe page are in the browser's history entry, so none of it is lost.
- **Each photo has a hash of its own,** and is kept under its address and that hash. A photo that is replaced is fetched again, and the others stay.

Without scripts, in a browser without service workers, or on a page that is not served over https or from `localhost`, there is no copy. The site works as before, and every page needs a connection.

## What is kept

| Kept | When | Where |
|---|---|---|
| Every page, as its folder's address: `./`, `sv/`, `sv/artsoppa/` | At the first visit, and again after each change to the site | The cache `recipes:<address>:site:<version>` |
| `<language>/shopping-list.html` and `<language>/shopping-list.json` | The same | The same |
| `404.html`, where the build writes one | The same | The same. The worker does not answer a wrong address with it: see [Pitfalls](#pitfalls). |
| The files in `static/` | The same | The same |
| A photo | When a page first shows it | The cache `recipes:<address>:photos`, under the photo's address with `?v=` and its hash |

`<address>` is the address the worker is served at. Every site on a host shares that host's caches, so the names start with this site's own.

The reader's shopping list and their language are not in these caches. They are in local storage: [the stored list](shopping-list.md#the-stored-list).

## Settings

The build fills these into `sw.js`. No file sets them.

| Setting | Default | Meaning |
|---|---|---|
| `VERSION` | a hash of the files in `FILES` and of the worker's template | The version of the copy |
| `FILES` | every file of the built site but the photos, `sw.js` and the build's `.build_site` file | What the first visit fetches, relative to `sw.js` |
| `PHOTOS` | every photo, with a hash of what it holds | What is kept when it is first shown |

## Files

| Path | What |
|---|---|
| `site/templates/sw.js` | The service worker, as a template with three places the build fills |
| `sw.js` in the output folder | The worker as it is published, at the top of the site |
| `site/static/offline.js` | Registers the worker, reloads a page that was shown from an older copy, and has the first page's photos kept |
| `tools/build_site.py` | `Site.worker` lists the files and makes the version |
| `tests/test_build_site.py` | The worker's lists against the built tree, its version across builds, and the address each page registers |

## Pitfalls

- **The worker stands at the top of the site, not in `static/`.** A worker answers only for the folder it is in and the folders under it. So the build writes it, and it is not a static file.
- **`FILES` must match the built tree.** A file that is listed and missing makes the install fail, and then nothing is kept. A file that is missing from the list needs a connection. `test_the_service_workers_file_list_matches_the_built_tree` compares the two.
- **A page is listed by its folder's address,** `sv/artsoppa/`, because that is what a link names. A request for `sv/artsoppa/index.html`, or without the last `/`, is not in the copy and goes to the network.
- **`404.html` is in the copy, but the worker never shows it for an address that leads nowhere.** It is in `FILES` because every page is. The worker passes such an address on to the network. So with a connection the reader gets the page from GitHub Pages, and without one the browser's own error.
- **The version must change when a file in `FILES` or the worker's template does, and only then.** A version that stays the same leaves readers with the old site. One that changes with every build makes every reader fetch the site again after every merge. `test_the_service_worker_changes_when_the_site_does` holds both.
- **A changed photo changes `sw.js`, though not the version.** The browser installs it as a new worker, which fetches every file in `FILES` again into the copy it has, and the open page reloads once. Only the photo needed fetching: backlog item 008.
- **The first visit fetches every page of every language,** and a reader uses one. What is fetched grows with the recipes times the languages: backlog item 007. Fetching fewer pages, or every photo, changes ADR 0011.
- **A request is matched without its query,** so a link that a message app added `?something` to still opens from the copy. A page must therefore never depend on a query.
- **Nothing tests the worker or `offline.js` but a browser.** Check them when you change either, or `Site.worker`: [Preview the site](../guides/preview-the-site.md#7-check-offline-use-and-print).
- **A preview on `localhost` is kept too.** After a build the page you reload shows the old site for a moment and then reloads itself. A reader of the published site sees the same after a merge.
- **A page that is open keeps the scripts it loaded.** After the new worker takes over it reloads, so the old script and the new [data file](build-script.md#the-data-file) meet only for that moment.
- **The reload happens once for each new worker.** `offline.js` reloads only a page that an older worker was serving, so the first visit is not reloaded. A change that makes the worker differ on every request would reload without end.
- **The worker must not answer for another site on the same host.** It leaves every address outside its own folder alone, and deletes only caches whose names start with its own address.
