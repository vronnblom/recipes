package io.github.vronnblom.recipes.rules

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonArray
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put

// The stored list: a reader's list as text. The application keeps it in the form of the site's
// stored list, with the same keys and the same version (ADR 0021). It is stringify() and parse()
// of site/static/shopping-list.js written again. docs/components/shopping-list.md is the home of
// the format, and tests/list-stored.json holds both to the same cases.

// The versions whose stored list and link this one reads. Version 1 kept the staples a reader
// added, as "staples" and as s in a link, where the later ones keep every ingredient a reader
// added, as "added" and as a. Version 3 added the store, as "store" and as w.
internal val READ = listOf(1, 2, LIST_VERSION)
internal const val FIRST_WITH_A_STORE = 3

private fun ids(values: List<String>) = buildJsonArray { values.forEach { add(JsonPrimitive(it)) } }

/** A list as it is stored. */
fun stringify(list: ShoppingList): String = buildJsonObject {
    put("v", LIST_VERSION)
    put("recipes", buildJsonArray {
        for (recipe in list.recipes) {
            add(buildJsonObject {
                put("slug", recipe.slug)
                put("servings", recipe.servings)
            })
        }
    })
    put("added", ids(list.added))
    put("removed", ids(list.removed))
    put("ticked", ids(list.ticked))
    put("store", storeId(list.store)?.let(::JsonPrimitive) ?: JsonNull)
}.toString()

// A number as JSON writes one. The reader of JSON below takes more for a value than JSON has:
// a bare word, and a number with a zero in front.
private val NUMBER = Regex("-?(?:0|[1-9][0-9]*)(?:\\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")

/** Whether every value is one that JSON has. */
private fun isJson(value: JsonElement): Boolean = when (value) {
    is JsonObject -> value.values.all(::isJson)
    is JsonArray -> value.all(::isJson)
    is JsonNull -> true
    is JsonPrimitive -> value.isString || value.content == "true" || value.content == "false" || NUMBER.matches(value.content)
}

private fun JsonElement?.number(): Double? = (this as? JsonPrimitive)?.takeIf { !it.isString && NUMBER.matches(it.content) }?.content?.toDouble()

private fun JsonElement?.text(): String? = (this as? JsonPrimitive)?.takeIf { it.isString }?.content

/** The ids of a stored list of them: an entry of another form, or one that is there twice, is dropped. */
private fun ids(value: JsonElement?): List<String> =
    (value as? JsonArray).orEmpty().mapNotNull { it.text()?.takeIf(::isId) }.distinct()

/**
 * Reads what stringify() wrote, in this version or in an earlier one. Version 1's list differs
 * from version 2's by the name of what the reader added, and neither has a store. Anything else
 * is an empty list: nothing stored, text that is not a list, and a list of a version above this
 * one. One entry of another form does not lose the rest.
 */
fun parse(text: String?): ShoppingList {
    val stored = try {
        Json.parseToJsonElement(text ?: return ShoppingList())
    } catch (_: IllegalArgumentException) {
        return ShoppingList()
    }
    if (stored !is JsonObject || !isJson(stored)) {
        return ShoppingList()
    }
    val version = READ.firstOrNull { it.toDouble() == stored["v"].number() } ?: return ShoppingList()
    val entries = stored["recipes"] as? JsonArray ?: return ShoppingList()
    val recipes = mutableListOf<Picked>()
    for (entry in entries) {
        if (entry !is JsonObject) {
            continue
        }
        val slug = entry["slug"].text()?.takeIf(::isId) ?: continue
        val servings = entry["servings"].number()?.takeIf { it % 1.0 == 0.0 && it >= 1 && it <= MAX_SERVINGS } ?: continue
        if (recipes.none { it.slug == slug }) {
            recipes += Picked(slug, servings.toInt())
        }
    }
    return ShoppingList(
        recipes = recipes,
        added = ids(stored[if (version == 1) "staples" else "added"]),
        removed = ids(stored["removed"]),
        ticked = ids(stored["ticked"]),
        store = if (version >= FIRST_WITH_A_STORE) storeId(stored["store"].text()) else null,
    )
}
