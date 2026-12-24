package io.github.vronnblom.recipes

import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.semantics.getOrNull
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.assertIsEnabled
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.hasAnyAncestor
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import io.github.vronnblom.recipes.rules.MAX_SERVINGS
import io.github.vronnblom.recipes.rules.scaled
import io.github.vronnblom.recipes.screens.LINE_TAG
import io.github.vronnblom.recipes.screens.NOTE_TAG
import io.github.vronnblom.recipes.screens.NOTICE_TAG
import io.github.vronnblom.recipes.screens.ONE_OF_TAG
import io.github.vronnblom.recipes.screens.SERVINGS_TAG
import io.github.vronnblom.recipes.screens.STEP_TAG
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * A recipe's screen: it reads as the recipe's page on the site, from the application's data
 * (AD-9, AD-11, AD-12 and AD-14 of docs/reference/application-data.md), and the servings scale its amounts
 * and nothing else.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = PHONE)
class RecipeTest {
    @get:Rule(order = 0)
    val window = PlainWindow()

    @get:Rule(order = 1)
    val screen = createComposeRule()

    private fun JsonObject.own(): Int = getValue("servings").jsonPrimitive.content.toInt()

    /** What a line says at some servings, in the order of RF-18: the name, that it is optional, the amount with its unit, the note. */
    private fun JsonObject.line(file: JsonObject, own: Int, servings: Int): List<String> = buildList {
        add(headed(text("name")))
        if (has("optional")) {
            add("(${file.siteText("optional")})")
        }
        get("quantity")?.let { quantity ->
            // At the recipe's own servings the amount is the build's. At others it is the rule's, which its table holds.
            val amount = if (servings == own) text("amount") else scaled(quantity.jsonPrimitive.content.toDouble(), own, servings, file.text("decimal_mark"))
            add("$amount\u00a0${text("label")}")
        }
        textOrNull("note")?.let(::add)
    }

    private fun words(tag: String): List<List<String>> = screen.onAllNodes(hasTestTag(tag)).fetchSemanticsNodes().map { it.words() }

    private fun servingsShown(): String = screen.onNodeWithTag(SERVINGS_TAG).fetchSemanticsNode().words().single()

    private fun press(file: JsonObject, key: String) {
        screen.onNode(hasContentDescription(file.siteText(key))).performScrollTo().performClick()
        screen.waitForIdle()
    }

    /** Everything of a recipe that the servings never change. */
    private fun assertTexts(file: JsonObject, recipe: JsonObject, where: String) {
        val steps = recipe.objects("steps").map { it.text("text") }
        assertEquals(steps.mapIndexed { index, step -> listOf("${index + 1}", step) }, words(STEP_TAG), where)
        assertEquals(recipe.texts("notes").map { listOf(it) }, words(NOTE_TAG), where)
        screen.onNode(hasText(recipe.text("title")) and SemanticsMatcher.keyIsDefined(SemanticsProperties.Heading)).assertExists()
        recipe.textOrNull("description")?.let { screen.onNodeWithText(it).assertExists() }
        val source = recipe.getValue("source").jsonObject
        screen.onNodeWithText("${file.siteText("source")}: ${source.text("text")}").assertExists()
    }

