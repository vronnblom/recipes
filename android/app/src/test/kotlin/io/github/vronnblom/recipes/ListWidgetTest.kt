package io.github.vronnblom.recipes

import android.app.Application
import android.appwidget.AppWidgetHostView
import android.appwidget.AppWidgetManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.os.Looper
import android.view.View
import android.view.ViewGroup
import android.widget.ListView
import android.widget.TextView
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.semantics.getOrNull
import androidx.compose.ui.state.ToggleableState
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createEmptyComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performScrollToNode
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.platform.app.InstrumentationRegistry
import io.github.vronnblom.recipes.rules.Picked
import io.github.vronnblom.recipes.rules.ShoppingList
import io.github.vronnblom.recipes.rules.parse
import io.github.vronnblom.recipes.screens.INDEX_TAG
import io.github.vronnblom.recipes.screens.ITEM_TAG
import io.github.vronnblom.recipes.screens.LIST_TAG
import io.github.vronnblom.recipes.screens.PICK_TAG
import kotlin.test.assertEquals
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

// What the tests of the widget share. A widget is what a home screen draws from what the
// application hands it. The tests draw it the same way, and read it as a reader would: the texts
// that show, line by line.

private val phone: Application get() = ApplicationProvider.getApplicationContext()

/** The texts that show in one part of the widget, in the order they stand in. */
fun shownIn(view: View): List<String> = when {
    view.visibility != View.VISIBLE -> emptyList()
    view is TextView -> listOf(view.text.toString())
    view is ViewGroup -> (0 until view.childCount).flatMap { shownIn(view.getChildAt(it)) }
    else -> emptyList()
}

/** A widget laid out so tall that every line of its list is drawn, as a home screen lays one out. */
fun laidOut(widget: View, width: Int = 900, height: Int = 20000): View {
    widget.measure(View.MeasureSpec.makeMeasureSpec(width, View.MeasureSpec.EXACTLY), View.MeasureSpec.makeMeasureSpec(height, View.MeasureSpec.EXACTLY))
    widget.layout(0, 0, width, height)
    return widget
}

/** The lines of the widget's list, each as its own part of the widget, from the top. */
fun linesOf(widget: View): List<View> {
    val list = laidOut(widget).findViewById<ListView>(R.id.widget_items)
    return (0 until list.childCount).map(list::getChildAt)
}

/** The lines of the widget's list as a reader gets them: the texts of each. No line while the list is not shown. */
fun readLines(widget: View): List<List<String>> = linesOf(widget).filter { widget.findViewById<View>(R.id.widget_items).visibility == View.VISIBLE }.map(::shownIn)

/** Whether a line is an item, and no heading: an item to taste has a name alone, as a heading has. */
fun isItem(line: View): Boolean = line.findViewById<View>(R.id.widget_name) != null

/** The names of the items on the widget, from the top, as the widget writes them. */
fun itemsOf(widget: View): List<String> = linesOf(widget).filter(::isItem).map { it.findViewById<TextView>(R.id.widget_name).text.toString() }

/** What the widget says in the place of its list, or null while it shows the list. */
fun saidInstead(widget: View): String? = laidOut(widget).findViewById<TextView>(R.id.widget_empty).takeIf { it.visibility == View.VISIBLE }?.text?.toString()

fun titleOf(widget: View): String = widget.findViewById<TextView>(R.id.widget_title).text.toString()

/** Presses a line of the widget's list, as a finger does: the list is told which of its lines was pressed. */
fun press(line: View) {
    val list = line.parent as ListView
    val at = list.getPositionForView(line)
    list.performItemClick(line, at, list.adapter.getItemId(at))
    shadowOf(Looper.getMainLooper()).idle()
}

/** The line of an item of the repository's own data or of a table, by the item's name as the widget writes it. */
fun lineOf(widget: View, name: String): View = linesOf(widget).single { name in shownIn(it) }

