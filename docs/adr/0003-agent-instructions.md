# 0003. Agent rules in AGENTS.md, imported by a short CLAUDE.md

- **Status:** Accepted
- **Date:** 2026-11-06
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

The agent files of the seven repositories ranged from a model to a warning:

- **A model.** hetzner-server's CLAUDE.md is 77 lines:
  - a map, the checks and invariants that each link an ADR;
  - a "change together" list and style;
  - a closing "say which docs you changed".
- **Dev logs.** gondor's CLAUDE.md is 122 KB, 92% of it per-feature status, commit hashes and test counts. evidenceos's has a status paragraph of about 5,900 words. Both are loaded into every session and churn on every commit, so their rules get buried and their history goes stale.
- **Agent-only files.** One repository's only agent file was ignored by git, though committed docs pointed to it (midas). Another had rules only Claude Code could read (osint).
- **A shared base.** forensic-scripts keeps the shared rules in AGENTS.md, which other agents read, and a CLAUDE.md that imports it with `@AGENTS.md` and adds only what is specific to Claude Code.

What agents miss most often is cross-file coupling ("a new X needs Y and Z") and the checks to run. Hooks that run the checks themselves (hetzner-server, osint, evidenceos, forensic-scripts) catch what the rules alone miss. They must be bounded so they never loop, and they must never be routed around.

## Decision

- [AGENTS.md](../../AGENTS.md) holds the rules every agent follows: Map, Checks, Invariants (each with its principle and ADR), Change together, Docs and ADRs, and Style. It stays within 120 lines.
- [CLAUDE.md](../../CLAUDE.md) starts with `@AGENTS.md` and adds only the hooks, rules, skills and session notes of Claude Code. It stays within 60 lines.
- A subfolder that needs its own notes gets a nested `CLAUDE.md` of the same shape. The checker reads its line budget from `tools/docs_check.toml`.
- Agent files hold no status, progress or history (P-4). Status lives in [status.md](../roadmap/status.md), and the session-start hook prints it. History lives in the task log, the ADRs and the CHANGELOG. `tools/docs_check.py` fails on a Status, Progress, History, Changelog or Recent changes heading in an agent file, and on a file over its budget.
- `.claude/` is committed. It holds:
  - path-scoped rules of at most 60 lines that point to the page owning each rule;
  - skills in the shape trigger description → "read X first" → numbered procedure → Done when, at most 80 lines each;
  - hooks:
    - session start prints the active tasks and the next skill;
    - the guard refuses force pushes, pushes to `main`, `--no-verify` and `git add -f`, and asks before an edit to an Accepted ADR's body;
    - after an edit, the edited page is checked;
    - before stopping, a bounded full check runs.
- The hooks are guardrails, not a security boundary ([SECURITY.md](../../SECURITY.md)).

## Consequences

- **Easier:**
  - Every agent reads the same rules.
  - Claude Code sessions start with the next step printed.
  - The always-loaded context stays small.
- **Harder:** a gotcha cannot go into the agent file "so the agent sees it". It goes in its component's Pitfalls section or, better, in a test.
- **Must change together from now on:** a new hook or skill and its row in [.claude/README.md](../../.claude/README.md), which a coverage rule checks.
- **What a later change could accidentally break:**
  - Adding a "Current status" section to an agent file, which fails the check.
  - Raising a budget to fit a log instead of moving the log out.
  - Making the Stop hook block without a limit.
