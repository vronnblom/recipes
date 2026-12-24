---
name: check
description: Run every check this repository has and explain any failure. Use before committing or pushing, when asked to "run the checks/tests/CI locally", or after the Stop hook blocked and you want the full output.
---

# Run the checks

Read first: Checks in [AGENTS.md](../../../AGENTS.md#checks). It is the home of the list of commands. Step 1 repeats them for the eye: where the two differ, AGENTS.md is right, and this file is corrected.

## Procedure

1. **Run each command** listed under Checks in AGENTS.md, from the repository root:
   - `python3 tools/docs_check.py --strict`;
   - `python3 tools/recipe_check.py`;
   - `python3 -m unittest discover -s tests`;
   - `node --test tests/js/*.test.js`.

   A change to `android/`, to a table of cases, to the shopping list's script, or to what a picture of a screen shows, has the application's own check too, which the same section names.
2. **For each failure**, quote the failing lines. Say what rule they enforce: the docs-checker page lists every check ([docs-checker](../../../docs/components/docs-checker.md#checks)), and a recipe check message ends with its rule's id in the [recipe format](../../../docs/reference/recipe-format.md).
3. **Fix the cause.** Never weaken a check to make it pass:
   - no wider `scan.exclude`;
   - no higher budget;
   - no skipped test.

   If a check is wrong, say so and propose the change to its rule.
4. **Re-run** until everything passes. If something cannot pass here, say what is missing (a tool, network, hardware).

## Done when

- [ ] Every command has passed, or each one that still fails is reported with its output and the reason.
