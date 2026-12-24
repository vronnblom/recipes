package io.github.vronnblom.recipes.rules

import java.io.ByteArrayOutputStream

// The link: a list as the fragment of an address, which the application reads and writes as the
// site does, with the site's version (ADR 0021). It is toFragment(), fromFragment(), same() and
// linkAnswer() of site/static/shopping-list.js written again. docs/components/shopping-list.md is
// the home of the format, and tests/list-links.json and tests/list-link-answers.json hold both to
// the same cases.

/** What a link's fragment holds, when it holds a list at all. */
sealed interface Linked {
    /** A list. Whether its recipes and its store are still on the site is the data file's to say. */
    data class Read(val list: ShoppingList) : Linked

    /** A list that can't be read. */
    data class Refused(val why: Refusal) : Linked
}

/** Why a link's list can't be read: it is of a version that is not read, or it is cut short or changed. */
enum class Refusal { VERSION, FORMAT }

/** What is done with the list of a link. */
enum class Answer {
    /** The link names no recipe the site has. It never replaces the reader's list, and asks nothing. */
    EMPTY,

    /** The reader has no list, or the same one: the link's is theirs. */
    TAKE,

    /** The reader has another list, and chooses between the two. */
    ASK,
}

// The lists of ingredient ids in a link, each with its key, and what version 1 called the first.
private const val ADDED = "a"
private const val ADDED_V1 = "s"
private const val REMOVED = "x"
private const val TICKED = "t"
private const val STORE = "w"

/**
 * The list as the fragment of a link, without the #:
 *     list=3&r=artsoppa.6,pannkakor.4&w=corner-shop&a=salt&x=milk&t=egg
 * list is the version, r the recipes with their servings, w the store the reader chose, a the
 * ingredients they added, x what they removed and t what they ticked off. A key with nothing to
 * hold is left out, and the ids of a key are in the order of their letters.
 */
fun toFragment(list: ShoppingList): String {
    val parts = mutableListOf("list=$LIST_VERSION")
    if (list.recipes.isNotEmpty()) {
        parts += "r=" + list.recipes.joinToString(",") { "${it.slug}.${it.servings}" }
    }
    storeId(list.store)?.let { parts += "$STORE=$it" }
    for ((key, ids) in listOf(ADDED to list.added, REMOVED to list.removed, TICKED to list.ticked)) {
        if (ids.isNotEmpty()) {
            parts += "$key=" + ids.sorted().joinToString(",")
        }
    }
    return parts.joinToString("&")
}

private fun hex(byte: Byte): Int = Character.digit(byte.toInt().toChar(), 16)

/**
 * A key or a value of a link as a browser reads it: %2E is a dot, and an escape that is none stays
 * as it is. A browser reads + as a space too. Neither is in a key, an id or a version, so the list
 * is refused with either.
 */
private fun unescaped(text: String): String {
    val bytes = text.toByteArray(Charsets.UTF_8)
    val read = ByteArrayOutputStream()
    var at = 0
    while (at < bytes.size) {
        if (bytes[at] == '%'.code.toByte() && at + 2 < bytes.size && hex(bytes[at + 1]) != -1 && hex(bytes[at + 2]) != -1) {
            read.write(hex(bytes[at + 1]) * 16 + hex(bytes[at + 2]))
            at += 3
        } else {
            read.write(bytes[at].toInt())
            at += 1
        }
    }
    return read.toString(Charsets.UTF_8)
}

/** The keys of a fragment with their values, as a browser's URLSearchParams reads them. */
private fun pairs(text: String): List<Pair<String, String>> =
    text.removePrefix("?").split("&").filter { it.isNotEmpty() }.map { pair ->
        // A key with no = has an empty value.
        unescaped(pair.substringBefore("=")) to unescaped(pair.substringAfter("=", ""))
    }

private val HOLDS_A_LIST = Regex("(^|&)list=")
private val RECIPE = Regex("([a-z0-9-]+)\\.([1-9][0-9]?)")

