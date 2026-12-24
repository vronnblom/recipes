package io.github.vronnblom.recipes

import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.semantics.getOrNull
import androidx.compose.ui.state.ToggleableState
import androidx.compose.ui.test.assertIsDisplayed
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
import io.github.vronnblom.recipes.rules.Picked
import io.github.vronnblom.recipes.rules.ShoppingList
import io.github.vronnblom.recipes.rules.parse
import io.github.vronnblom.recipes.screens.CARD_TAG
import io.github.vronnblom.recipes.screens.CLEAR_CONFIRM_TAG
import io.github.vronnblom.recipes.screens.CLEAR_TAG
import io.github.vronnblom.recipes.screens.COPY_MANUAL_TAG
import io.github.vronnblom.recipes.screens.COPY_STATUS_TAG
import io.github.vronnblom.recipes.screens.DROP_TAG
import io.github.vronnblom.recipes.screens.FEWER_TAG
import io.github.vronnblom.recipes.screens.INDEX_TAG
import io.github.vronnblom.recipes.screens.ITEM_TAG
import io.github.vronnblom.recipes.screens.LINK_NOTICE_TAG
import io.github.vronnblom.recipes.screens.LIST_TAG
import io.github.vronnblom.recipes.screens.MORE_TAG
import io.github.vronnblom.recipes.screens.OFF_TAG
import io.github.vronnblom.recipes.screens.PICKED_SERVINGS_TAG
import io.github.vronnblom.recipes.screens.PICKED_TAG
import io.github.vronnblom.recipes.screens.PICK_TAG
import io.github.vronnblom.recipes.screens.PUT_ON_TAG
import io.github.vronnblom.recipes.screens.REMOVE_TAG
import io.github.vronnblom.recipes.screens.SERVINGS_TAG
import io.github.vronnblom.recipes.screens.STORE_CHOICE_TAG
import io.github.vronnblom.recipes.screens.STORE_FROM_TAG
import io.github.vronnblom.recipes.screens.STORE_TAG
import kotlin.test.assertEquals
import kotlin.test.assertNull
import kotlin.test.assertTrue
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.jsonObject
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * The shopping list in the application: the buttons that pick a recipe, the list's screen, and a
 * list that moves by its link (ADR 0021). What a list is and what each change does to one are the
 * rules', which their own tests hold to the site's tables. These hold that a reader's press
 * reaches the kept list, and that the screen shows the list that is kept.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = TALL)
class ListTest {
    @get:Rule(order = 0)
    val window = PlainWindow()

    @get:Rule(order = 1)
    val screen = createComposeRule()

    private val language = languages().first()
    private val file = tree("$language.json")

    /** The words of the first site language's screen. The tables' English data files are shown under them. */
    private fun text(key: String): String = file.siteText(key)

    private fun kept(memory: Kept): ShoppingList = parse(memory.list)

    private fun press(tag: String) {
        screen.onNodeWithTag(tag).performScrollTo().performClick()
        screen.waitForIdle()
    }

    private fun pressText(text: String) {
        screen.onNode(hasText(text) and hasClickAction()).performScrollTo().performClick()
        screen.waitForIdle()
    }

    private fun tags(start: String): List<String> = screen.onAllNodes(tagged(start)).fetchSemanticsNodes().sortedBy { it.positionInRoot.y }.map { it.named(start) }

    private fun wordsOf(tag: String): List<String> = screen.onNodeWithTag(tag).fetchSemanticsNode().words()

    private fun notices(): List<String> = screen.wordsOf(hasTestTag(LINK_NOTICE_TAG)).flatten()

    /** What the bar says of the list: the number of picked recipes, or nothing while there is none. */
    private fun counted(): List<String> = screen.onNode(hasContentDescription(text("list_title"))).fetchSemanticsNode().words()

    /** The English data file of the tables with two stores, shown in the first site language's words. */
    private fun stocked(change: (JsonObject) -> JsonObject = { it }): Library = Library(changed(language) { it.with("list" to change(listData("stocked"))) })

    private val pancakes = stored(recipes = listOf("pancakes" to 4))
    private val both = stored(recipes = listOf("pancakes" to 4, "soup" to 2))

