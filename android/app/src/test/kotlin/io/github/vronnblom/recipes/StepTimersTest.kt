package io.github.vronnblom.recipes

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.assertHasClickAction
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.StateRestorationTester
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import io.github.vronnblom.recipes.rules.Timer
import io.github.vronnblom.recipes.rules.Timers
import io.github.vronnblom.recipes.rules.parseTimers
import io.github.vronnblom.recipes.rules.stringifyTimers
import io.github.vronnblom.recipes.screens.INDEX_TAG
import io.github.vronnblom.recipes.screens.STEP_TAG
import io.github.vronnblom.recipes.screens.TIMERS_ROW_TAG
import io.github.vronnblom.recipes.screens.TIMERS_SILENT_TAG
import io.github.vronnblom.recipes.screens.TIMERS_STOP_TAG
import io.github.vronnblom.recipes.screens.TIMERS_TAG
import io.github.vronnblom.recipes.screens.TIMER_STOP_TAG
import io.github.vronnblom.recipes.screens.TIMER_TAG
import kotlin.test.assertEquals
import kotlin.test.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * The timers on the screens (ADR 0021): a step has a button for each time that the data states
 * for it (AD-13), a timer that is started is kept with the minute it ends, counts down on its
 * step and above every screen, and is named after its recipe. When a timer is up and what is
 * left of one are the rules', which TimersTest holds. The clock is the test's own, and nothing
 * here rings: TimerBellTest holds the phone's alarms and notifications.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = TALL)
class StepTimersTest {
    @get:Rule(order = 0)
    val window = PlainWindow()

    @get:Rule(order = 1)
    val screen = createComposeRule()

    private val language = languages().first()
    private val file = tree("$language.json")
    private val minute = 60_000L

    // A day in 2026, as a phone's clock counts it. The test moves it.
    private val noon = 1_798_113_600_000L
    private var time = noon

    private fun text(key: String, vararg filled: Pair<String, String>): String = filled.fold(file.siteText(key)) { text, (name, value) -> text.replace("{$name}", value) }

    private fun kept(memory: Kept): Timers = parseTimers(memory.timers)

    /** Two recipes with steps that state times, in the place of the first two of the data. */
    private fun soupAndBread(): Library = Library(
        made(language) { recipes ->
            listOf(
                recipes[0].with(
                    "title" to jsonText("Test soup"),
                    "steps" to json(
                        """[{"text": "Boil the peas.", "times": []},
                            {"text": "Let it simmer.", "times": [{"minutes": 10, "text": "10 min"}, {"minutes": 90, "text": "1 h 30 min"}]},
                            {"text": "Serve.", "times": []}]""",
                    ),
                ),
                recipes[1].with(
                    "title" to jsonText("Test bread"),
                    "steps" to json("""[{"text": "Knead.", "times": []}, {"text": "Let it rise.", "times": [{"minutes": 30, "text": "30 min"}]}]"""),
                ),
            ) + recipes.drop(2)
        },
    )

    private fun slugs(): List<String> = file.recipes().take(2).map { it.text("slug") }

    private fun press(tag: String) {
        screen.onNodeWithTag(tag).performScrollTo().performClick()
        screen.waitForIdle()
    }

    /** Moves the clock, and lets the second pass in which the screen looks at it. */
    private fun clockAt(moment: Long) {
        time = moment
        screen.mainClock.advanceTimeBy(1100)
        screen.waitForIdle()
    }

    /** What stands at each time of the steps in view, by its place: the step and the time, each counted from 0. */
    private fun atTimes(): List<Pair<String, List<String>>> =
        screen.onAllNodes(tagged(TIMER_TAG)).fetchSemanticsNodes().sortedWith(compareBy({ it.positionInRoot.y }, { it.positionInRoot.x })).map { it.named(TIMER_TAG) to it.words() }

