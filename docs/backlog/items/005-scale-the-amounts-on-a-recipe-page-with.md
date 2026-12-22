# 005. Scale the amounts on a recipe page with the servings

- **Status:** Done
- **Closed:** 2026-12-22
- **Opened:** 2026-12-21

A recipe page has a control for the servings beside the button that picks the recipe for the [shopping list](../../components/shopping-list.md). It changes the servings on the list and nothing else. The ingredient amounts on the page stay those of the recipe's own servings, and the page shows two numbers of servings: the recipe's, among its facts, and the reader's, beside the button. A reader who cooks for eight has to do the sums for the page themselves. It was found while the shopping list was looked at in a browser.

The page's amounts are written by the [build script](../../components/build-script.md), and the list's by `site/static/shopping-list.js`. Scaling the page means the script writes amounts there too, by the same rules (RF-18 to RF-21). A count on a recipe page should probably not be rounded up as it is on the list: half an egg matters to a cook. The two `number()` functions round an exact tie differently, 0.625 to `0.63` in the script and to `0.62` in the build, and a page that shows both has to settle that.

**What would close it:** changing the servings on a recipe page changes the amounts on that page, in the unit and with the decimal mark of the language, and the page says which servings the amounts are for. Without scripts the page shows the recipe's own amounts, as now. A Node test in `tests/js/` shows a scaled amount is written as the build script writes an unscaled one.

**Done on 2026-12-22:** the control for the servings scales the amounts on the recipe page and the servings among its facts, and both `number()` functions round an exact tie up. Test: "a scaled amount is written as the build writes an unscaled one" in `tests/js/shopping-list.test.js`.
