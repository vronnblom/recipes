# Stable ids

- **Standard:** every record that others cite has a number. The number is never changed or reused, and citations use it, never a section number or a page position.
- **Older forms:** citations by section number, such as "CONTRIBUTING §3". Replace each with the id of what it meant.
- **Lives in:** `tools/docs_check.py`, which fails on a citation of an id that is not defined, and `tools/scaffold.py`, which hands out the numbers.
- **Adopted:** 2026-11-06, ADR 0002.

## The ids

| Id | Example | Defined in | Numbering |
|---|---|---|---|
| ADR | `ADR 0002` | its file name in `docs/adr/` | `0001` up, no gaps |
| Backlog item | `backlog item 001` | its file name in `docs/backlog/items/` | `001` up, no gaps |
| Principle | `P-2` | a `## P-2. Title` heading in [principles.md](../reference/principles.md) | `1` up |
| Definition of Done item | `DOD-3` | a `- **DOD-3 …**` item in [CONTRIBUTING.md](../../CONTRIBUTING.md#definition-of-done) | `1` up |
| Recipe format rule | `RF-3` | a `- **RF-3.** …` item in [recipe-format.md](../reference/recipe-format.md) | `1` up |
| Application data rule | `AD-3` | a `- **AD-3.** …` item in [application-data.md](../reference/application-data.md) | `1` up |
| Task | `task 004` | its row in [status.md](../roadmap/status.md) and its `plans/004-slug/` folder | `001` up |

A withdrawn record keeps its number, so the number is never handed out again. Add a new kind of id as `[[ids]]` entries in `tools/docs_check.toml` ([docs-checker](../components/docs-checker.md#settings)).
