package io.github.vronnblom.recipes

import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasAnyAncestor
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performScrollToNode
import io.github.vronnblom.recipes.rules.scaledFigure
import io.github.vronnblom.recipes.screens.DarkColours
import io.github.vronnblom.recipes.screens.ESTIMATE_NOTICE_TAG
import io.github.vronnblom.recipes.screens.ESTIMATE_TAG
import io.github.vronnblom.recipes.screens.FIGURES_TAG
import io.github.vronnblom.recipes.screens.FIGURE_TAG
import io.github.vronnblom.recipes.screens.LINE_TAG
import io.github.vronnblom.recipes.screens.LightColours
import io.github.vronnblom.recipes.screens.NUMBER_TAG
import io.github.vronnblom.recipes.screens.SERVINGS_TAG
import io.github.vronnblom.recipes.screens.TABLE_TAG
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * A recipe's estimate of energy and nutrients, as the application's data has it (AD-15): the
 * figures never stand without their notice, a recipe with no counted line shows neither, and the
 * application works out no sum of its own. It only writes the whole recipe's figures again for
 * the servings a reader sets (ADR 0023).
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = PHONE)
class EstimateTest {
    @get:Rule(order = 0)
    val window = PlainWindow()

    @get:Rule(order = 1)
    val screen = createComposeRule()

    private fun JsonObject.own(): Int = getValue("servings").jsonPrimitive.content.toInt()

    private fun JsonObject.estimate(): JsonObject? = get("estimate")?.jsonObject

    /** What a row of figures says at some servings: the figure's name, its numbers for one serving, and those for the whole recipe. */
    private fun JsonObject.figure(file: JsonObject, own: Int, servings: Int): List<String> = listOf(
        text("name"),
        // A serving holds the same at any servings.
        written { it.text("serving") },
        // At the recipe's own servings the number is the build's. At others it is the rule's, which its table holds.
        written {
            if (servings == own) it.text("recipe") else scaledFigure(it.getValue("figure").jsonPrimitive.content.toDouble(), own, servings, file.text("decimal_mark"), it.has("whole_number"))
        },
    )

    private fun JsonObject.figures(keys: List<String>, file: JsonObject, own: Int, servings: Int = own): List<List<String>> =
        keys.flatMap { key -> objects(key).map { it.figure(file, own, servings) } }

    private fun figuresShown(): List<List<String>> = screen.wordsOf(hasTestTag(FIGURE_TAG))

    private fun noticeShown(): List<String> = screen.wordsOf(hasTestTag(ESTIMATE_NOTICE_TAG)).flatten()

    private fun press(file: JsonObject, key: String) {
        screen.onNode(hasContentDescription(file.siteText(key))).performScrollTo().performClick()
        screen.waitForIdle()
    }

    /** Opens or closes the vitamins and the minerals. */
    private fun more(file: JsonObject) {
        screen.onNode(hasText(file.siteText("estimate_more")) and hasClickAction()).performScrollTo().performClick()
        screen.waitForIdle()
    }

    @Test
    fun `a recipe's estimate reads as the data has it, in each language`() {
        var now = languages().first()
        screen.show(phone = listOf(now))
        var some = 0
        for (language in languages()) {
            screen.choose(language, now)
            now = language
            val file = tree("$language.json")
            for (recipe in file.recipes()) {
                val where = "$language/${recipe.text("slug")}"
                val own = recipe.own()
                val estimate = recipe.estimate()
                screen.openRecipe(recipe.text("title"))
                if (estimate == null) {
                    // AD-15: a recipe with no counted line has no estimate, and its screen then has nothing of one.
                    screen.onNodeWithTag(ESTIMATE_TAG).assertDoesNotExist()
                    screen.back(language)
                    continue
                }
                some++
                val inEstimate = hasAnyAncestor(hasTestTag(ESTIMATE_TAG))
                screen.onNode(hasText(file.siteText("estimate_title")) and SemanticsMatcher.keyIsDefined(SemanticsProperties.Heading) and inEstimate).assertExists()
                // What each column is for.
                screen.onNode(hasText(file.siteText("estimate_per_serving")) and inEstimate).assertExists()
                screen.onNode(hasText(file.siteText("estimate_whole_recipe")) and inEstimate).assertExists()
                // The figures of a food label. The vitamins and the minerals are closed at first.
                assertTrue(estimate.objects("label").isNotEmpty() && estimate.objects("others").isNotEmpty(), where)
                assertEquals(estimate.figures(listOf("label"), file, own), figuresShown(), where)
                assertEquals(estimate.texts("notice"), noticeShown(), where)
                screen.onNode(hasText(estimate.text("how")) and hasClickAction() and inEstimate).assertExists()
                more(file)
                assertEquals(estimate.figures(listOf("label", "others"), file, own), figuresShown(), where)
                // Every paragraph of the notice stands with the figures, in the one box, under them (ADR 0023).
                assertEquals(estimate.texts("notice"), noticeShown(), where)
                val lowest = screen.onAllNodes(hasTestTag(FIGURE_TAG)).fetchSemanticsNodes().maxOf { it.positionInRoot.y }
                for (paragraph in screen.onAllNodes(hasTestTag(ESTIMATE_NOTICE_TAG) and inEstimate).fetchSemanticsNodes().also { assertEquals(estimate.texts("notice").size, it.size, where) }) {
                    assertTrue(paragraph.positionInRoot.y > lowest, where)
                }
                more(file)
                assertEquals(estimate.figures(listOf("label"), file, own), figuresShown(), where)
                screen.back(language)
            }
        }
        assertTrue(some > 0, "no recipe of the repository has an estimate")
    }

