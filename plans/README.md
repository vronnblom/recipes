# Plans

How a planned task gets from idea to merged code, written down so that a fresh session, a new person or another agent can pick it up. `plans/` is committed. It records how the work went. What is true now lives in `docs/`, so code and durable docs never cite a file here (P-5). The tiers were decided in [ADR 0004](../docs/adr/0004-work-tiers.md).

## Tiers

| Tier | Use it for | What you write |
|---|---|---|
| Core | A change that fits one pull request | Nothing here. Use the [Definition of Done](../CONTRIBUTING.md#definition-of-done) and the PR template. |
| Planned | A task over several pull requests or sessions | `NNN-slug/plan.md`, `log.md` and `review.md`, plus a row in [status.md](../docs/roadmap/status.md) |
| Staged | A high-assurance task | Planned, plus `handoff.md` first and a review of each workstage before it merges |

## The planned tier

```text
scaffold task ──► /plan-task ──► /implement-task (one workstage per session) ──► /review-task
 Not started       Planned        In progress (WS k/N)            …               In review ──► Done
```

1. **Create** the task with `python3 tools/scaffold.py task <slug> "Title"`. It writes `plan.md` and `log.md` from [templates/](templates/plan.md) and adds the row to status.md, with the status Not started.
2. **Plan** with `/plan-task <n>`:
   - fill in `plan.md`: the goal, the Done when criteria, and the workstages;
   - settle the open decisions with the owner, and write ADRs for them;
   - merge the plan, then set the status to Planned.

   **A merged `plan.md` is frozen.** After merge, only its Workstages rows and its Amendments section change.
3. **Implement** with `/implement-task <n>`. Each session does one workstage:
   - write the code, tests and docs for that workstage;
   - append one entry to `log.md`, then open the pull request;
   - set the status to In progress (WS k/N).

   **`log.md` is append-only.**
4. **Review** with `/review-task <n>` after the last workstage merges:
   - check every Done when criterion against evidence, and write `review.md` from [the template](templates/review.md);
   - if the review passes, set the status to Done;
   - if it doesn't, add a fix workstage as an amendment.

## The staged tier

It adds two stages to the planned tier:
- **Handoff.** Before planning, a session writes `handoff.md` from [the template](templates/handoff.md). It is a briefing, not a design: the spec pages to read and why, the requirements, what still needs checking, and the decisions to make.
- **Workstage review.** Each workstage's pull request gets a review before merge. The review appends a Review bullet to that workstage's log entry, Approved or Changes needed, and the latest bullet counts.

A milestone review, a review of many tasks together, writes `review.md` in its own `NNN-slug/` folder. It uses the same template, with a section per area reviewed.

## Shared review rules

- **Severity** is High (wrong or misleading, or a broken guarantee), Medium (incomplete) or Low (cosmetic).
- **Verify before recording.** A finding from a subagent or another model is a lead until you have checked it in the code.
- **Small fixes only.** A review fixes what is small and records the rest as findings, with a follow-up backlog item or workstage.
- **Verdicts:**
  - a workstage is Approved or Changes needed;
  - a task is Passed, Passed with follow-ups, or Not passed.

## Layout

`plans/` holds this README, [templates/](templates/plan.md), and one `NNN-slug/` folder per task. The task's number is the one in status.md. `tools/docs_check.py` checks:
- each task folder's name;
- that `plan.md` and `log.md` exist;
- the Workstages table and its status values.
