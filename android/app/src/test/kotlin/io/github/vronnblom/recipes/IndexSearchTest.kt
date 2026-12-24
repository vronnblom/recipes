package io.github.vronnblom.recipes

import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.semantics.getOrNull
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsNotSelected
import androidx.compose.ui.test.assertIsSelected
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.StateRestorationTester
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.test.performTextReplacement
import io.github.vronnblom.recipes.screens.CARD_TAG
import io.github.vronnblom.recipes.screens.FILTER_TAG
import io.github.vronnblom.recipes.screens.INDEX_TAG
import io.github.vronnblom.recipes.screens.SEARCH_TAG
import io.github.vronnblom.recipes.screens.SERVINGS_TAG
import io.github.vronnblom.recipes.screens.STATUS_TAG
import java.text.Normalizer
import kotlin.test.assertEquals
import kotlin.test.assertTrue
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * The search and the tags on the index (ADR 0012, AD-10). What a search finds is the rule of
 * rules/Search.kt, which its own tests hold to tests/search.json. These hold the screen to the
 * same table: the cards that a reader sees are the ones the table names.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = TALL)
class IndexSearchTest {
    @get:Rule(order = 0)
    val window = PlainWindow()

    @get:Rule(order = 1)
    val screen = createComposeRule()

    private val language = languages().first()
    private val file = tree("$language.json")

    private val searchTable = table("search.json").jsonObject

    /** The cards of the table, by slug: each has what a search finds it by, the title first, and its tags. */
    private val cards = searchTable.getValue("cards").jsonObject.mapValues { it.value.jsonObject }

    /** The tags that some card carries, in the order they are first met. An index offers these and no other. */
    private val offered = cards.values.flatMap { it.texts("tags") }.distinct()

    /** The table's cards as the recipes of an index: each is a recipe of the packed data, found by what the table says. */
    private fun library(): Library {
        val base = file.recipes().first()
        return Library(
            changed(language) { whole ->
                whole.with(
                    "tags" to JsonArray(offered.map { JsonObject(mapOf("id" to JsonPrimitive(it), "name" to JsonPrimitive("#$it"))) }),
                    "recipes" to JsonArray(
                        cards.map { (slug, card) ->
                            // A card of nothing but a title and its tags: all six are then drawn at once, and a test reads which are shown.
                            JsonObject(base - "description" - "total_time" - "estimate").with(
                                "slug" to JsonPrimitive(slug),
                                "title" to card.list("lines").first(),
                                "search" to card.list("lines"),
                                "tags" to card.list("tags"),
                            )
                        },
                    ),
                )
            },
        )
    }

    private val aFilter = SemanticsMatcher("is a tag's button") { it.config.getOrNull(SemanticsProperties.TestTag)?.startsWith(FILTER_TAG) == true }

    private fun title(slug: String): String = cards.getValue(slug).texts("lines").first()

    private fun shown(): List<String> = screen.wordsOf(hasTestTag(CARD_TAG)).map { it.first() }

    private fun type(query: String) {
        screen.onNodeWithTag(SEARCH_TAG).performTextReplacement(query)
        screen.waitForIdle()
    }

    private fun press(tag: String) {
        screen.onNodeWithTag(FILTER_TAG + tag).performClick()
        screen.waitForIdle()
    }

    private fun chosen(): List<String> = offered.filter { tag ->
        screen.onNodeWithTag(FILTER_TAG + tag).fetchSemanticsNode().config.getOrNull(SemanticsProperties.Selected) == true
    }

