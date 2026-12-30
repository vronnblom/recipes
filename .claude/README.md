# Claude Code setup

What is in `.claude/`, and how to keep it true. The rules the agent follows are in [AGENTS.md](../AGENTS.md), and the Claude-specific notes are in [CLAUDE.md](../CLAUDE.md). Why it is built this way is recorded in [ADR 0003](../docs/adr/0003-agent-instructions.md). Every hook and skill must be named on this page; `tools/docs_check.py` fails when one is not.

## Hooks

The hooks are configured in `settings.json`. They are Python standard library only, and they share `hooklib.py`, which reuses the checker's Markdown parser.

| Hook | Event | Does |
|---|---|---|
| `session_start.py` | SessionStart | Prints the branch, each active task in [status.md](../docs/roadmap/status.md) with its next skill, the Proposed ADRs, and the count of open backlog items |
| `guard.py` | PreToolUse (Bash, Edit, Write, MultiEdit) | Denies force pushes, pushes to `main` or `master` (also `HEAD` while on them, and `--all` or `--mirror`), `--no-verify` and `git add -f`, including git behind `VAR=x`, `env`, `bash -c` or `bash -lc`, chains and one command per line. Applies an edit to a settled ADR in memory and asks when the result differs in more than its Status line. |
| `post_edit.py` | PostToolUse (Edit, Write, MultiEdit) | Runs `docs_check.py --files` on an edited `.md` page; problems go back to Claude at once |
| `stop_check.py` | Stop | Runs `docs_check.py --strict`, `recipe_check.py`, the tests and the Node tests of the site's scripts, as CI does, when the tree differs from the last green run. It blocks with the output at most 3 stops in a row, even when the tree changes in between. Without Node it says that the Node tests did not run, and does not block for it. Its state is in the git directory, so it works in a worktree. |
| `hooklib.py` | — | Shared helpers: project root, hook input, importing the checker |

The guard is a guardrail, not a security boundary ([SECURITY.md](../SECURITY.md)). When a hook blocks, fix the cause. Never route around it, and never edit `settings.json` to get past it.

## Rules

Path-scoped rules load when Claude works on matching files. Each is at most 60 lines and points at the page that owns its rule, instead of restating that page.

| Rule | Paths |
|---|---|
| `rules/docs.md` | `docs/**`, `*.md` |
| `rules/adr.md` | `docs/adr/**` |
| `rules/agent-files.md` | `AGENTS.md`, `CLAUDE.md`, `**/CLAUDE.md`, `.claude/**` |
| `rules/android.md` | `android/**` |

## Skills

Every skill has the same shape, in at most 80 lines:
- a description that names its triggers and the sibling skill to use instead;
- "Read first";
- a numbered Procedure;
- a Done when list.

| Skill | Use when |
|---|---|
| `adr` | Recording or superseding a decision |
| `docs-change` | Changing docs with no code change: fixing, moving or splitting a page |
| `backlog-item` | Working one backlog item to done |
| `check` | Running the checks and explaining failures |
| `add-recipe` | Adding a recipe from a photo, typed text or a link, with its pull request ([Add a recipe](../docs/guides/add-a-recipe.md)) |
| `find-shelves` | Looking up ingredients' shelves on the site of a store of S Group that the catalogue has, and placing them in its walk ([Look a shelf up on the store's site](../docs/guides/add-a-recipe.md#look-a-shelf-up-on-the-stores-site)) |
| `plan-task` | Planned tier: writing a task's plan |
| `implement-task` | Planned tier: implementing the next workstage |
| `review-task` | Planned tier: reviewing a task after its last workstage |

## Agents

| Agent | Does |
|---|---|
| `agents/docs-consistency-reviewer.md` | Read-only. Given a change, finds every page that states the same fact, and reports contradictions, stale references and missing updates. |

## Keeping this current

- **A new hook:**
  1. add the script under `hooks/`;
  2. register it in `settings.json`;
  3. add a row above;
  4. add a test in `tests/test_hooks.py`.
- **A new skill:** add `skills/<name>/SKILL.md` and a row above. Mention it in [CLAUDE.md](../CLAUDE.md) only if a session needs it every time.
- **A changed status value:** update the Status values section of [status.md](../docs/roadmap/status.md), `tools/docs_check.toml`, the `NEXT` mapping in `session_start.py`, and the task skills.
- `settings.local.json` is for your own machine and is ignored by git.
- `worktrees/` holds the git worktree of a subagent that works in isolation, while it runs. Git ignores it, and so do the checks.
