package io.github.vronnblom.recipes.rules

import kotlin.test.assertEquals
import kotlin.test.assertTrue
import kotlin.test.fail
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonArray
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonArray

// What the tests of the shopping list's tables share: the data files that the cases add up from,
// a list as a table writes it, and what the rules give, written as a table writes it.
// tests/js/shopping-list.test.js reads the same tables in the same way.

private val files: JsonObject by lazy { table("list-data.json") as JsonObject }

/** "but" laid over a data file: an object is merged key by key, and any other value takes the place of the old one. */
private fun merged(base: JsonElement, but: JsonElement): JsonElement {
    if (base !is JsonObject || but !is JsonObject) {
        return but
    }
    return JsonObject(base + but.mapValues { (key, value) -> base[key]?.let { merged(it, value) } ?: value })
}

private fun file(name: String): JsonObject {
    val file = files[name] as? JsonObject ?: fail("tests/list-data.json has no data file $name")
    if ("like" !in file) {
        return file
    }
    assertEquals(listOf("like", "but"), file.keys.toList(), name)
    return merged(file(file.text("like")), file.getValue("but")) as JsonObject
}

/**
 * A data file of tests/list-data.json, as tools/build_site.py writes one, read as the application
 * reads the one it packs. A file with "like" is the file of that name with the changes of "but".
 */
fun data(name: String): DataFile = dataFile(file(name))

private val LIST = listOf("v", "recipes", "added", "removed", "ticked", "store")

/** A list in a table is written whole, as the stored list holds it. */
fun whole(written: JsonElement?, where: String): ShoppingList {
    assertTrue(written is JsonObject, "$where is no list")
    assertEquals(LIST, written.keys.toList(), where)
    assertEquals(LIST_VERSION, written.whole("v"), where)
    val recipes = written["recipes"] as? JsonArray ?: fail("$where has no list of recipes")
    return ShoppingList(
        // rows() refuses a part with no row, and a list with no recipe is a list all the same.
        recipes = if (recipes.isEmpty()) emptyList() else rows(recipes, listOf("slug", "servings"), where).map { Picked(it.text("slug"), it.whole("servings")) },
        added = written.texts("added"),
        removed = written.texts("removed"),
        ticked = written.texts("ticked"),
        store = written.textOrNothing("store"),
    )
}

/** A list as a table writes it, and as the stored list holds it. */
fun written(list: ShoppingList): JsonObject = buildJsonObject {
    put("v", LIST_VERSION)
    putJsonArray("recipes") {
        for (recipe in list.recipes) {
            add(buildJsonObject {
                put("slug", recipe.slug)
                put("servings", recipe.servings)
            })
        }
    }
    put("added", texts(list.added))
    put("removed", texts(list.removed))
    put("ticked", texts(list.ticked))
    put("store", list.store?.let(::JsonPrimitive) ?: JsonNull)
}

private fun texts(values: List<String>): JsonArray = buildJsonArray { values.forEach { add(JsonPrimitive(it)) } }

private fun written(item: Item): JsonObject = buildJsonObject {
    put("id", item.id)
    put("name", item.name)
    put("amount", item.amount)
    put("ticked", item.ticked)
    // An item has a shelf only in the walk of a chosen store.
    item.shelf?.let { put("shelf", it) }
}

/** All that addUp() gives, as tests/list-added-up.json writes it. */
fun written(result: AddedUp): JsonObject = buildJsonObject {
    putJsonArray("recipes") {
        for (recipe in result.recipes) {
            add(buildJsonObject {
                put("slug", recipe.slug)
                put("title", recipe.title)
                put("servings", recipe.servings)
            })
        }
    }
    put("store", result.store?.let { store ->
        buildJsonObject {
            put("id", store.id)
            put("name", store.name)
            put("checked", store.checked)
            put("from", store.from)
            // Only a store whose shelves are from its own site has these.
            store.address?.let { put("address", it) }
            store.credit?.let { put("credit", it) }
        }
    } ?: JsonNull)
    putJsonArray("walk") { result.walk.forEach { add(written(it)) } }
    putJsonArray("sections") {
        for (section in result.sections) {
            add(buildJsonObject {
                put("id", section.id)
                put("name", section.name)
                putJsonArray("items") { section.items.forEach { add(written(it)) } }
            })
        }
    }
    putJsonArray("off") {
        for (item in result.off) {
            add(buildJsonObject {
                put("id", item.id)
                put("name", item.name)
                put("amount", item.amount)
                put("staple", item.staple)
            })
        }
    }
}
