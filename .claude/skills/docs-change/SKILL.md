---
name: docs-change
description: Change the documentation on its own (a page in docs/, README.md, CONTRIBUTING.md, an agent file or a skill), with no code change. Use when fixing, moving, splitting or rewriting docs, renaming a heading, removing a duplicate, or checking that a page is still true. For a decision use /adr; for docs that go with code, update them in the same change as the code.
argument-hint: "<page or topic>"
---

# Change the docs

Input: `$ARGUMENTS`. Read first: [doc-style](../../../docs/conventions/doc-style.md) and [Which page owns what](../../../CONTRIBUTING.md#which-page-owns-what).

## Procedure

1. **Find the home.** Decide which page owns each fact you touch.
   - If the fact is written in more than one place, keep it at its home.
   - Everywhere else, replace the copy with one sentence and a link.
2. **Check it against the code**, not against memory or another page. Read the code that the page describes.
3. **Write in the house voice**, with the [glossary](../../../docs/glossary.md) terms. Leave out history ("since…", "was…") in normative text.
4. **Renaming a heading?** First search for its `#slug` and for its name in quotes, across the whole repository. Update every pointer.
5. **Moving or adding a page?**
   - Update its folder's index and, for a new folder, [docs/README.md](../../../docs/README.md).
   - Update the pointers in non-Markdown files too: comments, workflows and settings.
6. **Agent files stay pointers.** A rule gets one line there, plus a link to the page that owns it.
7. **Pages that state the same fact:** run the `docs-consistency-reviewer` agent on what you changed.
8. **Check:** run `python3 tools/docs_check.py --strict`. If you re-read a page with a `last_reviewed` line against the code, update its date.
9. **Commit** with the subject `docs: <what changed>`.

## Done when

- [ ] Each changed fact is stated once, at its home, and linked from everywhere else.
- [ ] `docs_check.py --strict` passes.
- [ ] Your final message lists the pages changed, and any page you suspect is stale but did not fix.