    private fun link(stored: String): String = "https://example.org/recipes/en/shopping-list.html#" + fragment(json(stored).jsonObject)

    // Picking ---------------------------------------------------------------------------------

    @Test
    fun `a list with no recipe says so, and leads to the index`() {
        val memory = Memory()
        screen.show(kept = memory, phone = listOf(language))
        assertEquals(emptyList(), counted())
        screen.openList(language)
        screen.onNodeWithText(text("list_title")).assertIsDisplayed()
        screen.onNodeWithText(text("list_empty")).assertIsDisplayed()
        screen.onNodeWithText(text("list_to_buy")).assertDoesNotExist()
        screen.onNodeWithText(text("list_off")).assertDoesNotExist()
        screen.onNodeWithText(text("list_copy_link")).assertDoesNotExist()
        screen.onNodeWithTag(STORE_TAG).assertDoesNotExist()
        pressText(text("list_browse"))
        screen.onNodeWithTag(INDEX_TAG).assertIsDisplayed()
        // Opening the list wrote nothing: there is nothing to keep.
        assertTrue(kept(memory).recipes.isEmpty())
    }

    @Test
    fun `the button on a card picks the recipe for its own servings, and the bar counts the picked recipes`() {
        val memory = Memory()
        screen.show(kept = memory, phone = listOf(language))
        val recipes = file.recipes().take(2)
        assertEquals(2, recipes.size)
        val picked = mutableListOf<Picked>()
        for (recipe in recipes) {
            val slug = recipe.text("slug")
            screen.onNodeWithTag(INDEX_TAG).performScrollToNode(hasTestTag(PICK_TAG + slug))
            screen.onNode(hasTestTag(PICK_TAG + slug) and hasText(text("list_add"))).performClick()
            screen.waitForIdle()
            picked += Picked(slug, recipe.getValue("servings").toString().toInt())
            assertEquals(picked, kept(memory).recipes)
            assertEquals(listOf("${picked.size}"), counted())
            // The button now takes the recipe off the list, and says so.
            screen.onNode(hasTestTag(PICK_TAG + slug) and hasText(text("list_drop"))).assertExists()
        }
        // The card still opens its recipe: the button is a part of its own.
        screen.onNode(card(recipes.last().text("title"))).assertExists()
        assertEquals(recipes.size, screen.onAllNodes(tagged(PICK_TAG) and hasText(text("list_drop"))).fetchSemanticsNodes().size)
        screen.onNodeWithTag(PICK_TAG + recipes.first().text("slug")).performScrollTo().performClick()
        screen.waitForIdle()
        assertEquals(picked.drop(1), kept(memory).recipes)
        assertEquals(listOf("1"), counted())
        // The words of a card are the recipe's alone: the button's are no part of them.
        assertTrue(screen.onAllNodes(hasTestTag(CARD_TAG)).fetchSemanticsNodes().none { text("list_add") in it.words() || text("list_drop") in it.words() })
    }

    @Test
    fun `a recipe is picked for the servings that its screen shows, and they are the list's from then on`() {
        val memory = Memory()
        val recipe = file.recipes().first()
        val slug = recipe.text("slug")
        val own = recipe.getValue("servings").toString().toInt()
        screen.show(kept = memory, phone = listOf(language))
        screen.openRecipe(recipe.text("title"))
        screen.onNode(hasContentDescription(text("list_more"))).performClick()
        screen.onNode(hasTestTag(PICK_TAG + slug) and hasText(text("list_add"))).performScrollTo().performClick()
        screen.waitForIdle()
        assertEquals(listOf(Picked(slug, own + 1)), kept(memory).recipes)
        assertEquals(listOf("1"), counted())
        // The buttons beside the servings now set the list's.
        screen.onNode(hasContentDescription(text("list_more"))).performScrollTo().performClick()
        screen.waitForIdle()
        assertEquals(listOf(Picked(slug, own + 2)), kept(memory).recipes)
        assertEquals(listOf("${own + 2}"), wordsOf(SERVINGS_TAG))
        // The list shows the same, and changes them too.
        screen.openList(language)
        assertEquals(listOf("${own + 2}"), wordsOf(PICKED_SERVINGS_TAG + slug))
        press(FEWER_TAG + slug)
        assertEquals(listOf(Picked(slug, own + 1)), kept(memory).recipes)
        screen.back(language)
        assertEquals(listOf("${own + 1}"), wordsOf(SERVINGS_TAG))
        // Taken off the list, the recipe's screen keeps the servings it showed.
        screen.onNode(hasTestTag(PICK_TAG + slug) and hasText(text("list_drop"))).performScrollTo().performClick()
        screen.waitForIdle()
        assertTrue(kept(memory).recipes.isEmpty())
        assertEquals(listOf("${own + 1}"), wordsOf(SERVINGS_TAG))
        assertEquals(emptyList(), counted())
    }

