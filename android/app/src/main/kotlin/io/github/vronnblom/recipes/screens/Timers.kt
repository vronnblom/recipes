package io.github.vronnblom.recipes.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.vronnblom.recipes.Recipe
import io.github.vronnblom.recipes.Shown
import io.github.vronnblom.recipes.Step
import io.github.vronnblom.recipes.rules.Timer
import io.github.vronnblom.recipes.rules.Timers
import io.github.vronnblom.recipes.rules.isUp
import io.github.vronnblom.recipes.rules.leftOf
import io.github.vronnblom.recipes.rules.leftText
import io.github.vronnblom.recipes.rules.timerAt
import io.github.vronnblom.recipes.timerName

// The timers on the screens (ADR 0021): under a step, a button for each time that its recipe
// file states, and above every screen, the timers that the reader has started. When a timer is
// up, and what is left of it, are the rules' (rules/Timers.kt). The clock is handed in, and the
// phone rings by itself (TimerBell.kt): nothing here makes a sound.

/** What a test finds the parts by. A time's tag ends in its step and its place among the step's times, as `4.0`, and a row's in its timer's id. */
const val TIMER_TAG = "timer:"
const val TIMER_STOP_TAG = "timer-stop:"
const val TIMERS_TAG = "timers"
const val TIMERS_ROW_TAG = "timers-row:"
const val TIMERS_STOP_TAG = "timers-stop:"
const val TIMERS_SILENT_TAG = "timers-silent"

// The digits of a clock that counts down are all as wide as each other, so the words beside it stand still.
private val Counting = TextStyle(fontSize = 15.sp, lineHeight = 20.sp, fontWeight = FontWeight.SemiBold, fontFeatureSettings = "tnum")

/**
 * The times of one step, under the step's words: the button that starts a timer, or, while the
 * time has a timer, what is left of it and the button that stops it. The times are the data's
 * (AD-13): none is read out of the step's words, and the servings change none.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
internal fun StepTimers(shown: Shown, recipe: Recipe, index: Int, step: Step, timers: Timers, now: () -> Long, onStart: (step: Int, time: Int, minutes: Int) -> Unit, onStop: (Int) -> Unit) {
    if (step.times.isEmpty()) {
        return
    }
    val colours = LocalColours.current
    // Under the step's words, which stand 48 dp in: beside the step's number.
    Column(Modifier.padding(start = 48.dp, top = 10.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        step.times.forEachIndexed { at, time ->
            val place = "$index.$at"
            // A timer that was kept for another time than the step now states is not this time's.
            val timer = timerAt(timers, recipe.slug, index, at)?.takeIf { it.minutes == time.minutes }
            if (timer == null) {
                PillButton(shown.text("app_timer_start").replace("{time}", time.text), Modifier.testTag(TIMER_TAG + place), quiet = true) { onStart(index, at, time.minutes) }
            } else {
                val up = isUp(timer, now())
                FlowRow(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp), itemVerticalAlignment = Alignment.CenterVertically) {
                    Text(
                        if (up) timerName(shown, timer).up else shown.text("app_timer_left").replace("{left}", leftText(leftOf(timer, now()))),
                        style = Counting,
                        color = if (up) colours.accent else colours.ink,
                        modifier = Modifier.testTag(TIMER_TAG + place),
                    )
                    PillButton(shown.text("app_timer_stop"), Modifier.testTag(TIMER_STOP_TAG + place), quiet = !up) { onStop(timer.id) }
                }
            }
        }
    }
}

/**
 * The reader's timers, above every screen while there is one: each under its recipe's title,
 * which leads to the recipe, with its step and time and what is left of it, or that its time is
 * up, and the button that stops it. With [silent], a notice says that no timer can ring.
 */
@Composable
internal fun TimersBar(shown: Shown, timers: Timers, now: () -> Long, silent: Boolean, onRecipe: (String) -> Unit, onStop: (Int) -> Unit) {
    if (timers.running.isEmpty()) {
        return
    }
    val colours = LocalColours.current
    Column(Modifier.fillMaxWidth().background(colours.surface).testTag(TIMERS_TAG)) {
        Column(Modifier.padding(start = 16.dp, end = 16.dp, top = 10.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text(shown.text("app_timers"), style = Heading3, modifier = Modifier.semantics { heading() })
            if (silent) {
                NoticeBox {
                    Text(shown.text("app_timer_silent"), fontSize = 15.sp, lineHeight = 23.sp, modifier = Modifier.testTag(TIMERS_SILENT_TAG))
                }
            }
        }
        // Many timers scroll in the room of three, and leave the rest of the screen to what the reader was reading.
        Column(Modifier.heightIn(max = 190.dp).verticalScroll(rememberScrollState()).padding(start = 16.dp, end = 16.dp, top = 6.dp, bottom = 10.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            for (timer in timers.running) {
                TimerRow(shown, timer, now, onRecipe, onStop)
            }
        }
        HorizontalDivider(color = colours.line)
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun TimerRow(shown: Shown, timer: Timer, now: () -> Long, onRecipe: (String) -> Unit, onStop: (Int) -> Unit) {
    val colours = LocalColours.current
    val name = timerName(shown, timer)
    val up = isUp(timer, now())
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        // A timer of a recipe that the data no longer has leads nowhere.
        val leads = shown.recipe(timer.slug) != null
        Column(
            Modifier.weight(1f).testTag(TIMERS_ROW_TAG + timer.id)
                .let { if (leads) it.clickable(role = Role.Button) { onRecipe(timer.slug) } else it.semantics(mergeDescendants = true) {} }
                .padding(vertical = 2.dp),
        ) {
            Text(name.title, fontWeight = FontWeight.SemiBold, fontSize = 16.sp, lineHeight = 22.sp)
            if (up) {
                Text(name.up, style = Counting, color = colours.accent)
            } else {
                FlowRow(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text(name.step, style = Small, color = colours.muted)
                    Text(shown.text("app_timer_left").replace("{left}", leftText(leftOf(timer, now()))), style = Counting.copy(fontSize = 14.sp))
                }
            }
        }
        PillButton(shown.text("app_timer_stop"), Modifier.testTag(TIMERS_STOP_TAG + timer.id), quiet = !up) { onStop(timer.id) }
    }
}
