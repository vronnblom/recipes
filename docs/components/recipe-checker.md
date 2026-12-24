# Recipe checker

`tools/recipe_check.py` holds the site settings, the catalogue and every recipe file to the [recipe format](../reference/recipe-format.md). A recipe that fails is not published: the [build script](build-script.md) stops on it, and CI and the Stop hook run the same check ([ADR 0006](../adr/0006-build-the-site-with-a-standard-library-python.md)). It reads files and never edits one. It needs only Python 3.11 or later.

## How it works

```text
site.toml ──► the site languages, the site's address, where the application is, and the photo limit
                 │   wrong languages: stop here, because no text can be judged without them
                 ▼
catalogue/ ──► sections, tags, units, food tables, ingredients: ids, names, sections,
               dimensions, and an ingredient's figures and weights
               stores, last: each one's name, date and source, its walk, and its
               shelves against the ingredients and the walk
                 │
                 ▼
recipes/ ────► each folder: the slug, recipe.toml against the catalogue, the times
               of its steps, the photos, and every other file in the folder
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

The checker reads the site languages, the site's address, the address where the application is, and the photo limit from `site.toml`. The [recipe format](../reference/recipe-format.md#settings) describes those keys.

## Files

| Path | What |
|---|---|
| `tools/recipe_check.py` | The checker, and how a page writes a quantity: `number()`, `hundredths()` and `shown_as()` |
| `site.toml` | The settings it reads |
| `catalogue/` | The store sections, tags, units, food tables, ingredients and stores |
| `recipes/` | One folder per recipe |
| `tests/test_recipe_check.py` | Each rule exercised with one planted fault in a small collection, and the examples and the list of figures on the contract page checked against the repository's catalogue and the checker. The small collection is the one the build's tests build from. |
| `tests/numbers.json`, `tests/test_build_site.py` | Numbers and how a page writes them, and the test that holds `number()` to them |

## Pitfalls

- **It walks the disk, not git's list of files.** An ignored file in a recipe's folder fails the check, and so does a `.DS_Store`. That is on purpose: an ignored photo of a cookbook page is one `git add -f` away from being published ([ADR 0010](../adr/0010-source-material-is-never-committed-web-recipes-are.md)). Delete the file, or keep it outside the repository.
- **It can't tell what a photo shows.** A photo of a cookbook page that the recipe lists passes. So does a wrong translation. Both stay with the review in the pull request.
- **It can't tell whether a step's times are those its words name.** It checks their form alone (RF-39). A time that is missing, or that names the longer end of a range, passes, and stays with the review in the pull request. It does not read the words for a time: a pattern would take "25–30 %" or "six times" for one ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)).
- **Line numbers are found by searching the file.** Python's TOML reader keeps no positions. A problem in an ingredient or a step points at its `[[ingredients]]` or `[[steps]]` line, and one in a group at its `[groups.<key>]` line. A list written inline points at its key, and anything not found points at line 1.
- **A folder whose recipe file is missing or is not valid TOML is not searched for other files.** The photos it lists are unknown until the file can be read. Fix the file, and the check then names every file that does not belong.
- **A new rule needs its id on the contract page.** The docs checker fails on an `RF-n` in the code that the page does not define.
- **The tests use two site languages, not the site's four.** A check that names a language in the code passes on the repository and fails there.
- **How a page writes a quantity stands here, for the build script too.** `number()` writes it, `hundredths()` rounds it, and `shown_as()` converts it into the unit a language shows (RF-20, RF-21). The check refuses a quantity that they would show as `0` (RF-15), so it must round as a page does. A second copy of the rounding in the build script could let through a quantity that a page then shows as `0`.
- **A quantity is judged in each unit a language shows it in.** 0.4 ml passes as it is written, and fails where a language shows `ml` as `dl`: it would be `0 dl` there. The message names the language and the unit.
- **It reads a figure, and never the food table.** It makes no network call ([ADR 0017](../adr/0017-nutrient-figures-come-from-open-food-tables-a.md)). So it can't tell whether a figure is the table's, whether the food stands for the ingredient, or whether a weight was ever weighed. Those stay with the review of the pull request.
- **Figures are judged together, with wide margins (RF-31).** The margins are constants at the top of the checker. They were set from the foods of the three food tables: every food of Matvaretabellen without alcohol passes, and all but one of a sample of 258 from Livsmedelsdatabasen. They catch a decimal mark in the wrong place. A wrong last digit passes.
- **A few foods fail RF-31 with their true figures.** A food with alcohol in it gets energy from what the format has no figure for (backlog item 020). So does a sweetener that gives no energy. FoodData Central works its energy out by other factors, and about 20 of its 5,800 foods without alcohol fail: cocoa powder, oat bran, seed gums and the like. Such an ingredient stays without figures.
- **The list of figures stands twice:** `FIGURES` in the checker and the table on the contract page. A test holds the two together. The build names the figures again for a page, in its site texts and in what [nutrients](nutrients.md#settings) lists, and its own tests hold those to `FIGURES`.
- **The small collection of the tests has no figures.** `figured()` in `tests/test_recipe_check.py` gives it some, so that the line numbers of the other cases hold.
- **It can't tell where a shelf came from, or whether it is right.** A store's shelves are held to the store's own `walk` and to the catalogue's ingredients, and to nothing outside the repository ([ADR 0020](../adr/0020-the-list-follows-a-chosen-store-s-shelves.md)). Whether a shelf is the one on the sign or on the store's site, whether the `walk` is the order of the store, whether a site's terms were read and whether `checked` is the day the shelves were last checked whole all stay with the review of the pull request.
- **A shelf is never asked for.** An ingredient with no shelf in a store passes, and so does a store whose `shelves` table is empty. The table itself must be there (RF-38). The check refuses only a shelf that is there and wrong (RF-37, RF-38).
- **A shelf without quotes is a number to TOML.** `milk = 12` is refused, with a message that says to write `"12"` (RF-37).
- **A problem in a store points at its own line.** Two stores each have a `walk`, and a shelf for the same ingredient, so `within()` searches from the store's header to the next entry's. A key written inside an inline table points at the store's header.
- **The small collection of the tests has two stores,** one for each source of its shelves. The build's tests build from the same collection.
- **The last line counts no stores.** It names the recipes and the ingredients, as before.
- **An entry nobody uses is not a problem.** The checker does not report an ingredient, a tag or a unit that no recipe names.
