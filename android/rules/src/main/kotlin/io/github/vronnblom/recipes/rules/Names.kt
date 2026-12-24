package io.github.vronnblom.recipes.rules

import java.text.Normalizer

// The order of names on a shopping list. The site's script asks the browser, which orders names
// by Unicode's rules for the page's language (localeCompare). A JVM's own Collator has other
// rules: it passes over a space, and it has its own for w, ё and й. So the order is written out
// here, for the letters of the site languages, and is the same on a JVM and on every phone.
// tests/list-added-up.json holds it to the browser's.
//
// A name is compared on three levels, as Unicode compares it: first its letters, then their marks,
// then their case. "creme" comes before "crème", and both before "cremes".

// The white space, punctuation and symbols that come before every digit and letter, in the order a
// browser has them. The members of one entry differ on a later level only: a no-break space from a
// space by the third, and a curly quote from a straight one by the second.
private val BEFORE_DIGITS: List<Pair<String, Int>> = listOf(
    "\t" to 3, "\n" to 3, "\u000b" to 3, "\u000c" to 3, "\r" to 3, " \u00a0" to 3, "_" to 3, "-" to 3, "\u2010\u2011" to 3,
    "\u2013" to 3, "\u2014" to 3, "," to 3, ";" to 3, ":" to 3, "!" to 3, "\u00a1" to 3, "?" to 3, "\u00bf" to 3,
    "\u2026" to 3, "." to 3, "\u00b7" to 3, "'\u2018\u2019" to 2, "\"\u201c\u201d" to 2, "\u00ab" to 3, "\u00bb" to 3,
    "(" to 3, ")" to 3, "[" to 3, "]" to 3, "{" to 3, "}" to 3, "\u00a7" to 3, "\u00b6" to 3, "@" to 3, "*" to 3,
    "/" to 3, "\\" to 3, "&" to 3, "#" to 3, "%" to 3, "\u2022" to 3, "\u2033" to 3, "\u2032" to 3, "`" to 3,
    "\u00b4" to 3, "^" to 3, "\u00af" to 3, "\u00a8" to 3, "\u00b8" to 3, "\u00b0" to 3, "\u00a9" to 3, "\u00ae" to 3,
    "+" to 3, "\u00b1" to 3, "\u00f7" to 3, "\u00d7" to 3, "<" to 3, "=" to 3, ">" to 3, "\u00ac" to 3, "|" to 3,
    "\u00a6" to 3, "~" to 3, "\u00a4" to 3, "\u00a2" to 3, "$" to 3, "\u00a3" to 3, "\u00a5" to 3, "\u20ac" to 3,
)

// The marks of a letter, from the one that comes first: acute, grave, breve, circumflex, caron,
// ring, diaeresis, double acute, tilde, dot above, stroke, cedilla, ogonek, macron.
private const val MARKS = "\u0301\u0300\u0306\u0302\u030c\u030a\u0308\u030b\u0303\u0307\u0338\u0327\u0328\u0304"

// The second level of a letter with no mark, and of the first mark. Between them is room for the
// letters that a language orders as a variant of another: they come before any letter with a mark.
private const val PLAIN = 1
private const val FIRST_MARK = 10

// What joins the two letters that æ, œ and ß are ordered as. It comes after every mark.
private const val JOINED = 1_000_000

// Where each kind of character starts on the first level. A letter takes four places, so that
// another can stand between two.
private const val DIGITS = 1_000
private const val FIRST_LETTERS = 2_000
private const val SECOND_LETTERS = 4_000
private const val OTHER = 100_000

/** A letter that a language orders as its own, or as a variant of another: where it stands, and its second level. */
private class Tailored(val after: Char, val places: Int, val second: Int)

// Swedish and Finnish have å, ä and ö as letters after z, and order a few foreign letters as a
// variant of one of their own: ü with y, æ with ä and ø with ö. Swedish does so with more.
private val FINNISH = mapOf(
    'å' to Tailored('z', 1, PLAIN), 'ä' to Tailored('z', 2, PLAIN), 'ö' to Tailored('z', 3, PLAIN),
    'æ' to Tailored('z', 2, PLAIN + 1), 'ø' to Tailored('z', 3, PLAIN + 1), 'ü' to Tailored('y', 0, PLAIN + 1),
)
private val SWEDISH = FINNISH + mapOf(
    'ę' to Tailored('z', 2, PLAIN + 2), 'ő' to Tailored('z', 3, PLAIN + 2), 'œ' to Tailored('z', 3, PLAIN + 3),
    'ô' to Tailored('z', 3, PLAIN + 4), 'ű' to Tailored('y', 0, PLAIN + 2),
)
private val TAILORED = mapOf("sv" to SWEDISH, "fi" to FINNISH)

