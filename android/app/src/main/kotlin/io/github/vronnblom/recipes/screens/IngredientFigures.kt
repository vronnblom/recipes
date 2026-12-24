package io.github.vronnblom.recipes.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.FirstBaseline
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.vronnblom.recipes.Food
import io.github.vronnblom.recipes.FoodTable
import io.github.vronnblom.recipes.Per100
import io.github.vronnblom.recipes.Row as FigureRow
import io.github.vronnblom.recipes.Shown
import io.github.vronnblom.recipes.rules.capital
import kotlinx.coroutines.launch

// The ingredients' figures: what 100 g of each ingredient of the catalogue holds, how a recipe's
// figures are estimated from them, and the food tables that the figures come from, each with the
// words it asks to be named by (ADR 0017, AD-16). It is what the site's page of them shows. It
// shows no sum of a recipe: a recipe's own screen has that, with its notice (ADR 0023).

/** What a test finds the screen by, an ingredient's entry and the name that leads to it, each with the ingredient's id after it, and a food table, with the table's id after it. */
const val FIGURES_TAG = "figures"
const val FOOD_TAG = "food:"
const val FOOD_LINK_TAG = "food-link:"
const val TABLE_TAG = "table:"

// What stands above the entries in the list: the texts with the food tables, and the names.
private const val ABOVE = 2

/** @param open opens an address in the phone's browser. The application loads nothing from it (AD-16). */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun FiguresScreen(shown: Shown, open: (String) -> Unit) {
    val colours = LocalColours.current
    val state = rememberLazyListState()
    val scope = rememberCoroutineScope()
    LazyColumn(
        state = state,
        modifier = Modifier.fillMaxSize().testTag(FIGURES_TAG),
        contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 32.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        item {
            Column {
                Text(shown.text("nutrition_title"), style = Heading1, modifier = Modifier.semantics { heading() })
                Text(shown.text("nutrition_intro"), color = colours.muted, fontSize = 19.sp, lineHeight = 29.sp, modifier = Modifier.padding(top = 8.dp))
                Text(shown.text("nutrition_how"), style = Heading2, modifier = Modifier.padding(top = 36.dp).semantics { heading() })
                for (paragraph in listOf(shown.text("nutrition_how_sum"), shown.text("nutrition_how_left_out"), shown.text("nutrition_how_estimate"))) {
                    Text(paragraph, modifier = Modifier.padding(top = 12.dp))
                }
                FoodTables(shown, open, Modifier.padding(top = 36.dp))
            }
        }
        item {
            Column(Modifier.padding(top = 20.dp)) {
                Text(shown.text("ingredients"), style = Heading2, modifier = Modifier.semantics { heading() })
                // The names of the ingredients, each of which leads to its entry: the entries are a long way to scroll.
                FlowRow(Modifier.padding(top = 12.dp), horizontalArrangement = Arrangement.spacedBy(20.dp)) {
                    shown.foods.forEachIndexed { index, food ->
                        Text(
                            capital(food.name, shown.language),
                            color = colours.accent,
                            fontSize = 15.sp,
                            lineHeight = 22.sp,
                            textDecoration = TextDecoration.Underline,
                            modifier = Modifier.testTag(FOOD_LINK_TAG + food.id)
                                .clickable(role = Role.Button) { scope.launch { state.animateScrollToItem(ABOVE + index) } }
                                .padding(vertical = 7.dp),
                        )
                    }
                }
            }
        }
        items(shown.foods, key = { it.id }) { Entry(shown, it) }
    }
}

/**
 * The food tables that the figures come from: each with its name, the words it asks to be named
 * by, its edition and its licence. Its name and its licence each lead to an address. A collection
 * with no figure has no food table, and then nothing stands here, as on the site.
 */
@Composable
fun FoodTables(shown: Shown, open: (String) -> Unit, modifier: Modifier = Modifier) {
    if (shown.tables.isEmpty()) {
        return
    }
    Column(modifier) {
        Text(shown.text("nutrition_sources"), style = Heading2, modifier = Modifier.semantics { heading() })
        Text(shown.text("nutrition_sources_text"), modifier = Modifier.padding(top = 8.dp))
        for (table in shown.tables) {
            FoodTableLines(shown, table, open)
        }
    }
}

