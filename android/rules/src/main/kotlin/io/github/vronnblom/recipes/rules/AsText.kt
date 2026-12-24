package io.github.vronnblom.recipes.rules

import java.util.Locale

// The list as text, for pasting into a message or a note: capital() and asText() of
// site/static/shopping-list.js written again (ADR 0021). tests/list-as-text.json holds both to
// the same cases.

/** A catalogue name is written in lower case. At the head of a line it gets a capital, by the language's own rules for one. */
fun capital(name: String, language: String): String = name.take(1).uppercase(Locale.forLanguageTag(language)) + name.drop(1)

/**
 * The list as text: the recipes with their servings, then what is still to buy, by store section.
 * With a store chosen it is what a screen shows (ADR 0020): the store's name over the walk, each
 * line with its shelf in front, then the items with no shelf there, by store section. Nothing
 * reads it back, so it carries no version.
 */
fun asText(data: DataFile, list: ShoppingList, title: String): String {
    val result = addUp(data, list)
    val lines = mutableListOf(title)
    result.recipes.forEach { lines += "${it.title} (${it.servings})" }
    // A heading and what is still to buy under it. With nothing left to buy the heading is left out too.
    fun block(heading: String, all: List<Item>) {
        val items = all.filter { !it.ticked }
        if (items.isEmpty()) {
            return
        }
        lines += listOf("", heading)
        for (item in items) {
            // The name first, then the amount (RF-18). A shelf stands in front of both, with a
            // colon: "12 Eggs 3 pcs" would read as twelve eggs.
            val shelf = item.shelf?.let { "$it: " }.orEmpty()
            val amount = if (item.amount.isEmpty()) "" else " ${item.amount}"
            lines += "- " + shelf + capital(item.name, data.language) + amount
        }
    }
    result.store?.let { block(it.name, result.walk) }
    result.sections.forEach { block(it.name, it.items) }
    return lines.joinToString("\n") + "\n"
}
