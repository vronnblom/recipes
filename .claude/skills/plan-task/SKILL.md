---
name: plan-task
description: Planned tier - turn a task into an approved plan split into workstages (plans/NNN-slug/plan.md), settle its open decisions with the owner, and set its status to Planned. Use for "plan task 3", or when the session start shows a task as Not started. Writes no code; implementation is /implement-task.
argument-hint: "<task number>"
---

# Plan a task

Input: `$ARGUMENTS`, the task's number. Read first: "The planned tier" in [plans/README.md](../../../plans/README.md), and the task's row in [status.md](../../../docs/roadmap/status.md).

## Procedure

1. **Find or create the task.**
   - If the task has no row, create it with `python3 tools/scaffold.py task <slug> "Title"`.
   - If it has a `handoff.md` (staged tier), read it first.
2. **Read the spec.** Read the pages, ADRs and code the task touches. Note each claim you checked against the code.
3. **Fill in `plan.md`:**
   - **Goal:** what the task delivers, and why.
   - **Done when:** observable criteria `D-1`…, each with how it is shown.
   - **Workstages:** each one reviewable on its own, with its scope, out-of-scope, files, tests to write first, docs and criteria.
4. **Settle the decisions** with the owner. Ask; don't assume. Each one that binds later changes becomes an ADR (`/adr`). Record the rest under Decisions.
5. **Check:** run `python3 tools/docs_check.py --strict`.
6. **Open a pull request** with the plan. Its merge is the plan's approval.
7. **After merge:**
   - set the task's status to Planned in status.md;
   - set Approved in `plan.md`;
   - from now on, change `plan.md` only in its Workstages rows and Amendments.
8. **End** by telling the user the next prompt: `/implement-task <n>`.

## Done when

- [ ] `plan.md` has a goal, Done when criteria and a Workstages table, every workstage with a section.
- [ ] Every open decision is settled, as an ADR or under Decisions.
- [ ] The status row says Planned once the plan is merged.
