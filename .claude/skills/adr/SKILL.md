---
name: adr
description: Record a new decision or supersede an existing one in docs/adr/. Use when a change chooses between real alternatives that later changes must respect (a component, dependency, format, contract, secret, trust boundary, an invariant or its exception), when implementation must deviate from an Accepted ADR, or when asked for an ADR. For a docs-only change use /docs-change.
argument-hint: "\"<the decision, in a few words>\""
---

# Record a decision

Input: `$ARGUMENTS`, the decision's title. Read first: [the ADR README](../../../docs/adr/README.md) for the rules and [ADR 0001](../../../docs/adr/0001-record-architecture-decisions.md) for the reasons.

## Procedure

1. **Is it a decision?** Check it against "When to write one" in the ADR README. If it is a bug fix, a refactor or a decision about one backlog item, stop and say so.
2. **Find what it touches.** Search the ADR index for decisions on the same question. If one exists, this ADR supersedes it.
3. **Create it:** `python3 tools/scaffold.py adr "<title>"`. The title says what was decided, in at most 80 characters.
4. **Write it:**
   - **Context:** the forces, the alternatives and why each falls short.
   - **Decision:** rules a later change can be checked against.
   - **Consequences:** what gets easier and harder, what must change together, and what a later change could accidentally break.
   - **Deciders:** the people who accept it.
5. **If it supersedes an older ADR**, list that ADR under Supersedes. Leave the old one alone until the new one is Accepted. Then change only its Status line to `Superseded by [NNNN](…)`, and its index row to match.
6. **Carry it into the docs.**
   - Update the pages the decision changes, at each fact's home.
   - Move its row out of "Decisions pending" in [status.md](../../../docs/roadmap/status.md), if it has one.
   - Run the `docs-consistency-reviewer` agent on the decision.
7. **Check:** run `python3 tools/docs_check.py --strict`.
8. **Commit** the ADR together with the change it records, with the subject `adr: <title in lower case>`.

## Done when

- [ ] The ADR exists, is Proposed (or Accepted by its Deciders), and its index row matches it.
- [ ] Every page that states the decided fact agrees with it.
- [ ] `docs_check.py --strict` passes.
- [ ] Your final message names the ADR, says whether it supersedes one, and says who must accept it.
