# 007. Fetch one language at a time for offline use

- **Status:** Done
- **Closed:** 2026-12-22
- **Opened:** 2026-12-21

The service worker fetches the whole site but its photos at a reader's first visit, and again after every change to the site: every page in every site language ([offline use](../../components/offline.md#how-it-works)). A reader uses one language, so three quarters of that is never read. With three recipes in four languages it is 32 files and about 200 kB before compression. Each recipe adds four pages and about 30 kB, so a few hundred recipes are over a thousand requests on a phone's connection. An install that fails on one of them keeps nothing and starts again at the next visit. It was seen when the worker's file list was first built.

The worker lists its files in `FILES`, which `Site.worker` in `tools/build_site.py` writes. One way is a list for each language: the worker fetches the static files and the start page at once, and a language's pages when a page of that language first opens. Changing language without a connection would then show only what was opened before, which the page has to say. [ADR 0011](../../adr/0011-keep-every-page-offline-from-the-first-visit.md) decides that the first visit keeps every page in every site language, so this item needs a new ADR that supersedes it.

**What would close it:** an ADR that supersedes ADR 0011 is accepted, a first visit fetches the pages of the language that is read and of no other, the site still opens without a connection in that language, and a reader who changes language without a connection is told what is missing. `test_the_service_workers_file_list_matches_the_built_tree` holds each language's list to the built tree.

**Done on 2026-12-22:** [ADR 0014](../../adr/0014-keep-one-language-at-a-time-offline-and.md) supersedes ADR 0011. The worker has a list of the shared files and one for each language, and keeps a language when a page of it is first opened with a connection. Without a connection, a page that is not kept gets a notice in every site language. Test: `test_the_service_workers_file_list_matches_the_built_tree`.
