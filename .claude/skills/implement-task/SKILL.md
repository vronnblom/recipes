---
name: implement-task
description: Planned tier - implement the next workstage of a planned task (plans/NNN-slug/plan.md) in this session, append its log.md entry and open its pull request. One workstage per session. Use for "implement task 3", "next workstage", or when the session start says /implement-task. Planning is /plan-task; the final review is /review-task.
argument-hint: "<task number>"
---

# Implement the next workstage

Input: `$ARGUMENTS`, the task's number. Read first: the task's `plan.md`, its `log.md` (especially "Notes for the next workstage"), and "The planned tier" in [plans/README.md](../../../plans/README.md).

## Procedure

1. **Pick the workstage:** the first row in Workstages that is Not started, or the one In progress. Do only that one.
2. **Tests first.** Write the tests its section names, and see them fail.
3. **Implement it** within its scope. Update the docs at each fact's home in the same change. Don't edit `plan.md` beyond the workstage's row.
   - **If the plan turns out wrong**, add a dated entry under Amendments with the reason.
   - **If a decision changes**, write an ADR.
4. **Check:** run `python3 tools/docs_check.py --strict`, the tests and the project's own checks.
5. **Append the log entry** to `log.md` from [the template](../../../plans/templates/log.md): PR, Landed, Deviations, Notes for the next workstage, Follow-ups. Never edit an earlier entry.
6. **Update the records:**
   - set the workstage row to In review, with its PR;
   - set the task's row in [status.md](../../../docs/roadmap/status.md) to `In progress (WS k/N)` (`In review` after the last workstage merges);
   - keep the Notes cell short.
7. **Open the pull request.** Its description follows the PR template and its Definition of Done.
8. **End** by telling the user the next prompt: `/implement-task <n>`, or `/review-task <n>` after the last workstage.

## Done when

- [ ] One workstage is implemented, with its tests and docs, and its pull request is open.
- [ ] `log.md` has its entry, and the Workstages row and status row are updated.
- [ ] All checks pass.
