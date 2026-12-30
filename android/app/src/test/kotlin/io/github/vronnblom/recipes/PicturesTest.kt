package io.github.vronnblom.recipes

import android.appwidget.AppWidgetHostView
import android.widget.ListView
import androidx.compose.foundation.background
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import io.github.vronnblom.recipes.rules.parse
import io.github.vronnblom.recipes.rules.Timer
import io.github.vronnblom.recipes.rules.Timers
import io.github.vronnblom.recipes.rules.stringifyTimers
import io.github.vronnblom.recipes.screens.TIMER_TAG
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.test.performTextReplacement
import com.github.takahirom.roborazzi.captureRoboImage
import com.github.takahirom.roborazzi.captureScreenRoboImage
import io.github.vronnblom.recipes.screens.CLEAR_TAG
import io.github.vronnblom.recipes.screens.FIGURES_TAG
import io.github.vronnblom.recipes.screens.FILTER_TAG
import io.github.vronnblom.recipes.screens.FOOD_TAG
import io.github.vronnblom.recipes.screens.INDEX_TAG
import io.github.vronnblom.recipes.screens.ONE_OF_TAG
import io.github.vronnblom.recipes.screens.SEARCH_TAG
import kotlin.test.assertEquals
import kotlin.test.assertTrue
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.jsonObject
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * Pictures of the screens, in src/test/pictures. Each is what its screen looked like when the
 * picture was last taken, and a test fails when the screen no longer looks so. A pull request
 * that changes a screen changes its picture, and GitHub shows the two side by side.
 *
 * The pictures show recipes and ingredients that are named here, so a new recipe changes none of
 * them. The pictures of the shopping list and of the widget show the data files of the tables of
 * cases, which no recipe or store of the repository changes. A change to one of those, to a site text or to a food table changes some: take them anew with
 * `./gradlew :app:testDebugUnitTest -Precipes.pictures=record`, and look at each.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class PicturesTest {
    @get:Rule(order = 0)
    val window = PlainWindow()

    @get:Rule(order = 1)
    val screen = createComposeRule()

    /** The recipes that the index's pictures show. */
    private val onIndex = listOf("chili-con-carne", "purjolokssoppa", "tacopaj")

    /** A short recipe, for the pictures of a whole recipe. */
    private val whole = "purjolokssoppa"

    /** A recipe with a choice, which the notice of its estimate speaks of. */
    private val choice = "focaccia"

    /** The ingredients that the pictures of their figures show: two with figures and a weight, and one with no figures. */
    private val foods = listOf("butter", "egg", "italian-salad-seasoning")

    // A window as tall as a whole short recipe with its estimate, so that one picture shows all of it.
    private companion object {
        const val WHOLE = "w412dp-h2500dp-xhdpi"
        const val WHOLE_DARK = "w412dp-h2500dp-night-xhdpi"
        const val TALL_DARK = "w412dp-h1700dp-night-xhdpi"
    }

    /** A question stands in a window of its own, over the screen. The picture is then of both. */
    private var withQuestion = false

    private fun take(name: String) {
        screen.waitForIdle()
        if (withQuestion) captureScreenRoboImage("src/test/pictures/$name.png") else screen.onRoot().captureRoboImage("src/test/pictures/$name.png")
    }

    private fun title(language: String, slug: String): String = tree("$language.json").recipes().first { it.text("slug") == slug }.text("title")

    private fun index(language: String, kept: Kept = Memory()) {
        // The recipes that are named, and the tags that they carry: a new recipe changes no picture, with a new tag either.
        val library = Library(
            changed(language) { whole ->
                val named = whole.recipes().filter { it.text("slug") in onIndex }
                val carried = named.flatMap { it.texts("tags") }
                whole.with("recipes" to JsonArray(named), "tags" to JsonArray(whole.objects("tags").filter { it.text("id") in carried }))
            },
        )
        assertEquals(onIndex.size, library.shown(language).recipes.size, "a recipe of the picture is gone")
        screen.show(library = library, kept = kept, phone = listOf(language))
    }

    @Test
    @Config(qualifiers = PHONE)
    fun `the index`() {
        index("sv")
        take("index-sv")
    }

    @Test
    @Config(qualifiers = DARK_PHONE)
    fun `the index on a dark phone, with a picked recipe`() {
        index("ru", Memory(list = stored(recipes = listOf(whole to 4))))
        take("index-ru-dark")
    }

    private fun recipe(language: String) {
        screen.show(phone = listOf(language))
        screen.openRecipe(title(language, whole))
    }

    @Test
    @Config(qualifiers = WHOLE)
    fun `a recipe in Swedish`() {
        recipe("sv")
        take("recipe-sv")
    }

    @Test
    @Config(qualifiers = WHOLE)
    fun `a recipe in Finnish`() {
        recipe("fi")
        take("recipe-fi")
    }

    @Test
    @Config(qualifiers = WHOLE)
    fun `a recipe in English`() {
        recipe("en")
        take("recipe-en")
    }

    @Test
    @Config(qualifiers = WHOLE)
    fun `a recipe in Russian`() {
        recipe("ru")
        take("recipe-ru")
    }

    @Test
    @Config(qualifiers = WHOLE_DARK)
    fun `a recipe at twice its servings, on a dark phone`() {
        val file = tree("en.json")
        val own = file.recipes().first { it.text("slug") == whole }.getValue("servings").toString().toInt()
        recipe("en")
        repeat(own) { screen.onNode(hasContentDescription(file.siteText("list_more"))).performClick() }
        take("recipe-en-twice-dark")
    }

    @Test
    @Config(qualifiers = PHONE)
    fun `a recipe with a choice`() {
        screen.show(phone = listOf("en"))
        screen.openRecipe(title("en", choice))
        screen.onAllNodes(hasTestTag(ONE_OF_TAG), useUnmergedTree = true).onFirst().performScrollTo()
        take("recipe-choice-en")
    }

    @Test
    @Config(qualifiers = PHONE)
    fun `the licences`() {
        val file = tree("en.json")
        screen.show(phone = listOf("en"))
        screen.onNodeWithTag(INDEX_TAG).performScrollToNode(hasText(file.siteText("app_licences")))
        screen.onNodeWithText(file.siteText("app_licences")).performClick()
        take("licences-en")
    }

    @Test
    @Config(qualifiers = PHONE)
    fun `the index narrowed by a search and a tag`() {
        index("en")
        screen.onNodeWithTag(SEARCH_TAG).performTextReplacement("SOUP")
        screen.onNodeWithTag(FILTER_TAG + "vegetarian").performClick()
        take("index-search-en")
    }

    private fun estimate(language: String) {
        val file = tree("$language.json")
        screen.show(phone = listOf(language))
        screen.openRecipe(title(language, choice))
        screen.onNode(hasText(file.siteText("estimate_more")) and hasClickAction()).performScrollTo().performClick()
        screen.onNode(hasText(file.siteText("source"), substring = true)).performScrollTo()
    }

    @Test
    @Config(qualifiers = TALL)
    fun `the estimate of a recipe, with its vitamins and minerals open`() {
        estimate("en")
        take("estimate-en")
    }

    @Test
    @Config(qualifiers = TALL_DARK)
    fun `the estimate of a recipe in Russian, on a dark phone`() {
        estimate("ru")
        take("estimate-ru-dark")
    }

    private fun figures(language: String) {
        val file = tree("$language.json")
        val library = Library(
            changed(language) { whole ->
                val named = whole.nutrition().objects("ingredients").filter { it.text("id") in foods }
                assertEquals(foods.size, named.size, "an ingredient of the picture is gone")
                whole.with("nutrition" to whole.nutrition().with("ingredients" to JsonArray(named)))
            },
        )
        screen.show(library = library, phone = listOf(language))
        screen.onNodeWithTag(INDEX_TAG).performScrollToNode(hasText(file.siteText("nutrition_title")))
        screen.onNode(hasText(file.siteText("nutrition_title")) and hasClickAction()).performClick()
    }

    @Test
    @Config(qualifiers = TALL)
    fun `the ingredients' figures`() {
        figures("en")
        take("figures-en")
    }

    @Test
    @Config(qualifiers = PHONE)
    fun `an entry of the ingredients' figures, in Finnish`() {
        figures("fi")
        screen.onNodeWithTag(FIGURES_TAG).performScrollToNode(hasTestTag(FOOD_TAG + "egg"))
        take("figures-entry-fi")
    }

    /** The shopping list of a data file of the tables of cases, in the data file's language. */
    private fun list(data: String, stored: String, shared: String? = null) {
        val file = listData(data)
        screen.show(library = withList(file), kept = Memory(list = stored), phone = listOf(file.text("language")), shared = shared)
        screen.waitForIdle()
        if (shared == null) {
            screen.openList(file.text("language"))
        }
    }

    @Test
    @Config(qualifiers = PHONE)
    fun `a shopping list with no recipe`() {
        screen.show(phone = listOf("sv"))
        screen.openList("sv")
        take("list-empty-sv")
    }

    @Test
    @Config(qualifiers = TALL)
    fun `a shopping list by store section, with something ticked and something left off`() {
        list("en-choices", stored(recipes = listOf("pancakes" to 4, "soup" to 2), added = listOf("salt"), removed = listOf("jam"), ticked = listOf("egg")))
        take("list-en")
    }

    @Test
    @Config(qualifiers = TALL)
    fun `a shopping list that follows a store's shelves`() {
        list("stocked", stored(recipes = listOf("pancakes" to 4, "soup" to 2), ticked = listOf("onion"), store = "big-market"))
        take("list-store-en")
    }

    @Test
    @Config(qualifiers = TALL_DARK)
    fun `a link that carries another list, in Russian on a dark phone`() {
        val theirs = json(stored(recipes = listOf("desert" to 6))).jsonObject
        list("ru", stored(recipes = listOf("uzhin" to 2, "desert" to 4), ticked = listOf("yogurt"), store = "u-doma"), shared = "https://example.org/ru/shopping-list.html#" + fragment(theirs))
        take("list-link-ru-dark")
    }

    private fun short(copy: (String) -> Boolean = { true }): kotlinx.serialization.json.JsonObject {
        screen.show(library = withList(listData("en")), kept = Memory(list = stored(recipes = listOf("pancakes" to 4))), phone = listOf("en"), copy = copy)
        screen.openList("en")
        return tree("en.json")
    }

    @Test
    @Config(qualifiers = PHONE)
    fun `the question before the list is emptied`() {
        short()
        screen.onNodeWithTag(CLEAR_TAG).performScrollTo().performClick()
        withQuestion = true
        take("list-clear-en")
    }

    @Test
    @Config(qualifiers = PHONE)
    fun `a copy that the phone did not take`() {
        val file = short(copy = { false })
        screen.onNode(hasText(file.siteText("list_copy_link")) and hasClickAction()).performScrollTo().performClick()
        screen.onNode(hasText(file.siteText("app_list_read")) and hasClickAction()).performScrollTo()
        take("list-copy-en")
    }

    /**
     * The widget of a data file of the tables of cases, drawn as a home screen draws it: inside
     * the part of Android's own that holds a widget, three cells wide and four tall, on a
     * wallpaper of one colour.
     */
    private fun widget(data: String, stored: String) {
        val file = listData(data)
        val shown = withList(file).shown(file.text("language"))
        screen.setContent {
            Box(Modifier.background(if (isSystemInDarkTheme()) Color(0xFF20262B) else Color(0xFF8A99A6)).padding(24.dp)) {
                AndroidView(
                    modifier = Modifier.size(width = 300.dp, height = 400.dp),
                    factory = { context ->
                        AppWidgetHostView(context).also { host ->
                            host.addView(widgetViews(context, 1, shown, parse(stored)).apply(context, host))
                            // A list that scrolls shows its bar for a moment after it is drawn, and then fades it.
                            // A picture must come out the same each time.
                            host.findViewById<ListView>(R.id.widget_items).isVerticalScrollBarEnabled = false
                        }
                    },
                )
            }
        }
    }

    @Test
    @Config(qualifiers = PHONE)
    fun `the widget with a store's shelves`() {
        widget("stocked", stored(recipes = listOf("pancakes" to 4, "soup" to 2), ticked = listOf("onion"), store = "big-market"))
        take("widget-store-en")
    }

    @Test
    @Config(qualifiers = DARK_PHONE)
    fun `the widget by store section, in Russian on a dark phone`() {
        widget("ru", stored(recipes = listOf("uzhin" to 2, "desert" to 4), ticked = listOf("yogurt")))
        take("widget-ru-dark")
    }

    @Test
    @Config(qualifiers = PHONE)
    fun `the widget with no recipe picked`() {
        widget("sv", stored())
        take("widget-empty-sv")
    }

    // A moment of the test's own, at which every picture of a timer is taken.
    private val noon = 1_798_113_600_000L

    /** The first time of a named recipe that is of so many minutes, as a timer that ends in so many seconds, or ended so many ago. */
    private fun timer(id: Int, slug: String, minutes: Int, ends: Long): Timer {
        val steps = tree("en.json").recipes().first { it.text("slug") == slug }.objects("steps")
        val step = steps.indexOfFirst { step -> step.objects("times").any { it.getValue("minutes").jsonPrimitive.content.toInt() == minutes } }
        assertTrue(step >= 0, "$slug has no step of $minutes minutes any more")
        return Timer(id, slug, step, 0, minutes, noon + ends * 1000)
    }

    /** A recipe with timers that are kept, scrolled to the step of one of them. */
    private fun timers(language: String, timers: List<Timer>, canRing: Boolean = true) {
        screen.show(phone = listOf(language), kept = Memory(timers = stringifyTimers(Timers(timers, next = timers.size + 1))), clock = { noon }, canRing = { canRing })
        screen.openRecipe(title(language, whole))
        val own = timers.first { it.slug == whole }
        screen.onNodeWithTag(TIMER_TAG + "${own.step}.${own.time}").performScrollTo()
    }

    @Test
    @Config(qualifiers = TALL)
    fun `two timers, one of which is up, above a recipe with its own on its step`() {
        timers("en", listOf(timer(1, choice, 25, ends = -40), timer(2, whole, 20, ends = 754)))
        take("timers-en")
    }

    @Test
    @Config(qualifiers = TALL_DARK)
    fun `a timer on a phone that shows no notification, in Russian on a dark phone`() {
        timers("ru", listOf(timer(1, whole, 20, ends = 1200)), canRing = false)
        take("timers-silent-ru-dark")
    }
}
