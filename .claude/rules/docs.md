---
paths:
  - "docs/**"
  - "*.md"
---

# Writing docs

The rules for docs live in [doc-style](../../docs/conventions/doc-style.md) and the [glossary](../../docs/glossary.md). This file only reminds you of them.

- **Find the fact's home first.** Look it up in [Which page owns what](../../CONTRIBUTING.md#which-page-owns-what). Update the home, and anywhere else link to it.
- **Check against the code, not memory.** Every claim you write about behaviour should be read from the code in this session.
- **Headings are link targets.** Before you rename one, search for its `#slug` across the repository.
- **A new page** goes in the folder's index and, for a new folder, in the map ([docs/README.md](../../docs/README.md)).
- **No history in normative text.** Leave out "since task N" and "changed in review". History goes in the CHANGELOG, the ADRs and `log.md`.
- **Never cite a plan or an audit** from a durable page. Cite the ADR or page that holds the outcome.
- **When you're done:** run `python3 tools/docs_check.py --strict`, and say in your final message which pages you changed.
