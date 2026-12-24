package io.github.vronnblom.recipes.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.OutlinedIconButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.layout.FirstBaseline
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.hideFromAccessibility
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.vronnblom.recipes.Group
import io.github.vronnblom.recipes.Line
import io.github.vronnblom.recipes.Part
import io.github.vronnblom.recipes.Recipe
import io.github.vronnblom.recipes.Shown
import io.github.vronnblom.recipes.rules.MAX_SERVINGS
import io.github.vronnblom.recipes.rules.Timers
import io.github.vronnblom.recipes.rules.capital
import io.github.vronnblom.recipes.rules.isScaled
import io.github.vronnblom.recipes.rules.scaled

// A recipe, as its page on the site reads: its facts, the button that picks it for the shopping
// list, its ingredients in their groups, its steps, its notes, its photos, its estimate and its
// source. A step has what the site's page lacks: a button for each of its times, which starts a
// timer (Timers.kt, ADR 0021). The servings scale the amounts and the whole recipe's figures, by the rules that the
// site's script has too (rules/Scaled.kt), and nothing else on the screen. For a picked recipe
// they are the list's servings, and the buttons beside them change the list.

/** What a test finds the parts of the screen by. */
const val LINE_TAG = "line"
const val ONE_OF_TAG = "one-of"
const val STEP_TAG = "step"
const val NOTE_TAG = "note"
const val SERVINGS_TAG = "servings"
const val NOTICE_TAG = "servings-notice"

/**
 * @param picked the servings that the recipe is picked for on the shopping list, or null: it is not picked
 * @param onPick picks the recipe for the servings it is given, or sets the servings of a picked one
 * @param onDrop takes the recipe off the shopping list
 * @param onTag leads to the index narrowed by a tag of the recipe
 * @param onFigures leads to the ingredients' figures, from the notice of the estimate
 * @param timers the reader's timers, of which a step shows its own
 * @param now gives what the clock says, for what is left of a timer
 * @param onStart starts a timer for a time of a step: the step and the time, each counted from 0, and the time's minutes
 * @param onStop stops a timer, by its id
 */
@Composable
fun RecipeScreen(
    shown: Shown,
    recipe: Recipe,
    photos: Photos,
    open: (String) -> Unit,
    picked: Int?,
    onPick: (Int) -> Unit,
    onDrop: () -> Unit,
    onTag: (String) -> Unit,
    onFigures: () -> Unit,
    timers: Timers = Timers(),
    now: () -> Long = { 0 },
    onStart: (step: Int, time: Int, minutes: Int) -> Unit = { _, _, _ -> },
    onStop: (Int) -> Unit = {},
) {
    val colours = LocalColours.current
    // Kept while the recipe is open, and over a turn of the phone. Opening the recipe again starts from its own servings,
    // or from the list's while it is picked: the two always show the same, as on the site.
    var shownFor by rememberSaveable { mutableIntStateOf(recipe.servings) }
    val servings = picked ?: shownFor
    val set = { wanted: Int ->
        shownFor = wanted.coerceIn(1, MAX_SERVINGS)
        if (picked != null) {
            onPick(shownFor)
        }
    }
    Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 32.dp)) {
        Text(recipe.title, style = Heading1, modifier = Modifier.semantics { heading() })
        recipe.description?.let { Text(it, color = colours.muted, fontSize = 19.sp, lineHeight = 29.sp, modifier = Modifier.padding(top = 8.dp)) }
        if (recipe.tags.isNotEmpty()) {
            Box(Modifier.padding(top = 14.dp)) { Tags(shown, recipe, onTag) }
        }
        Facts(shown, recipe, servings, set)
        PickButton(shown, recipe.slug, picked != null, Modifier.padding(top = 18.dp)) {
            if (picked == null) {
                onPick(servings)
            } else {
                // The screen keeps the servings that it showed.
                shownFor = picked
                onDrop()
            }
        }
        recipe.photos.firstOrNull()?.let { name -> RecipePhoto(photos, recipe, name) }

        Heading(shown.text("ingredients"))
        recipe.parts.forEachIndexed { index, part -> Ingredients(shown, recipe, part, servings, first = index == 0) }

        Heading(shown.text("method"))
        // While the amounts are for other servings, the reader is told that the steps and the notes are not (AD-9).
        if (isScaled(recipe.servings, servings)) {
            Notice(recipe.servingsNotice)
        }
        Column(verticalArrangement = Arrangement.spacedBy(20.dp)) {
            recipe.steps.forEachIndexed { index, step ->
                Column {
                    Step(index + 1, step.text)
                    // The times are the recipe file's, and the servings change none (AD-13). They stand
                    // under the step and are no part of it: a screen reader reads the step as its words.
                    StepTimers(shown, recipe, index, step, timers, now, onStart, onStop)
                }
            }
        }

        if (recipe.notes.isNotEmpty()) {
            Notes(shown.text("notes"), recipe.notes)
        }
        for (name in recipe.photos.drop(1)) {
            RecipePhoto(photos, recipe, name)
        }
        // A recipe with no counted line has no estimate, and then nothing of one stands here (AD-15).
        recipe.estimate?.let { EstimateBox(shown, recipe, it, servings, onFigures) }
        SourceLine(shown.text("source"), recipe, open)
    }
}

