# Commit messages

- **Standard:** `area: lowercase summary of what changed`. The body explains why, and what was observed.
- **Older forms:** none yet.
- **Lives in:** review only.
- **Adopted:** 2026-11-06, ADR 0002.

## Subject

- **The area** is the part of the repository the commit changes: `docs`, `adr`, `tools`, `tests`, `claude`, `ci`, `site` for the templates, the stylesheet, the scripts and the site's own texts, `recipes` for a recipe or the catalogue, or `android` for the application's Gradle project. Add new areas here.
- **The summary** is imperative and lower-case, with no full stop, in at most 72 characters. For example: `docs: add troubleshooting for stale anchors`.
- **One subject per commit.** A commit with several fixes gets one `- ` bullet per fix in its body.

## Body

- Wrap at about 72 columns.
- Say why the change was needed and what was observed. Name the ADR, backlog item or issue it carries out.
- Leave out what the diff already shows.
