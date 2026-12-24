package io.github.vronnblom.recipes

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.os.Build
import android.view.View
import android.widget.RemoteViews
import androidx.core.widget.RemoteViewsCompat
import io.github.vronnblom.recipes.rules.Item
import io.github.vronnblom.recipes.rules.ShoppingList
import io.github.vronnblom.recipes.rules.addUp
import io.github.vronnblom.recipes.rules.capital
import io.github.vronnblom.recipes.rules.isEmpty
import io.github.vronnblom.recipes.rules.parse
import io.github.vronnblom.recipes.rules.stringify
import io.github.vronnblom.recipes.rules.tick
import io.github.vronnblom.recipes.rules.tidy
import io.github.vronnblom.recipes.rules.toBuy

// The widget on a phone's home screen (ADR 0021): what is still to buy of the reader's shopping
// list, in the list's order, and a press on an item ticks it off. What is to buy, and what a tick
// is, are the rules' (rules/AsText.kt, rules/AddedUp.kt, rules/ShoppingList.kt). This file asks
// them, and hands the home screen what they give. It shows no figure of energy or of a nutrient
// (ADR 0023), and holds no word of its own: each is a site text.
//
// A home screen draws a widget from a description that the application hands the phone, and the
// application is not running while it is shown. So the widget is drawn anew by whoever changes
// what it shows: KeptOnPhone, for the list and the language. The phone asks for it when the
// widget is placed, when the phone has started, and when the application was updated.

/** What the widget's heading asks the window for: the shopping list's screen. */
const val ACTION_LIST = "io.github.vronnblom.recipes.action.LIST"

// A press on an item. It comes back to the receiver below with the item's id.
private const val ACTION_TICK = "io.github.vronnblom.recipes.action.TICK"
private const val TICKED = "id"

// The two kinds of line in the widget's list: a heading and an item.
private const val KINDS_OF_LINE = 2

/**
 * The widget's receiver: the phone asks it to draw the widget and tells it of a new language,
 * and a press on an item comes to it as the application's own message. The manifest closes it to
 * every other application.
 */
class ListWidget : AppWidgetProvider() {
    override fun onReceive(context: Context, intent: Intent) {
        when (intent.action) {
            ACTION_TICK -> tickOff(context.applicationContext, intent.getStringExtra(TICKED))
            // The widget is in the application's language, which is the phone's until a reader chooses one.
            Intent.ACTION_LOCALE_CHANGED -> refresh(context)
            else -> super.onReceive(context, intent)
        }
    }

    // Every widget shows the same list, so all are drawn, whichever the phone asked for.
    override fun onUpdate(context: Context, manager: AppWidgetManager, ids: IntArray) = refresh(context)

    companion object {
        /** Draws every widget on the home screen anew, from the kept list. With no widget there, it does nothing. */
        fun refresh(context: Context) {
            val phone = context.applicationContext
            val manager = AppWidgetManager.getInstance(phone) ?: return
            val widgets = manager.getAppWidgetIds(ComponentName(phone, ListWidget::class.java))
            if (widgets.isEmpty()) {
                return
            }
            val kept = KeptOnPhone(phone)
            val shown = shownOn(phone, kept)
            val list = parse(kept.list)
            for (widget in widgets) {
                manager.updateAppWidget(widget, widgetViews(phone, widget, shown, list))
            }
        }
    }
}

/** What the application shows in its language on this phone: the reader's choice, else the phone's languages decide. */
private fun shownOn(phone: Context, kept: Kept): Shown {
    val library = packedData(phone)
    val locales = phone.resources.configuration.locales
    return library.shown(chosen(kept.language, List(locales.size()) { locales[it].toLanguageTag() }, library.languages.map { it.code }))
}

/**
 * A press on an item of the widget: the item is ticked in the kept list, and nothing else of the
 * list changes. The press carries an id, and only the id of an item that is still to buy is
 * ticked: a home screen may hand over a press on a line that the list no longer has.
 */
