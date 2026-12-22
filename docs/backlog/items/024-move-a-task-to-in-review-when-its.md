# 024. Move a task to In review when its last workstage merges

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-22

After the last workstage of a planned task merges, the task's row in [status.md](../../roadmap/status.md) still says `In progress (WS k/N)`, and the session-start hook sends the next session to `/implement-task`, where `/review-task` is due. It happened to both planned tasks so far, 001 and 002. Each task review found the row and set it.

The `implement-task` skill has a session set the row to `In review` "after the last workstage merges". No session runs then: the session that implemented the workstage ends when it opens the pull request, and the owner merges it later.

Ways to close it, for whoever takes the item to weigh:

- the last workstage's own pull request sets the row to `In review`, so that the merge makes it true. The row is then early for as long as the pull request is open;
- the session-start hook reads the plan's Workstages table, and names `/review-task` when no row is left to implement;
- the `review-task` skill sets the row first, and the hook's hint says that a task at `WS N-1/N` may be waiting for its review.

**What would close it:** a task whose last workstage has merged is shown by the session-start hook with `/review-task` as its next skill, with no edit by hand between the merge and that session. A test in `tests/test_hooks.py` holds it, or the skills say who sets the row and when.
