package io.github.vronnblom.recipes

import androidx.compose.material3.LocalRippleConfiguration
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.semantics.SemanticsNode
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.semantics.getOrNull
import androidx.compose.ui.state.ToggleableState
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import io.github.vronnblom.recipes.rules.dataFile
import io.github.vronnblom.recipes.rules.dateText
import io.github.vronnblom.recipes.rules.parse
import io.github.vronnblom.recipes.rules.same
import io.github.vronnblom.recipes.rules.tidy
import io.github.vronnblom.recipes.screens.App
import io.github.vronnblom.recipes.screens.COPY_STATUS_TAG
import io.github.vronnblom.recipes.screens.DROP_TAG
import io.github.vronnblom.recipes.screens.FEWER_TAG
import io.github.vronnblom.recipes.screens.ITEM_TAG
import io.github.vronnblom.recipes.screens.LINK_NOTICE_TAG
import io.github.vronnblom.recipes.screens.MORE_TAG
import io.github.vronnblom.recipes.screens.OFF_TAG
import io.github.vronnblom.recipes.screens.PICKED_SERVINGS_TAG
import io.github.vronnblom.recipes.screens.PICKED_TAG
import io.github.vronnblom.recipes.screens.PUT_ON_TAG
import io.github.vronnblom.recipes.screens.REMOVE_TAG
import io.github.vronnblom.recipes.screens.REST_TAG
import io.github.vronnblom.recipes.screens.SECTION_TAG
import io.github.vronnblom.recipes.screens.STORE_CHECKED_TAG
import io.github.vronnblom.recipes.screens.STORE_CREDIT_TAG
import io.github.vronnblom.recipes.screens.STORE_FROM_TAG
import io.github.vronnblom.recipes.screens.STORE_TAG
import kotlin.test.assertEquals
import kotlin.test.assertTrue
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * The shopping list's screen, held to the tables of cases that hold the rules (ADR 0021). The
 * rules' own tests hold what a list adds up to, what a link's answer is and what the list is as
 * text. These hold the screen to the same cases: a reader sees what the table names, in its order,
 * and a link does on the screen what the table says it does.
 *
 * A test draws once, so each case is drawn in the place of the one before it, as an application
 * of its own: with the case's data file as what the list adds up from, and its list as the kept one.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = TALL)
class ListTablesTest {
    @get:Rule(order = 0)
    val window = PlainWindow()

    @get:Rule(order = 1)
    val screen = createComposeRule()

    /** One application: the data it shows, the phone's language, what is kept, and what was shared with it. */
    private class Drawn(val library: Library, val language: String, val kept: Memory, val shared: String?)

    private var drawn by mutableStateOf<Drawn?>(null)
    private val copies = mutableListOf<String>()

    private fun start() {
        screen.setContent {
            drawn?.let { now ->
                key(now) {
                    CompositionLocalProvider(LocalRippleConfiguration provides null) {
                        App(now.library, now.kept, listOf(now.language), { _, _ -> null }, "", "", {}, shared = now.shared, copy = { copies.add(it) })
                    }
                }
            }
        }
    }

    /** Draws the application of a case, and opens the list unless a shared text already did. */
    private fun draw(data: String, list: JsonObject, shared: String? = null): Drawn {
        val file = listData(data)
        val now = Drawn(withList(file), file.text("language"), Memory(list = list.toString()), shared)
        drawn = now
        screen.waitForIdle()
        if (shared == null) {
            screen.openList(now.language)
        }
        return now
    }

    private fun tags(start: String): List<String> = screen.onAllNodes(tagged(start)).fetchSemanticsNodes().sortedBy { it.positionInRoot.y }.map { it.named(start) }

    private fun shows(text: String): Boolean = screen.onAllNodes(hasText(text)).fetchSemanticsNodes().isNotEmpty()

    private fun wordsOf(tag: String): List<String> = screen.onNodeWithTag(tag).fetchSemanticsNode().words()

    private fun SemanticsNode.ticked(): Boolean = config.getOrNull(SemanticsProperties.ToggleableState) == ToggleableState.On