private fun tickOff(phone: Context, id: String?) {
    val kept = KeptOnPhone(phone)
    val list = parse(kept.list)
    val data = shownOn(phone, kept).list
    if (toBuy(addUp(data, tidy(list, data))).any { block -> block.items.any { it.id == id } } && id != null) {
        // Writing the list draws the widget anew.
        kept.list = stringify(tick(list, id, true))
    } else {
        ListWidget.refresh(phone)
    }
}

/**
 * What a home screen draws one widget from: the shopping list's title, which opens the list in
 * the application, and what is still to buy of the kept list, under the headings it has on the
 * list's screen. A recipe that the data lacks is left out first, as the list's screen leaves it
 * out. With nothing to buy, the widget says whether no recipe is picked or nothing is left.
 */
internal fun widgetViews(phone: Context, widget: Int, shown: Shown, kept: ShoppingList): RemoteViews {
    val list = tidy(kept, shown.list)
    val views = RemoteViews(phone.packageName, R.layout.widget)
    views.setTextViewText(R.id.widget_title, shown.text("list_title"))
    views.setOnClickPendingIntent(R.id.widget_title, toList(phone))
    views.setTextViewText(R.id.widget_empty, if (isEmpty(list)) shown.text("list_empty") else shown.text("app_widget_done"))
    views.setOnClickPendingIntent(R.id.widget_empty, toList(phone))
    views.setEmptyView(R.id.widget_items, R.id.widget_empty)

    val lines = RemoteViewsCompat.RemoteCollectionItems.Builder().setViewTypeCount(KINDS_OF_LINE)
    var at = 0L
    for (block in toBuy(addUp(shown.list, list))) {
        lines.addItem(at++, RemoteViews(phone.packageName, R.layout.widget_heading).apply { setTextViewText(R.id.widget_heading, block.heading) })
        for (item in block.items) {
            lines.addItem(at++, line(phone, shown, item))
        }
    }
    // On Android 12L and later the lines go to the home screen with the widget. On Android 10, 11
    // and 12 the library keeps them in a file of the application's own, and a service of the
    // library's hands them over when the home screen asks.
    RemoteViewsCompat.setRemoteAdapter(phone, views, widget, R.id.widget_items, lines.build())
    views.setPendingIntentTemplate(R.id.widget_items, tickOfALine(phone))
    return views
}

/** A line of the widget's list: the item's shelf where it has one, its name and its amount. A press on it sends the item's id. */
private fun line(phone: Context, shown: Shown, item: Item): RemoteViews = RemoteViews(phone.packageName, R.layout.widget_item).apply {
    val shelf = item.shelf
    setViewVisibility(R.id.widget_shelf, if (shelf == null) View.GONE else View.VISIBLE)
    if (shelf != null) {
        setTextViewText(R.id.widget_shelf, shelf)
        // A screen reader says "Shelf 12", not "12 eggs".
        setContentDescription(R.id.widget_shelf, "${shown.text("list_shelf")} $shelf")
    }
    setTextViewText(R.id.widget_name, capital(item.name, shown.language))
    setViewVisibility(R.id.widget_amount, if (item.amount.isEmpty()) View.GONE else View.VISIBLE)
    setTextViewText(R.id.widget_amount, item.amount)
    setOnClickFillInIntent(R.id.widget_row, Intent().putExtra(TICKED, item.id))
}

/**
 * What a press on the heading does: it starts the application's window at the shopping list, or
 * shows the list in the window that is open. It carries nothing of the list.
 */
private fun toList(phone: Context): PendingIntent = PendingIntent.getActivity(
    phone,
    0,
    Intent(phone, MainActivity::class.java).setAction(ACTION_LIST)
        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP),
    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
)

/**
 * What a press on a line of the list sends: a message to the receiver above, by its name, so that
 * no other application gets it. The home screen fills in the id of the line that was pressed,
 * which is why this one message may be added to.
 */
private fun tickOfALine(phone: Context): PendingIntent = PendingIntent.getBroadcast(
    phone,
    0,
    Intent(phone, ListWidget::class.java).setAction(ACTION_TICK),
    // Android 12 and later ask each such message to say whether it may be added to. Earlier ones know no such word.
    PendingIntent.FLAG_UPDATE_CURRENT or if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) PendingIntent.FLAG_MUTABLE else 0,
)
