# Contributing

This page is for anyone changing the repository, person or agent. The rules agents load every session are in [AGENTS.md](AGENTS.md). This page holds the workflow, the ownership table and the Definition of Done.

## Workflow

1. Work on a branch. Never commit to `main` or push to it, never force-push, and never skip hooks.
2. Pick the tier ([ADR 0004](docs/adr/0004-work-tiers.md)):
   - a small change needs only the Definition of Done below;
   - planned work starts with `python3 tools/scaffold.py task <slug> "Title"` and follows [plans/README.md](plans/README.md).
3. Keep each change focused. Docs and code change in the same commit.
4. Run the checks in [AGENTS.md](AGENTS.md#checks), then open a pull request. The [PR template](.github/pull_request_template.md) repeats the Definition of Done as a checklist.

## Which page owns what

Each fact has one home. Update the home, and link to it from everywhere else.

| You change | Update |
|---|---|
| Something a user types or sees | The guide in [docs/guides/](docs/guides/README.md). For a new failure mode, also [troubleshooting](docs/operations/troubleshooting.md). |
| A component's settings, files or pitfalls | Its page in [docs/components/](docs/components/README.md). |
| A top-level file or folder | The [Repo layout](docs/architecture.md#repo-layout) table. |
| How the parts fit together | [docs/architecture.md](docs/architecture.md). |
| A contract: a format, an interface, or a promise to another program | Its page in [docs/reference/](docs/reference/README.md). |
| A word, or the word to avoid | The [glossary](docs/glossary.md). |
| How to write docs or commits | The rule in [docs/conventions/](docs/conventions/README.md). |
| A decision between alternatives | A new ADR in [docs/adr/](docs/adr/README.md). |
| Open work that is not planned yet | A backlog item in [docs/backlog/](docs/backlog/README.md). |
| The status of a planned task | [status.md](docs/roadmap/status.md). |
| What a release changed, for its users | [CHANGELOG.md](CHANGELOG.md). |
| A rule every agent must follow | [AGENTS.md](AGENTS.md), one line linking to the rule's home. |

The checker cannot tell whether the words are still true. Read the page you touch against the code.

## Definition of Done

Each item has a stable id. The PR template and the review templates cite these ids.

- **DOD-1 Checks pass.** Every command under Checks in [AGENTS.md](AGENTS.md#checks) passes: the docs check, the recipe check, the tests and the Node tests. A change to `android/`, to a table of cases that the Kotlin reads, to the shopping list's script, or to what a picture of a screen shows also passes the application's own check, which the same section names.
- **DOD-2 Docs are updated at the fact's home**, in the same change. Otherwise the PR says why no docs were needed.
- **DOD-3 Decisions are recorded.** An ADR is added or superseded, or the PR says the change makes no decision.
- **DOD-4 Tests come with the change.** A bug fix starts with a test that fails on the old code.
- **DOD-5 The CHANGELOG has an entry** under Unreleased for any change a user notices. The [CHANGELOG](CHANGELOG.md) says what needs none, such as a new recipe.
- **DOD-6 Records are moved.** Status, backlog items and plan rows reflect the change.
- **DOD-7 Agent files are still true.** The Map, Checks and Change together sections of [AGENTS.md](AGENTS.md) match the repository.

## Commits

Follow the [commit message rule](docs/conventions/commit-messages.md).
