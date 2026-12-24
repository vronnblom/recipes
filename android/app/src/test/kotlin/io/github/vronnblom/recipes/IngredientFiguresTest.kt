package io.github.vronnblom.recipes

import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.semantics.getOrNull
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasAnyAncestor
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollToNode
import io.github.vronnblom.recipes.screens.DarkColours
import io.github.vronnblom.recipes.screens.FIGURES_TAG
import io.github.vronnblom.recipes.screens.FOOD_LINK_TAG
import io.github.vronnblom.recipes.screens.FOOD_TAG
import io.github.vronnblom.recipes.screens.INDEX_TAG
import io.github.vronnblom.recipes.screens.LightColours
import io.github.vronnblom.recipes.screens.NUMBER_TAG
import io.github.vronnblom.recipes.screens.TABLE_TAG
import kotlin.test.assertEquals
import kotlin.test.assertTrue
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonObject
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * The screen of the ingredients' figures: what the site's page of them shows, from the
 * application's data (AD-16). The food tables' credits stand on the screen itself, so no figure
 * is further than that from whose it is (ADR 0017).
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = PHONE)
class IngredientFiguresTest {
    @get:Rule(order = 0)
    val window = PlainWindow()

    @get:Rule(order = 1)
    val screen = createComposeRule()

    /** Opens the screen from the index, by the link under the recipes. */
    private fun openFigures(language: String, library: Library = packedLibrary(), opened: Opened = Opened()) {
        val file = tree("$language.json")
        screen.show(library = library, phone = listOf(language), open = opened)
        screen.onNodeWithTag(INDEX_TAG).performScrollToNode(hasText(file.siteText("nutrition_title")))
        screen.onNode(hasText(file.siteText("nutrition_title")) and hasClickAction()).performClick()
        screen.waitForIdle()
    }

    /** What an ingredient's entry says, in order: its name, its figures for 100 g or that it has none, their source, and its weights. */
    private fun JsonObject.entry(file: JsonObject): List<String> = buildList {
        add(headed(text("name")))
        val figures = get("figures")?.jsonObject
        if (figures == null) {
            add(file.siteText("nutrition_none"))
        } else {
            add(file.siteText("nutrition_per_100g"))
            for (row in figures.objects("label") + figures.objects("others")) {
                add(row.text("name"))
                add(row.written { it.text("per_100g") })
            }
            add(getValue("source").jsonObject.text("text"))
        }
        for (weight in objects("weights")) {
            add("${weight.text("label")} ${weight.text("amount")}\u00a0${weight.text("unit")} (${weight.text("origin")})")
        }
    }

    private val aLink = SemanticsMatcher("leads to an ingredient's entry") { it.config.getOrNull(SemanticsProperties.TestTag)?.startsWith(FOOD_LINK_TAG) == true }

    @Test
    fun `the screen reads as the data has it, in each language`() {
        var now = languages().first()
        openFigures(now)
        for (language in languages()) {
            screen.choose(language, now)
            now = language
            val file = tree("$language.json")
            val nutrition = file.nutrition()
            val list = screen.onNodeWithTag(FIGURES_TAG)
            screen.onNodeWithTag(INDEX_TAG).assertDoesNotExist()
            // What the figures are, and how a recipe's figures are estimated from them.
            list.performScrollToNode(hasText(file.siteText("nutrition_title")) and SemanticsMatcher.keyIsDefined(SemanticsProperties.Heading))
            for (key in listOf("nutrition_intro", "nutrition_how", "nutrition_how_sum", "nutrition_how_left_out", "nutrition_how_estimate")) {
                list.performScrollToNode(hasText(file.siteText(key)))
            }
            // Whose the figures are: each food table with the words it asks to be named by (ADR 0017).
            val tables = nutrition.objects("tables")
            assertTrue(tables.isNotEmpty(), language)
            list.performScrollToNode(hasText(file.siteText("nutrition_sources")))
            list.performScrollToNode(hasText(file.siteText("nutrition_sources_text")))
            for (table in tables) {
                val own = hasAnyAncestor(hasTestTag(TABLE_TAG + table.text("id")))
                list.performScrollToNode(hasTestTag(TABLE_TAG + table.text("id")))
                screen.onNode(own and hasText(table.text("name")) and hasClickAction()).assertIsDisplayed()
                screen.onNode(own and hasText(table.text("credit"))).assertIsDisplayed()
                screen.onNode(own and hasText("${file.siteText("nutrition_edition")}: ${table.text("edition")}")).assertIsDisplayed()
                screen.onNode(own and hasText("${file.siteText("nutrition_licence")}: ${table.text("licence")}") and hasClickAction()).assertIsDisplayed()
            }
            // Every ingredient of the catalogue, in the data's order: first as a list of names, then each with its entry.
            val foods = nutrition.objects("ingredients")
            assertTrue(foods.isNotEmpty(), language)
            list.performScrollToNode(hasText(file.siteText("ingredients")) and SemanticsMatcher.keyIsDefined(SemanticsProperties.Heading))
            list.performScrollToNode(aLink)
            assertEquals(foods.map { headed(it.text("name")) }, screen.wordsOf(aLink).flatten(), language)
            var above: String? = null
            for (food in foods) {
                val id = food.text("id")
                list.performScrollToNode(hasTestTag(FOOD_TAG + id))
                assertEquals(food.entry(file), screen.wordsOf(hasAnyAncestor(hasTestTag(FOOD_TAG + id))).flatten(), "$language/$id")
                above?.let { before ->
                    val earlier = screen.onAllNodes(hasTestTag(FOOD_TAG + before)).fetchSemanticsNodes()
                    if (earlier.isNotEmpty()) {
                        assertTrue(earlier.single().positionInRoot.y < screen.onNodeWithTag(FOOD_TAG + id).fetchSemanticsNode().positionInRoot.y, "$language: $before is not above $id")
                    }
                }
                above = id
            }
        }
    }

