# repo-draft

A template repository for a documentation strategy that people and coding agents can both keep true. It is built from the strategies of seven earlier repositories. It keeps the patterns that held up and adds checks against the ones that drifted.

Take it as the starting point for a new repository, or copy its parts into an existing one. Nothing here is specific to a language or a product.

## What you get

- **A docs tree with one home per fact.** [docs/README.md](docs/README.md) maps every folder. [CONTRIBUTING.md](CONTRIBUTING.md#which-page-owns-what) says which page owns which kind of fact.
- **Decision records (ADRs)** that are short and numbered without gaps. They are never rewritten, only superseded ([docs/adr/](docs/adr/README.md)).
- **Agent files that stay small.** [AGENTS.md](AGENTS.md) is for every coding agent. [CLAUDE.md](CLAUDE.md) imports it and adds only what is specific to Claude Code. Neither file holds status or history.
- **A docs checker** with no dependencies, [tools/docs_check.py](tools/docs_check.py), and its tests. The same check runs in CI, in the Claude Code hooks and by hand ([docs/components/docs-checker.md](docs/components/docs-checker.md)).
- **Work in tiers.** Small changes need nothing but the Definition of Done. Planned work gets a plan, a log and a review in [plans/](plans/README.md). A heavier staged review is there when you want it ([ADR 0004](docs/adr/0004-work-tiers.md)).
- **Two optional modules:**
  - a backlog with one file per item ([docs/backlog/](docs/backlog/README.md));
  - contract pages with stable ids that code can cite ([docs/reference/](docs/reference/README.md)).
- **Claude Code tooling:** hooks, path-scoped rules, skills and a read-only consistency reviewer ([.claude/README.md](.claude/README.md)). There are also GitHub templates for pull requests and issues.

## Use it

Follow [Adopt the template](docs/guides/adopt-the-template.md). It covers what to replace, what to delete and how to turn modules off.

## Checks

```bash
python3 tools/docs_check.py --strict
```

```bash
python3 -m unittest discover -s tests
```

Both need only Python 3.11 or later and git.

## Where the patterns come from

Each pattern is recorded with its reasons in an ADR. This table names the repository each one was taken from.

| Pattern | Taken from | Recorded in |
|---|---|---|
| One home per fact, with a "which page owns what" table and a "change together" list | hetzner-server | [ADR 0002](docs/adr/0002-documentation-system.md) |
| A checked docs map, rule files with Standard / Older forms / Lives in / Adopted, and one file per backlog item | forensic-scripts | [ADR 0002](docs/adr/0002-documentation-system.md) |
| AGENTS.md shared by every agent, with CLAUDE.md importing it | forensic-scripts | [ADR 0003](docs/adr/0003-agent-instructions.md) |
| A status table the session-start hook reads, a frozen plan with an append-only log, path-scoped rules, and skills with "Done when" | evidenceos | [ADR 0004](docs/adr/0004-work-tiers.md) |
| Contract pages with a Status line, RFC 2119 keywords and stable principle ids | evidenceos, rome | [ADR 0002](docs/adr/0002-documentation-system.md) |
| A docs checker tested by mutations, run from CI and from a Stop hook that blocks a bounded number of times | hetzner-server, osint | [ADR 0002](docs/adr/0002-documentation-system.md) |
| Checks against agent files growing into dev logs, links into ignored folders, and process records cited from code | lessons from gondor, midas, rome, evidenceos | [ADR 0003](docs/adr/0003-agent-instructions.md) |

## Licence

Proprietary, all rights reserved; see [LICENSE](LICENSE). Replace it when you adopt the template.