    /** The timers above the screen, from the top: the id of each with what its row says. Empty while none stands there. */
    private fun rows(): List<Pair<Int, List<String>>> =
        screen.onAllNodes(tagged(TIMERS_ROW_TAG), useUnmergedTree = false).fetchSemanticsNodes().sortedBy { it.positionInRoot.y }.map { it.named(TIMERS_ROW_TAG).toInt() to it.words() }

    private fun start(time: String) = text("app_timer_start", "time" to time)

    private fun left(clock: String) = text("app_timer_left", "left" to clock)

    private fun place(step: Int, time: String) = text("app_timer_step", "step" to "$step", "time" to time)

    private fun up(step: Int, time: String) = text("app_timer_up", "step" to "$step", "time" to time)

    @Test
    fun `each time of a step has its button, as the data has it in each language, and the servings change none`() {
        var now = languages().first()
        screen.show(phone = listOf(now), clock = { time })
        for (language in languages()) {
            screen.choose(language, now)
            now = language
            val texts = tree("$language.json")
            for (recipe in texts.recipes()) {
                val where = "$language/${recipe.text("slug")}"
                screen.openRecipe(recipe.text("title"))
                // AD-13: a button for each time, under its step, with the time as the build writes it.
                val buttons = recipe.objects("steps").flatMapIndexed { step, written ->
                    written.objects("times").mapIndexed { index, stated -> "$step.$index" to listOf(texts.siteText("app_timer_start").replace("{time}", stated.text("text"))) }
                }
                assertEquals(buttons, atTimes(), where)
                // The steps read as their words alone: a time's button is no part of its step.
                assertEquals(recipe.objects("steps").mapIndexed { index, step -> listOf("${index + 1}", step.text("text")) }, screen.wordsOf(hasTestTag(STEP_TAG)), where)
                // Other servings change every amount, and no time.
                screen.onNode(hasContentDescription(texts.siteText("list_more"))).performScrollTo().performClick()
                screen.waitForIdle()
                assertEquals(buttons, atTimes(), where)
                // No timer runs, so none stands above the screen.
                screen.onNodeWithTag(TIMERS_TAG).assertDoesNotExist()
                screen.back(language)
            }
        }
    }

    @Test
    fun `a step with two times has a button for each, and a step with none has none`() {
        screen.show(library = soupAndBread(), phone = listOf(language), clock = { time })
        screen.openRecipe("Test soup")
        assertEquals(listOf("1.0" to listOf(start("10 min")), "1.1" to listOf(start("1 h 30 min"))), atTimes())
        screen.onNodeWithTag(TIMER_TAG + "1.0").assertHasClickAction()
        // Each button stands under the words of its own step, and above the next step.
        val steps = screen.onAllNodes(hasTestTag(STEP_TAG)).fetchSemanticsNodes().map { it.positionInRoot.y }
        val buttons = screen.onAllNodes(tagged(TIMER_TAG)).fetchSemanticsNodes().map { it.positionInRoot.y }
        assertEquals(3, steps.size)
        assertTrue(buttons.all { it > steps[1] && it < steps[2] }, "$buttons between $steps")
        screen.back(language)
        screen.openRecipe("Test bread")
        assertEquals(listOf("1.0" to listOf(start("30 min"))), atTimes())
    }