@Composable
private fun Heading(text: String) {
    Text(text, style = Heading2, modifier = Modifier.padding(top = 36.dp, bottom = 12.dp).semantics { heading() })
}

/** The facts under the title: the servings with the buttons that change them, and the times that the recipe states. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Facts(shown: Shown, recipe: Recipe, servings: Int, set: (Int) -> Unit) {
    val colours = LocalColours.current
    FlowRow(Modifier.padding(top = 20.dp), horizontalArrangement = Arrangement.spacedBy(28.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        Column {
            Text(shown.text("servings"), color = colours.muted, style = Small)
            Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(top = 2.dp)) {
                StepButton("−", shown.text("list_fewer"), enabled = servings > 1) { set(servings - 1) }
                Text(
                    "$servings",
                    fontWeight = FontWeight.SemiBold,
                    textAlign = TextAlign.Center,
                    // A screen reader says the new number when a button changed it.
                    modifier = Modifier.width(44.dp).testTag(SERVINGS_TAG).semantics { liveRegion = LiveRegionMode.Polite },
                )
                StepButton("+", shown.text("list_more"), enabled = servings < MAX_SERVINGS) { set(servings + 1) }
            }
        }
        for ((label, time) in listOf(shown.text("active_time") to recipe.activeTime, shown.text("total_time") to recipe.totalTime)) {
            if (time != null) {
                Column(Modifier.semantics(mergeDescendants = true) {}) {
                    Text(label, color = colours.muted, style = Small)
                    // The buttons beside the servings set the height of that fact. A time stands level with the number.
                    Box(Modifier.padding(top = 2.dp).height(40.dp), contentAlignment = Alignment.CenterStart) { Text(time) }
                }
            }
        }
    }
}

/** One of the two buttons beside the servings, on a recipe's screen and beside a picked recipe on the shopping list. */
@Composable
internal fun StepButton(sign: String, label: String, enabled: Boolean, modifier: Modifier = Modifier, onClick: () -> Unit) {
    val colours = LocalColours.current
    OutlinedIconButton(
        onClick = onClick,
        enabled = enabled,
        modifier = modifier.size(40.dp).semantics { contentDescription = label },
        border = androidx.compose.foundation.BorderStroke(1.dp, colours.line),
    ) {
        // The sign is for the eye. A screen reader gets the button's name.
        Text(sign, fontSize = 20.sp, fontWeight = FontWeight.SemiBold, color = if (enabled) colours.ink else colours.muted.copy(alpha = 0.5f), modifier = Modifier.semantics { hideFromAccessibility() })
    }
}

/** One part of the ingredients: its groups, and for a choice the sentence above them and the rule that shows where it ends (RF-27). */
@Composable
private fun Ingredients(shown: Shown, recipe: Recipe, part: Part, servings: Int, first: Boolean) {
    val colours = LocalColours.current
    if (!part.oneOf) {
        Groups(shown, recipe, part.groups, servings, first)
        return
    }
    Row(Modifier.padding(top = if (first) 0.dp else 24.dp).height(IntrinsicSize.Min).testTag(ONE_OF_TAG)) {
        Box(Modifier.width(3.dp).fillMaxHeight().background(colours.accent))
        Column(Modifier.padding(start = 14.dp)) {
            Text(shown.text("one_of"), color = colours.muted, style = Small, fontWeight = FontWeight.SemiBold, modifier = Modifier.padding(bottom = 10.dp))
            Groups(shown, recipe, part.groups, servings, first = true)
        }
    }
}

@Composable
private fun Groups(shown: Shown, recipe: Recipe, groups: List<Group>, servings: Int, first: Boolean) {
    val colours = LocalColours.current
    groups.forEachIndexed { index, group ->
        group.heading?.let {
            Text(it, style = Heading3, modifier = Modifier.padding(top = if (first && index == 0) 0.dp else 24.dp, bottom = 2.dp).semantics { heading() })
        }
        for (line in group.lines) {
            IngredientLine(shown, recipe, line, servings)
            HorizontalDivider(color = colours.line)
        }
    }
}

/**
 * An ingredient line, in the order of RF-18: the name, that it is optional, the amount with its
 * unit, and the note. A screen reader gets it as one line.
 */
