package io.github.vronnblom.recipes

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollToNode
import io.github.vronnblom.recipes.screens.CARD_TAG
import io.github.vronnblom.recipes.screens.INDEX_TAG
import kotlin.test.assertEquals
import kotlin.test.assertTrue
import kotlinx.serialization.json.JsonObject
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** The index: every recipe of the repository, in each site language, as the application's data lists them. */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = PHONE)
class IndexTest {
    @get:Rule(order = 0)
    val window = PlainWindow()

    @get:Rule(order = 1)
    val screen = createComposeRule()

    /** What a card says: the title, the description, the total time and the names of the tags. */
    private fun JsonObject.card(file: JsonObject): List<String> {
        val names = file.objects("tags").associate { it.text("id") to it.text("name") }
        return listOfNotNull(text("title"), textOrNull("description"), textOrNull("total_time")) + texts("tags").map { names.getValue(it) }
    }

    @Test
    fun `the index lists every recipe of the repository in each language, in the data's order`() {
        var now = languages().first()
        screen.show(phone = listOf(now))
        for (language in languages()) {
            screen.choose(language, now)
            now = language
            val file = tree("$language.json")
            screen.onNodeWithText(file.siteText("site_title")).assertIsDisplayed()
            val recipes = file.recipes()
            assertTrue(recipes.isNotEmpty(), "$language has no recipe")
            val titles = recipes.map { it.text("title") }
            var above: String? = null
            for (recipe in recipes) {
                val title = recipe.text("title")
                screen.onNodeWithTag(INDEX_TAG).performScrollToNode(card(title))
                val node = screen.onNode(card(title)).assertIsDisplayed().fetchSemanticsNode()
                assertEquals(recipe.card(file), node.words(), "$language: $title")
                // The card before it in the data stands above it on the screen.
                above?.let { before ->
                    val earlier = screen.onAllNodes(card(before)).fetchSemanticsNodes()
                    assertEquals(1, earlier.size, "$language: $before is not drawn beside $title")
                    assertTrue(earlier.single().boundsInRoot.bottom <= node.boundsInRoot.top, "$language: $before is not above $title")
                }
                above = title
                // No card is of a recipe that the language's data lacks.
                for (shown in screen.onAllNodes(hasTestTag(CARD_TAG)).fetchSemanticsNodes()) {
                    assertTrue(shown.words().first() in titles, "$language: ${shown.words()}")
                }
            }
        }
    }

    @Test
    fun `a card opens its recipe, and the arrow leads back to the index`() {
        val language = languages().first()
        val file = tree("$language.json")
        val recipe = file.recipes().last()
        screen.show(phone = listOf(language))
        screen.openRecipe(recipe.text("title"))
        screen.onNodeWithTag(INDEX_TAG).assertDoesNotExist()
        screen.onNode(hasText(recipe.objects("steps").first().text("text"))).assertExists()
        screen.back(language)
        // The index is where the reader left it: at the card they opened.
        screen.onNode(card(recipe.text("title"))).assertIsDisplayed()
    }

    @Test
    fun `an index with no recipe says so`() {
        val language = languages().first()
        screen.show(library = Library(made(language) { emptyList() }), phone = listOf(language))
        screen.onNodeWithText(tree("$language.json").siteText("no_recipes")).assertIsDisplayed()
        screen.onAllNodes(hasTestTag(CARD_TAG)).fetchSemanticsNodes().let { assertEquals(0, it.size) }
    }

    @Test
    fun `a card shows the recipe's main photo`() {
        val language = languages().first()
        val asked = mutableListOf<Pair<String, String>>()
        val library = Library(made(language) { recipes -> listOf(recipes.first().with("photos" to json("""["main.png", "more.png"]"""))) })
        val slug = tree("$language.json").recipes().first().text("slug")
        screen.show(library = library, phone = listOf(language), photos = { recipe, name ->
            asked += recipe to name
            picture()
        })
        screen.waitForIdle()
        assertEquals(listOf(slug to "main.png"), asked)
    }
}