    @Test
    fun `a recipe with no counted line shows no figure and no notice`() {
        val language = languages().first()
        val file = tree("$language.json")
        val recipe = file.recipes().first { it.estimate() != null }
        val library = Library(made(language) { recipes -> listOf(JsonObject(recipes.first { it.estimate() != null } - "estimate")) })
        screen.show(library = library, phone = listOf(language))
        screen.openRecipe(recipe.text("title"))
        screen.onNodeWithTag(ESTIMATE_TAG).assertDoesNotExist()
        screen.onNodeWithText(file.siteText("estimate_title")).assertDoesNotExist()
        screen.onNodeWithText(file.siteText("estimate_more")).assertDoesNotExist()
        screen.onNodeWithText(recipe.estimate()!!.text("how")).assertDoesNotExist()
        assertEquals(emptyList(), figuresShown())
        assertEquals(emptyList(), noticeShown())
        // The recipe itself is all there.
        assertEquals(recipe.lines().size, screen.onAllNodes(hasTestTag(LINE_TAG)).fetchSemanticsNodes().size)
    }

    @Test
    fun `the whole recipe's figures follow the servings, and a serving's never change`() {
        var now = languages().first()
        screen.show(phone = listOf(now))
        for (language in languages()) {
            screen.choose(language, now)
            now = language
            val file = tree("$language.json")
            for (recipe in file.recipes()) {
                val estimate = recipe.estimate() ?: continue
                val where = "$language/${recipe.text("slug")}"
                val own = recipe.own()
                screen.openRecipe(recipe.text("title"))
                more(file)
                val keys = listOf("label", "others")
                // Twice the servings, one at a time, and then back past the recipe's own to one fewer.
                val visited = (own + 1..own * 2) + (own * 2 - 1 downTo maxOf(own - 1, 1)) + listOf(own)
                var servings = own
                for (wanted in visited) {
                    press(file, if (wanted > servings) "list_more" else "list_fewer")
                    servings = wanted
                    if (servings !in listOf(own + 1, own * 2, own - 1, own)) {
                        continue
                    }
                    assertEquals("$servings", screen.onNodeWithTag(SERVINGS_TAG).fetchSemanticsNode().words().single(), where)
                    assertEquals(estimate.figures(keys, file, own, servings), figuresShown(), "$where at $servings")
                    // The notice stands at any servings.
                    assertEquals(estimate.texts("notice"), noticeShown(), "$where at $servings")
                }
                // Some figure of the whole recipe did change, or the test held nothing.
                assertFalse(estimate.figures(keys, file, own) == estimate.figures(keys, file, own, own * 2), where)
                assertEquals(estimate.figures(keys, file, own).map { it[1] }, estimate.figures(keys, file, own, own * 2).map { it[1] }, where)
                screen.back(language)
            }
        }
    }

    @Test
    fun `every figure reads as the table of figures has it`() {
        // tests/figures.json holds how a figure is written, for the build, the site's script and the
        // rule in Kotlin. Here the screen is held to it: a recipe for one serving, shown for two, with
        // half of each value as what its figure is scaled from. Halving and doubling a double are exact.
        val rows = table("figures.json").jsonArray.map { it.jsonObject }
        assertTrue(rows.size > 20)
        // A recipe of the test's own in each language, which holds the rows that have the language's decimal mark.
        fun mine(file: JsonObject) = rows.filter { it.text("mark") == file.text("decimal_mark") }
        val files = languages().associateWith { language ->
            val file = tree("$language.json")
            val base = file.recipes().first { it.estimate() != null }
            val label = mine(file).mapIndexed { index, row ->
                val number = JsonObject(
                    mapOf("serving" to JsonPrimitive("s"), "recipe" to JsonPrimitive("r"), "figure" to JsonPrimitive(row.getValue("value").jsonPrimitive.content.toDouble() / 2)) +
                        (if (row.has("whole")) mapOf("whole_number" to JsonPrimitive(true)) else emptyMap()) + mapOf("unit" to JsonPrimitive("u")),
                )
                JsonObject(mapOf("name" to JsonPrimitive("figure $index"), "numbers" to JsonArray(listOf(number))))
            }
            val estimate = base.estimate()!!.with("label" to JsonArray(label), "others" to JsonArray(emptyList()))
            file.with("recipes" to JsonArray(listOf(base.with("servings" to JsonPrimitive(1), "estimate" to estimate))))
        }
        val library = Library(Made(mapOf("data.json" to packedFile("$PACKED_DATA/data.json")) + files.map { (language, file) -> "$language.json" to file.toString().toByteArray(Charsets.UTF_8) }))
        var now = languages().first()
        screen.show(library = library, phone = listOf(now))
        val held = mutableSetOf<JsonObject>()
        for (language in languages()) {
            screen.choose(language, now)
            now = language
            val file = files.getValue(language)
            val mine = mine(file)
            screen.openRecipe(file.recipes().single().text("title"))
            // At the recipe's own servings a number is the one that the build wrote, whatever the number beside it would give.
            assertEquals(mine.indices.map { listOf("figure $it", "s\u00a0u", "r\u00a0u") }, figuresShown(), language)
            press(file, "list_more")
            assertEquals(mine.mapIndexed { index, row -> listOf("figure $index", "s\u00a0u", "${row.text("text")}\u00a0u") }, figuresShown(), language)
            held += mine
            screen.back(language)
        }
        // Every row was held in some language: the site languages have both decimal marks.
        assertEquals(rows.toSet(), held)
    }