@Composable
private fun FoodTableLines(shown: Shown, table: FoodTable, open: (String) -> Unit) {
    val colours = LocalColours.current
    Column(Modifier.padding(top = 16.dp).testTag(TABLE_TAG + table.id)) {
        Text(
            table.name,
            color = colours.accent,
            textDecoration = TextDecoration.Underline,
            modifier = Modifier.clickable(role = Role.Button) { open(table.address) },
        )
        Text(table.credit, color = colours.muted, style = Small)
        Text("${shown.text("nutrition_edition")}: ${table.edition}", color = colours.muted, style = Small)
        Text(
            "${shown.text("nutrition_licence")}: ${table.licence}",
            color = colours.accent,
            style = Small,
            textDecoration = TextDecoration.Underline,
            modifier = Modifier.clickable(role = Role.Button) { open(table.licenceAddress) },
        )
    }
}

/**
 * One ingredient: its figures for 100 g, a line for each as a food label has, the food of a food
 * table that they are the figures of, and what a decilitre and a piece of it weigh.
 */
@Composable
private fun Entry(shown: Shown, food: Food) {
    val colours = LocalColours.current
    val shape = RoundedCornerShape(12.dp)
    Column(
        Modifier.fillMaxWidth().clip(shape).background(colours.surface).border(1.dp, colours.line, shape)
            .padding(horizontal = 18.dp, vertical = 16.dp).testTag(FOOD_TAG + food.id),
    ) {
        Text(capital(food.name, shown.language), style = Heading3.copy(fontSize = 19.sp, lineHeight = 25.sp), modifier = Modifier.padding(bottom = 4.dp).semantics { heading() })
        val figures = food.figures
        if (figures == null) {
            Text(shown.text("nutrition_none"), color = colours.muted, style = Small, modifier = Modifier.padding(top = 6.dp))
        } else {
            // What the figures are for: 100 g.
            Text(shown.text("nutrition_per_100g"), color = colours.muted, fontSize = 13.sp, lineHeight = 18.sp, modifier = Modifier.padding(bottom = 4.dp))
            for (row in figures.label) {
                Per100Row(row)
                HorizontalDivider(color = colours.line)
            }
            // The vitamins and the minerals, under a heavier rule.
            HorizontalDivider(color = colours.muted)
            for (row in figures.others) {
                Per100Row(row)
                HorizontalDivider(color = colours.line)
            }
            Text(figures.source, color = colours.muted, style = Small, modifier = Modifier.padding(top = 10.dp))
        }
        for (weight in food.weights) {
            Text(
                buildAnnotatedString {
                    append("${weight.label} ")
                    // A weight is an amount, and reads as one. A no-break space keeps its unit beside it.
                    withStyle(SpanStyle(color = colours.ink)) { append("${weight.amount}\u00a0${weight.unit}") }
                    append(" (${weight.origin})")
                },
                color = colours.muted,
                style = Small,
                modifier = Modifier.padding(top = if (figures == null) 6.dp else 2.dp),
            )
        }
    }
}

/** A figure for 100 g: its name, then the number at the end of the line. */
@Composable
private fun Per100Row(row: FigureRow<Per100>) {
    val colours = LocalColours.current
    Row(
        Modifier.fillMaxWidth().padding(vertical = 5.dp).testTag(FIGURE_TAG).semantics(mergeDescendants = true) {},
        horizontalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        Text(row.name, style = FigureNameStyle, modifier = Modifier.weight(1f).alignBy { it[FirstBaseline] }.padding(start = if (row.part) 16.dp else 0.dp))
        Text(written(row.numbers, { it.text }, { it.unit }), style = FigureStyle, color = colours.ink, textAlign = TextAlign.End, modifier = Modifier.alignByBaseline().testTag(NUMBER_TAG))
    }
}
