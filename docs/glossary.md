# Glossary

The words this repository uses, and the words it avoids. Use a term exactly as it appears here. `tools/docs_check.py` fails on a word in the Never say column when it appears in prose outside code. Add your project's own terms when you adopt the template.

| Term | Meaning | Never say |
|---|---|---|
| ADR | An architecture decision record: one decision, its context and its consequences, in `docs/adr/`. It is never rewritten, only superseded. | decision doc, design doc |
| agent file | `AGENTS.md`, `CLAUDE.md`, or a nested `CLAUDE.md` in a subfolder. It holds the rules and pointers an agent needs every session. | prompt file |
| backlog item | One piece of open work, in its own file in `docs/backlog/items/`, with a number that never changes. | ticket |
| contract page | A page in `docs/reference/` that other code or people rely on. It has a Status line, and RFC 2119 keywords mark what is required. | — |
| Definition of Done | The checklist a change must meet, items `DOD-1`… in [CONTRIBUTING.md](../CONTRIBUTING.md#definition-of-done). | — |
| home | The one page that owns a fact. Every other page links to it. | — |
| principle | A numbered rule (`P-1`…) in [principles.md](reference/principles.md). Code and docs cite it by its id. | — |
| process record | A plan, log, review or audit. It records how work went, not what is true now. | — |
| status table | The task table in [status.md](roadmap/status.md). It is the only place a task's status is written. | — |
| tier | How much process a piece of work gets: core, planned or staged ([ADR 0004](adr/0004-work-tiers.md)). | — |
| workstage | One reviewable part of a planned task. It has one session and one pull request. | — |