/**
 * Reads a link's fragment, with or without its #. Returns null when it holds no list. A link of
 * version 1 or 2 is read. Version 1 has s where the later ones have a, and only this version has
 * w: a key in a link whose version does not have it is a changed link. A list is never half read:
 * one entry that can't be read refuses the link. A cut that leaves entries of the right form reads
 * as the list those entries make.
 */
fun fromFragment(fragment: String): Linked? {
    val text = fragment.removePrefix("#")
    if (!HOLDS_A_LIST.containsMatchIn(text)) {
        return null
    }
    val pairs = pairs(text)
    val keys = pairs.map { it.first }
    if (keys.distinct().size != keys.size) {
        return Linked.Refused(Refusal.FORMAT)
    }
    val held = pairs.toMap()
    val version = READ.firstOrNull { it.toString() == held["list"] } ?: return Linked.Refused(Refusal.VERSION)
    val added = if (version == 1) ADDED_V1 else ADDED
    val known = listOfNotNull("list", "r", added, REMOVED, TICKED, STORE.takeIf { version >= FIRST_WITH_A_STORE })
    if (keys.any { it !in known }) {
        return Linked.Refused(Refusal.FORMAT)
    }
    val recipes = mutableListOf<Picked>()
    for (entry in held["r"]?.split(",").orEmpty()) {
        val (slug, servings) = RECIPE.matchEntire(entry)?.destructured ?: return Linked.Refused(Refusal.FORMAT)
        if (!isId(slug) || recipes.any { it.slug == slug }) {
            return Linked.Refused(Refusal.FORMAT)
        }
        recipes += Picked(slug, servings.toInt())
    }
    // An id of another form, or one that is there twice, refuses the link.
    fun ids(key: String): List<String>? = held[key]?.split(",").orEmpty().takeIf { ids -> ids.all(::isId) && ids.distinct().size == ids.size }
    val store = held[STORE]?.let { storeId(it) ?: return Linked.Refused(Refusal.FORMAT) }
    return Linked.Read(
        ShoppingList(
            recipes = recipes,
            added = ids(added) ?: return Linked.Refused(Refusal.FORMAT),
            removed = ids(REMOVED) ?: return Linked.Refused(Refusal.FORMAT),
            ticked = ids(TICKED) ?: return Linked.Refused(Refusal.FORMAT),
            store = store,
        ),
    )
}

// What parts two words of a text: white space as a browser has it. The characters are written
// out, as in Search.kt: a JVM's own \s lacks the no-break spaces, and a phone's has more.
private val BETWEEN_WORDS = Regex("[\\t\\n\\u000b\\f\\r \\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000\\ufeff]+")

/**
 * The list of a link in a text that a reader copied, or shared with the application: the first
 * word of the text that is an address whose fragment holds a list, read by fromFragment(). A link
 * comes with words around it when a message is shared whole. Returns null when no word holds a
 * list: a text with no # in it holds none.
 *
 * The site has no such rule. A browser parts an address from what stands around it, and gives the
 * site's script the fragment alone.
 */
fun linkIn(text: String): Linked? =
    text.split(BETWEEN_WORDS).firstNotNullOfOrNull { word -> if ('#' in word) fromFragment(word.substringAfter('#')) else null }

/** Whether two lists are the same list: their links are. So the order that items were ticked in tells no two apart, and a store does. */
fun same(a: ShoppingList, b: ShoppingList): Boolean = toFragment(a) == toFragment(b)

/**
 * What is done with the list of a link, by the data file, which says which recipes and which
 * stores the site has. Both lists are tidied first, so a recipe or a store that is gone decides
 * nothing. A list that differs from the reader's by its store alone is another list.
 */
fun linkAnswer(data: DataFile, mine: ShoppingList, linked: ShoppingList): Answer {
    val theirs = tidy(linked, data)
    if (isEmpty(theirs)) {
        return Answer.EMPTY
    }
    val own = tidy(mine, data)
    return if (isEmpty(own) || same(own, theirs)) Answer.TAKE else Answer.ASK
}
