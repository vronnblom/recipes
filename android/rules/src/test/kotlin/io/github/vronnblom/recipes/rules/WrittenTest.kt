package io.github.vronnblom.recipes.rules

import kotlin.test.Test
import kotlin.test.assertEquals

/**
 * How a number and a figure are written, and how each is scaled on a recipe's screen.
 *
 * tests/js/shopping-list.test.js holds number(), figure(), scaled() and scaledFigure() of the
 * site's script to the same four tables.
 */
class WrittenTest {
    private val numbers = rows(table("numbers.json"), listOf("value", "mark", "text"), "tests/numbers.json")

    // "whole" is there for an energy only.
    private val figures = rows(
        table("figures.json"), listOf("value", "mark", "text"), "tests/figures.json",
        or = listOf("value", "mark", "whole", "text"),
    )

    private fun whole(row: kotlinx.serialization.json.JsonObject) = "whole" in row && row.mark("whole")

    @Test
    fun `a number is written with at most two decimals and no trailing zero`() {
        for (row in numbers) {
            assertEquals(row.text("text"), number(row.number("value"), row.text("mark")), row.toString())
        }
    }

    @Test
    fun `scaled to the recipe's own servings, an amount is what the build wrote`() {
        for (row in numbers) {
            for (servings in 1..MAX_SERVINGS) {
                assertEquals(
                    row.text("text"), scaled(row.number("value"), servings, servings, row.text("mark")),
                    "$row for $servings",
                )
            }
        }
    }

    @Test
    fun `a figure is written as the build writes it`() {
        for (row in figures) {
            assertEquals(row.text("text"), figure(row.number("value"), row.text("mark"), whole(row)), row.toString())
        }
    }

    @Test
    fun `scaled to the recipe's own servings, a figure is what the build wrote`() {
        for (row in figures) {
            for (servings in 1..MAX_SERVINGS) {
                assertEquals(
                    row.text("text"),
                    scaledFigure(row.number("value"), servings, servings, row.text("mark"), whole(row)),
                    "$row for $servings",
                )
            }
        }
    }

    @Test
    fun `a scaled amount is written as the build writes an unscaled one`() {
        val table = rows(
            table("scaled-amounts.json"), listOf("quantity", "own", "servings", "mark", "text", "scaled"),
            "tests/scaled-amounts.json",
        )
        for (row in table) {
            val (own, servings) = row.whole("own") to row.whole("servings")
            assertEquals(row.text("text"), scaled(row.number("quantity"), own, servings, row.text("mark")), row.toString())
            // A screen shows its notice by this answer, and the amounts go by it too.
            assertEquals(row.mark("scaled"), isScaled(own, servings), row.toString())
        }
    }

    @Test
    fun `a scaled figure is written as the build writes an unscaled one`() {
        val table = rows(
            table("scaled-figures.json"), listOf("value", "own", "servings", "mark", "whole", "text"),
            "tests/scaled-figures.json",
        )
        for (row in table) {
            assertEquals(
                row.text("text"),
                scaledFigure(row.number("value"), row.whole("own"), row.whole("servings"), row.text("mark"), row.mark("whole")),
                row.toString(),
            )
        }
    }
}
