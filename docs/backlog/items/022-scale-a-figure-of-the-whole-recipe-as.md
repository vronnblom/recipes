# 022. Scale a figure of the whole recipe as the build adds it up

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-22

A figure of the whole recipe at other servings can be a last digit off the sum that it stands for. `scaledFigure()` in `site/static/shopping-list.js` scales a float, and the build adds up fractions ([The whole recipe at other servings](../../components/nutrients.md#the-whole-recipe-at-other-servings)). The two differ where the scaled sum ends exactly on a tie, which the component page's Pitfalls name. Two things follow that the page does not say:

- **A recipe of the repository shows it.** `purjolokssoppa` holds 21.4 g of fibre for its 4 servings. At one serving the column for one serving says `5.4 g`, which the build wrote from 5.35, and the column for the whole recipe says `5.3 g`, which the script wrote from the float. The two columns stand side by side and are for the same serving. On 2026-12-22 the script's figures on the seven recipe pages were compared with sums worked out apart from the build, at 1, 2, 3, 7, 50 and 99 servings and at one more than the recipe's own: four figures of 833 were a last digit off, and this is the one at one serving.
- **A sum too large for a float stops the build.** `scales_from()` in `tools/build_site.py` looks for a float that is written as the sum is. Above 2^53 a float seldom holds the whole number that such a sum is written as, and then none beside it does. A catalogue with `weights = { pcs = { g = 1e300, from = "table" } }` on an ingredient that a recipe counts passes the recipe check, and the build then ends with an internal error that names no file. No real catalogue has such a weight.

Both come from the same place: what the script scales from is a float.

**What would close it:** the script writes for any servings the figure that the build would write for the recipe at those servings. One way is to give the script the sum as a fraction of two whole numbers, and to scale and round in whole numbers. A row of `tests/scaled-figures.json` scales 21.4 from 4 servings to 1 and finds `5.4`, and a test in `tests/test_build_site.py` builds a recipe whose sum is above 2^53. What changes together is in the Change together list of `AGENTS.md`, under what a recipe page's amounts are scaled from. The table changes first: its rows hold the float's figures today, such as 0.75 from 5 servings to 1 as `0,1`.
