# Recipe checker

`tools/recipe_check.py` holds the site settings, the catalogue and every recipe file to the [recipe format](../reference/recipe-format.md). A recipe that fails is not published: the [build script](build-script.md) stops on it, and CI and the Stop hook run the same check ([ADR 0006](../adr/0006-build-the-site-with-a-standard-library-python.md)). It reads files and never edits one. It needs only Python 3.11 or later.

## How it works

```text
site.toml ──► the site languages, the site's address and the photo limit
                 │   wrong languages: stop here, because no text can be judged without them
                 ▼
catalogue/ ──► sections, tags, units, ingredients: ids, names, sections, dimensions
                 │
                 ▼
recipes/ ────► each folder: the slug, recipe.toml against the catalogue, the photos,
               and every other file in the folder
                 │
                 ▼
            file:line: message (RF-n)   (sorted)
```

Run it from the repository root:

```bash
python3 tools/recipe_check.py
```

`load(root)` returns what the files hold together with the problems. The build script builds from it, and stops when there is a problem.

## Output

- Each problem is one line, `<path>:<line>: <message> (RF-n)`. The id is the requirement in the [recipe format](../reference/recipe-format.md) that the file breaks.
- The lines are sorted by path, then line, then message.
- The last line is `recipe_check: OK (<n> recipe(s), <m> ingredient(s))`, or `recipe_check: <n> error(s)`.
- The exit code is 0 when there is no problem and 1 when there is one. It is 2 when the checker itself failed, with the message on standard error.

There are no warnings: a recipe passes or it doesn't.

## Settings

| Setting | Default | Meaning |
|---|---|---|
| `--root DIR` | the repository the script is in | The folder that holds `site.toml`, `catalogue/` and `recipes/`. The tests use it. |

The checker reads the site languages, the site's address and the photo limit from `site.toml`. The [recipe format](../reference/recipe-format.md#settings) describes those keys.

## Files

| Path | What |
|---|---|
| `tools/recipe_check.py` | The checker, and how a page writes a quantity: `number()`, `hundredths()` and `shown_as()` |
| `site.toml` | The settings it reads |
| `catalogue/` | The store sections, tags, units and ingredients |
| `recipes/` | One folder per recipe |
| `tests/test_recipe_check.py` | Each rule exercised with one planted fault in a small collection, and the examples on the contract page checked against the repository's catalogue |
| `tests/numbers.json`, `tests/test_build_site.py` | Numbers and how a page writes them, and the test that holds `number()` to them |

## Pitfalls

- **It walks the disk, not git's list of files.** An ignored file in a recipe's folder fails the check, and so does a `.DS_Store`. That is on purpose: an ignored photo of a cookbook page is one `git add -f` away from being published ([ADR 0010](../adr/0010-source-material-is-never-committed-web-recipes-are.md)). Delete the file, or keep it outside the repository.
- **It can't tell what a photo shows.** A photo of a cookbook page that the recipe lists passes. So does a wrong translation. Both stay with the review in the pull request.
- **Line numbers are found by searching the file.** Python's TOML reader keeps no positions. A problem in an ingredient or a step points at its `[[ingredients]]` or `[[steps]]` line, and one in a group at its `[groups.<key>]` line. A list written inline points at its key, and anything not found points at line 1.
- **A folder whose recipe file is missing or is not valid TOML is not searched for other files.** The photos it lists are unknown until the file can be read. Fix the file, and the check then names every file that does not belong.
- **A new rule needs its id on the contract page.** The docs checker fails on an `RF-n` in the code that the page does not define.
- **The tests use two site languages, not the site's four.** A check that names a language in the code passes on the repository and fails there.
- **How a page writes a quantity stands here, for the build script too.** `number()` writes it, `hundredths()` rounds it, and `shown_as()` converts it into the unit a language shows (RF-20, RF-21). The check refuses a quantity that they would show as `0` (RF-15), so it must round as a page does. A second copy of the rounding in the build script could let through a quantity that a page then shows as `0`.
- **A quantity is judged in each unit a language shows it in.** 0.4 ml passes as it is written, and fails where a language shows `ml` as `dl`: it would be `0 dl` there. The message names the language and the unit.
- **An entry nobody uses is not a problem.** The checker does not report an ingredient, a tag or a unit that no recipe names.