    @Test
    fun `a started timer is kept with the minute it ends, counts down on its step and above the screen, and is up at its minute`() {
        val memory = Memory()
        screen.show(library = soupAndBread(), kept = memory, phone = listOf(language), clock = { time })
        screen.openRecipe("Test soup")
        time = noon + 7
        press(TIMER_TAG + "1.0")
        // The time is the data's, and the end is by the clock at the press.
        assertEquals(Timers(listOf(Timer(1, slugs()[0], step = 1, time = 0, minutes = 10, end = noon + 7 + 10 * minute)), next = 2), kept(memory))
        // The step shows what is left where the button stood, and the button that stops it. The other time is as it was.
        assertEquals(listOf("1.0" to listOf(left("10:00")), "1.1" to listOf(start("1 h 30 min"))), atTimes())
        screen.onNodeWithTag(TIMER_STOP_TAG + "1.0").assertHasClickAction()
        screen.onNode(hasTestTag(TIMER_STOP_TAG + "1.0") and hasText(text("app_timer_stop"))).assertExists()
        screen.onNodeWithTag(TIMER_STOP_TAG + "1.1").assertDoesNotExist()
        // Above the screen it is named after its recipe, with its step, counted from 1, and its time.
        screen.onNode(hasText(text("app_timers")) and SemanticsMatcher.keyIsDefined(SemanticsProperties.Heading)).assertIsDisplayed()
        assertEquals(listOf(1 to listOf("Test soup", place(2, "10 min"), left("10:00"))), rows())

        clockAt(noon + 7 + 61_000)
        assertEquals(listOf("1.0" to listOf(left("8:59")), "1.1" to listOf(start("1 h 30 min"))), atTimes())
        assertEquals(listOf(1 to listOf("Test soup", place(2, "10 min"), left("8:59"))), rows())
        clockAt(noon + 7 + 10 * minute - 1)
        assertEquals(listOf(1 to listOf("Test soup", place(2, "10 min"), left("0:01"))), rows())

        // At its minute the time is up, and it says so until the reader stops it. It is still kept.
        clockAt(noon + 7 + 10 * minute)
        assertEquals(listOf("1.0" to listOf(up(2, "10 min")), "1.1" to listOf(start("1 h 30 min"))), atTimes())
        assertEquals(listOf(1 to listOf("Test soup", up(2, "10 min"))), rows())
        clockAt(noon + 3 * 60 * minute)
        assertEquals(listOf(1 to listOf("Test soup", up(2, "10 min"))), rows())
        assertEquals(1, kept(memory).running.size)

        // Stopped, it is gone from the step, from above the screen and from what is kept.
        press(TIMER_STOP_TAG + "1.0")
        assertEquals(Timers(next = 2), kept(memory))
        assertEquals(listOf("1.0" to listOf(start("10 min")), "1.1" to listOf(start("1 h 30 min"))), atTimes())
        screen.onNodeWithTag(TIMERS_TAG).assertDoesNotExist()
        assertEquals(emptyList(), rows())
    }

    @Test
    fun `several timers run at once, each under its recipe's title, on every screen, and one is stopped without the others`() {
        val memory = Memory()
        screen.show(library = soupAndBread(), kept = memory, phone = listOf(language), clock = { time })
        screen.openRecipe("Test soup")
        press(TIMER_TAG + "1.1")
        screen.back(language)
        screen.openRecipe("Test bread")
        time = noon + 5 * minute
        press(TIMER_TAG + "1.0")
        // Two times of one step run as two timers.
        screen.back(language)
        screen.openRecipe("Test soup")
        time = noon + 6 * minute
        press(TIMER_TAG + "1.0")
        assertEquals(
            listOf(Timer(1, slugs()[0], 1, 1, 90, noon + 90 * minute), Timer(2, slugs()[1], 1, 0, 30, noon + 35 * minute), Timer(3, slugs()[0], 1, 0, 10, noon + 16 * minute)),
            kept(memory).running,
        )
        clockAt(noon + 6 * minute)
        val all = listOf(
            1 to listOf("Test soup", place(2, "1 h 30 min"), left("1:24:00")),
            2 to listOf("Test bread", place(2, "30 min"), left("29:00")),
            3 to listOf("Test soup", place(2, "10 min"), left("10:00")),
        )
        assertEquals(all, rows())
        // The step of the one recipe shows its own two, and nothing of the other recipe's.
        assertEquals(listOf("1.0" to listOf(left("10:00")), "1.1" to listOf(left("1:24:00"))), atTimes())

        // They stand above the index too, and above the shopping list.
        screen.back(language)
        screen.onNodeWithTag(INDEX_TAG).assertIsDisplayed()
        assertEquals(all, rows())
        // Above the screen, where a reader who cooks looks first, and not under it.
        assertTrue(screen.onNodeWithTag(TIMERS_TAG).fetchSemanticsNode().positionInRoot.y < screen.onNodeWithTag(INDEX_TAG).fetchSemanticsNode().positionInRoot.y)
        screen.openList(language)
        assertEquals(all, rows())
        screen.back(language)

        // A timer's row leads to its recipe.
        press(TIMERS_ROW_TAG + "2")
        screen.onNode(hasText("Test bread") and SemanticsMatcher.keyIsDefined(SemanticsProperties.Heading)).assertExists()
        assertEquals(listOf("1.0" to listOf(left("29:00"))), atTimes())

        // One is stopped from above the screen, and the others run on.
        screen.onNode(hasTestTag(TIMERS_STOP_TAG + "1") and hasText(text("app_timer_stop"))).assertExists()
        press(TIMERS_STOP_TAG + "1")
        assertEquals(listOf(2, 3), kept(memory).running.map { it.id })
        assertEquals(all.drop(1), rows())
        // The one that ends first is up first, and stays in its place.
        clockAt(noon + 16 * minute)
        assertEquals(listOf(2 to listOf("Test bread", place(2, "30 min"), left("19:00")), 3 to listOf("Test soup", up(2, "10 min"))), rows())
        press(TIMER_STOP_TAG + "1.0")
        assertEquals(listOf(3), kept(memory).running.map { it.id })
        // The next timer gets an id that none had.
        press(TIMER_TAG + "1.0")
        assertEquals(listOf(3, 4), kept(memory).running.map { it.id })
    }

