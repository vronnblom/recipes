package io.github.vronnblom.recipes

import android.content.Context

// Which language a reader gets, and where their choice and their shopping list are kept. The
// site's start page chooses a language the same way, in site/static/language.js.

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
}

/**
 * The reader's choices in the application's own files on the phone. They stay out of Android's
 * backup to a Google account, by the manifest (ADR 0021).
 */
class KeptOnPhone(context: Context) : Kept {
    private val file = context.getSharedPreferences("reader", Context.MODE_PRIVATE)

    override var language: String?
        get() = file.getString(LANGUAGE, null)
        set(value) = file.edit().putString(LANGUAGE, value).apply()

    // Written at once, and to the phone's storage a moment later. Another window of the
    // application reads the same file, and gets what was written.
    override var list: String?
        get() = file.getString(LIST, null)
        set(value) = file.edit().putString(LIST, value).apply()

    private companion object {
        const val LANGUAGE = "language"
        const val LIST = "list"
    }
}