    @Test
    fun `a search and a tag narrow the index as the table says`() {
        screen.show(library = library(), phone = listOf(language))
        val cases = searchTable.getValue("found").jsonArray.map { it.jsonObject }
        var held = 0
        for (case in cases) {
            for (row in case.objects("rows")) {
                val tags = row.texts("tags")
                // An index has a button only for a tag that a recipe carries. What a tag without one finds is the rule's own test.
                if (!offered.containsAll(tags)) {
                    continue
                }
                val where = "${case.text("name")}: $row"
                type(row.text("query"))
                for (tag in chosen()) {
                    press(tag)
                }
                tags.forEach(::press)
                assertEquals(tags.toSet(), chosen().toSet(), where)
                assertEquals(row.texts("shown").map(::title), shown(), where)
                // The box holds what was typed, with its spaces: a reader types the space before the next word.
                assertEquals(row.text("query"), screen.onNodeWithTag(SEARCH_TAG).fetchSemanticsNode().config[SemanticsProperties.EditableText].text, where)
                held++
                // The line under the tags says how many recipes are shown, while the search narrows the index at all.
                val narrowed = tags.isNotEmpty() || row.text("query").any { !it.isWhitespace() && it != '\u00a0' && it != '\u202f' && it != '\u3000' }
                val status = screen.wordsOf(hasTestTag(STATUS_TAG)).flatten()
                assertEquals(if (narrowed) listOf("${file.siteText("search_shown")} ${row.texts("shown").size}") else emptyList(), status, where)
                assertEquals(narrowed, screen.onAllNodes(hasText(file.siteText("search_reset"))).fetchSemanticsNodes().isNotEmpty(), where)
                assertEquals(row.texts("shown").isEmpty(), screen.onAllNodes(hasText(file.siteText("search_none"))).fetchSemanticsNodes().isNotEmpty(), where)
            }
        }
        assertTrue(held > 40, "$held rows of the table were held to the screen")
    }

    @Test
    fun `the search is labelled, and has a button for each tag that a recipe carries, by the tag's name`() {
        screen.show(phone = listOf(language))
        screen.onNodeWithText(file.siteText("search_label")).assertIsDisplayed()
        screen.onNode(hasTestTag(SEARCH_TAG) and hasContentDescription(file.siteText("search_label"))).assertIsDisplayed()
        // AD-8: the tags of the data are the ones a reader filters by, in the data's order.
        val tags = file.objects("tags")
        assertTrue(tags.isNotEmpty())
        var before = Pair(Float.NEGATIVE_INFINITY, Float.NEGATIVE_INFINITY)
        for (tag in tags) {
            val node = screen.onNode(hasTestTag(FILTER_TAG + tag.text("id")) and hasText(tag.text("name"))).assertIsDisplayed().assertIsNotSelected().fetchSemanticsNode()
            val place = Pair(node.positionInRoot.y, node.positionInRoot.x)
            assertTrue(compareValuesBy(before, place, { it.first }, { it.second }) < 0, tag.text("id"))
            before = place
        }
        assertEquals(tags.size, screen.onAllNodes(aFilter).fetchSemanticsNodes().size)
        screen.onNodeWithTag(STATUS_TAG).assertDoesNotExist()
        screen.onNodeWithText(file.siteText("search_reset")).assertDoesNotExist()
        screen.onNodeWithText(file.siteText("search_none")).assertDoesNotExist()
    }

    @Test
    fun `a tag narrows the repository's own index to the recipes that carry it, and the button shows all again`() {
        screen.show(phone = listOf(language))
        val recipes = file.recipes()
        val tag = file.objects("tags").first().text("id")
        val carrying = recipes.filter { tag in it.texts("tags") }
        assertTrue(carrying.isNotEmpty() && carrying.size < recipes.size, "$tag is carried by ${carrying.size} of ${recipes.size}")
        press(tag)
        screen.onNodeWithTag(FILTER_TAG + tag).assertIsSelected()
        // Every card that is drawn carries the tag, and each recipe that carries it has its card.
        val titles = carrying.map { it.text("title") }
        for (title in titles) {
            screen.onNodeWithTag(INDEX_TAG).performScrollToNode(card(title))
            assertTrue(shown().all { it in titles }, "$title: ${shown()}")
        }
        screen.onNodeWithTag(INDEX_TAG).performScrollToNode(hasTestTag(STATUS_TAG))
        assertEquals(listOf(listOf("${file.siteText("search_shown")} ${carrying.size}")), screen.wordsOf(hasTestTag(STATUS_TAG)))
        screen.onNode(hasText(file.siteText("search_reset")) and hasClickAction()).performClick()
        screen.waitForIdle()
        screen.onNodeWithTag(FILTER_TAG + tag).assertIsNotSelected()
        screen.onNodeWithTag(STATUS_TAG).assertDoesNotExist()
        for (recipe in recipes) {
            screen.onNodeWithTag(INDEX_TAG).performScrollToNode(card(recipe.text("title")))
        }
    }