    @Test
    fun `the kept timers show when the application is opened again, one that ended meanwhile too, and over a turn of the phone`() {
        val restoring = StateRestorationTester(screen)
        val timers = Timers(listOf(Timer(4, slugs()[1], 1, 0, 30, noon - minute), Timer(6, slugs()[0], 1, 1, 90, noon + 20 * minute)), next = 7)
        val memory = Memory(timers = stringifyTimers(timers))
        screen.show(library = soupAndBread(), kept = memory, phone = listOf(language), clock = { time }, restoring = restoring)
        val shown = listOf(4 to listOf("Test bread", up(2, "30 min")), 6 to listOf("Test soup", place(2, "1 h 30 min"), left("20:00")))
        assertEquals(shown, rows())
        screen.openRecipe("Test soup")
        assertEquals(listOf("1.0" to listOf(start("10 min")), "1.1" to listOf(left("20:00"))), atTimes())
        restoring.emulateSavedInstanceStateRestore()
        screen.waitForIdle()
        assertEquals(shown, rows())
        assertEquals(listOf("1.0" to listOf(start("10 min")), "1.1" to listOf(left("20:00"))), atTimes())
        // It still counts after the turn.
        clockAt(noon + minute)
        assertEquals(listOf("1.0" to listOf(start("10 min")), "1.1" to listOf(left("19:00"))), atTimes())
        // Showing them wrote nothing.
        assertEquals(timers, kept(memory))
    }

    @Test
    fun `a timer that is stopped elsewhere leaves the screen when the kept timers are read anew`() {
        var visits by mutableIntStateOf(0)
        val memory = Memory()
        screen.show(library = soupAndBread(), kept = memory, phone = listOf(language), clock = { time }, visits = { visits })
        screen.openRecipe("Test soup")
        press(TIMER_TAG + "1.0")
        press(TIMER_TAG + "1.1")
        assertEquals(listOf(1, 2), rows().map { it.first })
        // The timer's notification stopped it, and started nothing: the window is told to read anew.
        memory.timers = stringifyTimers(Timers(kept(memory).running.drop(1), next = 3))
        visits++
        clockAt(noon + minute)
        assertEquals(listOf(2 to listOf("Test soup", place(2, "1 h 30 min"), left("1:29:00"))), rows())
        assertEquals(listOf("1.0" to listOf(start("10 min")), "1.1" to listOf(left("1:29:00"))), atTimes())
        // The window writes the timers that it now shows, and not the ones it had.
        press(TIMER_TAG + "1.0")
        assertEquals(listOf(2, 3), kept(memory).running.map { it.id })
    }

