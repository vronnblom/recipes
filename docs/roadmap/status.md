# Status

The status of every planned task, in one table. This is the only place a task's status is written. Agent files, logs and reviews don't repeat it. The session-start hook reads this table and prints each active task with the skill to run next. Work that is not planned yet is in the [backlog](../backlog/backlog.md).

## Tasks

| Task | Title | Status | Plan | Notes |
|---|---|---|---|---|
| 001 | Build the recipe site | Done | [plan](../../plans/001-recipe-site/plan.md) | Second review, 2026-12-22: Passed with follow-ups, which are done. |
| 002 | Show the energy and the nutrients of a recipe | Done | [plan](../../plans/002-nutrients/plan.md) | Review, 2026-12-22: Passed with follow-ups, which are backlog items 019 to 024. |
| 003 | Choose a store and show each item's shelf on the shopping list | Done | [plan](../../plans/003-store-shelves/plan.md) | Review, 2026-12-23: Passed with follow-ups: backlog item 024, and the questions of #37 and #38 that the owner has not answered. |
| 004 | Offer the recipes as an Android application | In progress (WS 11/12) | [plan](../../plans/004-android-app/plan.md) | WS 12 is in review (#52), and raises the version to 1.0.0. After its merge the owner makes the first release and tries it on a phone. Then `/review-task 4` records the trial. |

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
| Whether the owner registers with Google's developer verification, or leads readers through the phone's own switch ([ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md)) | The owner, on the day the rule reaches a downloaded file where the readers are. Google's pages were last read on 2026-12-24: the rule then covered applications from seven stores in four countries, was to reach every way of installing in 2027 with no day named, and did not yet cover a file that a reader downloads. |
