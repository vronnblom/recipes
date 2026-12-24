package io.github.vronnblom.recipes.rules

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import org.junit.runner.RunWith
import org.junit.runners.Parameterized

// The stored list: a new list, stringify() and parse(). The application keeps a reader's list in
// the form of the site's (ADR 0021). tests/js/shopping-list.test.js holds the site's script to
// the same table.

private const val WHERE = "tests/list-stored.json"

private val stored: JsonObject by lazy { parts(table("list-stored.json"), listOf("new", "written", "read"), WHERE) }

class ListStoredTest {
    @Test
    fun `a new list has no recipe and no store`() {
        assertEquals(whole(stored["new"], "new"), ShoppingList())
        assertTrue(isEmpty(ShoppingList()))
    }
}

/** One test for each case of "written". */
@RunWith(Parameterized::class)
class ListStoredWrittenTest(private val name: String, private val case: JsonObject) {
    companion object {
        @JvmStatic
        @Parameterized.Parameters(name = "{0}")
        fun cases(): List<Array<Any>> = cases(stored["written"], listOf("list", "stored"), "$WHERE, written")
    }

    @Test
    fun `a list is stored as the table names`() {
        val text = stringify(whole(case["list"], "list"))
        assertEquals(case["stored"], Json.parseToJsonElement(text), name)
        // What is written reads back as the list that was stored: the same list, but for a store in no form of an id's.
        assertEquals(whole(case["stored"], "stored"), parse(text), name)
    }
}

/** One test for each case of "read". */
@RunWith(Parameterized::class)
class ListStoredReadTest(private val name: String, private val case: JsonObject) {
    companion object {
        @JvmStatic
        @Parameterized.Parameters(name = "{0}")
        fun cases(): List<Array<Any>> = cases(stored["read"], listOf("text", "gives"), "$WHERE, read")
    }

    @Test
    fun `stored text reads as the list that the table names`() {
        // "text" is what is kept on the phone: null where nothing is stored.
        val list = parse(case.textOrNothing("text"))
        assertEquals(whole(case["gives"], "gives"), list, name)
        // It is written back as the current version, and reads back the same.
        assertEquals(list, parse(stringify(list)), name)
    }
}