/**
 * What the widget is given (ADR 0021): the lists of the tables of cases, drawn as a home screen
 * draws them, and held to what each case of the table has still to buy.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = PHONE)
class WidgetTablesTest {
    // A home screen draws a widget inside a part of Android's own, and Android hands a list to no other.
    private fun drawn(shown: Shown, list: ShoppingList): View = widgetViews(phone, 1, shown, list).apply(phone, AppWidgetHostView(phone))

    @Test
    fun `the widget shows what each list of the table has still to buy, in the list's order`() {
        val cases = table("list-added-up.json").jsonArray.map { it.jsonObject }
        assertTrue(cases.size > 50, "${cases.size} cases")
        var withWalk = 0
        var withTicked = 0
        var withNothing = 0
        for (case in cases) {
            val where = case.text("name")
            val file = listData(case.text("data"))
            val language = file.text("language")
            val texts = tree("$language.json")
            val widget = drawn(withList(file).shown(language), parse(case.getValue("list").toString()))
            val gives = case.getValue("gives").jsonObject

            // The walk of a chosen store under the store's name, each item with its shelf, then the
            // store sections. A ticked item is not there, and neither is a heading with nothing left under it.
            fun left(items: List<JsonObject>) = items.filter { !it.has("ticked") }.map { listOfNotNull(it.textOrNull("shelf"), headed(it.text("name")), it.text("amount").ifEmpty { null }) }
            val store = gives["store"] as? JsonObject
            val walk = if (store == null) emptyList() else listOf(store.text("name") to left(gives.objects("walk")))
            val blocks = (walk + gives.objects("sections").map { it.text("name") to left(it.objects("items")) }).filter { it.second.isNotEmpty() }
            assertEquals(blocks.flatMap { (heading, items) -> listOf(listOf(heading)) + items }, readLines(widget), where)

            // The heading is the shopping list's title, in the language of the data.
            assertEquals(texts.siteText("list_title"), titleOf(widget), where)
            // With no line, the widget says why: no recipe is picked, or nothing is left to buy.
            val nothing = when {
                blocks.isNotEmpty() -> null
                gives.objects("recipes").isEmpty() -> texts.siteText("list_empty")
                else -> texts.siteText("app_widget_done")
            }
            assertEquals(nothing, saidInstead(widget), where)

            // A screen reader says "Shelf 12", and never "12 eggs".
            for (item in gives.objects("walk").filter { !it.has("ticked") }) {
                val shelf = lineOf(widget, headed(item.text("name"))).findViewById<TextView>(R.id.widget_shelf)
                assertEquals("${texts.siteText("list_shelf")} ${item.text("shelf")}", shelf.contentDescription?.toString(), where)
            }
            // What is left off the list is on no line (ADR 0016), but where the list has the ingredient too.
            val onList = (gives.objects("walk") + gives.objects("sections").flatMap { it.objects("items") }).map { it.text("id") }
            for (off in gives.objects("off").filter { it.text("id") !in onList }) {
                assertTrue(readLines(widget).none { headed(off.text("name")) in it }, "$where: ${off.text("id")}")
            }
            if (store != null && blocks.firstOrNull()?.first == store.text("name")) withWalk++
            if (onList.size > blocks.sumOf { it.second.size }) withTicked++
            if (blocks.isEmpty()) withNothing++
        }
        // The table holds each: a table that lost one would hold the widget to less than it seems to.
        assertTrue(withWalk >= 3, "$withWalk cases with a walk")
        assertTrue(withTicked >= 3, "$withTicked cases with a ticked item")
        assertTrue(withNothing >= 2, "$withNothing cases with nothing to buy")
    }

    @Test
    fun `the widget shows a recipe that the data lacks no more than the list's screen does`() {
        // The kept list is tidied before it is added up, as the list's screen does it. A list that
        // names only recipes that the application was built without has no recipe.
        val file = listData("en")
        val texts = tree("en.json")
        val widget = drawn(withList(file).shown("en"), ShoppingList(recipes = listOf(Picked("not-in-the-data", 4))))
        assertEquals(emptyList(), readLines(widget))
        assertEquals(texts.siteText("list_empty"), saidInstead(widget))
    }
}

/**
 * The widget on a home screen, with the repository's own recipes: what it shows of the kept list,
 * and what a press on it does (ADR 0021). Robolectric stands in for the home screen: it asks the
 * widget's receiver to draw the widget, and draws what the receiver hands it.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = "en-rGB-$PHONE")
class ListWidgetTest {
    private val file = tree("en.json")
    private val recipe = file.recipes().first { it.lines().size > 2 }
    private val slug = recipe.text("slug")
    private val servings = recipe.getValue("servings").toString().toInt()

    // Each time the widget is drawn anew, it is drawn from nothing, inside the part of Android's own that a home screen has for it.
    private val home get() = shadowOf(AppWidgetManager.getInstance(phone)).also { it.alwaysRecreateViewsDuringUpdate = true }

    private fun kept(): ShoppingList = parse(KeptOnPhone(phone).list)

    /** Puts a widget on the home screen, as a reader does. */
    private fun place(): Int = home.createWidget(ListWidget::class.java, R.layout.widget)

    private fun widget(id: Int): View = home.getViewFor(id)

    private fun items(id: Int): List<String> = itemsOf(widget(id))

    /** The names of what the list's data file has of an ingredient, as the widget writes one. */
    private fun name(ingredient: String): String = headed(file.getValue("list").jsonObject.getValue("ingredients").jsonObject.getValue(ingredient).jsonObject.text("name"))

    /** The ids of the widget's items, from the top: each line's name is one ingredient's. */
    private fun ids(id: Int): List<String> {
        val names = file.getValue("list").jsonObject.getValue("ingredients").jsonObject.mapValues { headed(it.value.jsonObject.text("name")) }
        return items(id).map { shown -> names.entries.single { it.value == shown }.key }
    }

    @Test
    fun `a widget that is placed shows the kept list, and says so when no recipe is picked`() {
        val empty = place()
        assertEquals(file.siteText("list_title"), titleOf(widget(empty)))
        assertEquals(emptyList(), readLines(widget(empty)))
        assertEquals(file.siteText("list_empty"), saidInstead(widget(empty)))

        KeptOnPhone(phone).list = stored(recipes = listOf(slug to servings))
        // The widget that was there follows the list, and one that is placed now shows the same.
        val second = place()
        for (id in listOf(empty, second)) {
            assertTrue(items(id).size > 1, "${items(id)}")
            assertNull(saidInstead(widget(id)))
        }
        assertEquals(items(empty), items(second))
    }

    @Test
    fun `a press on an item ticks it in the kept list, and the item leaves the widget`() {
        KeptOnPhone(phone).list = stored(recipes = listOf(slug to servings))
        val id = place()
        val before = ids(id)
        val ticked = before[1]
        press(lineOf(widget(id), name(ticked)))
        // The list is as it was, but for the tick: the widget changes nothing else of it.
        assertEquals(ShoppingList(recipes = listOf(Picked(slug, servings)), ticked = listOf(ticked)), kept())
        assertEquals(before - ticked, ids(id))

        // Every item ticked: the widget says that nothing is left, and the recipe is still picked.
        for (left in before - ticked) {
            press(lineOf(widget(id), name(left)))
        }
        assertEquals(before.toSet(), kept().ticked.toSet())
        assertEquals(listOf(Picked(slug, servings)), kept().recipes)
        assertEquals(emptyList(), readLines(widget(id)))
        assertEquals(file.siteText("app_widget_done"), saidInstead(widget(id)))
    }

    @Test
    fun `a press on the widget changes nothing of the list but the tick`() {
        // The list's screen tidies the kept list when it is shown. The widget shows the list tidied,
        // and leaves the kept one alone: a recipe that the application lacks, and marks for
        // ingredients that no picked recipe uses, are still there after a tick.
        val untidy = stored(recipes = listOf("not-in-the-data" to 2, slug to servings), added = listOf("no-such-ingredient"), removed = listOf("nor-this"), store = "no-such-store")
        KeptOnPhone(phone).list = untidy
        val id = place()
        val item = ids(id).first()
        press(lineOf(widget(id), name(item)))
        assertEquals(parse(untidy).copy(ticked = listOf(item)), kept())
        assertEquals(false, item in ids(id))
    }

    @Test
    fun `a press on a line that the list no longer has draws the widget anew`() {
        KeptOnPhone(phone).list = stored(recipes = listOf(slug to servings))
        val id = place()
        val before = ids(id)
        // The list changes without the widget being told: the file is written by no KeptOnPhone.
        val later = stored(recipes = listOf(slug to servings), ticked = before.take(2))
        phone.getSharedPreferences("reader", Context.MODE_PRIVATE).edit().putString("list", later).commit()
        assertEquals(before, ids(id))
        press(lineOf(widget(id), name(before[0])))
        // Nothing is ticked that was not, and the widget shows the list as it is.
        assertEquals(parse(later), kept())
        assertEquals(before.drop(2), ids(id))
    }

    @Test
    @Config(qualifiers = "fi-rFI-$PHONE")
    fun `before the application has drawn it, the widget has the list's title in the phone's language`() {
        // A phone shows the widget's own layout where it lists the widgets, and until the first drawing.
        val layout = android.view.LayoutInflater.from(phone).inflate(R.layout.widget, null)
        assertEquals(tree("fi.json").siteText("list_title"), titleOf(layout))
        assertEquals("", layout.findViewById<TextView>(R.id.widget_empty).text.toString())
    }

    @Test
    fun `a press on a heading of the widget's list does nothing`() {
        KeptOnPhone(phone).list = stored(recipes = listOf(slug to servings))
        val id = place()
        val before = readLines(widget(id))
        press(linesOf(widget(id)).first { !isItem(it) })
        assertEquals(ShoppingList(recipes = listOf(Picked(slug, servings))), kept())
        assertEquals(before, readLines(widget(id)))
    }

    @Test
    fun `a press that comes late ticks nothing that the widget no longer shows`() {
        // A home screen may hand over a press on a line that it has not drawn anew yet. What comes
        // back from a press is an id, and only an id of an item that is still to buy is ticked.
        KeptOnPhone(phone).list = stored(recipes = listOf(slug to servings))
        val id = place()
        val item = ids(id).first()
        val line = lineOf(widget(id), name(item))
        // Meanwhile the reader takes the recipe off the list in the application.
        val old = widget(id)
        KeptOnPhone(phone).list = stored()
        assertEquals(emptyList(), items(id))
        press(line)
        assertEquals(ShoppingList(), kept())
        assertNotNull(old)

        // The same for what is no id at all, and for a press with nothing in it.
        KeptOnPhone(phone).list = stored(recipes = listOf(slug to servings))
        val tick = home.getAppWidgetProviderFor(id)
        val sent = sentBy(lineOf(widget(id), name(item)))
        // The press was delivered too. The list is put back as it was, and the same message is handed over by hand.
        assertEquals(listOf(item), kept().ticked)
        KeptOnPhone(phone).list = stored(recipes = listOf(slug to servings))
        for (other in listOf("no-such-ingredient", "Not An Id", "")) {
            tick.onReceive(phone, Intent(sent).putExtra(sent.extras!!.keySet().single(), other))
            assertEquals(ShoppingList(recipes = listOf(Picked(slug, servings))), kept(), other)
        }
        tick.onReceive(phone, Intent(sent).apply { replaceExtras(null as android.os.Bundle?) })
        assertEquals(ShoppingList(recipes = listOf(Picked(slug, servings))), kept())
        // And the press as it was sent does tick.
        tick.onReceive(phone, sent)
        assertEquals(listOf(item), kept().ticked)
    }

    /** What a press on a part of the widget sends, as the phone would deliver it. */
    private fun sentBy(part: View): Intent {
        val application = shadowOf(phone)
        application.clearBroadcastIntents()
        press(part)
        return application.broadcastIntents.single()
    }

    @Test
    fun `a press on an item is the application's own message to its own receiver`() {
        KeptOnPhone(phone).list = stored(recipes = listOf(slug to servings))
        val id = place()
        val sent = sentBy(linesOf(widget(id)).first(::isItem))
        // It names the receiver itself, so no other application gets it, and it carries one id and nothing else.
        assertEquals(ComponentName(phone, ListWidget::class.java), sent.component)
        assertEquals(1, sent.extras?.size())
        assertTrue(ids(id).isNotEmpty())
    }

    @Test
    fun `the heading opens the application at the shopping list`() {
        val id = place()
        for (part in listOf(R.id.widget_title, R.id.widget_empty)) {
            widget(id).findViewById<View>(part).performClick()
            val started = shadowOf(phone).nextStartedActivity
            assertEquals(ComponentName(phone, MainActivity::class.java), started.component)
            assertEquals(ACTION_LIST, started.action)
            // The phone shows the window that is open, or starts one, and never a second one over it.
            val wanted = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            assertEquals(wanted, started.flags and wanted)
            // It carries nothing: the window reads the kept list by itself.
            assertNull(started.extras)
            assertNull(started.data)
        }
    }

    @Test
    @Config(qualifiers = "fi-rFI-$PHONE")
    fun `the widget is in the application's language, and follows a new choice and a new language of the phone`() {
        KeptOnPhone(phone).list = stored(recipes = listOf(slug to servings))
        val id = place()
        fun title(language: String) = tree("$language.json").siteText("list_title")
        fun heading(language: String) = tree("$language.json").getValue("list").jsonObject.objects("sections").map { it.text("name") }
        // The phone's language, while the reader has chosen none.
        assertEquals(title("fi"), titleOf(widget(id)))
        assertTrue(readLines(widget(id)).first().single() in heading("fi"))
        // The reader's choice, from the moment it is made.
        KeptOnPhone(phone).language = "ru"
        assertEquals(title("ru"), titleOf(widget(id)))
        assertTrue(readLines(widget(id)).first().single() in heading("ru"))
        // Without a choice the phone's language decides, and the phone says when it has another.
        KeptOnPhone(phone).language = null
        assertEquals(title("fi"), titleOf(widget(id)))
        org.robolectric.RuntimeEnvironment.setQualifiers("sv-rSE")
        home.getAppWidgetProviderFor(id).onReceive(phone, Intent(Intent.ACTION_LOCALE_CHANGED))
        assertEquals(title("sv"), titleOf(widget(id)))
        assertTrue(readLines(widget(id)).first().single() in heading("sv"))
    }

    @Test
    fun `a reader of the kept list is told of another's change, and never of its own`() {
        val mine = KeptOnPhone(phone)
        val widgets = KeptOnPhone(phone)
        var told = 0
        mine.watch { told++ }
        assertNull(mine.list)
        // Its own change, and a change of the language, are none that it is told of.
        mine.list = stored(recipes = listOf(slug to 2))
        mine.language = "fi"
        widgets.language = "sv"
        assertEquals(0, told)
        // Another's change of the list is. This reader then reads the list, and knows it.
        widgets.list = stored(recipes = listOf(slug to 3))
        assertEquals(1, told)
        assertEquals(listOf(Picked(slug, 3)), parse(mine.list).recipes)
        // The same list written again is no change. Another one is, also when it is none at all.
        widgets.list = stored(recipes = listOf(slug to 3))
        assertEquals(1, told)
        widgets.list = null
        assertEquals(2, told)
        // What it knows is what it last read, and no longer what it once wrote: the list that it
        // wrote first, written by another after it read a later one, is a change.
        assertNull(mine.list)
        widgets.list = stored(recipes = listOf(slug to 2))
        assertEquals(3, told)
        // A reader that no longer watches is told nothing.
        mine.unwatch()
        widgets.list = stored(recipes = listOf(slug to 4))
        assertEquals(3, told)
    }

    @Test
    fun `with no widget on the home screen, a change to the list draws none`() {
        KeptOnPhone(phone).list = stored(recipes = listOf(slug to servings))
        KeptOnPhone(phone).language = "sv"
        assertEquals(0, AppWidgetManager.getInstance(phone).getAppWidgetIds(ComponentName(phone, ListWidget::class.java)).size)
    }
}