    @Test
    fun `a recipe reads as the data has it, in each language`() {
        var now = languages().first()
        screen.show(phone = listOf(now))
        for (language in languages()) {
            screen.choose(language, now)
            now = language
            val file = tree("$language.json")
            val names = file.objects("tags").associate { it.text("id") to it.text("name") }
            for (recipe in file.recipes()) {
                val where = "$language/${recipe.text("slug")}"
                val own = recipe.own()
                screen.openRecipe(recipe.text("title"))
                assertTexts(file, recipe, where)
                for (tag in recipe.texts("tags")) {
                    screen.onNodeWithText(names.getValue(tag)).assertExists()
                }
                // The facts: the servings with their label, and each time that the recipe states.
                assertEquals("$own", servingsShown(), where)
                screen.onNodeWithText(file.siteText("servings")).assertExists()
                for (time in listOf("active_time", "total_time")) {
                    val stated = recipe.textOrNull(time)
                    val shown = screen.onAllNodes(hasText(file.siteText(time))).fetchSemanticsNodes()
                    assertEquals(if (stated == null) emptyList() else listOf(listOf(file.siteText(time), stated)), shown.map { it.words() }, where)
                }
                // The ingredients: each line as the data has it, under its group's heading, in the data's order.
                screen.onNodeWithText(file.siteText("ingredients")).assertExists()
                assertEquals(recipe.lines().map { it.line(file, own, own) }, words(LINE_TAG), where)
                val headings = recipe.objects("ingredients").flatMap { part -> part.objects("groups").mapNotNull { it.textOrNull("heading") } }
                // By where it is laid out: the bounds of what is scrolled out of view are cut to nothing.
                var top = Float.NEGATIVE_INFINITY
                for (heading in headings) {
                    val node = screen.onNode(hasText(heading) and SemanticsMatcher.keyIsDefined(SemanticsProperties.Heading)).fetchSemanticsNode()
                    assertTrue(node.positionInRoot.y > top, "$where: $heading")
                    top = node.positionInRoot.y
                }
                // A choice says that the cook chooses one of its groups, and holds those groups and no other (RF-27).
                val choices = recipe.objects("ingredients").filter { it.has("one_of") }
                val drawn = screen.onAllNodes(hasTestTag(ONE_OF_TAG), useUnmergedTree = true).fetchSemanticsNodes()
                assertEquals(choices.size, drawn.size, where)
                assertEquals(choices.size, screen.onAllNodes(hasText(file.siteText("one_of")) and hasAnyAncestor(hasTestTag(ONE_OF_TAG))).fetchSemanticsNodes().size, where)
                assertEquals(
                    choices.flatMap { part -> part.objects("groups").flatMap { it.objects("lines") } }.map { it.line(file, own, own) },
                    screen.onAllNodes(hasTestTag(LINE_TAG) and hasAnyAncestor(hasTestTag(ONE_OF_TAG))).fetchSemanticsNodes().map { it.words() },
                    where,
                )
                screen.onNodeWithText(file.siteText("method")).assertExists()
                assertEquals(recipe.texts("notes").isEmpty(), screen.onAllNodes(hasText(file.siteText("notes"))).fetchSemanticsNodes().isEmpty(), where)
                screen.onNodeWithTag(NOTICE_TAG).assertDoesNotExist()
                screen.back(language)
            }
        }
    }

    @Test
    fun `the servings change every amount and no step`() {
        var now = languages().first()
        screen.show(phone = listOf(now))
        for (language in languages()) {
            screen.choose(language, now)
            now = language
            val file = tree("$language.json")
            for (recipe in file.recipes()) {
                val where = "$language/${recipe.text("slug")}"
                val own = recipe.own()
                screen.openRecipe(recipe.text("title"))
                // Twice the servings, one at a time, and then back past the recipe's own to one fewer.
                val visited = (own + 1..own * 2) + (own * 2 - 1 downTo maxOf(own - 1, 1)) + listOf(own)
                var servings = own
                for (wanted in visited) {
                    press(file, if (wanted > servings) "list_more" else "list_fewer")
                    servings = wanted
                    if (servings !in listOf(own + 1, own * 2, own - 1, own)) {
                        continue
                    }
                    assertEquals("$servings", servingsShown(), where)
                    assertEquals(recipe.lines().map { it.line(file, own, servings) }, words(LINE_TAG), "$where at $servings")
                    assertTexts(file, recipe, "$where at $servings")
                    // While the amounts are for other servings, the screen says that the steps and the notes are not (AD-9).
                    val notice = screen.onAllNodes(hasTestTag(NOTICE_TAG)).fetchSemanticsNodes().map { it.words() }
                    assertEquals(if (servings == own) emptyList() else listOf(listOf(recipe.text("servings_notice"))), notice, "$where at $servings")
                }
                // Some amount did change, or the test held nothing.
                if (recipe.lines().any { "quantity" in it }) {
                    assertFalse(recipe.lines().map { it.line(file, own, own) } == recipe.lines().map { it.line(file, own, own * 2) }, where)
                }
                screen.back(language)
            }
        }
    }

    @Test
    fun `the servings stay between one and the most a reader can set`() {
        val language = languages().first()
        val file = tree("$language.json")
        val recipe = file.recipes().first()
        screen.show(phone = listOf(language))
        screen.openRecipe(recipe.text("title"))
        repeat(recipe.own() - 1) { press(file, "list_fewer") }
        assertEquals("1", servingsShown())
        screen.onNode(hasContentDescription(file.siteText("list_fewer"))).assertIsNotEnabled()
        screen.onNode(hasContentDescription(file.siteText("list_more"))).assertIsEnabled()
        repeat(MAX_SERVINGS - 1) { press(file, "list_more") }
        assertEquals("$MAX_SERVINGS", servingsShown())
        screen.onNode(hasContentDescription(file.siteText("list_more"))).assertIsNotEnabled()
        assertEquals(recipe.lines().map { it.line(file, recipe.own(), MAX_SERVINGS) }, words(LINE_TAG))
    }

