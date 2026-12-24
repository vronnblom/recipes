package io.github.vronnblom.recipes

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
import com.github.takahirom.roborazzi.captureRoboImage
import io.github.vronnblom.recipes.screens.INDEX_TAG
import io.github.vronnblom.recipes.screens.ONE_OF_TAG
import kotlin.test.assertEquals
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
 * The pictures show recipes that are named here, so a new recipe changes none of them. A change
 * to one of the named recipes, or to a site text, changes some: take them anew with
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
    private val onIndex = listOf("artsoppa", "lohikeitto", "pannkakor")

    /** A short recipe with a note, for the pictures of a whole recipe. */
    private val whole = "pannkakor"

    /** A recipe with a choice. */
    private val choice = "focaccia"

    // A window as tall as a whole short recipe, so that one picture shows all of it.
    private companion object {
        const val DARK_PHONE = "w412dp-h915dp-night-xhdpi"
        const val TALL = "w412dp-h1700dp-xhdpi"
        const val TALL_DARK = "w412dp-h1700dp-night-xhdpi"
    }

    private fun take(name: String) {
        screen.waitForIdle()
        screen.onRoot().captureRoboImage("src/test/pictures/$name.png")
    }

    private fun title(language: String, slug: String): String = tree("$language.json").recipes().first { it.text("slug") == slug }.text("title")

    private fun index(language: String) {
        val library = Library(made(language) { recipes -> recipes.filter { it.text("slug") in onIndex } })
        assertEquals(onIndex.size, library.shown(language).recipes.size, "a recipe of the picture is gone")
        screen.show(library = library, phone = listOf(language))
    }

    @Test
    @Config(qualifiers = PHONE)
    fun `the index`() {
        index("sv")
        take("index-sv")
    }

    @Test
    @Config(qualifiers = DARK_PHONE)
    fun `the index on a dark phone`() {
        index("ru")
        take("index-ru-dark")
    }

    private fun recipe(language: String) {
        screen.show(phone = listOf(language))
        screen.openRecipe(title(language, whole))
    }

    @Test
    @Config(qualifiers = TALL)
    fun `a recipe in Swedish`() {
        recipe("sv")
        take("recipe-sv")
    }

    @Test
    @Config(qualifiers = TALL)
    fun `a recipe in Finnish`() {
        recipe("fi")
        take("recipe-fi")
    }

    @Test
    @Config(qualifiers = TALL)
    fun `a recipe in English`() {
        recipe("en")
        take("recipe-en")
    }

    @Test
    @Config(qualifiers = TALL)
    fun `a recipe in Russian`() {
        recipe("ru")
        take("recipe-ru")
    }

    @Test
    @Config(qualifiers = TALL_DARK)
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
}