    @Test
    fun `a food table's name and its licence open in the phone's browser`() {
        val language = languages().first()
        val file = tree("$language.json")
        val opened = Opened()
        openFigures(language, opened = opened)
        val tables = file.nutrition().objects("tables")
        for (table in tables) {
            val own = hasAnyAncestor(hasTestTag(TABLE_TAG + table.text("id")))
            screen.onNodeWithTag(FIGURES_TAG).performScrollToNode(hasTestTag(TABLE_TAG + table.text("id")))
            screen.onNode(own and hasText(table.text("name")) and hasClickAction()).performClick()
            screen.onNode(own and hasText("${file.siteText("nutrition_licence")}: ${table.text("licence")}") and hasClickAction()).performClick()
        }
        assertEquals(tables.flatMap { listOf(it.text("address"), it.text("licence_address")) }, opened.addresses)
    }

    @Test
    fun `a name in the list of ingredients leads to the ingredient's entry`() {
        val language = languages().first()
        val foods = tree("$language.json").nutrition().objects("ingredients")
        openFigures(language)
        val last = foods.last().text("id")
        screen.onNodeWithTag(FOOD_TAG + last).assertDoesNotExist()
        screen.onNodeWithTag(FIGURES_TAG).performScrollToNode(hasTestTag(FOOD_LINK_TAG + last))
        screen.onNodeWithTag(FOOD_LINK_TAG + last).performClick()
        screen.waitForIdle()
        screen.onNodeWithTag(FOOD_TAG + last).assertIsDisplayed()
    }

    @Test
    fun `an ingredient with no figures says so, and has no source`() {
        // An ingredient of the test's own: the catalogue's may one day all have figures.
        val language = languages().first()
        val file = tree("$language.json")
        val bare = json("""{"id": "bare", "name": "ärtor utan siffror", "weights": []}""").jsonObject
        val weighed = json("""{"id": "weighed", "name": "weighed", "weights": [{"label": "1 dl weighs", "amount": "60", "unit": "g", "origin": "weighed"}]}""").jsonObject
        val library = Library(changed(language) { it.with("nutrition" to it.nutrition().with("ingredients" to JsonArray(listOf(bare, weighed)))) })
        openFigures(language, library = library)
        val list = screen.onNodeWithTag(FIGURES_TAG)
        list.performScrollToNode(hasTestTag(FOOD_TAG + "bare"))
        assertEquals(listOf("Ärtor utan siffror", file.siteText("nutrition_none")), screen.wordsOf(hasAnyAncestor(hasTestTag(FOOD_TAG + "bare"))).flatten())
        list.performScrollToNode(hasTestTag(FOOD_TAG + "weighed"))
        assertEquals(listOf("Weighed", file.siteText("nutrition_none"), "1 dl weighs 60\u00a0g (weighed)"), screen.wordsOf(hasAnyAncestor(hasTestTag(FOOD_TAG + "weighed"))).flatten())
        screen.onAllNodes(hasTestTag(NUMBER_TAG), useUnmergedTree = true).fetchSemanticsNodes().let { assertEquals(0, it.size) }
    }

    @Test
    fun `a collection with no figure names no food table here either`() {
        val language = languages().first()
        val file = tree("$language.json")
        val library = Library(changed(language) { it.with("nutrition" to it.nutrition().with("tables" to JsonArray(emptyList()), "ingredients" to JsonArray(emptyList()))) })
        openFigures(language, library = library)
        screen.onNodeWithTag(FIGURES_TAG).performScrollToNode(hasText(file.siteText("ingredients")))
        screen.onNodeWithText(file.siteText("nutrition_sources")).assertDoesNotExist()
        screen.onNodeWithText(file.siteText("nutrition_sources_text")).assertDoesNotExist()
    }

    @Test
    fun `the arrow leads back to the index`() {
        val language = languages().first()
        openFigures(language)
        screen.back(language)
        screen.onNodeWithTag(FIGURES_TAG).assertDoesNotExist()
        screen.onNodeWithTag(INDEX_TAG).assertIsDisplayed()
    }

    private fun assertOneColour(ink: androidx.compose.ui.graphics.Color) {
        val language = languages().first()
        val foods = tree("$language.json").nutrition().objects("ingredients").filter { "figures" in it }
        assertTrue(foods.size > 1)
        openFigures(language)
        // ADR 0023: no figure is marked with a colour, whatever it is of and however large.
        for (food in listOf(foods.first(), foods.last())) {
            screen.onNodeWithTag(FIGURES_TAG).performScrollToNode(hasTestTag(FOOD_TAG + food.text("id")))
            val numbers = screen.onAllNodes(hasTestTag(NUMBER_TAG) and hasAnyAncestor(hasTestTag(FOOD_TAG + food.text("id"))), useUnmergedTree = true).fetchSemanticsNodes()
            val figures = food.getValue("figures").jsonObject
            assertEquals(figures.objects("label").size + figures.objects("others").size, numbers.size)
            assertEquals(setOf(ink), numbers.map { it.colour() }.toSet())
        }
    }

    @Test
    fun `no figure has a colour of its own`() = assertOneColour(LightColours.ink)

    @Test
    @Config(qualifiers = DARK_PHONE)
    fun `no figure has a colour of its own on a dark phone`() = assertOneColour(DarkColours.ink)
}