    /** A name as a keyboard without marks writes it in capitals: ÄRTOR as ARTOR. */
    private fun plain(text: String): String = Normalizer.normalize(text, Normalizer.Form.NFD).replace(Regex("[\\u0300-\\u036f]"), "").uppercase()

    @Test
    fun `a recipe is found by an ingredient of the data, typed without its mark and in capitals`() {
        // The data's own names: a recipe is found by what its `search` holds (AD-10).
        screen.show(phone = listOf(language))
        val recipes = file.recipes()
        // An ingredient's name of one word, the last that any recipe has. A new recipe may have the same
        // word in a name of its own, so the test reads which recipes have it and names none.
        val word = recipes.flatMap { it.texts("search").drop(1) }.last { name -> name.none { it.isWhitespace() || it == '\u00a0' } }
        val having = recipes.filter { recipe -> recipe.texts("search").any { plain(word) in plain(it) } }
        assertTrue(having.isNotEmpty() && having.size < recipes.size, "$word is in ${having.size} of ${recipes.size}")
        type(plain(word))
        val titles = having.map { it.text("title") }
        for (title in titles) {
            screen.onNodeWithTag(INDEX_TAG).performScrollToNode(card(title))
            assertTrue(shown().all { it in titles }, "$title: ${shown()}")
        }
        screen.onNodeWithTag(INDEX_TAG).performScrollToNode(hasTestTag(STATUS_TAG))
        assertEquals(listOf(listOf("${file.siteText("search_shown")} ${having.size}")), screen.wordsOf(hasTestTag(STATUS_TAG)))
        type("")
        screen.onNodeWithTag(STATUS_TAG).assertDoesNotExist()
    }

    @Test
    fun `the index is as a reader left it after a recipe, with its search`() {
        val library = library()
        screen.show(library = library, phone = listOf(language))
        type("soppa")
        press("fish")
        assertEquals(listOf(title("lohikeitto")), shown())
        screen.openRecipe(title("lohikeitto"))
        screen.onNodeWithTag(INDEX_TAG).assertDoesNotExist()
        screen.back(language)
        assertEquals(listOf(title("lohikeitto")), shown())
        screen.onNode(hasTestTag(SEARCH_TAG) and hasText("soppa")).assertIsDisplayed()
        screen.onNodeWithTag(FILTER_TAG + "fish").assertIsSelected()
    }

    @Test
    fun `another language keeps the tags and not the words`() {
        // A tag is the same recipes in every language, and a word is not: the site's language switcher carries the one alone.
        val other = languages().first { it != language }
        screen.show(phone = listOf(language))
        val tag = file.objects("tags").first().text("id")
        type("x")
        press(tag)
        screen.choose(other, now = language)
        screen.onNodeWithTag(FILTER_TAG + tag).assertIsSelected()
        screen.onNode(hasTestTag(SEARCH_TAG) and hasText("x")).assertDoesNotExist()
        val carrying = tree("$other.json").recipes().count { tag in it.texts("tags") }
        screen.onNodeWithTag(INDEX_TAG).performScrollToNode(hasTestTag(STATUS_TAG))
        assertEquals(listOf(listOf("${tree("$other.json").siteText("search_shown")} $carrying")), screen.wordsOf(hasTestTag(STATUS_TAG)))
    }