    @Test
    fun `a picked recipe opens at the list's servings, with its amounts scaled`() {
        val recipe = file.recipes().first()
        val own = recipe.getValue("servings").toString().toInt()
        val memory = Memory(list = stored(recipes = listOf(recipe.text("slug") to own * 3)))
        screen.show(kept = memory, phone = listOf(language))
        assertEquals(listOf("1"), counted())
        screen.openRecipe(recipe.text("title"))
        assertEquals(listOf("${own * 3}"), wordsOf(SERVINGS_TAG))
        screen.onNode(hasTestTag(PICK_TAG + recipe.text("slug")) and hasText(text("list_drop"))).assertExists()
        // While the amounts are for other servings, the notice above the steps says so.
        screen.onNodeWithText(recipe.text("servings_notice")).assertExists()
    }

    @Test
    fun `a recipe on the list opens from its title, and the way back leads to the list`() {
        val recipe = file.recipes().last()
        val memory = Memory(list = stored(recipes = listOf(recipe.text("slug") to 2)))
        screen.show(kept = memory, phone = listOf(language))
        screen.openList(language)
        press(PICKED_TAG + recipe.text("slug"))
        screen.onNodeWithText(text("method")).assertExists()
        assertEquals(listOf("2"), wordsOf(SERVINGS_TAG))
        screen.back(language)
        screen.onNodeWithTag(LIST_TAG).assertIsDisplayed()
        screen.back(language)
        screen.onNodeWithTag(INDEX_TAG).assertIsDisplayed()
    }

    @Test
    fun `the basket leads back to the list that is open under a recipe, and no screen is open twice`() {
        val recipe = file.recipes().last()
        val memory = Memory(list = stored(recipes = listOf(recipe.text("slug") to 2)))
        screen.show(kept = memory, phone = listOf(language))
        // From the index to the recipe, to the list, to the recipe again, and to the list again.
        screen.openRecipe(recipe.text("title"))
        screen.openList(language)
        press(PICKED_TAG + recipe.text("slug"))
        screen.onNodeWithText(text("method")).assertExists()
        screen.openList(language)
        screen.onNodeWithTag(LIST_TAG).assertIsDisplayed()
        // The basket on the list itself opens nothing.
        screen.openList(language)
        // Two steps back lead to the index: the recipe under the list, and then the index.
        screen.back(language)
        screen.onNodeWithText(text("method")).assertExists()
        screen.back(language)
        screen.onNodeWithTag(INDEX_TAG).assertIsDisplayed()
    }

    // What a reader does on the list ----------------------------------------------------------

    @Test
    fun `a tick, the cross and the button under the list reach the kept list`() {
        val memory = Memory(list = both)
        screen.show(library = Library(changed(language) { it.with("list" to listData("en")) }), kept = memory, phone = listOf(language))
        screen.openList(language)
        // The whole line ticks an item off, and a second press takes the tick away.
        press(ITEM_TAG + "egg")
        assertEquals(listOf("egg"), kept(memory).ticked)
        assertEquals(ToggleableState.On, screen.onNodeWithTag(ITEM_TAG + "egg").fetchSemanticsNode().config.getOrNull(SemanticsProperties.ToggleableState))
        press(ITEM_TAG + "milk")
        press(ITEM_TAG + "egg")
        assertEquals(listOf("milk"), kept(memory).ticked)
        // The cross moves an item under the list, and the button there puts it back.
        press(REMOVE_TAG + "butter")
        assertEquals(listOf("butter"), kept(memory).removed)
        assertTrue("butter" in tags(OFF_TAG) && "butter" !in tags(ITEM_TAG))
        press(PUT_ON_TAG + "butter")
        assertTrue(kept(memory).removed.isEmpty())
        assertTrue("butter" in tags(ITEM_TAG))
        // A staple is under the list until it is added. The cross then takes the addition back first.
        assertTrue("salt" in tags(OFF_TAG))
        press(PUT_ON_TAG + "salt")
        assertEquals(listOf("salt"), kept(memory).added)
        assertTrue("salt" in tags(ITEM_TAG))
        press(REMOVE_TAG + "salt")
        assertEquals(ShoppingList(recipes = kept(memory).recipes, ticked = listOf("milk")), kept(memory))
        assertTrue("salt" in tags(OFF_TAG))
    }

