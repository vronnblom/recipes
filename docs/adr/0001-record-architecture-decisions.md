# 0001. Record decisions as short, immutable, numbered ADRs

- **Status:** Accepted
- **Date:** 2026-11-06
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

The seven repositories this template draws on kept their decisions in three ways.

**Short, numbered ADRs with a linked index** (hetzner-server, forensic-scripts). These held up best. A reader could find the current decision in one file.

**Free prose in long files** (gondor's agent file, rome's contract pages, evidenceos's status page). These drifted. Decisions were restated in several places with "[superseded by …]" notes inline, so a reader had to replay a history to learn what is true now.

**ADRs with mutable status lines.** Where ADRs existed but their status line could change freely ("Accepted; amended by 0037, 0048"), the line turned into a changelog. ADR files gained `Extension` sections that changed the decision without a new number.

## Decision

- Decisions are recorded as ADRs in `docs/adr/`, one decision per file, numbered from 0001 without gaps, from [template.md](template.md).
- The fields are Status, Date, Deciders and Supersedes. The sections are Context, Decision and Consequences, in that order, then an optional Alternatives section and dated Addendum sections.
- Status is Proposed, Accepted, Withdrawn or `Superseded by [NNNN](…)`. An ADR stays Proposed until its Deciders accept it.
- An Accepted ADR is never rewritten. A changed decision gets a new ADR that supersedes the old one and restates what still holds. An addendum may only clarify.
- The index in [README.md](README.md) lists every ADR with its title and its exact status.
- `tools/docs_check.py` checks the form, the numbering, mutual supersession and the index ([ADR 0002](0002-documentation-system.md)). The guard hook asks before an edit to an Accepted ADR that touches more than its Status line ([ADR 0003](0003-agent-instructions.md)).

## Consequences

- **Easier:** the current decision on any question is one file, found from the index. The history is the chain of Supersedes links, and nobody has to write it into the text.
- **Harder:** a small change to a decision costs a new ADR. That cost is deliberate.
- **Must change together from now on:** the ADR file and its index row. `scaffold.py` writes both.
- **What a later change could accidentally break:**
  - an "amended by" status, or a status written as a sentence, fails the check;
  - so does an ADR added without its index row.
