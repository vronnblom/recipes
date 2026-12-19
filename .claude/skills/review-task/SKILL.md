---
name: review-task
description: Planned tier - review all changes of a task after its last workstage is merged. Verify every Done when criterion with evidence, check the changes against the docs and ADRs, write plans/NNN-slug/review.md, and mark the task Done if it passes. Use for "review task 3", or when the session start says /review-task.
argument-hint: "<task number>"
---

# Review a task

Input: `$ARGUMENTS`, the task's number. Read first: the task's `plan.md` and `log.md`, and "Shared review rules" in [plans/README.md](../../../plans/README.md).

## Procedure

1. **Pin the scope.** Find the commits from the plan's merge to the last workstage's merge, and list the files changed.
2. **Verify each Done when criterion** against evidence you produce in this session: a test run, a check, the page and the code read side by side. A criterion without evidence is Not met.
3. **Review the changes** against the docs, the ADRs, [the principles](../../../docs/reference/principles.md) and the [Definition of Done](../../../CONTRIBUTING.md#definition-of-done). Run the `docs-consistency-reviewer` agent on the facts the task changed.
4. **Verify before recording.** A finding from an agent is a lead until you have confirmed it in the code. Give each finding a severity (High, Medium or Low).
5. **Fix small things** on a branch. Record the rest as findings with a follow-up: a backlog item or a fix workstage under the plan's Amendments.
6. **Write `review.md`** from [the template](../../../plans/templates/review.md). The verdict is Passed, Passed with follow-ups, or Not passed.
7. **Update the records:**
   - if it passed, set the status row to Done;
   - if not, keep it In review and add the fix workstage to `plan.md`.

   Add a CHANGELOG entry if users notice the task.
8. **Open the pull request** with the review, and tell the user the next prompt.

## Done when

- [ ] Every criterion has evidence and a result in `review.md`.
- [ ] Every finding is fixed or has a follow-up.
- [ ] The status row matches the verdict, and `docs_check.py --strict` passes.