    @Test
    fun `where the phone shows no notification, a started timer asks for it, and the timers say that none can ring`() {
        var visits by mutableIntStateOf(0)
        var allowed = false
        var asked = 0
        screen.show(library = soupAndBread(), kept = Memory(), phone = listOf(language), clock = { time }, visits = { visits }, canRing = { allowed }, askToRing = { asked++ })
        // With no timer nothing is asked and nothing is said.
        screen.onNodeWithTag(TIMERS_SILENT_TAG).assertDoesNotExist()
        screen.openRecipe("Test soup")
        assertEquals(0, asked)
        press(TIMER_TAG + "1.0")
        assertEquals(1, asked)
        assertEquals(listOf(text("app_timer_silent")), screen.wordsOf(hasTestTag(TIMERS_SILENT_TAG)).flatten())
        // The timer runs all the same, and counts down on the screen.
        assertEquals(listOf(1 to listOf("Test soup", place(2, "10 min"), left("10:00"))), rows())
        // Each timer that is started asks again: a phone that will not ask twice shows nothing then.
        press(TIMER_TAG + "1.1")
        assertEquals(2, asked)
        // The reader allowed it, in the phone's question or in its settings, and the window came back.
        allowed = true
        visits++
        screen.waitForIdle()
        screen.onNodeWithTag(TIMERS_SILENT_TAG).assertDoesNotExist()
        assertEquals(2, rows().size)
        press(TIMER_STOP_TAG + "1.0")
        press(TIMER_TAG + "1.0")
        assertEquals(2, asked)
    }

    @Test
    fun `a phone that shows notifications is asked nothing`() {
        var asked = 0
        screen.show(library = soupAndBread(), kept = Memory(), phone = listOf(language), clock = { time }, canRing = { true }, askToRing = { asked++ })
        screen.openRecipe("Test bread")
        press(TIMER_TAG + "1.0")
        assertEquals(0, asked)
        screen.onNodeWithTag(TIMERS_SILENT_TAG).assertDoesNotExist()
        assertEquals(1, rows().size)
    }

    @Test
    fun `a timer whose recipe or step the data no longer has is still shown, and still stopped`() {
        // A release may change a recipe while a timer of it is kept. The timer rings all the same.
        val site = text("site_title")
        val timers = Timers(listOf(Timer(1, "a-recipe-that-is-gone", 2, 0, 45, noon + 45 * minute), Timer(2, slugs()[0], 7, 0, 5, noon - 1), Timer(3, slugs()[0], 1, 0, 12, noon + 12 * minute)), next = 4)
        val memory = Memory(timers = stringifyTimers(timers))
        screen.show(library = soupAndBread(), kept = memory, phone = listOf(language), clock = { time })
        assertEquals(
            listOf(
                // Named after the site where the recipe is gone, with its minutes as a clock writes them.
                1 to listOf(site, place(3, "45:00"), left("45:00")),
                // A step that the recipe no longer has, and a time whose minutes are no longer the step's.
                2 to listOf("Test soup", up(8, "5:00")),
                3 to listOf("Test soup", place(2, "12:00"), left("12:00")),
            ),
            rows(),
        )
        // The row of a recipe that is gone leads nowhere: the index stays, with no way back from it.
        screen.onNodeWithTag(TIMERS_ROW_TAG + "1").performClick()
        screen.waitForIdle()
        screen.onNodeWithTag(INDEX_TAG).assertIsDisplayed()
        screen.onNode(hasContentDescription(text("app_back"))).assertDoesNotExist()
        press(TIMERS_STOP_TAG + "1")
        press(TIMERS_STOP_TAG + "2")
        assertEquals(listOf(3), kept(memory).running.map { it.id })
        // The step's own time has its button: the kept timer is not that time's.
        screen.openRecipe("Test soup")
        assertEquals(listOf("1.0" to listOf(start("10 min")), "1.1" to listOf(start("1 h 30 min"))), atTimes())
    }
}