    @Test
    fun `the servings and the button beside a recipe reach the kept list`() {
        val memory = Memory(list = both)
        screen.show(library = Library(changed(language) { it.with("list" to listData("en")) }), kept = memory, phone = listOf(language))
        screen.openList(language)
        press(MORE_TAG + "soup")
        press(MORE_TAG + "soup")
        press(FEWER_TAG + "pancakes")
        assertEquals(listOf(Picked("pancakes", 3), Picked("soup", 4)), kept(memory).recipes)
        assertEquals(listOf("4"), wordsOf(PICKED_SERVINGS_TAG + "soup"))
        press(DROP_TAG + "pancakes")
        assertEquals(listOf(Picked("soup", 4)), kept(memory).recipes)
        assertEquals(listOf("soup"), tags(PICKED_TAG))
        assertEquals(listOf("1"), counted())
    }

    @Test
    fun `what the list no longer holds leaves the kept list when the list is opened`() {
        // A recipe that the data lacks, and a tick for an ingredient that no picked recipe uses.
        val memory = Memory(list = stored(recipes = listOf("gone" to 2, "pancakes" to 4), ticked = listOf("onion", "egg"), store = "closed-shop"))
        screen.show(library = stocked(), kept = memory, phone = listOf(language))
        assertEquals(2, kept(memory).recipes.size)
        screen.openList(language)
        assertEquals(ShoppingList(recipes = listOf(Picked("pancakes", 4)), ticked = listOf("egg")), kept(memory))
        assertEquals(listOf("pancakes"), tags(PICKED_TAG))
    }

    // A chosen store ---------------------------------------------------------------------------

    private fun choose(store: String) {
        press(STORE_TAG)
        screen.onNodeWithTag(STORE_CHOICE_TAG + store).performClick()
        screen.waitForIdle()
    }

    @Test
    fun `choosing a store is kept, and the choice names every store of the data and no store`() {
        val memory = Memory(list = both)
        val opened = Opened()
        screen.show(library = stocked(), kept = memory, phone = listOf(language), open = opened)
        screen.openList(language)
        assertEquals(listOf(text("list_store_none")), wordsOf(STORE_TAG))
        screen.onNode(hasTestTag(STORE_TAG) and hasContentDescription("${text("list_store")}: ${text("list_store_none")}")).assertExists()
        press(STORE_TAG)
        val stores = listData("stocked").objects("stores")
        assertEquals(listOf("") + stores.map { it.text("id") }, tags(STORE_CHOICE_TAG))
        assertEquals(listOf(listOf(text("list_store_none"))) + stores.map { listOf(it.text("name")) }, screen.wordsOf(tagged(STORE_CHOICE_TAG)))
        screen.onNodeWithTag(STORE_CHOICE_TAG + "big-market").performClick()
        screen.waitForIdle()
        assertEquals("big-market", kept(memory).store)
        assertEquals(listOf("Big Market"), wordsOf(STORE_TAG))
        // The shelves of this store come from its own site, which opens in the phone's browser.
        press(STORE_FROM_TAG)
        assertEquals(listOf("https://example.test/big-market/"), opened.addresses)
        // A store whose shelves were noted down in the store has no address to open.
        choose("corner-shop")
        assertEquals("corner-shop", kept(memory).store)
        assertEquals(listOf(text("list_store_from_walk")), wordsOf(STORE_FROM_TAG))
        screen.onNode(hasTestTag(STORE_FROM_TAG) and hasClickAction()).assertDoesNotExist()
        choose("")
        assertNull(kept(memory).store)
        assertEquals(1, opened.addresses.size)
    }

