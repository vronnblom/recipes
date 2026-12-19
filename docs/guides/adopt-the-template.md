# Adopt the template

Start a repository from this template, or bring its parts into one you already have.

## 1. Copy it

Make the new repository from this one with GitHub's **Use this template**, or copy the files.

For an existing repository, copy these:
- `tools/`, `tests/`, `.claude/` and `.github/`;
- the parts of `docs/` you want.

Then merge the root files by hand.

## 2. Replace the placeholders

Search for these, and replace each one:

```bash
grep -rn -e '<project>' -e '<owner>' -e '<Project>' -e 'TODO' --exclude-dir=.git .
```

- **[AGENTS.md](../../AGENTS.md):** the first paragraph, and your build and test commands under Checks.
- **[README.md](../../README.md):** all of it. Keep a pointer to `docs/README.md`.
- **[LICENSE](../../LICENSE) and [SECURITY.md](../../SECURITY.md):** your licence, contact and policy.
- **[architecture.md](../architecture.md):** your components and data flow. Keep the Repo layout section.
- **[glossary.md](../glossary.md):** your project's terms, and the words to avoid.

## 3. Keep or drop the optional modules

Each module is a folder. When the folder is gone, the checker skips its checks.

| Module | To drop it |
|---|---|
| Backlog | Delete `docs/backlog/`, then its rows in [docs/README.md](../README.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md#which-page-owns-what), and the `backlog-item` skill. |
| Contract pages | Delete `docs/reference/`, then its rows, the principle ids (the `[[ids]]` entry named principle in `tools/docs_check.toml`) and the `P-n` citations in [AGENTS.md](../../AGENTS.md#invariants). |
| Planned work (tier 2) | Delete `plans/` and `docs/roadmap/`, then the three task skills and their lines in [CLAUDE.md](../../CLAUDE.md). |

## 4. Rewrite ADRs 0001–0004 for your project

They record the template's own decisions.
- To keep a decision, keep its ADR and change its Deciders line to your people.
- To reject one, mark it Withdrawn, or supersede it with your own.
- Keep the numbers. Numbers are never reused.

## 5. Add your project's coverage rules

Settings, routes, commands and scripts that must be documented each get a rule ([Add a check](add-a-check.md)).

## 6. Run the checks

```bash
python3 tools/docs_check.py --strict
```

```bash
python3 -m unittest discover -s tests
```

Fix every problem it reports. Then record the adoption as the first entry under Unreleased in [CHANGELOG.md](../../CHANGELOG.md).
