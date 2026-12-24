package io.github.vronnblom.recipes

import android.appwidget.AppWidgetHost
import android.appwidget.AppWidgetHostView
import android.appwidget.AppWidgetManager
import android.content.ComponentName
import android.os.ParcelFileDescriptor
import android.os.SystemClock
import android.view.View
import android.view.ViewGroup
import android.widget.ListView
import android.widget.TextView
import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import io.github.vronnblom.recipes.rules.Picked
import io.github.vronnblom.recipes.rules.ShoppingList
import io.github.vronnblom.recipes.rules.addUp
import io.github.vronnblom.recipes.rules.capital
import io.github.vronnblom.recipes.rules.parse
import io.github.vronnblom.recipes.rules.stringify
import io.github.vronnblom.recipes.rules.toBuy
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/**
 * The widget on an Android that runs: the emulator of the application's workflow, with the oldest
 * Android the application runs on (ADR 0021). The tests on a plain JVM show what the widget is
 * given, on the newest Android. This shows what they can't: on Android 10 a home screen gets the
 * widget's lines from a service of the widget's library, and a press on a line comes back to the
 * application through the phone itself.
 *
 * The test is a home screen of its own: it places the widget, draws it over the application's
 * window, and presses a line of it.
 */
@RunWith(AndroidJUnit4::class)
class WidgetOnAPhoneTest {
    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val phone = instrumentation.targetContext.applicationContext

    private fun shell(command: String): String =
        ParcelFileDescriptor.AutoCloseInputStream(instrumentation.uiAutomation.executeShellCommand(command)).use { it.readBytes().toString(Charsets.UTF_8) }

    /** Asks on the thread that draws, until there is an answer: a home screen is handed a widget's lines a while after it asks. */
    private fun <T : Any> waitFor(what: String, seconds: Int = 60, ask: () -> T?): T {
        val end = SystemClock.uptimeMillis() + seconds * 1000
        while (true) {
            var answer: T? = null
            instrumentation.runOnMainSync { answer = ask() }
            answer?.let { return it }
            if (SystemClock.uptimeMillis() > end) {
                throw AssertionError("Waited $seconds s for $what")
            }
            Thread.sleep(250)
        }
    }

    /** The lines of the widget's list that are drawn, each with its name where it is an item. */
    private fun lines(widget: View): List<Pair<View, String?>> {
        val list = widget.findViewById<ListView>(R.id.widget_items) ?: return emptyList()
        return (0 until list.childCount).map { list.getChildAt(it) }.map { it to it.findViewById<TextView>(R.id.widget_name)?.text?.toString() }
    }

    private fun names(widget: View): List<String> = lines(widget).mapNotNull { it.second }

    @Test
    fun the_widget_shows_what_is_to_buy_and_a_press_on_a_line_ticks_the_item() {
        // Only a home screen may place a widget. The phone's shell lets this application be one, for the test.
        shell("appwidget grantbind --package ${phone.packageName} --user 0")
        val kept = KeptOnPhone(phone)
        val library = packedData(phone)
        val locales = phone.resources.configuration.locales
        val shown = library.shown(chosen(kept.language, List(locales.size()) { locales[it].toLanguageTag() }, library.languages.map { it.code }))
        val recipe = shown.recipes.first { recipe -> toBuy(addUp(shown.list, ShoppingList(recipes = listOf(Picked(recipe.slug, recipe.servings))))).sumOf { it.items.size } > 2 }
        val list = ShoppingList(recipes = listOf(Picked(recipe.slug, recipe.servings)))
        val items = toBuy(addUp(shown.list, list)).flatMap { it.items }
        fun written(names: List<io.github.vronnblom.recipes.rules.Item>) = names.map { capital(it.name, shown.language) }

        val manager = AppWidgetManager.getInstance(phone)
        val host = AppWidgetHost(phone, 1)
        val id = host.allocateAppWidgetId()
        try {
            kept.list = stringify(list)
            assertTrue("The phone lets the test place a widget", manager.bindAppWidgetIdIfAllowed(id, ComponentName(phone, ListWidget::class.java)))
            ActivityScenario.launch(MainActivity::class.java).use { window ->
                lateinit var widget: AppWidgetHostView
                window.onActivity { activity ->
                    host.startListening()
                    widget = host.createView(activity, id, manager.getAppWidgetInfo(id))
                    activity.addContentView(widget, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
                }
                // The heading, and the items from the top, as many as the window has room for.
                waitFor("the widget's heading") { widget.findViewById<TextView>(R.id.widget_title)?.text?.toString()?.takeIf { it == shown.text("list_title") } }
                waitFor("the widget's lines: ${written(items)}") {
                    names(widget).takeIf { it.size >= 2 && it == written(items).take(it.size) }
                }

                // A press on the first item, as a finger makes it: the list is told which of its lines was pressed.
                val first = items.first()
                instrumentation.runOnMainSync {
                    val listView = widget.findViewById<ListView>(R.id.widget_items)
                    val line = lines(widget).first { it.second == capital(first.name, shown.language) }.first
                    val at = listView.getPositionForView(line)
                    listView.performItemClick(line, at, listView.adapter.getItemId(at))
                }
                // The phone hands the press to the application, which ticks the item and nothing else.
                waitFor("the tick in the kept list") { parse(KeptOnPhone(phone).list).takeIf { it.ticked == listOf(first.id) } }
                assertEquals(list.copy(ticked = listOf(first.id)), parse(KeptOnPhone(phone).list))
                // The item leaves the widget, and the others stay in their order.
                waitFor("the widget without the ticked item: ${written(items.drop(1))}") {
                    names(widget).takeIf { it.isNotEmpty() && it == written(items.drop(1)).take(it.size) }
                }
            }
        } finally {
            host.stopListening()
            host.deleteAppWidgetId(id)
            // The other tests start from an application that keeps no list.
            kept.list = null
        }
    }
}