    @Test
    fun `the screen shows what a list adds up to, as the table names it`() {
        start()
        val cases = table("list-added-up.json").jsonArray.map { it.jsonObject }
        assertTrue(cases.size > 50, "${cases.size} cases")
        for (case in cases) {
            val where = case.text("name")
            val file = listData(case.text("data"))
            val now = draw(case.text("data"), case.getValue("list").jsonObject)
            val texts = tree("${now.language}.json")
            val gives = case.getValue("gives").jsonObject

            // The picked recipes, each with its servings, the two buttons that change them and the one that removes it.
            val recipes = gives.objects("recipes")
            val slugs = recipes.map { it.text("slug") }
            assertEquals(slugs, tags(PICKED_TAG), where)
            for (recipe in recipes) {
                val slug = recipe.text("slug")
                assertEquals(listOf(recipe.text("title")), wordsOf(PICKED_TAG + slug), where)
                assertEquals(listOf(recipe.getValue("servings").toString()), wordsOf(PICKED_SERVINGS_TAG + slug), where)
                screen.onNode(hasTestTag(FEWER_TAG + slug) and hasContentDescription(texts.siteText("list_fewer"))).assertExists(where)
                screen.onNode(hasTestTag(MORE_TAG + slug) and hasContentDescription(texts.siteText("list_more"))).assertExists(where)
                screen.onNode(hasTestTag(DROP_TAG + slug) and hasText(texts.siteText("list_remove"))).assertExists(where)
            }
            assertEquals(slugs, tags(FEWER_TAG), where)
            assertEquals(recipes.isEmpty(), shows(texts.siteText("list_empty")), where)
            assertEquals(recipes.isEmpty(), shows(texts.siteText("list_browse")), where)

            // What is to buy: the walk of a chosen store first, then the rest under their store sections.
            val walk = gives.objects("walk")
            val sections = gives.objects("sections")
            val store = gives["store"] as? JsonObject
            val toBuy = walk.isNotEmpty() || sections.isNotEmpty()
            val rest = store != null && sections.isNotEmpty()
            assertEquals(toBuy, shows(texts.siteText("list_to_buy")), where)
            val expected = walk.map { ITEM_TAG + it.text("id") } + listOfNotNull(REST_TAG.takeIf { rest }) +
                sections.flatMap { section -> listOf(SECTION_TAG + section.text("id")) + section.objects("items").map { ITEM_TAG + it.text("id") } }
            val parts = screen.onAllNodes(tagged(ITEM_TAG) or tagged(SECTION_TAG) or hasTestTag(REST_TAG)).fetchSemanticsNodes().sortedBy { it.positionInRoot.y }
            assertEquals(expected, parts.map { it.config[SemanticsProperties.TestTag] }, where)
            if (rest) {
                assertEquals(listOf(texts.siteText("list_store_rest")), wordsOf(REST_TAG), where)
            }
            for (section in sections) {
                assertEquals(listOf(section.text("name")), wordsOf(SECTION_TAG + section.text("id")), where)
            }
            for (item in walk + sections.flatMap { it.objects("items") }) {
                val id = item.text("id")
                val line = screen.onNodeWithTag(ITEM_TAG + id).fetchSemanticsNode()
                // The shelf first, where the item has one, then the name with its capital, then the amount (RF-18).
                assertEquals(listOfNotNull(item.textOrNull("shelf"), headed(item.text("name")), item.text("amount").ifEmpty { null }), line.words(), "$where: $id")
                assertEquals(item.has("ticked"), line.ticked(), "$where: $id")
                screen.onNode(hasTestTag(REMOVE_TAG + id) and hasContentDescription("${texts.siteText("list_remove")}: ${item.text("name")}")).assertExists("$where: $id")
            }

            // The choice of a store stands with the items, where the data has a store at all.
            val stores = (file["stores"]?.jsonArray).orEmpty()
            assertEquals(toBuy && stores.isNotEmpty(), screen.onAllNodes(hasTestTag(STORE_TAG)).fetchSemanticsNodes().isNotEmpty(), where)
            if (toBuy && stores.isNotEmpty()) {
                assertEquals(listOf(store?.text("name") ?: texts.siteText("list_store_none")), wordsOf(STORE_TAG), where)
            }
            // What the screen says of the chosen store: the day, where its shelves come from, and the words it asks for.
            assertEquals(toBuy && store != null, screen.onAllNodes(hasTestTag(STORE_CHECKED_TAG)).fetchSemanticsNodes().isNotEmpty(), where)
            if (toBuy && store != null) {
                assertEquals(listOf(texts.siteText("list_store_checked").replace("{date}", dateText(store.text("checked"), now.language))), wordsOf(STORE_CHECKED_TAG), where)
                assertEquals(listOf(texts.siteText("list_store_from_${store.text("from")}")), wordsOf(STORE_FROM_TAG), where)
                assertEquals(listOfNotNull(store.textOrNull("credit")), screen.wordsOf(hasTestTag(STORE_CREDIT_TAG)).flatten(), where)
            }

            // What is left off, each with the button that adds it.
            val off = gives.objects("off")
            assertEquals(off.map { it.text("id") }, tags(OFF_TAG), where)
            for (item in off) {
                assertEquals(listOfNotNull(headed(item.text("name")), item.text("amount").ifEmpty { null }), wordsOf(OFF_TAG + item.text("id")), where)
                screen.onNode(hasTestTag(PUT_ON_TAG + item.text("id")) and hasText(texts.siteText("list_put_on"))).assertExists(where)
            }
            assertEquals(off.isNotEmpty(), shows(texts.siteText("list_off")), where)
            assertEquals(off.isNotEmpty(), shows(texts.siteText("list_off_hint")), where)

            // The buttons that share the list and the one that empties it need a list.
            for (key in listOf("list_copy_link", "list_copy_text", "list_clear")) {
                assertEquals(recipes.isNotEmpty(), shows(texts.siteText(key)), "$where: $key")
            }
            // A list moves here from a browser whether or not the reader has one.
            assertTrue(shows(texts.siteText("app_list_read")), where)
        }
    }