    @Test
    fun `an address of a store that is no web address is no link`() {
        val opened = Opened()
        val library = stocked { whole ->
            whole.with("stores" to JsonArray(whole.objects("stores").map { if (it.text("id") == "big-market") it.with("address" to JsonPrimitive("javascript:alert(1)")) else it }))
        }
        screen.show(library = library, kept = Memory(list = stored(recipes = listOf("pancakes" to 4), store = "big-market")), phone = listOf(language), open = opened)
        screen.openList(language)
        assertEquals(listOf(text("list_store_from_site")), wordsOf(STORE_FROM_TAG))
        screen.onNode(hasTestTag(STORE_FROM_TAG) and hasClickAction()).assertDoesNotExist()
        assertTrue(opened.addresses.isEmpty())
    }

    @Test
    fun `emptying the list asks first, and keeps the store`() {
        val memory = Memory(list = stored(recipes = listOf("pancakes" to 4, "soup" to 2), ticked = listOf("egg"), store = "corner-shop"))
        screen.show(library = stocked(), kept = memory, phone = listOf(language))
        screen.openList(language)
        val before = memory.list
        press(CLEAR_TAG)
        screen.onNodeWithText(text("list_clear_confirm")).assertIsDisplayed()
        // The question is a window of its own, with nothing to scroll.
        screen.onNode(hasText(text("app_cancel")) and hasClickAction()).performClick()
        screen.waitForIdle()
        screen.onNodeWithText(text("list_clear_confirm")).assertDoesNotExist()
        assertEquals(before, memory.list)
        press(CLEAR_TAG)
        screen.onNodeWithTag(CLEAR_CONFIRM_TAG).performClick()
        screen.waitForIdle()
        assertEquals(ShoppingList(store = "corner-shop"), kept(memory))
        screen.onNodeWithText(text("list_empty")).assertIsDisplayed()
        screen.onNodeWithText(text("list_clear_confirm")).assertDoesNotExist()
        assertEquals(emptyList(), counted())
    }

    // Sharing ------------------------------------------------------------------------------------

    @Test
    fun `the list is copied as a link to the list's page on the published site`() {
        val copies = mutableListOf<String>()
        val memory = Memory(list = stored(recipes = listOf("pancakes" to 4, "soup" to 2), added = listOf("salt"), ticked = listOf("milk", "egg"), store = "corner-shop"))
        screen.show(library = stocked(), kept = memory, phone = listOf(language), copy = { copies.add(it) })
        screen.openList(language)
        screen.onNodeWithTag(COPY_STATUS_TAG).assertDoesNotExist()
        pressText(text("list_copy_link"))
        // AD-17: the address of the list's page in the language, a # and the list.
        assertEquals(listOf(file.text("list_address") + "#list=3&r=pancakes.4,soup.2&w=corner-shop&a=salt&t=egg,milk"), copies)
        assertTrue(file.text("list_address").startsWith(tree("data.json").text("address")))
        assertEquals(listOf(text("list_copied")), wordsOf(COPY_STATUS_TAG))
        screen.onNodeWithTag(COPY_MANUAL_TAG).assertDoesNotExist()
    }

    @Test
    fun `when the phone does not take a copy, the screen shows the text to copy by hand`() {
        val memory = Memory(list = pancakes)
        screen.show(library = stocked(), kept = memory, phone = listOf(language), copy = { false })
        screen.openList(language)
        pressText(text("list_copy_link"))
        assertEquals(listOf(text("list_copy_manual")), wordsOf(COPY_STATUS_TAG))
        assertEquals(listOf(file.text("list_address") + "#list=3&r=pancakes.4"), wordsOf(COPY_MANUAL_TAG))
        pressText(text("list_copy_text"))
        assertTrue(wordsOf(COPY_MANUAL_TAG).single().startsWith(text("list_title") + "\nPancakes (4)\n"))
    }

    // A list that moves --------------------------------------------------------------------------

