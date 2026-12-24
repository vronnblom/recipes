package io.github.vronnblom.recipes.rules

import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive

// The data file that a shopping list adds up from, in one language: what tools/build_site.py
// writes as <language>/shopping-list.json, and as "list" in the application's data (AD-17).
// docs/components/build-script.md is the home of its form. The site's script reads the same file.

/** What the shopping list adds up from, in one language. */
class DataFile(
    val language: String,
    val decimalMark: String,
    /** The store sections, in the order of the shop (RF-4). */
    val sections: List<StoreSection>,
    val units: Map<String, Measure>,
    val ingredients: Map<String, Ingredient>,
    val recipes: Map<String, ListedRecipe>,
    /** The stores, in the order they are offered in. A site with no store has none. */
    val stores: List<Store>,
)

data class StoreSection(val id: String, val name: String)

/** A unit: what it measures, how many of its dimension's base unit it is, and the unit the language shows it as. */
data class Measure(val dimension: String, val factor: Double, val label: String, val showAs: String?)

data class Ingredient(val name: String, val section: String, val staple: Boolean)

data class ListedRecipe(val title: String, val servings: Double, val lines: List<Line>)

/**
 * One ingredient line. A line to taste has no quantity. A line that the list leaves off until a
 * reader adds its ingredient has the build's mark, `off` (ADR 0016): the rules read the mark, and
 * never decide it.
 */
data class Line(val id: String, val quantity: Double?, val unit: String?, val off: Boolean)

/** A store: its walk, which is never sorted (RF-37), and the shelf of each ingredient there (ADR 0020). */
data class Store(
    val id: String,
    val name: String,
    val checked: String,
    val from: String,
    val address: String?,
    val credit: String?,
    val walk: List<String>,
    val shelves: Map<String, String>,
)

private fun wrong(what: String): Nothing = throw IllegalArgumentException("The shopping list's data file: $what")

private fun JsonElement?.table(what: String): JsonObject = this as? JsonObject ?: wrong("$what is no table")

private fun JsonElement?.list(what: String): JsonArray = this as? JsonArray ?: wrong("$what is no list")

private fun JsonElement?.textOrNothing(): String? = (this as? JsonPrimitive)?.takeIf { it.isString }?.content

private fun JsonObject.text(key: String): String = get(key).textOrNothing() ?: wrong("$key of $this is no text")

private fun JsonObject.number(key: String): Double =
    (get(key) as? JsonPrimitive)?.takeIf { !it.isString }?.content?.toDoubleOrNull() ?: wrong("$key of $this is no number")

private fun JsonObject.has(key: String): Boolean = get(key).let { it != null && it !is JsonNull }

private fun JsonElement?.isTrue(): Boolean = this is JsonPrimitive && !isString && content == "true"

private fun line(line: JsonObject): Line = Line(
    id = line.text("id"),
    quantity = if (line.has("quantity")) line.number("quantity") else null,
    unit = if (line.has("unit")) line.text("unit") else null,
    // A line with no mark is one every cook needs.
    off = line["off"].isTrue(),
)

private fun store(store: JsonObject): Store = Store(
    id = store.text("id"),
    name = store.text("name"),
    checked = store.text("checked"),
    from = store.text("from"),
    // Only a store whose shelves are from its own site has these (RF-36).
    address = store["address"].textOrNothing(),
    credit = store["credit"].textOrNothing(),
    walk = store["walk"].list("a store's walk").map { it.textOrNothing() ?: wrong("$it of a walk is no text") },
    // A shelf that is no text is no shelf: the item is then shown under its store section.
    shelves = store["shelves"].table("a store's shelves").mapNotNull { (id, shelf) -> shelf.textOrNothing()?.let { id to it } }.toMap(),
)

/**
 * Reads a data file. A file from before the stores has no list of them, and reads as one with
 * none. Anything else that has not the form the build writes is refused: the build wrote it.
 */
fun dataFile(file: JsonObject): DataFile = DataFile(
    language = file.text("language"),
    decimalMark = file.text("decimal_mark"),
    sections = file["sections"].list("sections").map { it.table("a store section").let { section -> StoreSection(section.text("id"), section.text("name")) } },
    units = file["units"].table("units").mapValues { (id, unit) ->
        unit.table(id).let { Measure(it.text("dimension"), it.number("factor"), it.text("label"), if (it.has("show_as")) it.text("show_as") else null) }
    },
    ingredients = file["ingredients"].table("ingredients").mapValues { (id, ingredient) ->
        ingredient.table(id).let { Ingredient(it.text("name"), it.text("section"), it["staple"].isTrue()) }
    },
    recipes = file["recipes"].table("recipes").mapValues { (slug, recipe) ->
        recipe.table(slug).let { ListedRecipe(it.text("title"), it.number("servings"), it["ingredients"].list("ingredients").map { line -> line(line.table("a line")) }) }
    },
    stores = (file["stores"] as? JsonArray).orEmpty().map { store(it.table("a store")) },
)
