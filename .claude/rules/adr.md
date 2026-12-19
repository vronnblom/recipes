---
paths:
  - "docs/adr/**"
---

# ADRs

The rules are in [the ADR README](../../docs/adr/README.md), and the reason for them is in [ADR 0001](../../docs/adr/0001-record-architecture-decisions.md).

- **A new ADR** comes from `python3 tools/scaffold.py adr "Title"` or the `/adr` skill. It starts as Proposed, and only its Deciders accept it.
- **An ADR that is no longer Proposed** gets only two kinds of edit: its Status line, or a typo or link fix. The guard hook asks before anything else.
- **A changed decision** gets a new ADR that lists the old one under Supersedes. Once the new one is Accepted, set the old one's status to `Superseded by [NNNN](…)` and update both index rows.
- **A clarification** that changes nothing decided may be a dated `## Addendum YYYY-MM-DD` at the end.
- **After a decision changes,** run the `docs-consistency-reviewer` agent to find the pages that still state the old decision.
