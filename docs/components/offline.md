<!-- last_reviewed: 2026-12-22; review_every: 180 -->
# Offline use

A service worker keeps a copy of the site in the reader's browser, so that the recipes and the [shopping list](shopping-list.md) work without a connection after the first visit ([ADR 0008](../adr/0008-the-shopping-list-lives-in-the-browser-with.md)). It keeps the languages the reader has opened, and no other. What is kept, and how a changed site reaches a reader, was decided in [ADR 0014](../adr/0014-keep-one-language-at-a-time-offline-and.md). The [build script](build-script.md) writes the worker with lists of the site's files. The worker answers only for addresses inside the site, and must never ask another host for anything ([ADR 0005](../adr/0005-publish-from-a-public-repository-to-a-public.md)).

## How it works

```text
a page of a language ──► offline.js registers sw.js, which stands at the top of the site
                                   │
                                   ▼
install:   fetch the static files, the pages of no language, and the languages
           that an older copy holds ──► the copy, named for its version
activate:  delete the older copy, and the kept photos the site no longer has
                                   │
                                   ▼
offline.js tells the worker the page's language, on every page:
    kept already ─────► nothing to do
    not kept ─────────► fetch all of its pages and its data file ──► the copy
                                   │
                                   ▼
each request inside the site:
    a page or a file ──► from the copy; from the network only if the copy lacks it
                         └─ a page, and no connection: the notice
    a photo ──────────► from the kept photos; else from the network, and then kept
```

- **The first visit fetches one language:** the static files and the pages of no language, and then every page and the data file of the language the reader is reading. From then on a page of that language opens from the copy, with or without a connection.
- **The page says which language it is in.** The worker has no page to ask when it installs, so it fetches no new language then. Once it has taken over, `offline.js` sends it the language that the build wrote into the script's own tag. Only a page of a language has that script: the start page sends the reader on to one, and says nothing to the worker.
- **Another language is fetched when a page of it is opened.** Every page tells the worker its language, and the worker fetches it only when the copy lacks it. When a fetch fails on the way, the next page of the language starts it again.
- **A language's index is kept last,** once every other file of the language is. So a copy that has the index has the whole language, and that is how the worker tells. A language that was half fetched has no index, and counts as not kept.
- **Without a connection, a page the copy lacks gets the notice,** `not-kept.html`. The worker answers with it at the page's own address, so a reload with a connection shows the page. A file that is not a page gets no notice, and fails as it would without a worker.
- **A photo is kept when a page first shows it,** on a recipe's page or on an index. So the first visit does not fetch every photo, and a photo that was never shown is missing without a connection. The first page of the first visit is shown before there is a worker, so `offline.js` asks for that page's photos again once the worker has taken over. It asks at once for a photo that has loaded, and for one that is still loading when it has loaded.
- **The copy has one version:** a hash of the files in every list and of the worker's template. The build writes the version into `sw.js`, so a changed site is a changed worker.
- **A browser asks for `sw.js` when a page of the site opens.** When it has changed, the browser installs the new worker, which fetches the site again in the languages the copy holds, and then takes over at once.
- **A page that was shown from the older copy reloads itself once** when the new worker takes over. A reader sees the site as it was for a moment, and then as it is. What they had typed in the search is in the address, their list is in local storage, and the servings they set on a recipe page are in the browser's history entry, so none of it is lost.
- **Each photo has a hash of its own,** and is kept under its address and that hash. A photo that is replaced is fetched again, and the others stay.

Without scripts, in a browser without service workers, or on a page that is not served over https or from `localhost`, there is no copy. The site works as before, and every page needs a connection.

## What is kept

