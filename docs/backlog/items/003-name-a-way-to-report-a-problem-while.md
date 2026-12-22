# 003. Name a way to report a problem while the repository is private

- **Status:** Done
- **Closed:** 2026-12-22
- **Opened:** 2026-12-21

[SECURITY.md](../../../SECURITY.md#reporting-a-problem) tells a reader to report a vulnerability on the repository's Security tab. The repository may be private ([ADR 0005](../../adr/0005-publish-from-a-public-repository-to-a-public.md)), and then a reader of the site cannot open that tab. It was found by the consistency review of the addendum to ADR 0005. Whether GitHub offers private reporting on a private repository was not checked.

The owner has to choose the route, because it names a contact.

**What would close it:** SECURITY.md names a way to report a problem that works for someone without access to the repository, or says that reporting is for people who have access. The check is a read of the page.

**Done on 2026-12-22:** the owner chose that reporting is for people who have access to the repository. SECURITY.md says so, and that they tell the owner privately and never report a vulnerability in a public issue. It names no route for anyone else, and no contact. The Security tab is no longer named: the repository was public on that day with GitHub's private vulnerability reporting switched off, so the route did not exist. Test: `python3 tools/docs_check.py --strict`, and a read of the page.
