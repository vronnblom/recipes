# Status

The status of every planned task, in one table. This is the only place a task's status is written. Agent files, logs and reviews don't repeat it. The session-start hook reads this table and prints each active task with the skill to run next. Work that is not planned yet is in the [backlog](../backlog/backlog.md).

## Tasks

| Task | Title | Status | Plan | Notes |
|---|---|---|---|---|
| 001 | Build the recipe site | In progress (WS 3/5) | [plan](../../plans/001-recipe-site/plan.md) | WS 4, the add-recipe skill, waits on its pull request. D-7 then needs three recipes added with it: a photo, a text and a link from the owner. After that, WS 5. |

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
