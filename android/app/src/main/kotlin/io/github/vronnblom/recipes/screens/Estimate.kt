package io.github.vronnblom.recipes.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.collapse
import androidx.compose.ui.semantics.expand
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.hideFromAccessibility
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.vronnblom.recipes.Counted
import io.github.vronnblom.recipes.Estimate
import io.github.vronnblom.recipes.Recipe
import io.github.vronnblom.recipes.Row as FigureRow
import io.github.vronnblom.recipes.Shown
import io.github.vronnblom.recipes.rules.isScaled
import io.github.vronnblom.recipes.rules.scaledFigure

// The estimate of what one serving of a recipe holds and what the whole recipe holds, with the
// notice that says what the figures are. The figures and the notice are drawn by one function,
// from one object of the data, so a screen can't show the one without the other (ADR 0023).
// Nothing is worked out here but the whole recipe's figures at other servings, by the rule that
// the site's script has too (rules/Scaled.kt). No figure gets a colour, a bar or a claim.

/** What a test finds the estimate by, a paragraph of its notice, a row of figures and a number of a row. */
const val ESTIMATE_TAG = "estimate"
const val ESTIMATE_NOTICE_TAG = "estimate-notice"
const val FIGURE_TAG = "figure"
const val NUMBER_TAG = "number"

/** A number of a figure, as every screen writes one: heavier than its name, with digits of one width, in the screen's ink. */
val FigureStyle = TextStyle(fontSize = 15.sp, lineHeight = 21.sp, fontWeight = FontWeight.SemiBold, fontFeatureSettings = "tnum")

/** The name of a figure. */
val FigureNameStyle = TextStyle(fontSize = 15.sp, lineHeight = 21.sp)

/** The numbers of a row, each with its unit, which a no-break space keeps beside it (AD-15). The energy has two. */
fun <N> written(numbers: List<N>, number: (N) -> String, unit: (N) -> String): String =
    numbers.joinToString(" / ") { "${number(it)}\u00a0${unit(it)}" }

/**
 * @param servings the servings that the reader set on the recipe's screen
 * @param onFigures leads to the ingredients' figures, where the notice says how the figures are
 * worked out and whose they are (AD-15, AD-16)
 */
@Composable
fun EstimateBox(shown: Shown, recipe: Recipe, estimate: Estimate, servings: Int, onFigures: () -> Unit) {
    val colours = LocalColours.current
    val shape = RoundedCornerShape(12.dp)
    // The vitamins and the minerals are closed until a reader opens them.
    var more by rememberSaveable { mutableStateOf(false) }
    Column(
        Modifier.padding(top = 36.dp).fillMaxWidth().clip(shape).background(colours.surface).border(1.dp, colours.line, shape)
            .padding(horizontal = 16.dp, vertical = 16.dp).testTag(ESTIMATE_TAG),
    ) {
        Text(shown.text("estimate_title"), style = Heading2, modifier = Modifier.padding(bottom = 8.dp).semantics { heading() })
        Columns(shown)
        for (row in estimate.label) {
            CountedRow(shown, recipe, row, servings)
        }
        Row(
            Modifier.padding(top = 4.dp).fillMaxWidth()
                .clickable(role = Role.Button) { more = !more }
                // A screen reader says whether the rows under it are open.
                .semantics {
                    if (more) {
                        collapse { more = false; true }
                    } else {
                        expand { more = true; true }
                    }
                }
                .padding(vertical = 12.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            // The sign is for the eye.
            Text(if (more) "−" else "+", style = FigureStyle, color = colours.muted, modifier = Modifier.semantics { hideFromAccessibility() })
            Text(shown.text("estimate_more"), style = FigureStyle)
        }
        if (more) {
            Columns(shown)
            for (row in estimate.others) {
                CountedRow(shown, recipe, row, servings)
            }
        }
        // The notice, under the figures, in the same box. What the figures leave out is as plain to read as the figures.
        Column(Modifier.padding(top = 16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            estimate.notice.forEachIndexed { index, paragraph ->
                val leftOut = index in 1 until estimate.notice.lastIndex
                Text(paragraph, color = if (leftOut) colours.ink else colours.muted, style = Small, modifier = Modifier.testTag(ESTIMATE_NOTICE_TAG))
            }
            Text(
                estimate.how,
                color = colours.accent,
                style = Small,
                textDecoration = TextDecoration.Underline,
                modifier = Modifier.clickable(role = Role.Button, onClick = onFigures).padding(vertical = 6.dp),
            )
        }
    }
}

/** What each of the two columns of numbers is for. */
@Composable
private fun Columns(shown: Shown) {
    val colours = LocalColours.current
    Row(Modifier.fillMaxWidth().padding(bottom = 2.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        for (heading in listOf(shown.text("estimate_per_serving"), shown.text("estimate_whole_recipe"))) {
            Text(heading, color = colours.muted, fontSize = 13.sp, lineHeight = 18.sp, textAlign = TextAlign.End, modifier = Modifier.weight(1f))
        }
    }
    HorizontalDivider(color = colours.line)
}

/**
 * A figure of a recipe: its name on a line of its own, and under it its number for one serving
 * and for the whole recipe, each under the heading of its column. A name and two numbers do not
 * fit on one line of a phone in every language, which is how the site lays the row out on a phone.
 */
@Composable
private fun CountedRow(shown: Shown, recipe: Recipe, row: FigureRow<Counted>, servings: Int) {
    val colours = LocalColours.current
    // A serving holds the same at any servings. The whole recipe's figure is the build's at the recipe's own
    // servings, and is scaled from the build's sum at others: no sum is worked out here (AD-15).
    val whole = written(row.numbers, { if (isScaled(recipe.servings, servings)) scaledFigure(it.figure, recipe.servings, servings, shown.decimalMark, it.whole) else it.recipe }, { it.unit })
    Column(Modifier.fillMaxWidth().padding(vertical = 6.dp).testTag(FIGURE_TAG).semantics(mergeDescendants = true) {}) {
        // Saturated fat under fat, and sugars under carbohydrate, as on a food label.
        Text(row.name, style = FigureNameStyle, modifier = Modifier.padding(start = if (row.part) 16.dp else 0.dp))
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            for (text in listOf(written(row.numbers, { it.serving }, { it.unit }), whole)) {
                Text(text, style = FigureStyle, color = colours.ink, textAlign = TextAlign.End, modifier = Modifier.weight(1f).testTag(NUMBER_TAG))
            }
        }
    }
    HorizontalDivider(color = colours.line)
}