    @Test
    fun `a link does what the table says, and is taken, asked about, or holds no list`() {
        start()
        val cases = table("list-link-answers.json").jsonArray.map { it.jsonObject }
        assertTrue(cases.size > 20, "${cases.size} cases")
        val answers = mutableSetOf<String>()
        for (case in cases) {
            val where = case.text("name")
            val data = dataFile(listData(case.text("data")))
            val mine = tidy(parse(case.getValue("mine").toString()), data)
            val theirs = tidy(parse(case.getValue("linked").toString()), data)
            val link = "https://example.org/recipes/sv/shopping-list.html#" + fragment(case.getValue("linked").jsonObject)
            val now = draw(case.text("data"), case.getValue("mine").jsonObject, shared = "Look: $link")
            val texts = tree("${now.language}.json")
            fun kept() = parse(now.kept.list)
            fun notices() = screen.wordsOf(hasTestTag(LINK_NOTICE_TAG)).flatten()
            val answer = case.text("answer")
            answers += answer
            when (answer) {
                // The reader's own list stays, and nothing is asked.
                "empty" -> {
                    assertEquals(listOf(texts.siteText("app_list_link_empty")), notices(), where)
                    assertTrue(same(mine, kept()), "$where: ${now.kept.list}")
                }
                // The link's list is the reader's now, and the screen says nothing of a link.
                "take" -> {
                    assertEquals(emptyList(), notices(), where)
                    assertTrue(same(theirs, kept()), "$where: ${now.kept.list}")
                }
                // The reader chooses, and their own list is as it was until they do.
                "ask" -> {
                    assertEquals(listOf(texts.siteText("list_link_found")), notices(), where)
                    assertTrue(same(mine, kept()), "$where: ${now.kept.list}")
                    screen.onNode(hasText(texts.siteText("list_link_keep")) and hasClickAction()).assertExists(where)
                    screen.onNode(hasText(texts.siteText("list_link_use")) and hasClickAction()).performScrollTo().performClick()
                    screen.waitForIdle()
                    assertEquals(emptyList(), notices(), where)
                    assertTrue(same(theirs, kept()), "$where: ${now.kept.list}")
                }
                else -> error("$where: the table has an answer that this test does not know, $answer")
            }
            // Once a link is answered, nothing is left to choose.
            screen.onNodeWithText(texts.siteText("list_link_use")).assertDoesNotExist()
        }
        assertEquals(setOf("empty", "take", "ask"), answers)
    }

    @Test
    fun `the list is copied as the text that the table writes`() {
        start()
        val cases = table("list-as-text.json").jsonObject.getValue("text").jsonArray.map { it.jsonObject }
        assertTrue(cases.size > 10, "${cases.size} cases")
        var held = 0
        for (case in cases) {
            val where = case.text("name")
            val now = draw(case.text("data"), case.getValue("list").jsonObject)
            val texts = tree("${now.language}.json")
            val lines = case.texts("lines")
            copies.clear()
            // A list with no recipe is its title alone in the table. The screen has nothing to share then, and no button for it.
            if (lines.size <= 2) {
                screen.onNodeWithText(texts.siteText("list_copy_text")).assertDoesNotExist()
                continue
            }
            held++
            screen.onNode(hasText(texts.siteText("list_copy_text")) and hasClickAction()).performScrollTo().performClick()
            screen.waitForIdle()
            // The table's first line is the title it was given. The screen's is the site text of its heading.
            assertEquals(listOf((listOf(texts.siteText("list_title")) + lines.drop(1)).joinToString("\n")), copies, where)
            assertEquals(listOf(texts.siteText("list_copied")), wordsOf(COPY_STATUS_TAG), where)
        }
        assertTrue(held > 10, "$held texts of the table were copied")
    }
}
