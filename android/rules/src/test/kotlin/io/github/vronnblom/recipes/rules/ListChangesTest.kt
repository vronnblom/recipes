package io.github.vronnblom.recipes.rules

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull
import kotlin.test.assertTrue
import kotlin.test.fail
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import org.junit.runner.RunWith
import org.junit.runners.Parameterized

// What a reader does to a list: pick(), drop(), tick(), remove(), putOn() and chooseStore().
// tests/js/shopping-list.test.js holds the site's script to the same table.

private fun JsonArray.plain(at: Int): JsonPrimitive = getOrNull(at) as? JsonPrimitive ?: fail("$this has no plain value at $at")

private fun JsonArray.text(at: Int): String = plain(at).also { assertTrue(it.isString, "$this: no text at $at") }.content

/** One change of "do": the function's name, then what it is given after the list. */
private fun changed(list: ShoppingList, change: JsonArray): ShoppingList {
    val given = change.size - 1
    fun takes(count: Int) = assertEquals(count, given, change.toString())
    return when (val what = change.text(0)) {
        "pick" -> {
            takes(2)
            pick(list, change.text(1), change.plain(2).also { assertTrue(!it.isString, change.toString()) }.content.toDouble())
        }
        "drop" -> list.also { takes(1) }.let { drop(it, change.text(1)) }
        "tick" -> {
            takes(2)
            val on = change.plain(2)
            assertTrue(!on.isString && on.content in listOf("true", "false"), change.toString())
            tick(list, change.text(1), on.content == "true")
        }
        "remove" -> list.also { takes(1) }.let { remove(it, change.text(1)) }
        "putOn" -> list.also { takes(1) }.let { putOn(it, change.text(1)) }
        "chooseStore" -> list.also { takes(1) }.let { chooseStore(it, if (change[1] is JsonNull) null else change.text(1)) }
        else -> fail("$what is no change")
    }
}

/** One test for each case of the table. */
@RunWith(Parameterized::class)
class ListChangesTest(private val name: String, private val case: JsonObject) {
    companion object {
        @JvmStatic
        @Parameterized.Parameters(name = "{0}")
        fun cases(): List<Array<Any>> =
            cases(table("list-changes.json"), listOf("list", "do", "gives", "empty"), "tests/list-changes.json")
    }

    @Test
    fun `the changes give the list that the table names`() {
        val changes = case["do"] as? JsonArray ?: fail("$name changes nothing")
        assertTrue(changes.isNotEmpty(), "$name changes nothing")
        val list = changes.fold(whole(case["list"], "list")) { list, change -> changed(list, change as JsonArray) }
        assertEquals(whole(case["gives"], "gives"), list)
        assertEquals(case.mark("empty"), isEmpty(list))
        for (recipe in list.recipes) {
            assertEquals(recipe.servings, servingsOf(list, recipe.slug))
        }
        assertNull(servingsOf(list, "no-such-recipe"))
    }
}

class ServingsTest {
    @Test
    fun `servings that no table can hold are a whole number from 1 to the most all the same`() {
        // A table holds what JSON writes, and JSON writes no number that is none.
        assertEquals(1, wholeServings(Double.NaN))
        assertEquals(MAX_SERVINGS, wholeServings(Double.POSITIVE_INFINITY))
        assertEquals(1, wholeServings(Double.NEGATIVE_INFINITY))
        assertEquals(MAX_SERVINGS, wholeServings(1e300))
    }
}
