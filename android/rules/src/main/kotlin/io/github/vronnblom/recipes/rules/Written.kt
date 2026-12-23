package io.github.vronnblom.recipes.rules

import java.math.BigDecimal
import java.math.RoundingMode

// How a number and a figure are written. The site writes both twice already: the build in Python,
// and site/static/shopping-list.js in a browser. tests/numbers.json and tests/figures.json hold
// all three together (ADR 0021).

/**
 * The number that a double holds, rounded to so many decimals, an exact tie up.
 *
 * It is what the site's script gets from toFixed(): the double's own value is rounded, not the
 * value its shortest decimal form names. 1.45 is a little under the tie, and has one decimal 1.4.
 */
private fun rounded(value: Double, decimals: Int): BigDecimal =
    BigDecimal(value).setScale(decimals, RoundingMode.HALF_UP)

/** A quantity as a recipe shows it: at most two decimals and no trailing zero (RF-21). */
fun number(value: Double, mark: String): String {
    var hundredths = rounded(value, 2)
    if (value > 0 && hundredths.signum() == 0) {
        // A recipe scaled far down still needs a little of this. A screen never says 0 of it:
        // it writes the smallest amount two decimals hold.
        hundredths = BigDecimal("0.01")
    }
    return hundredths.toPlainString().trimEnd('0').trimEnd('.').replace(".", mark)
}

/**
 * A figure of energy or of a nutrient as a recipe shows it: energy as a whole number, any other
 * figure as a whole number from 10 up, and with one decimal below 10. A trace is 0: a figure is
 * not an amount a cook measures out.
 */
fun figure(value: Double, mark: String, whole: Boolean): String {
    val tenths = rounded(value, 1)
    // 9.96 is 10 with one decimal, and has none then.
    if (whole || tenths >= BigDecimal.TEN) {
        return rounded(value, 0).toPlainString()
    }
    return tenths.toPlainString().removeSuffix(".0").replace(".", mark)
}
