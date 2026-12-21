@AGENTS.md

# Claude Code in this repo

[AGENTS.md](AGENTS.md), imported above, holds the rules and checks every agent follows. This file adds only what is particular to Claude Code. The inventory of hooks, rules, skills and agents is in [.claude/README.md](.claude/README.md).

## Hooks

- **Session start:**
  - prints the branch and every active task in [status.md](docs/roadmap/status.md), each with the skill to run next;
  - prints the ADRs still Proposed and the count of open backlog items.
- **Before a command or an edit:**
  - refuses a force push, a push to `main`, `--no-verify` and `git add -f`;
  - asks before an edit to an Accepted ADR that changes more than its Status line.
- **After an edit:** checks the Markdown page you touched and shows any problem at once.
- **Before stopping:**
  - runs the full docs check, the recipe check, the tests and the Node tests when the tree differs from the last green run, and sends you back on failure;
  - after three blocked stops in a row it lets you stop with a warning, so it cannot loop.

Fix the cause a hook names. Never route around a hook, and never edit `.claude/settings.json` to get past one.

## Rules and skills

- Path-scoped rules in `.claude/rules/` load when you work on matching files. Each one is short and points at the page that owns the rule.
- **Skills:**
  - `/adr`: record or supersede a decision.
  - `/docs-change`: a change to docs with no code change.
  - `/backlog-item <n>`: work one backlog item to done.
  - `/check`: run the checks and explain failures.
  - `/add-recipe`: add a recipe from a photo, typed text or a link.
- **Planned work** (tier 2, [plans/README.md](plans/README.md)):
  - `/plan-task <n>` writes the plan;
  - `/implement-task <n>` implements one workstage per session;
  - `/review-task <n>` reviews the whole task.
- The `docs-consistency-reviewer` agent finds pages that contradict a change. Run it after a change to docs or a decision.

## Sessions

Sessions start without memory. Everything that must survive goes into the repository: code, docs, `status.md`, `plans/` and ADRs. End a stage by telling the user the exact prompt for the next session.