    @Test
    fun `a copied link is read by the button, and its list is taken while the reader has none`() {
        val memory = Memory()
        val theirs = stored(recipes = listOf("soup" to 6), ticked = listOf("onion"), store = "big-market")
        screen.show(library = stocked(), kept = memory, phone = listOf(language), copied = { link(theirs) })
        screen.openList(language)
        screen.onNodeWithText(text("app_list_read_hint")).assertExists()
        pressText(text("app_list_read"))
        assertEquals(parse(theirs), kept(memory))
        assertEquals(listOf("soup"), tags(PICKED_TAG))
        assertEquals(emptyList(), notices())
        assertEquals(listOf("1"), counted())
    }

    @Test
    fun `what was copied or shared with no link in it says so, and changes nothing`() {
        var copied: String? = null
        val memory = Memory(list = pancakes)
        screen.show(library = stocked(), kept = memory, phone = listOf(language), copied = { copied })
        screen.openList(language)
        // Nothing was copied, then words with no link, then a link to another page of the site.
        for (text in listOf(null, "milk, eggs and flour", "https://example.org/recipes/en/#search=soup")) {
            copied = text
            pressText(text("app_list_read"))
            assertEquals(listOf(text("app_list_no_link")), notices(), "$text")
            assertEquals(parse(pancakes), kept(memory), "$text")
        }
        // A link of a version that is not read, and one that is cut short.
        for (text in listOf("https://example.org/en/shopping-list.html#list=99&r=soup.2", "https://example.org/en/shopping-list.html#list=3&r=soup")) {
            copied = text
            pressText(text("app_list_read"))
            assertEquals(listOf(text("list_link_unreadable")), notices(), text)
            assertEquals(parse(pancakes), kept(memory), text)
        }
        // A link whose recipes the application lacks.
        copied = "https://example.org/en/shopping-list.html#list=3&r=newer.2"
        pressText(text("app_list_read"))
        assertEquals(listOf(text("app_list_link_empty")), notices())
        assertEquals(parse(pancakes), kept(memory))
        screen.onNodeWithText(text("list_link_use")).assertDoesNotExist()
        // A notice that asks nothing is gone when the reader comes back to the list.
        screen.back(language)
        screen.openList(language)
        assertEquals(emptyList(), notices())
    }

    @Test
    fun `a reader with a list of their own keeps it when they say so`() {
        val theirs = stored(recipes = listOf("soup" to 6))
        val memory = Memory(list = pancakes)
        screen.show(library = stocked(), kept = memory, phone = listOf(language), copied = { link(theirs) })
        screen.openList(language)
        pressText(text("app_list_read"))
        assertEquals(listOf(text("list_link_found")), notices())
        assertEquals(parse(pancakes), kept(memory))
        pressText(text("list_link_keep"))
        assertEquals(emptyList(), notices())
        assertEquals(parse(pancakes), kept(memory))
        screen.onNodeWithText(text("list_link_use")).assertDoesNotExist()
        assertEquals(listOf("pancakes"), tags(PICKED_TAG))
        // The question waits for its answer while the reader looks elsewhere, and is gone once it has one.
        pressText(text("app_list_read"))
        screen.back(language)
        screen.openList(language)
        assertEquals(listOf(text("list_link_found")), notices())
        pressText(text("list_link_keep"))
        screen.back(language)
        screen.openList(language)
        assertEquals(emptyList(), notices())
        assertEquals(parse(pancakes), kept(memory))
    }

    @Test
    fun `a link that is read while another waits for its answer takes its place`() {
        var copied = link(stored(recipes = listOf("soup" to 6)))
        val memory = Memory(list = pancakes)
        screen.show(library = stocked(), kept = memory, phone = listOf(language), copied = { copied })
        screen.openList(language)
        pressText(text("app_list_read"))
        copied = link(stored(recipes = listOf("soup" to 9)))
        pressText(text("app_list_read"))
        pressText(text("list_link_use"))
        assertEquals(listOf(Picked("soup", 9)), kept(memory).recipes)
        // One that can't be read leaves nothing to choose either.
        copied = link(pancakes)
        pressText(text("app_list_read"))
        assertEquals(listOf(text("list_link_found")), notices())
        copied = "https://example.org/en/shopping-list.html#list=99"
        pressText(text("app_list_read"))
        assertEquals(listOf(text("list_link_unreadable")), notices())
        screen.onNodeWithText(text("list_link_use")).assertDoesNotExist()
        assertEquals(listOf(Picked("soup", 9)), kept(memory).recipes)
    }

