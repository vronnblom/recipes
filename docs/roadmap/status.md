# Status

The status of every planned task, in one table. This is the only place a task's status is written. Agent files, logs and reviews don't repeat it. The session-start hook reads this table and prints each active task with the skill to run next. Work that is not planned yet is in the [backlog](../backlog/backlog.md).

## Tasks

| Task | Title | Status | Plan | Notes |
|---|---|---|---|---|
| 001 | Build the recipe site | Done | [plan](../../plans/001-recipe-site/plan.md) | Second review, 2026-12-22: Passed with follow-ups, which are done. |
| 002 | Show the energy and the nutrients of a recipe | Done | [plan](../../plans/002-nutrients/plan.md) | Review, 2026-12-22: Passed with follow-ups, which are backlog items 019 to 024. |
| 003 | Choose a store and show each item's shelf on the shopping list | In progress (WS 3/4) | [plan](../../plans/003-store-shelves/plan.md) | WS 4 waits on the owner's walk of the first store. Its site's terms, read on 2026-12-23, don't allow its shelves as a source. |

Create a task with `python3 tools/scaffold.py task <slug> "Title"`, which adds its row here. A Notes cell holds at most 200 characters: a blocker, or what waits on what. The detail goes in the task's `log.md`.

## Status values

| Status | Meaning | Next skill |
|---|---|---|
| Not started | The row exists; there is no approved plan yet | `/plan-task <n>` |
| Planned | `plan.md` is approved and merged | `/implement-task <n>` |
| In progress (WS k/N) | k of N workstages are merged | `/implement-task <n>` |
| In review | Every workstage is merged; the task review is due | `/review-task <n>` |
| Done | The task review passed | — |
| Blocked | Waiting on something the Notes cell names | — |

`tools/docs_check.toml` holds the same list as a regex, and `.claude/hooks/session_start.py` holds the next-skill mapping. Change all three together.

## Decisions pending

Open questions that a task must settle, so each one has an owner. Move a row out of this table when its ADR is written.

| Decision | Settled by |
|---|---|
| Which stores the catalogue starts with. The owner named the first one. The terms of its own website don't allow it as a source of the shelves, so they come from the owner's walk ([ADR 0019](../adr/0019-the-shopping-list-follows-a-chosen-store-s.md)). No ADR follows: the row leaves when the store is entered. | Task 003, WS 4 |
