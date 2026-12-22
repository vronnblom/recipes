# Task 002 log: Show the energy and the nutrients of a recipe

Append-only: add one entry per workstage at the end, and never edit an earlier one. A correction is a new entry that refers back.

## WS 1: The catalogue's fields for figures, tables and weights, and the recipe check (2026-12-22)

- **PR:** [#28](https://github.com/vronnblom/recipes/pull/28)
- **Landed:**
  - **The format,** rules RF-28 to RF-33 in `docs/reference/recipe-format.md`:
    - a fifth catalogue file, `catalogue/food-tables.toml`, with the three food tables of ADR 0017 (RF-28);
    - on an ingredient: `food` (the food table and the food's id) and `per_100g` with the 17 figures, all or none (RF-29, RF-30);
    - figures that can't be true together are refused (RF-31);
    - `weights.dl` and `weights.pcs`, each with `g` and `from` (`table` or `scale`), and `eaten` on a piece (RF-32, RF-33).
  - **The check:** `tools/recipe_check.py` holds each rule, and `load()` returns `food_tables` beside the rest. The tests were written first: 49 planted faults for the new rules, five tests of what passes, and the contract page's example and list of figures held to the catalogue and the checker. D-2 holds: `python3 -m unittest discover -s tests` runs 122 tests, all green.
  - **Three entries have figures,** from Matvaretabellen 2026: `onion` (06.042), `egg` (02.001) and `sugar` (09.002), with the table's weight of a decilitre, and of a piece for the first two. The egg is the contract page's example.
  - **The skill and the guide** (their part of D-9): "Look up an ingredient's figures" in `docs/guides/add-a-recipe.md` says how a food is found, which figure of each table is which, how a weight is taken, what happens when no table has the food, and what the pull request lists. The skill points at it in two lines, and is 79 lines long.
  - **Whose the figures are:** the LICENSE, `SECURITY.md`, the README and the headers of the two catalogue files.
  - **The site is unchanged.** The session built it from the commit before and from this one, and the two folders are the same, file for file.
- **Deviations:**
  - **The plan was approved by the merge of #27, and nothing recorded it.** This workstage sets the plan's Approved line, and moves the status from Not started straight to In progress.
  - **A food composition table is called a food table,** in the glossary and on the format's page, and the file is `food-tables.toml`: the format's page already calls a TOML table a table.
  - **The part that is eaten is a key of the weight of a piece,** `eaten`, and not of the ingredient. It is needed only where a weight includes a skin or a shell. Matvaretabellen's weight of a piece does not: its weights come from the report "Mål, vekt og porsjonsstørrelser for matvarer" (2015), which the session read, and the table's piece is that report's net weight. The egg is 63 g with its shell, 88 % of it is eaten, and the table's piece is 55 g.
  - **A food table may say what its piece is of,** with `pieces`, which the plan did not list. With it the check refuses an entry that takes the shell off twice, which is the mistake WS 2 could make 13 times. Matvaretabellen has `pieces = "eaten"`. FoodData Central has none: its documentation for SR Legacy does not say, and its file has no figure for what is not eaten.
  - **Two more fields of a food table** than the plan names: `licence_address`, which WS 3 links to, and `licence_read`, the day the licence was read (ADR 0017 asks a new table's pull request to record it).
  - **A figure in grams above 100 is refused** (RF-30), beside what the Decisions list. Nothing else would catch a salt of 50 where 0.5 was meant.
  - **The margins of RF-31,** set from the tables' own foods, which the session fetched into a temporary folder: all 2,121 foods of Matvaretabellen, 260 of Livsmedelsdatabasen picked at random, and all of FoodData Central's SR Legacy and Foundation Foods.
    - kJ against kcal: a twentieth of the kJ, or 10 kJ. The worst food of any table is 3.5 % off: the Nordic tables count 37 kJ and 9 kcal for a gram of fat.
    - kJ against what the grams give: a quarter of the larger, or 100 kJ. The two Nordic tables work their energy out by these factors, and no food of theirs is more than 7 kJ off. FoodData Central uses other factors, and a carbohydrate that counts the fibre. Its spices and brans are up to a third off.
    - saturated fat at most 0.5 g above fat, and sugars at most 2 g above carbohydrate: the tables round, and measure the two apart.
  - **A food with alcohol fails RF-31 with its true figures,** and so do a sweetener without energy and about 20 of FoodData Central's 5,800 foods without alcohol. Such an ingredient stays without figures. The recipe checker's page and troubleshooting say so, and backlog item 020 holds the alcohol.
  - **The guide names no figure by a table's own label.** ADR 0017 commits no text of a table's site but its credit, so the guide says in its own words which figure is which.
  - **Files beyond the plan's list:** `tools/docs_check.toml` and `tests/test_docs_check.py` (a food table must be named on the format's page), `CHANGELOG.md`, backlog item 020, `docs/conventions/commit-messages.md` (the area `recipes` is the whole catalogue) and `tests/test_hooks.py`.
  - **A test of the session-start hook failed in CI once the task was In progress.** It planted a task 002 beside the repository's own, and the real one is 002. It plants 901 and 902 now. The session had run the tests before it set the status, and not after: CI caught it on the pull request.
  - **The `docs-consistency-reviewer` read the change.** Its findings that held were fixed in the same pull request: five places said in five ways what of a food table is committed. They agree now, and the guide points at `SECURITY.md` for it.
- **Notes for the next workstage:**
  - **The tables' files are gone with the session.** Fetch them again, outside the repository. The guide's section "Find the food" names each table's page. Matvaretabellen is one file of 14 MB. Livsmedelsdatabasen answers one food at a time, after a list of 2,606. FoodData Central's SR Legacy is 13 MB zipped and 210 MB open.
  - **Check the editions** in `catalogue/food-tables.toml` against what you fetch. They are what the sites served on 2026-12-22: Matvaretabellen 2026, Livsmedelsdatabasen as updated on 2026-06-29, SR Legacy 2018-04 and Foundation Foods 2026-10-29.
  - **Matvaretabellen:**
    - a food's energy is under `energy` and `calories`, and the rest under `constituents`. Some energies are not rounded in the file (3059.5 kJ for butter): write a whole number, and each other figure with the decimals `nutrients.json` gives its nutrient;
    - vitamin A is the nutrient `Vit A`, in RAE, not `Vit A RE`;
    - `portions` holds the weights. Take `decilitre` and `pcs`. A `pcs` is not always the catalogue's piece: sugar's is a sugar cube of 2 g, garlic has a `clove` of 3 g beside a `pcs` of 45 g for the whole bulb, and a potato has three sizes;
    - its butter has vitamin D added, 10 µg in 100 g. Whether it stands for `butter` is the owner's call, as the mince is.
  - **Livsmedelsdatabasen** gives no weights. Its vitamin A in retinol equivalents counts a twelfth of the beta-carotene, so it is the RAE figure. It has "Green or yellow peas dried" as food 891. The session found no salted pork and no allspice under their English names: search the Swedish ones.
  - **FoodData Central:**
    - 1,786 of the 7,793 foods of SR Legacy have no sugars, and most Foundation Foods lack several figures. An entry is never partial (RF-29), so take a food that has every figure;
    - carbohydrate is by difference: take the fibre off. Salt is sodium times 2.5;
    - "Spices, allspice, ground" passes RF-31 with little to spare: 1,100 kJ against the 1,456 kJ its grams give, where 364 kJ apart is allowed. It is ground, and the catalogue's allspice is whole: a teaspoon weighs something else.
  - **For the pull request's list,** the guide's section "List it in the pull request" is the form. The owner weighs what no table weighs: list those measures first, as the plan says.
  - **Write an entry on five lines,** as the three are: `food`, `per_100g` and `weights` as inline tables. The format allows `[egg.per_100g]` too, and the check reads both.
  - **For WS 3 and WS 4:**
    - `recipe_check.FIGURES` is the list of figures with their units, in the order of a food label, and `load()` returns `food_tables` in the order of the file;
    - `figured()` in `tests/test_recipe_check.py` gives the small collection figures: the milk with the weight of a decilitre, and an egg with a piece that has `eaten`. The collection's own files have none, so the other tests' line numbers hold;
    - a piece weighs `g` × `eaten` / 100 where it has `eaten`, and a volume weighs its millilitres / 100 × `weights.dl.g`, by the unit's `factor` (RF-33 and the Weights section). The build has to work both out: nothing does yet.
- **Follow-ups:** backlog item 020, figures for an ingredient with alcohol in it.