    @Test
    fun `a shared text opens the list, and is read once, also over a turn of the phone`() {
        val restoring = StateRestorationTester(screen)
        val theirs = stored(recipes = listOf("soup" to 6), store = "corner-shop")
        val memory = Memory(list = pancakes)
        screen.show(library = stocked(), kept = memory, phone = listOf(language), restoring = restoring, shared = "The list for Saturday: ${link(theirs)}")
        screen.waitForIdle()
        // The list's screen, with the question. The reader's own list is as it was.
        screen.onNodeWithTag(LIST_TAG).assertIsDisplayed()
        assertEquals(listOf(text("list_link_found")), notices())
        assertEquals(parse(pancakes), kept(memory))
        // A turn of the phone keeps the question, and the link's list with it.
        restoring.emulateSavedInstanceStateRestore()
        screen.waitForIdle()
        assertEquals(listOf(text("list_link_found")), notices())
        assertEquals(parse(pancakes), kept(memory))
        pressText(text("list_link_use"))
        assertEquals(parse(theirs), kept(memory))
        assertEquals(listOf("soup"), tags(PICKED_TAG))
        // The same text is handed over again after a turn, and is not read again: the reader's changes stay.
        press(DROP_TAG + "soup")
        restoring.emulateSavedInstanceStateRestore()
        screen.waitForIdle()
        assertEquals(emptyList(), notices())
        assertTrue(kept(memory).recipes.isEmpty())
        screen.onNodeWithTag(LIST_TAG).assertIsDisplayed()
        // The way back from a list that was opened so leads to the index.
        screen.back(language)
        screen.onNodeWithTag(INDEX_TAG).assertIsDisplayed()
    }

    @Test
    fun `a shared text with a list is taken at once by a reader who has none`() {
        val theirs = stored(recipes = listOf("pancakes" to 2), removed = listOf("egg"))
        val memory = Memory()
        screen.show(library = stocked(), kept = memory, phone = listOf(language), shared = link(theirs))
        screen.waitForIdle()
        assertEquals(parse(theirs), kept(memory))
        assertEquals(emptyList(), notices())
        assertEquals(listOf("pancakes"), tags(PICKED_TAG))
        assertTrue("egg" in tags(OFF_TAG))
    }

    // Kept on the phone --------------------------------------------------------------------------

    @Test
    fun `the list is read anew when the window comes back to the front`() {
        // Another window of the application changed the kept list meanwhile, as one that a shared link opened does.
        val visits = mutableIntStateOf(0)
        val memory = Memory(list = pancakes)
        screen.show(library = stocked(), kept = memory, phone = listOf(language), visits = { visits.intValue })
        screen.openList(language)
        assertEquals(listOf("pancakes"), tags(PICKED_TAG))
        memory.list = both
        visits.intValue++
        screen.waitForIdle()
        assertEquals(listOf("pancakes", "soup"), tags(PICKED_TAG))
        assertEquals(listOf("2"), counted())
    }

    @Test
    fun `another language shows the same list in its own words`() {
        val other = languages().first { it != language }
        val recipe = file.recipes().first()
        val memory = Memory(list = stored(recipes = listOf(recipe.text("slug") to 3)))
        screen.show(kept = memory, phone = listOf(language))
        screen.openList(language)
        assertEquals(listOf(recipe.text("title")), wordsOf(PICKED_TAG + recipe.text("slug")))
        val items = tags(ITEM_TAG)
        assertTrue(items.isNotEmpty())
        screen.choose(other, now = language)
        val there = tree("$other.json")
        screen.onNodeWithText(there.siteText("list_title")).assertExists()
        assertEquals(listOf(there.recipes().first { it.text("slug") == recipe.text("slug") }.text("title")), wordsOf(PICKED_TAG + recipe.text("slug")))
        // The same items, by their ids, in whatever order the other language has their names.
        assertEquals(items.toSet(), tags(ITEM_TAG).toSet())
        assertEquals(listOf(Picked(recipe.text("slug"), 3)), kept(memory).recipes)
    }
}