    @Test
    fun `the figures stand with every paragraph that the notice holds, and with no other`() {
        val language = languages().first()
        val file = tree("$language.json")
        val base = file.recipes().first { it.estimate() != null }
        // AD-5: a text is shown as it is written, and is never read as markup.
        val notices = listOf(listOf("One.", "Two, with <b>names</b> & \"more\".", "Three.", "Four."), listOf("Alone."))
        val library = Library(
            made(language) {
                notices.mapIndexed { index, notice ->
                    base.with(
                        "slug" to JsonPrimitive("made-$index"),
                        "title" to JsonPrimitive("Made $index"),
                        "estimate" to base.estimate()!!.with("notice" to JsonArray(notice.map(::JsonPrimitive)), "how" to JsonPrimitive("The way $index")),
                    )
                }
            },
        )
        screen.show(library = library, phone = listOf(language))
        notices.forEachIndexed { index, notice ->
            screen.openRecipe("Made $index")
            assertEquals(notice, noticeShown())
            assertTrue(figuresShown().isNotEmpty())
            screen.onNode(hasText("The way $index") and hasClickAction()).assertExists()
            screen.back(language)
        }
    }

    @Test
    fun `the notice leads to the ingredients' figures with the food tables' credits, and back leads to the recipe as it was`() {
        val language = languages().first()
        val file = tree("$language.json")
        val recipe = file.recipes().first { it.estimate() != null }
        screen.show(phone = listOf(language))
        screen.openRecipe(recipe.text("title"))
        press(file, "list_more")
        screen.onNode(hasText(recipe.estimate()!!.text("how")) and hasClickAction()).performScrollTo().performClick()
        screen.waitForIdle()
        // One step from the figures: how they are worked out, and whose they are (ADR 0017, AD-16).
        screen.onNodeWithTag(ESTIMATE_TAG).assertDoesNotExist()
        val list = screen.onNodeWithTag(FIGURES_TAG).assertIsDisplayed()
        list.performScrollToNode(hasText(file.siteText("nutrition_how_sum")))
        val tables = file.nutrition().objects("tables")
        assertTrue(tables.isNotEmpty())
        for (table in tables) {
            list.performScrollToNode(hasTestTag(TABLE_TAG + table.text("id")))
            screen.onNode(hasAnyAncestor(hasTestTag(TABLE_TAG + table.text("id"))) and hasText(table.text("credit"))).assertIsDisplayed()
        }
        screen.back(language)
        // The recipe, and not the index: at the servings the reader had set.
        screen.onNodeWithTag(FIGURES_TAG).assertDoesNotExist()
        assertEquals("${recipe.own() + 1}", screen.onNodeWithTag(SERVINGS_TAG).fetchSemanticsNode().words().single())
        screen.onNodeWithTag(ESTIMATE_TAG).assertExists()
        screen.back(language)
        screen.onNode(card(recipe.text("title"))).assertIsDisplayed()
    }

    private fun assertOneColour(ink: androidx.compose.ui.graphics.Color) {
        val language = languages().first()
        val file = tree("$language.json")
        val recipe = file.recipes().first { it.estimate() != null }
        screen.show(phone = listOf(language))
        screen.openRecipe(recipe.text("title"))
        more(file)
        press(file, "list_more")
        // ADR 0023: no figure is marked with a colour. Each number of each column is in the screen's ink.
        val numbers = screen.onAllNodes(hasTestTag(NUMBER_TAG), useUnmergedTree = true).fetchSemanticsNodes()
        assertEquals(2 * (recipe.estimate()!!.objects("label").size + recipe.estimate()!!.objects("others").size), numbers.size)
        assertEquals(setOf(ink), numbers.map { it.colour() }.toSet())
    }

    @Test
    fun `no figure has a colour of its own`() = assertOneColour(LightColours.ink)

    @Test
    @Config(qualifiers = DARK_PHONE)
    fun `no figure has a colour of its own on a dark phone`() = assertOneColour(DarkColours.ink)
}