/**
 * The widget and the window together (ADR 0021): a tick on the one shows on the other, and the
 * widget's heading leads to the list's screen.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = "en-rGB-$TALL")
class WidgetAndWindowTest {
    @get:Rule
    val screen = createEmptyComposeRule()

    private val file = tree("en.json")
    private val recipe = file.recipes().first { it.lines().size > 2 }
    private val slug = recipe.text("slug")
    private val servings = recipe.getValue("servings").toString().toInt()
    private val names = file.getValue("list").jsonObject.getValue("ingredients").jsonObject.mapValues { headed(it.value.jsonObject.text("name")) }

    // Each time the widget is drawn anew, it is drawn from nothing, inside the part of Android's own that a home screen has for it.
    private val home get() = shadowOf(AppWidgetManager.getInstance(phone)).also { it.alwaysRecreateViewsDuringUpdate = true }

    private fun kept(): ShoppingList = parse(KeptOnPhone(phone).list)

    private fun ids(widget: Int): List<String> = itemsOf(home.getViewFor(widget)).map { shown -> names.entries.single { it.value == shown }.key }

    private fun ticked(item: String): Boolean =
        screen.onNodeWithTag(ITEM_TAG + item).fetchSemanticsNode().config.getOrNull(SemanticsProperties.ToggleableState) == ToggleableState.On

    private fun toList(): Intent = Intent(phone, MainActivity::class.java).setAction(ACTION_LIST)

    @Test
    fun `a tick on the list's screen takes the item off the widget, and a tick that is taken back puts it there again`() {
        KeptOnPhone(phone).list = stored(recipes = listOf(slug to servings))
        val widget = home.createWidget(ListWidget::class.java, R.layout.widget)
        val before = ids(widget)
        val item = before[1]
        ActivityScenario.launch(MainActivity::class.java).use {
            screen.openList("en")
            screen.onNodeWithTag(ITEM_TAG + item).performScrollTo().performClick()
            screen.waitForIdle()
            assertEquals(before - item, ids(widget))
            screen.onNodeWithTag(ITEM_TAG + item).performScrollTo().performClick()
            screen.waitForIdle()
            assertEquals(before, ids(widget))
        }
    }

    @Test
    fun `a recipe that is picked in the application fills the widget, and one that is dropped empties it`() {
        val widget = home.createWidget(ListWidget::class.java, R.layout.widget)
        assertEquals(emptyList(), ids(widget))
        ActivityScenario.launch(MainActivity::class.java).use {
            screen.onNodeWithTag(INDEX_TAG).performScrollToNode(hasTestTag(PICK_TAG + slug))
            screen.onNode(hasTestTag(PICK_TAG + slug) and hasText(file.siteText("list_add"))).performClick()
            screen.waitForIdle()
            assertTrue(ids(widget).size > 1, "${ids(widget)}")
            screen.onNode(hasTestTag(PICK_TAG + slug) and hasText(file.siteText("list_drop"))).performClick()
            screen.waitForIdle()
            assertEquals(emptyList(), ids(widget))
            assertEquals(file.siteText("list_empty"), saidInstead(home.getViewFor(widget)))
        }
    }

    @Test
    fun `a tick on the widget shows on the list's screen, also while the window is in front`() {
        KeptOnPhone(phone).list = stored(recipes = listOf(slug to servings))
        val widget = home.createWidget(ListWidget::class.java, R.layout.widget)
        val items = ids(widget)
        ActivityScenario.launch(MainActivity::class.java).use {
            screen.openList("en")
            assertEquals(false, ticked(items[0]))
            // A phone can show the home screen beside the application. The window does not come to the front again then.
            press(lineOf(home.getViewFor(widget), names.getValue(items[0])))
            screen.waitForIdle()
            assertEquals(listOf(items[0]), kept().ticked)
            assertEquals(true, ticked(items[0]))
            assertEquals(false, ticked(items[1]))
            // The window writes the list that it now shows, and not the one it had: the widget's tick stays.
            screen.onNodeWithTag(ITEM_TAG + items[1]).performScrollTo().performClick()
            screen.waitForIdle()
            assertEquals(setOf(items[0], items[1]), kept().ticked.toSet())
            assertEquals(items.drop(2), ids(widget))
        }
    }

    @Test
    fun `the widget's heading opens a window at the list's screen`() {
        KeptOnPhone(phone).list = stored(recipes = listOf(slug to servings))
        ActivityScenario.launch<MainActivity>(toList()).use {
            screen.onNodeWithTag(LIST_TAG).assertIsDisplayed()
            screen.onNodeWithText(recipe.text("title")).assertExists()
            // The way back leads to the index, as from a list that was opened by the bar.
            screen.back("en")
            screen.onNodeWithTag(INDEX_TAG).assertIsDisplayed()
        }
    }

    @Test
    fun `the widget's heading shows the list in a window that is open at another screen`() {
        KeptOnPhone(phone).list = stored(recipes = listOf(slug to servings))
        ActivityScenario.launch(MainActivity::class.java).use { window ->
            screen.openRecipe(recipe.text("title"))
            screen.onNodeWithTag(LIST_TAG).assertDoesNotExist()
            // The phone hands the heading's press to the window that is there, and starts no second one.
            window.onActivity { InstrumentationRegistry.getInstrumentation().callActivityOnNewIntent(it, toList()) }
            screen.waitForIdle()
            screen.onNodeWithTag(LIST_TAG).assertIsDisplayed()
            // A second press, with the list in view already, opens no second list over it.
            window.onActivity { InstrumentationRegistry.getInstrumentation().callActivityOnNewIntent(it, toList()) }
            screen.waitForIdle()
            screen.onNodeWithTag(LIST_TAG).assertIsDisplayed()
            // The recipe is still open under the list, one step back.
            screen.back("en")
            screen.onNodeWithTag(LIST_TAG).assertDoesNotExist()
            screen.onNodeWithText(file.siteText("method")).assertExists()
            // A press after the list was closed shows it again.
            window.onActivity { InstrumentationRegistry.getInstrumentation().callActivityOnNewIntent(it, toList()) }
            screen.waitForIdle()
            screen.onNodeWithTag(LIST_TAG).assertIsDisplayed()
            screen.back("en")
            screen.onNodeWithText(file.siteText("method")).assertExists()
        }
    }

    @Test
    fun `an intent that is not the heading's opens the window at the index`() {
        ActivityScenario.launch<MainActivity>(Intent(phone, MainActivity::class.java).setAction("io.github.vronnblom.recipes.action.OTHER")).use { window ->
            screen.onNodeWithTag(LIST_TAG).assertDoesNotExist()
            window.onActivity { InstrumentationRegistry.getInstrumentation().callActivityOnNewIntent(it, Intent(phone, MainActivity::class.java).setAction(Intent.ACTION_MAIN)) }
            screen.waitForIdle()
            screen.onNodeWithTag(LIST_TAG).assertDoesNotExist()
        }
    }
}