    @Test
    fun `a tag on a recipe leads to the index with that tag alone`() {
        // On the site a recipe's tag is a link to the index filtered by it.
        screen.show(phone = listOf(language))
        // A recipe far down the index: the index is then shown from its top, where the search is.
        val recipe = file.recipes().last { it.texts("tags").size > 1 }
        val names = file.objects("tags").associate { it.text("id") to it.text("name") }
        val (first, second) = recipe.texts("tags")
        type("x")
        type("")
        press(first)
        screen.openRecipe(recipe.text("title"))
        screen.onNode(hasText(names.getValue(second)) and hasClickAction()).performScrollTo().performClick()
        screen.waitForIdle()
        screen.onNodeWithTag(INDEX_TAG).assertIsDisplayed()
        screen.onNodeWithTag(SEARCH_TAG).assertIsDisplayed()
        screen.onNodeWithTag(FILTER_TAG + second).assertIsSelected()
        screen.onNodeWithTag(FILTER_TAG + first).assertIsNotSelected()
        val carrying = file.recipes().count { second in it.texts("tags") }
        assertEquals(listOf(listOf("${file.siteText("search_shown")} $carrying")), screen.wordsOf(hasTestTag(STATUS_TAG)))
    }

    @Test
    fun `a tag on a recipe far down a long index leads to the top of the index`() {
        // Thirty recipes of the test's own, which all carry the tag: the narrowed index is as long as it was.
        val tags = file.objects("tags").map { it.text("id") }.take(2)
        assertEquals(2, tags.size)
        val names = file.objects("tags").associate { it.text("id") to it.text("name") }
        val base = file.recipes().first()
        val library = Library(
            made(language) {
                List(30) { base.with("slug" to JsonPrimitive("made-$it"), "title" to JsonPrimitive("Made number $it"), "search" to json("""["Made number $it"]"""), "tags" to JsonArray(tags.map(::JsonPrimitive))) }
            },
        )
        screen.show(library = library, phone = listOf(language))
        screen.openRecipe("Made number 29")
        screen.onNode(hasText(names.getValue(tags.last())) and hasClickAction()).performScrollTo().performClick()
        screen.waitForIdle()
        screen.onNodeWithTag(SEARCH_TAG).assertIsDisplayed()
        screen.onNodeWithTag(FILTER_TAG + tags.last()).assertIsSelected()
        screen.onNode(card("Made number 0")).assertIsDisplayed()
    }

    @Test
    fun `a turn of the phone keeps the search, the open recipe and its servings`() {
        // Android throws the window away and makes it anew. What a reader had on the screen is then read back from what was saved.
        val restoring = StateRestorationTester(screen)
        val recipe = file.recipes().last()
        val tag = recipe.texts("tags").first()
        screen.show(phone = listOf(language), restoring = restoring)
        type("  ")
        press(tag)
        screen.openRecipe(recipe.text("title"))
        screen.onNode(hasContentDescription(file.siteText("list_more"))).performClick()
        val servings = screen.onNodeWithTag(SERVINGS_TAG).fetchSemanticsNode().words().single()
        restoring.emulateSavedInstanceStateRestore()
        screen.waitForIdle()
        assertEquals(servings, screen.onNodeWithTag(SERVINGS_TAG).fetchSemanticsNode().words().single())
        screen.back(language)
        screen.onNodeWithTag(FILTER_TAG + tag).assertIsSelected()
        assertEquals("  ", screen.onNodeWithTag(SEARCH_TAG).fetchSemanticsNode().config[SemanticsProperties.EditableText].text)
        restoring.emulateSavedInstanceStateRestore()
        screen.waitForIdle()
        screen.onNodeWithTag(FILTER_TAG + tag).assertIsSelected()
    }

    @Test
    fun `an index with no recipe has no search`() {
        screen.show(library = Library(made(language) { emptyList() }), phone = listOf(language))
        screen.onNodeWithTag(SEARCH_TAG).assertDoesNotExist()
        screen.onNodeWithText(file.siteText("search_label")).assertDoesNotExist()
    }
}
