package io.github.vronnblom.recipes.rules

import java.util.Locale

// The list as text, for pasting into a message or a note: capital() and asText() of
// site/static/shopping-list.js written again (ADR 0021). tests/list-as-text.json holds both to
// the same cases. What the text holds of the items is toBuy(), which the application's widget is
// given too: the site's script has it inside its asText().

/** A catalogue name is written in lower case. At the head of a line it gets a capital, by the language's own rules for one. */
fun capital(name: String, language: String): String = name.take(1).uppercase(Locale.forLanguageTag(language)) + name.drop(1)

/** What is still to buy under one heading: the name of a chosen store over its walk, or of a store section. */
data class Block(val heading: String, val items: List<Item>)

/**
 * What is still to buy of a list that was added up, in the list's order: with a store chosen, the
 * items of its walk under the store's name, each with its shelf, and then the items with no shelf
 * there, by store section (ADR 0020). A ticked item is not to buy, and a heading with nothing
 * left under it is left out. What is left off the list is no part of it (ADR 0016).
 */
fun toBuy(result: AddedUp): List<Block> {
    val walk = result.store?.let { listOf(Block(it.name, result.walk)) }.orEmpty()
    return (walk + result.sections.map { Block(it.name, it.items) })
        .map { block -> block.copy(items = block.items.filter { !it.ticked }) }
        .filter { it.items.isNotEmpty() }
}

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
    for (block in toBuy(result)) {
        lines += listOf("", block.heading)
        for (item in block.items) {
            // The name first, then the amount (RF-18). A shelf stands in front of both, with a
            // colon: "12 Eggs 3 pcs" would read as twelve eggs.
            val shelf = item.shelf?.let { "$it: " }.orEmpty()
            val amount = if (item.amount.isEmpty()) "" else " ${item.amount}"
            lines += "- " + shelf + capital(item.name, data.language) + amount
        }
    }
    return lines.joinToString("\n") + "\n"
}
