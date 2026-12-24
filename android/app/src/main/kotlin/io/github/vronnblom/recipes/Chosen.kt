package io.github.vronnblom.recipes

import android.content.Context
import android.content.SharedPreferences
import io.github.vronnblom.recipes.rules.parseTimers

// Which language a reader gets, and where their choice, their shopping list and their timers are
// kept. The site's start page chooses a language the same way, in site/static/language.js.

/**
 * The language to show: the one the reader chose, else the first of the phone's languages that
 * is a site language, else the first site language.
 *
 * A phone names a language as `sv-FI`, which asks for `sv`. A choice that is no site language
 * any more is passed over, as if none was made.
 */
fun chosen(kept: String?, phone: List<String>, site: List<String>): String {
    for (wanted in listOf(kept.orEmpty()) + phone) {
        val code = wanted.lowercase().substringBefore('-').substringBefore('_')
        if (code in site) {
            return code
        }
    }
    return site.first()
}

/** What the application keeps of a reader between two visits. */
interface Kept {
    /** The language the reader chose, or null while they have chosen none. */
    var language: String?

    /**
     * The reader's shopping list as text, in the form of the site's stored list (ADR 0021), or
     * null while none is kept. The rules write and read the text: stringify() and parse().
     */
    var list: String?

    /**
     * The reader's timers as text, as the rules write them, or null while none is kept:
     * stringifyTimers() and parseTimers().
     */
    var timers: String?
}

/**
 * The reader's choices in the application's own files on the phone. They stay out of Android's
 * backup to a Google account, by the manifest (ADR 0021).
 *
 * The window, the widget and the timers' receiver each read and write the file by one of these.
 * Whoever writes the list or the language has the widget drawn anew: a home screen shows what it
 * was last handed. Whoever writes the timers or the language has the phone's alarms and
 * notifications set to the kept timers: the phone rings by what it was last told.
 */
class KeptOnPhone(context: Context) : Kept {
    private val phone = context.applicationContext
    private val file = phone.getSharedPreferences("reader", Context.MODE_PRIVATE)

    // The list as this reader of the file last read or wrote it, to tell another's change from its own.
    private var known: String? = null

    // The same for the timers.
    private var knownTimers: String? = null

    // Android holds a listener only as long as something else does.
    private var listener: SharedPreferences.OnSharedPreferenceChangeListener? = null

    override var language: String?
        get() = file.getString(LANGUAGE, null)
        set(value) {
            file.edit().putString(LANGUAGE, value).apply()
            ListWidget.refresh(phone)
            // A timer's notification is in the application's language.
            TimerBell.sync(phone)
        }

    // Written at once, and to the phone's storage a moment later. Another window of the
    // application, and the widget, read the same file, and get what was written.
    override var list: String?
        get() = file.getString(LIST, null).also { known = it }
        set(value) {
            known = value
            file.edit().putString(LIST, value).apply()
            ListWidget.refresh(phone)
        }

    // A timer that is stopped is taken off the phone by its id, so the timers before the change go with it.
    override var timers: String?
        get() = file.getString(TIMERS, null).also { knownTimers = it }
        set(value) {
            val before = parseTimers(file.getString(TIMERS, null))
            knownTimers = value
            file.edit().putString(TIMERS, value).apply()
            TimerBell.sync(phone, before)
        }

    /**
     * Calls [changed] when the kept list or the kept timers are no longer what this reader of the
     * file knows: the widget ticked an item, a timer was stopped from its notification, or
     * another window of the application changed either. A window that is in front then reads
     * both anew, and never writes its old ones over the new.
     */
    fun watch(changed: () -> Unit) {
        unwatch()
        listener = SharedPreferences.OnSharedPreferenceChangeListener { _, key ->
            if (key == LIST && file.getString(LIST, null) != known || key == TIMERS && file.getString(TIMERS, null) != knownTimers) {
                changed()
            }
        }.also(file::registerOnSharedPreferenceChangeListener)
    }

    fun unwatch() {
        listener?.let(file::unregisterOnSharedPreferenceChangeListener)
        listener = null
    }

    private companion object {
        const val LANGUAGE = "language"
        const val LIST = "list"
        const val TIMERS = "timers"
    }
}

// The packed data is read once for the window, the widget and the timers' receiver: a language's
// file is read whole, and the three show the same language. It is read again for another application of a test.
private var read: Pair<Context, Library>? = null

/** The application's data, as the build packed it among the application's own files. */
fun packedData(context: Context): Library {
    val phone = context.applicationContext
    read?.takeIf { it.first === phone }?.let { return it.second }
    return Library { path -> phone.assets.open("$PACKED_DATA/$path") }.also { read = phone to it }
}

/**
 * What the application shows in its language on this phone: the reader's choice, else the phone's
 * languages decide. The widget and a timer's notification are drawn with no window open, and are in
 * the language that the window would have.
 */
internal fun shownOn(phone: Context, kept: Kept): Shown {
    val library = packedData(phone)
    val locales = phone.resources.configuration.locales
    return library.shown(chosen(kept.language, List(locales.size()) { locales[it].toLanguageTag() }, library.languages.map { it.code }))
}
