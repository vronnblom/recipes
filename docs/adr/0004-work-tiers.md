# 0004. Three tiers of process, with status in one table

- **Status:** Accepted
- **Date:** 2026-11-06
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

The seven repositories ranged from no process at all to a heavy one.

**The heavy end** (evidenceos) runs every task through four stages, each a fresh session that knows only what is committed:
1. handoff;
2. plan;
3. implement, one workstage at a time;
4. review of each workstage.

A task review and a milestone review follow, the milestone review by two models working in isolation.

Its strongest parts are:
- a status table with fixed values that the session-start hook turns into the next command;
- a `plan.md` frozen after merge apart from its Amendments section;
- an append-only `log.md`.

Its costs are a status page of about 220 KB, a ~5k-word review skill and a narrative copy of the status in the agent file.

**The light end** (hetzner-server, rome) has no plans in the repository, or keeps them in ignored folders. Its plans are lost to the next clone, though committed files still cite them (gondor, rome).

## Decision

Work happens in one of three tiers, described in [plans/README.md](../../plans/README.md).

| Tier | For | Records |
|---|---|---|
| Core | A change that fits in one pull request | The Definition of Done and the PR template |
| Planned | A task that spans several pull requests or sessions | `plans/NNN-slug/plan.md` (frozen after merge, apart from Workstages rows and Amendments), `log.md` (append-only), `review.md`, and a row in [status.md](../roadmap/status.md) |
| Staged | A high-assurance task | Planned, plus a `handoff.md` before planning, a review of each workstage before merge, and an optional milestone review |

- `plans/` is committed. Durable files never cite it (P-5).
- [status.md](../roadmap/status.md) is the only place a task's status is written:
  - the values are fixed;
  - a Notes cell has at most 200 characters;
  - the detail goes in the task's `log.md`.
- The session-start hook prints each active task with the skill to run next.
- Skills cover the planned tier (`/plan-task`, `/implement-task`, `/review-task`). The staged tier's extra stages use templates and the same skills. A project that runs it often adds its own skills.

## Consequences

- **Easier:**
  - Small changes carry no ceremony.
  - Planned work survives between sessions without anyone's memory.
  - The next step is printed at session start.
- **Harder:**
  - A planned task carries three files and a status row.
  - Detail that is tempting to put in the status table has to go in the log.
- **Must change together from now on:** a new status value, which has to change in the Status values section of status.md, `tools/docs_check.toml`, the session-start hook's mapping and the skills that set it.
- **What a later change could accidentally break:**
  - Ignoring `plans/` again, which leaves dangling citations.
  - Editing a merged `plan.md` outside Workstages and Amendments, which loses the record of what was approved.
  - Writing status anywhere but the table.