// The languages whose own script is Cyrillic: its letters come before the Latin ones there.
private val CYRILLIC_FIRST = setOf("ru")

/** A name as the order sees it: one list for each level. */
private class Levels {
    val first = mutableListOf<Int>()
    val second = mutableListOf<Int>()
    val third = mutableListOf<Int>()

    fun add(first: Int, second: Int, third: Int) {
        if (first != 0) {
            this.first += first
        }
        this.second += second
        this.third += third
    }
}

private fun mark(mark: Char): Int = MARKS.indexOf(mark).let { if (it == -1) FIRST_MARK + MARKS.length + mark.code else FIRST_MARK + it }

private fun levels(name: String, language: String): Levels {
    val tailored = TAILORED[language].orEmpty()
    val (latin, cyrillic) = if (language in CYRILLIC_FIRST) SECOND_LETTERS to FIRST_LETTERS else FIRST_LETTERS to SECOND_LETTERS
    val levels = Levels()

    // A letter with no mark of its own, or what a letter with marks is a mark upon.
    fun base(letter: Char, second: Int, third: Int) {
        val before = BEFORE_DIGITS.indexOfFirst { letter in it.first }
        when {
            before != -1 -> {
                val (members, level) = BEFORE_DIGITS[before]
                val variant = members.indexOf(letter)
                levels.add(1 + before, if (level == 2) second + variant else second, if (level == 3) third + variant else third)
            }
            letter in '0'..'9' -> levels.add(DIGITS + (letter - '0'), second, third)
            letter in 'a'..'z' -> levels.add(latin + 4 * (letter - 'a'), second, third)
            letter in 'а'..'я' -> levels.add(cyrillic + 4 * (letter - 'а'), second, third)
            // Neither a soft hyphen nor any other character that is not seen decides an order.
            Character.getType(letter).toByte() in listOf(Character.CONTROL, Character.FORMAT) -> Unit
            else -> levels.add(OTHER + letter.code, second, third)
        }
    }

    for (written in Normalizer.normalize(name, Normalizer.Form.NFC)) {
        val letter = written.lowercaseChar()
        val third = if (letter == written) 0 else 1
        val own = tailored[letter]
        when {
            own != null -> levels.add(latin + 4 * (own.after - 'a') + own.places * 4, own.second, third)
            // й is a letter of its own after и, and not и with a mark.
            letter == 'й' -> levels.add(cyrillic + 4 * (letter - 'а'), PLAIN, third)
            letter == 'æ' -> joined('a', 'e', third, ::base, levels)
            letter == 'œ' -> joined('o', 'e', third, ::base, levels)
            letter == 'ß' -> joined('s', 's', third, ::base, levels)
            else -> {
                // ø is o with a stroke, which Unicode does not take apart.
                val apart = if (letter == 'ø') "o\u0338" else Normalizer.normalize(letter.toString(), Normalizer.Form.NFD)
                base(apart[0], PLAIN, third)
                apart.drop(1).forEach { levels.add(0, mark(it), 0) }
            }
        }
    }
    return levels
}

private fun joined(a: Char, b: Char, third: Int, base: (Char, Int, Int) -> Unit, levels: Levels) {
    base(a, PLAIN, third)
    levels.add(0, JOINED, 0)
    base(b, PLAIN, third)
}

private fun compare(a: List<Int>, b: List<Int>): Int {
    for (at in 0 until minOf(a.size, b.size)) {
        if (a[at] != b[at]) {
            return a[at].compareTo(b[at])
        }
    }
    return a.size.compareTo(b.size)
}

/**
 * The order of names in a language, as a browser orders them for the letters of the site
 * languages: a space before a hyphen, both before a digit, a digit before a letter, å, ä and ö
 * after z in Swedish and Finnish, ё with е, and й after и. Two names are equal only when they
 * differ by nothing that is seen.
 */
fun nameOrder(language: String): Comparator<String> = Comparator { a, b ->
    val (one, other) = levels(a, language) to levels(b, language)
    compare(one.first, other.first).takeIf { it != 0 }
        ?: compare(one.second, other.second).takeIf { it != 0 }
        ?: compare(one.third, other.third)
}