@Composable
private fun IngredientLine(shown: Shown, recipe: Recipe, line: Line, servings: Int) {
    val colours = LocalColours.current
    Column(Modifier.fillMaxWidth().padding(vertical = 8.dp).testTag(LINE_TAG).semantics(mergeDescendants = true) {}) {
        Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
            // The words that say it is optional go to a line of their own, whole, where they do not fit beside the name.
            @OptIn(ExperimentalLayoutApi::class)
            FlowRow(Modifier.weight(1f).alignBy { it[FirstBaseline] }, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                Text(capital(line.name, shown.language), modifier = Modifier.alignByBaseline())
                if (line.optional) {
                    Text("(${shown.text("optional")})", color = colours.muted, style = Small, modifier = Modifier.alignByBaseline())
                }
            }
            if (line.quantity != null && line.amount != null && line.label != null) {
                // At the recipe's own servings the amount is the build's own. At others it is scaled, and keeps its unit (AD-12).
                val amount = if (isScaled(recipe.servings, servings)) scaled(line.quantity, recipe.servings, servings, shown.decimalMark) else line.amount
                // A no-break space: the number and its unit stay on one line.
                Text("$amount\u00a0${line.label}", fontWeight = FontWeight.SemiBold, style = LocalTextStyle.current.copy(fontFeatureSettings = "tnum"), modifier = Modifier.alignByBaseline())
            }
        }
        line.note?.let { Text(it, color = colours.muted, style = Small) }
    }
}

@Composable
private fun Notice(text: String) {
    NoticeBox(Modifier.padding(bottom = 20.dp)) {
        Text(text, fontSize = 15.sp, lineHeight = 23.sp, modifier = Modifier.testTag(NOTICE_TAG))
    }
}

/**
 * A notice, as the site's pages draw one: a box with the site's accent down its left edge. A
 * screen reader says it when it appears. The edge is drawn behind what the box holds, and is no
 * part of its own: a part that is as tall as the box asks what the box holds for its height
 * before it is laid out, and a row of buttons that wraps answers with the height of one row.
 */
@Composable
internal fun NoticeBox(modifier: Modifier = Modifier, content: @Composable ColumnScope.() -> Unit) {
    val colours = LocalColours.current
    val shape = RoundedCornerShape(8.dp)
    Column(
        modifier.fillMaxWidth().clip(shape).background(colours.surface).border(1.dp, colours.line, shape)
            .drawBehind { drawRect(colours.accent, size = Size(4.dp.toPx(), size.height)) }
            .semantics { liveRegion = LiveRegionMode.Polite }
            .padding(start = 18.dp, end = 14.dp, top = 12.dp, bottom = 12.dp),
        content = content,
    )
}

@Composable
private fun Step(number: Int, text: String) {
    val colours = LocalColours.current
    Row(Modifier.testTag(STEP_TAG).semantics(mergeDescendants = true) {}, horizontalArrangement = Arrangement.spacedBy(16.dp)) {
        Box(Modifier.size(32.dp).background(colours.accent, CircleShape), contentAlignment = Alignment.Center) {
            Text("$number", color = colours.accentInk, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
        }
        Text(text, modifier = Modifier.weight(1f).padding(top = 2.dp))
    }
}

@Composable
private fun Notes(heading: String, notes: List<String>) {
    val colours = LocalColours.current
    val shape = RoundedCornerShape(12.dp)
    Column(Modifier.padding(top = 36.dp).fillMaxWidth().clip(shape).background(colours.surface).border(1.dp, colours.line, shape).padding(horizontal = 20.dp, vertical = 18.dp)) {
        Text(heading, style = Heading2, modifier = Modifier.padding(bottom = 10.dp).semantics { heading() })
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            for (note in notes) {
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("•", color = colours.muted, modifier = Modifier.semantics { hideFromAccessibility() })
                    Text(note, modifier = Modifier.weight(1f).testTag(NOTE_TAG))
                }
            }
        }
    }
}

/** A photo at the width of the screen and its own height. A screen reader gets the recipe's title for it, as on the site. */
@Composable
private fun RecipePhoto(photos: Photos, recipe: Recipe, name: String) {
    Spacer(Modifier.height(28.dp))
    Photo(photos, recipe.slug, name, description = recipe.title, modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)), crop = false)
}

/**
 * Where the recipe came from. A recipe from the web leads to its address there, which the
 * phone's browser opens: the application loads nothing from it (AD-14).
 */
@Composable
private fun SourceLine(label: String, recipe: Recipe, open: (String) -> Unit) {
    val colours = LocalColours.current
    val url = recipe.source.url
    Text(
        "$label: ${recipe.source.text}",
        color = if (url == null) colours.muted else colours.accent,
        fontSize = 15.sp,
        lineHeight = 23.sp,
        textDecoration = if (url == null) null else TextDecoration.Underline,
        modifier = Modifier.padding(top = 36.dp).let { if (url == null) it else it.clickable(role = Role.Button) { open(url) } },
    )
}
