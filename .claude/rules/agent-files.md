---
paths:
  - "AGENTS.md"
  - "CLAUDE.md"
  - "**/CLAUDE.md"
  - ".claude/**"
---

# Agent files

Agent files hold rules and pointers, never status or history (P-4, [ADR 0003](../../docs/adr/0003-agent-instructions.md)).

- **`AGENTS.md`** has Map, Checks, Invariants (each with its principle and ADR), Change together, Docs and ADRs, and Style, in at most 120 lines.
- **`CLAUDE.md`** starts with `@AGENTS.md` and adds only what is specific to Claude Code, in at most 60 lines.
- **A new rule** gets one line and a link to the page that owns it. The rule itself is written there, not here.
- **No headed sections for status, progress, history or recent changes.** The checker fails on them.
- **A gotcha** goes in its component page's Pitfalls section, or better, in a test.
- **A hook or skill you add** gets its row in [.claude/README.md](../README.md), which the checker holds to the files.
- **Hooks must be bounded and fail open:**
  - a hook that blocks says what to fix and blocks a bounded number of times;
  - a hook that cannot parse its input allows the call.
