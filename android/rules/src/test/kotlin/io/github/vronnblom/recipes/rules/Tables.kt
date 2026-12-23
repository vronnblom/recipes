package io.github.vronnblom.recipes.rules

import java.io.File
import kotlin.test.assertEquals
import kotlin.test.assertTrue
import kotlin.test.fail
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive

// The tables of cases in tests/ of the repository, which the site's Node tests read too.
// A rule that exists twice is held by both to the same cases (ADR 0021).
// docs/components/shopping-list.md and docs/components/search.md say what each table holds.

private val folder: File by lazy {
    val path = System.getProperty("recipes.tables") ?: fail("recipes.tables is not set: run the tests with Gradle")
    File(path).also { assertTrue(it.isDirectory, "$path is no folder") }
}

/**
 * One table of cases, by its file's name in tests/.
 *
 * tests/test_tables.py finds the tables that the Kotlin tests read by this call, with the
 * name written out. So a table is never read by a name that is put together.
 */
fun table(name: String): JsonElement = Json.parseToJsonElement(File(folder, name).readText(Charsets.UTF_8))

/**
 * The rows of a table, or of one part of it.
 *
 * A row must hold the keys its test reads and no other: a key that no test reads would be
 * a case that nothing holds. An empty table holds nothing.
 */
fun rows(part: JsonElement?, keys: List<String>, where: String, or: List<String>? = null): List<JsonObject> {
    assertTrue(part is JsonArray && part.isNotEmpty(), "$where has no row")
    return part.map { row ->
        assertTrue(row is JsonObject, "$where: $row is no row")
        if (or == null || row.keys != or.toSet()) {
            assertEquals(keys.sorted(), row.keys.sorted(), "$where: $row")
        }
        row
    }
}

/** The parts of a table are the ones its test reads. */
fun parts(table: JsonElement, names: List<String>, where: String): JsonObject {
    assertTrue(table is JsonObject, "$where is no object")
    assertEquals(names.sorted(), table.keys.sorted(), where)
    return table
}

// A value of a row, of the type the table writes it with. JSON has "1" and 1, and true and "true":
// a row is not read more kindly than the Node tests read it.

private fun JsonObject.primitive(key: String): JsonPrimitive =
    get(key) as? JsonPrimitive ?: fail("$this has no plain value $key")

fun JsonObject.text(key: String): String =
    primitive(key).also { assertTrue(it.isString, "$key of $this is no text") }.content

fun JsonObject.number(key: String): Double =
    primitive(key).also { assertTrue(!it.isString, "$key of $this is no number") }.content.toDouble()

fun JsonObject.whole(key: String): Int =
    primitive(key).also { assertTrue(!it.isString, "$key of $this is no number") }.content.toInt()

fun JsonObject.mark(key: String): Boolean {
    val value = primitive(key)
    assertTrue(!value.isString && value.content in listOf("true", "false"), "$key of $this is neither true nor false")
    return value.content == "true"
}

fun JsonObject.texts(key: String): List<String> {
    val list = get(key) as? JsonArray ?: fail("$this has no list $key")
    return list.map { item ->
        assertTrue(item is JsonPrimitive && item.isString, "$key of $this holds $item, which is no text")
        item.content
    }
}
