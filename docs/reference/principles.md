# Principles

**Status: Stable.**

The principles every change upholds. Code, docs and reviews cite them by id. A change to one is a decision, so it needs an ADR that supersedes the one it names. Add your project's own principles after these, numbered on.

## P-1. One home per fact

Each fact MUST be stated on exactly one page: its home, as listed in [Which page owns what](../../CONTRIBUTING.md#which-page-owns-what). Any other page that needs the fact MUST link to its home and SHOULD NOT restate it. A copy goes stale without anyone noticing ([ADR 0002](../adr/0002-documentation-system.md)).

## P-2. Docs change with the code

A change to behaviour MUST update the docs at the fact's home in the same commit. If the code has to deviate from the docs, the docs MUST be fixed. If the deviation changes a decision, an ADR MUST record it ([ADR 0002](../adr/0002-documentation-system.md)).

## P-3. Decisions are recorded and never rewritten

A choice between real alternatives that later changes must respect MUST be recorded in an ADR. An Accepted ADR MUST NOT be rewritten, except for its Status line and dated addenda that clarify it. A changed decision MUST get a new ADR that supersedes the old one ([ADR 0001](../adr/0001-record-architecture-decisions.md)).

## P-4. Agent files are pointers

Agent files MUST hold only rules and pointers: a map, the checks, the invariants, what to change together, and style. They MUST NOT hold status, progress or history, and they MUST stay within their line budgets ([ADR 0003](../adr/0003-agent-instructions.md)).

## P-5. Citations resolve in a fresh clone

Every citation MUST resolve for someone who has only a fresh clone:
- a committed file MUST NOT link to an ignored path;
- code, comments and durable docs MUST NOT cite a process record (a plan, log, review or audit). They cite the ADR, contract id or page that holds the outcome;
- citations MUST use stable ids, never section numbers ([stable-ids](../conventions/stable-ids.md), [ADR 0002](../adr/0002-documentation-system.md)).

## P-6. Checks over memory

A rule a machine can check SHOULD be checked by `tools/docs_check.py` or a test, in CI and in the hooks. A rule that can't be checked MUST say so where it is stated, so that review knows to look ([ADR 0002](../adr/0002-documentation-system.md)).
