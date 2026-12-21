# 006. Keep the tests green while a subagent worktree is in the repository

- **Status:** Done
- **Closed:** 2026-12-21
- **Opened:** 2026-12-21

Claude Code gives a subagent that works in isolation a git worktree of its own, under `.claude/worktrees/` in the repository's folder. While one exists, `python3 -m unittest discover -s tests` fails, and so the Stop hook blocks. It was found while three subagents tried the `add-recipe` skill, each in a worktree: 50 of 74 tests failed while the worktrees were there.

`Fixture` in `tests/support.py` copies the whole folder and leaves out only `.git` and `__pycache__`. A worktree loses its `.git` file in the copy, so it arrives as a plain folder with a second set of docs and tests in it. The [docs checker](../../components/docs-checker.md) then reads those pages as the repository's own, and fails on them. In the repository itself it does not: git lists a worktree as one untracked folder, and the checker never looks inside.

`.gitignore` does not name `.claude/worktrees/`, so `git status` shows the folder, and a careless `git add` would commit a second repository.

**What would close it:** the tests pass with a worktree under `.claude/worktrees/`, and `git status` does not show that folder. A test in `tests/test_hooks.py` or `tests/test_docs_check.py` makes such a folder in the copy and shows that the checks ignore it.

**Done on 2026-12-21:** `.gitignore` names `/.claude/worktrees/`. The docs checker reads no ignored file, so the copy the tests make passes with a worktree in it, and `git status` no longer shows the folder. Test: `test_a_subagent_worktree_is_not_read` in `tests/test_docs_check.py`.