| Kept | When | Where |
|---|---|---|
| The start page, as `./`, and the files in `static/` | At the first visit, and again after each change to the site | The cache `recipes:<address>:site:<version>` |
| `not-kept.html`, the notice | The same | The same |
| `404.html`, where the build writes one | The same | The same. The worker does not answer a wrong address with it: see [Pitfalls](#pitfalls). |
| Every page of a language, as its folder's address: `sv/`, `sv/artsoppa/` | When a page of the language is first opened, and again after each change to the site | The same |
| `<language>/shopping-list.html` and `<language>/shopping-list.json` | With the language's other pages | The same |
| A photo | When a page first shows it | The cache `recipes:<address>:photos`, under the photo's address with `?v=` and its hash |

`<address>` is the address the worker is served at. Every site on a host shares that host's caches, so the names start with this site's own.

The reader's shopping list and their language are not in these caches. They are in local storage: [the stored list](shopping-list.md#the-stored-list).

## Settings

The build fills these into `sw.js`. No file sets them.

| Setting | Default | Meaning |
|---|---|---|
| `VERSION` | a hash of the files in `SHARED` and `LANGUAGES`, and of the worker's template | The version of the copy |
| `SHARED` | every file outside the languages' folders but the photos, `sw.js` and the build's `.build_site` file | What every reader's copy holds, relative to `sw.js` |
| `LANGUAGES` | for each site language's code, every file in the language's folder | What the copy holds once the language is kept |
| `PHOTOS` | every photo, with a hash of what it holds | What is kept when it is first shown |

## Files

| Path | What |
|---|---|
| `site/templates/sw.js` | The service worker, as a template with four places the build fills |
| `sw.js` in the output folder | The worker as it is published, at the top of the site |
| `site/templates/not-kept.html` | The notice for a page that is not kept |
| `site/static/offline.js` | Registers the worker, tells it the page's language, reloads a page that was shown from an older copy, and has the first page's photos kept |
| `tools/build_site.py` | `Site.worker` lists the files and makes the version |
| `tests/test_build_site.py` | The worker's lists against the built tree, its version across builds, the notice, and the address and the language in each page's script tag |

## Pitfalls

- **The worker stands at the top of the site, not in `static/`.** A worker answers only for the folder it is in and the folders under it. So the build writes it, and it is not a static file.
- **The lists must match the built tree.** A file that is listed and missing makes the fetch fail. In `SHARED`, or in a language the copy holds, nothing is then renewed. In a new language, that language is never kept. A file that is in no list needs a connection. `test_the_service_workers_file_list_matches_the_built_tree` holds every file but a photo to exactly one list.
- **The worker fetches a new language only for its own version.** The files on the server may be newer than the copy when a reader opens a language for the first time. So it asks for `sw.js` first. When that has changed it fetches nothing: the new worker takes over, the page reloads, and tells that worker its language.
- **The notice's links are relative, and it is shown at any depth.** The worker writes a `<base>` with the site's address after the page's `<head>` tag, so the template must keep that tag as it is. The page for an address that does not exist builds its links from `address` in `site.toml` instead, which leads away from a preview.
- **A copy from before the languages had lists of their own holds every language,** and goes on holding them. Clearing the browser's data for the site starts it again with one.
- **A page is listed by its folder's address,** `sv/artsoppa/`, because that is what a link names. A request for `sv/artsoppa/index.html`, or without the last `/`, is not in the copy and goes to the network. Without a connection it gets the notice, though the page is kept under its other address.
- **`404.html` is in the copy, but the worker never shows it for an address that leads nowhere.** It is in `SHARED` because every page outside the languages is. The worker passes such an address on to the network. So with a connection the reader gets the page from GitHub Pages, and without one the notice, because the worker can't tell a wrong address from a page it lacks.
- **The version must change when a file in `SHARED` or `LANGUAGES` or the worker's template does, and only then.** A version that stays the same leaves readers with the old site. One that changes with every build makes every reader fetch the site again after every merge. `test_the_service_worker_changes_when_the_site_does` holds both.
- **A changed photo changes `sw.js`, though not the version.** The browser installs it as a new worker, which fetches every file of the copy it has again, in the languages that copy holds, and the open page reloads once. Only the photo needed fetching: backlog item 008.
- **Fetching a language nobody opened, a part of a language, or every photo changes ADR 0014.**
- **The first page's photos are asked for twice, and must not be fetched twice.** The second question is the one `offline.js` asks after the worker has taken over. For a photo that came before the worker, the server answers that the browser's own copy still holds. A photo that started loading after the worker is stored by it. The worker makes the second question wait until the photo is stored, so the server is not asked again.
- **A request is matched without its query,** so a link that a message app added `?something` to still opens from the copy. A page must therefore never depend on a query.
- **Nothing tests the worker or `offline.js` but a browser.** Check them when you change either, or `Site.worker`: [Preview the site](../guides/preview-the-site.md#7-check-offline-use-and-print).
- **A preview on `localhost` is kept too.** After a build the page you reload shows the old site for a moment and then reloads itself. A reader of the published site sees the same after a merge.
- **A page that is open keeps the scripts it loaded.** After the new worker takes over it reloads, so the old script and the new [data file](build-script.md#the-data-file) meet only for that moment.
- **The reload happens once for each new worker.** `offline.js` reloads only a page that an older worker was serving, so the first visit is not reloaded. A change that makes the worker differ on every request would reload without end.
- **The worker must not answer for another site on the same host.** It leaves every address outside its own folder alone, and deletes only caches whose names start with its own address.
