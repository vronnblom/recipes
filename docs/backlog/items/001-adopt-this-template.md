# 001. Adopt this template

- **Status:** Done
- **Closed:** 2026-12-19
- **Opened:** 2026-11-06

This repository was started from a documentation template. Its placeholders (`<project>`, `<owner>`, the LICENSE TODO) and ADRs 0001–0004 described the template, not this project.

**What would close it:** every step of the template's adoption guide is done, `python3 tools/docs_check.py --strict` passes, and the adoption is the first CHANGELOG entry.

**Done on 2026-12-19:** the placeholders are replaced, ADRs 0001–0004 are kept with the repository's owner as their Deciders, and the adoption guide is removed because it no longer applies. No coverage rule was added: there is nothing of the project's own to cover yet. Test: `python3 tools/docs_check.py --strict`.
