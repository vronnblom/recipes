# Audits

Dated reviews of the project as a whole: correctness, security, or conformance to a contract. An audit is frozen once it lands and is never edited. A later audit refers back to it and records what changed. Audits are committed, because a review nobody can read later proves nothing.

Code and durable docs never cite an audit. A finding that changes what is true ends up in a test, an ADR, a contract page or a backlog item, and those are cited instead (P-5).

## File names

`YYYY-MM-DD-kebab-topic.md`, one per review. Add a second review on the same day as `-pass2`.

## Shape

```markdown
# Audit YYYY-MM-DD: <topic>

- **Scope:** the commits, paths or contract reviewed.
- **Method:** how, with which tools, by whom.

## Findings

### F-1 (High): title
What, where (path:line), why it matters, the fix, and the test that now guards it.

## Accepted risks

### A-1 (Low, accepted): title
What it is, and why it is not changed.

## Confirmed correct

Behaviours checked and found right. Each one is a regression anchor with the test that holds it.
```

## Severity

| Severity | Meaning |
|---|---|
| High | Wrong or misleading behaviour, or a broken guarantee |
| Medium | Incomplete or inaccurate, but not misleading |
| Low | Cosmetic, or an edge case |

## Index

| Date | Topic | Findings |
|---|---|---|

None yet.