    @Test
    fun `a recipe opens at its own servings each time`() {
        val language = languages().first()
        val file = tree("$language.json")
        val recipe = file.recipes().first()
        screen.show(phone = listOf(language))
        screen.openRecipe(recipe.text("title"))
        press(file, "list_more")
        assertEquals("${recipe.own() + 1}", servingsShown())
        screen.back(language)
        screen.openRecipe(recipe.text("title"))
        assertEquals("${recipe.own()}", servingsShown())
        screen.onNodeWithTag(NOTICE_TAG).assertDoesNotExist()
    }

    @Test
    fun `an optional line and a choice say so`() {
        // A recipe of the test's own: the repository's recipes may one day have neither.
        val language = languages().last()
        val file = tree("$language.json")
        val ingredients = json(
            """[
              {"groups": [{"lines": [
                {"id": "a", "name": "ärtor", "quantity": 3, "amount": "2,5", "label": "dl"},
                {"id": "b", "name": "ёлка", "optional": true, "note": "a note"}
              ]}]},
              {"one_of": true, "groups": [
                {"heading": "The first", "lines": [{"id": "c", "name": "c", "optional": true, "quantity": 1, "amount": "1", "label": "kg"}]},
                {"heading": "The second", "lines": [{"id": "d", "name": "d"}]}
              ]},
              {"groups": [{"heading": "After the choice", "lines": [{"id": "e", "name": "e"}]}]}
            ]""",
        )
        val library = Library(made(language) { recipes -> listOf(recipes.first().with("ingredients" to ingredients)) })
        screen.show(library = library, phone = listOf(language))
        screen.openRecipe(file.recipes().first().text("title"))
        val optional = "(${file.siteText("optional")})"
        // At the recipe's own servings an amount is the one that the build wrote, whatever the number beside it would give (AD-12).
        assertEquals(
            listOf(listOf("Ärtor", "2,5\u00a0dl"), listOf("Ёлка", optional, "a note"), listOf("C", optional, "1\u00a0kg"), listOf("D"), listOf("E")),
            words(LINE_TAG),
        )
        val inChoice = hasAnyAncestor(hasTestTag(ONE_OF_TAG))
        assertEquals(listOf(listOf("C", optional, "1\u00a0kg"), listOf("D")), screen.onAllNodes(hasTestTag(LINE_TAG) and inChoice).fetchSemanticsNodes().map { it.words() })
        // The sentence stands in the choice, above its first group, and the choice ends before the next group.
        val sentence = screen.onNode(hasText(file.siteText("one_of")) and inChoice).fetchSemanticsNode()
        val first = screen.onNode(hasText("The first") and inChoice).fetchSemanticsNode()
        assertTrue(sentence.positionInRoot.y + sentence.size.height <= first.positionInRoot.y)
        screen.onNode(hasText("The second") and inChoice).assertExists()
        screen.onNode(hasText("After the choice") and inChoice).assertDoesNotExist()
        screen.onNode(hasText("After the choice")).assertExists()
    }

    @Test
    fun `a source on the web opens in the phone's browser, and any other source opens nothing`() {
        val language = languages().first()
        val file = tree("$language.json")
        val label = file.siteText("source")
        val library = Library(
            made(language) { recipes ->
                listOf(
                    recipes[0].with("title" to jsonText("From the web"), "source" to json("""{"text": "A site", "url": "https://example.test/recipe"}""")),
                    recipes[1].with("title" to jsonText("Our own"), "source" to json("""{"text": "Our own recipe"}""")),
                )
            },
        )
        val opened = Opened()
        screen.show(library = library, phone = listOf(language), open = opened)
        screen.openRecipe("Our own")
        val plain = screen.onNodeWithText("$label: Our own recipe").performScrollTo().fetchSemanticsNode()
        assertEquals(null, plain.config.getOrNull(SemanticsActions.OnClick))
        screen.back(language)
        screen.openRecipe("From the web")
        screen.onNodeWithText("$label: A site").performScrollTo().performClick()
        assertEquals(listOf("https://example.test/recipe"), opened.addresses)
    }

    @Test
    fun `a recipe shows each of its photos, and says what each shows`() {
        val language = languages().first()
        val recipe = tree("$language.json").recipes().first()
        val asked = mutableListOf<Pair<String, String>>()
        val library = Library(made(language) { recipes -> listOf(recipes.first().with("photos" to json("""["main.png", "more.png"]"""))) })
        screen.show(library = library, phone = listOf(language), photos = { slug, name ->
            asked += slug to name
            picture()
        })
        screen.openRecipe(recipe.text("title"))
        // As on the site: a screen reader gets the recipe's title for each photo.
        assertEquals(2, screen.onAllNodes(hasContentDescription(recipe.text("title"))).fetchSemanticsNodes().size)
        assertEquals(setOf("main.png", "more.png"), asked.filter { it.first == recipe.text("slug") }.map { it.second }.toSet())
    }
}
