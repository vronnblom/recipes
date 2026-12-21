---
name: backlog-item
description: Work one backlog item (docs/backlog/items/NNN-*.md) to done. Read it, write a test that fails on the old code, fix, run the checks and close the item in its house form. Use for "do backlog item 12" or "fix item 7". An item big enough to need a plan becomes a task instead (/plan-task).
argument-hint: "<item number>"
---

# Work a backlog item

Input: `$ARGUMENTS`, the item's number. Read first: [the backlog README](../../../docs/backlog/README.md).

## Procedure

1. **Read the item** and its "What would close it". If it is Done or Withdrawn, stop and say so.
2. **Too big?** If it spans several pull requests, don't do it here. Propose a task (`python3 tools/scaffold.py task …`) and stop.
3. **Test first.** Write the test that fails on the current code and will pass when the item is done. Run it, and see it fail.
4. **Fix**, keeping to what the item asks. Update the docs at each fact's home in the same change.
5. **A decision** that binds more than this item becomes an ADR (`/adr`), and the item names it.
6. **Check:** run the commands under Checks in [AGENTS.md](../../../AGENTS.md#checks).
7. **Close the item:**
   - set Status to Done and Closed to today's date;
   - append `**Done on YYYY-MM-DD:** what changed. Test: <test name>.`;
   - set the index row in [backlog.md](../../../docs/backlog/backlog.md) to Done.

   Anything left over becomes a new item, never a note in this one.
8. **CHANGELOG:** if a user notices the change, add an entry under Unreleased.

## Done when

- [ ] A test that failed before passes now, and it is named in the item.
- [ ] The item and its index row both say Done, with the date.
- [ ] Every command under Checks in AGENTS.md passes.
