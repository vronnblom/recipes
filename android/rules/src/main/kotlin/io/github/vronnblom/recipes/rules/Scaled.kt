package io.github.vronnblom.recipes.rules

// A recipe at other servings than its own: scaled() and scaledFigure() of
// site/static/shopping-list.js. tests/scaled-amounts.json and tests/scaled-figures.json hold both.

/** The most servings a reader can set for a recipe. */
const val MAX_SERVINGS = 99

/**
 * Whether a recipe is shown for other servings than its own. Then its amounts and the whole
 * recipe's figures are scaled. Its steps and notes are not: they are texts, with the amounts they
 * were written with, and a screen says so by this answer.
 */
fun isScaled(own: Int, servings: Int): Boolean = servings != own

// The arithmetic is the site's, in doubles and with the product first: 49 / 6 has no exact form,
// and a decimal type would round 0.75 * 1 / 10 to 0.08 where the site writes 0.07.
private fun scale(value: Double, own: Int, servings: Int): Double =
    if (isScaled(own, servings)) value * servings / own else value

/**
 * A quantity of a recipe at the servings a reader set. At the recipe's own servings it is left
 * alone, so the screen shows what the build wrote. A count is not rounded up as on the shopping
 * list: half an egg matters to a cook.
 */
fun scaled(quantity: Double, own: Int, servings: Int, mark: String): String =
    number(scale(quantity, own, servings), mark)

/**
 * A figure of the whole recipe at the servings a reader set. The figures for one serving are
 * never scaled: a serving holds the same.
 */
fun scaledFigure(value: Double, own: Int, servings: Int, mark: String, whole: Boolean): String =
    figure(scale(value, own, servings), mark, whole)
