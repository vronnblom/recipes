package io.github.vronnblom.recipes.rules

import java.text.Normalizer

// Which recipes an index shows for a search and a choice of tags: what site/static/search.js
// decides on the site (ADR 0012), and what is kept of a search in another language.
// tests/search.json holds both. The site's script also writes the choice into a page's address,
// which the application has none of.

/** What a reader searches for: the words they typed, and the tags they chose, by id. */
data class Search(val query: String = "", val tags: List<String> = emptyList())

/** A recipe as the search sees it: its text as fold() leaves it, and its tags by id. */
data class Entry(val text: String, val tags: List<String>)

// The marks Unicode writes apart from their letter: the ring and the dots of å, ä and ö, the dots
// of ё, the breve of й.
private val MARKS = Regex("[\\u0300-\\u036f]")

// White space as the site's script parts words by it. A no-break space is among it, and Kotlin's
// own \s does not have it.
private val SPACE = Regex("[\\t\\n\\u000b\\f\\r \\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000\\ufeff]+")

/**
 * Text as the search compares it: in lower case and without marks. So "artsoppa" finds "Ärtsoppa"
 * on a keyboard without ä, "свекла" finds "свёкла", and the case of a letter never matters, in
 * Cyrillic either.
 */
fun fold(text: String): String =
    Normalizer.normalize(text.lowercase(), Normalizer.Form.NFD).replace(MARKS, "")

/** The words of a search. Each must be found. */
fun words(query: String): List<String> = fold(query).split(SPACE).filter { it.isNotEmpty() }

/**
 * A recipe as the search sees it, from what the application's data has it found by (AD-10):
 * a line for its title and one for each ingredient's name.
 */
fun entry(lines: List<String>, tags: List<String>): Entry = Entry(fold(lines.joinToString("\n")), tags)

/** Whether a search narrows an index at all. */
fun active(search: Search): Boolean = search.tags.isNotEmpty() || words(search.query).isNotEmpty()

/**
 * Whether an index shows the recipe: it carries every chosen tag, and every word of the search is
 * part of its title or of one ingredient's name. A word holds no white space and the names are on
 * lines of their own, so a word is never found across two of them.
 */
fun matches(recipe: Entry, search: Search): Boolean =
    search.tags.all { it in recipe.tags } && words(search.query).all { it in recipe.text }

/**
 * What the same index in another language is asked to show: a tag is the same recipes in every
 * language, and a word is not.
 */
fun tagsOnly(search: Search): Search = Search(tags = search.tags)

/** Chooses a tag, or drops it when it is chosen. */
fun toggle(search: Search, tag: String): Search =
    search.copy(tags = if (tag in search.tags) search.tags.filter { it != tag } else search.tags + tag)
