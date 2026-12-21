# Task 001 log: Build the recipe site

Append-only: add one entry per workstage at the end, and never edit an earlier one. A correction is a new entry that refers back.

## WS 1: Recipe format, ingredient catalogue and recipe checker (2026-12-21)

- **PR:** [#3](https://github.com/vronnblom/recipes/pull/3)
- **Landed:**
  - The recipe format as a Stable contract page, `docs/reference/recipe-format.md`, with rule ids RF-1 to RF-20. The docs checker fails on an RF id the page does not define, and on a unit in `catalogue/units.toml` that the page does not name.
  - `tools/recipe_check.py` and `tests/test_recipe_check.py`: one planted fault per rule, on a small collection with two site languages. The tests were written first and failed on the missing module. The checker runs in CI and in the Stop hook.
  - `site.toml`, the catalogue (11 store sections, 7 tags, 8 units, 20 ingredients) and three recipes: `artsoppa`, `pannkakor` and `lohikeitto`.
  - D-1 holds on the branch: 38 tests pass on Python 3.11 and 3.13. For D-2, `python3 tools/recipe_check.py` prints `recipe_check: OK (3 recipe(s), 20 ingredient(s))` in the session. CI has not shown it: see the notes.
- **Deviations:**
  - **The recipes are the session's own.** None came with the request, so the session wrote three, as the plan allows. Their `source` is `kind = "own"`.
  - **Unit ids are English** (`tsp`, `tbsp`, `pcs`), like the ingredient ids, with the Nordic abbreviations as the Swedish and Finnish labels. `ml` and `l` were added to the six units the plan names: Russian needs `ml` to show dl in.
  - **What the amendment of 2026-12-21 left to WS 1:**
    - an ingredient line shows the name first (RF-18), so the catalogue holds one name per language;
    - a label is an abbreviation (RF-19);
    - a unit may have `show_as` for a language (RF-7, RF-20), and Russian shows dl as ml. English still shows dl.

    These stay inside ADR 0007, so no ADR was written.
  - **Rules the plan did not list:** a file may hold no key the contract does not name (RF-17), which is what refuses a free-text ingredient name. An ingredient may have no quantity, for "to taste" and "to serve" (RF-15). A photo's name is lower-case ASCII (RF-16).
  - **Files beyond the plan's list:** `tools/docs_check.toml` (the id and coverage rules), `tests/support.py` (a plain temporary tree, split out of the repository copy), `tests/test_docs_check.py`, `tests/test_hooks.py`, `.gitattributes` (photo types are binary), and the places that listed the check commands: `CONTRIBUTING.md`, the PR template and the `check`, `backlog-item` and `implement-task` skills.
  - **The checker's output is not a contract.** It is described on the component page. Nothing reads it but people: the hook and CI use the exit code.
- **Notes for the next workstage:**
  - **CI did not run on this pull request.** The `docs` workflow is disabled in the repository's settings (`disabled_manually` in the GitHub API on 2026-12-21), and no run exists after 08:49 UTC that day. The session left the setting alone. D-2 and D-4 need the owner to enable it under Actions.
  - **Before WS 2 starts,** the owner sets Pages to deploy from GitHub Actions. On 2026-12-21 the GitHub API showed Pages off. The repository may stay private: the owner asked for that the same day, and it is an addendum to ADR 0005 and an amendment to the plan.
  - **Read the files through `recipe_check.load(root)`.** It returns the collection (the languages, the sections in shop order, the tags, units and ingredients, and the recipes by slug) and the sorted problems. Stop the build when there is a problem. Don't parse the TOML a second way.
  - **`site.toml` refuses a key the contract does not name.** The base path and the first language shown need a row in the contract's Settings table and a key in `Checker.settings`, in the same commit as the code that reads them.
  - **RF-18 to RF-20 are WS 2's to test.** The recipe checker can't check them. Cover: the name comes first; a Russian page shows 2.5 dl as 250 ml, by the two factors; an ingredient with no quantity shows its name and its note.
  - **How a number is written is not settled:** a decimal comma in Swedish, Finnish and Russian, a point in English. WS 2 decides and writes it down.
  - **The language names for the switcher** are not in `site.toml`. They belong in `site/texts.toml`.
  - **No recipe has a photo yet.** Only the test collection has one, so WS 2's tests need their own photo to show that the build copies it.
  - **For tests,** `Tree` in `tests/support.py` is a throw-away folder with file helpers, and `Collection` in `tests/test_recipe_check.py` is a small valid collection to build from.
- **Follow-ups:** backlog item 002, grouping a recipe's ingredients under headings.
