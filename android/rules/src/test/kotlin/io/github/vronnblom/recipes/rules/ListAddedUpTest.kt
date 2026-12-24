package io.github.vronnblom.recipes.rules

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlinx.serialization.json.JsonObject
import org.junit.runner.RunWith
import org.junit.runners.Parameterized

// Adding up, what is left off, a chosen store, and tidying: addUp() and tidy().
// tests/js/shopping-list.test.js holds the site's script to the same two tables.

/** One test for each case of tests/list-added-up.json: a case holds all that addUp() gives. */
@RunWith(Parameterized::class)
class ListAddedUpTest(private val name: String, private val case: JsonObject) {
    companion object {
        @JvmStatic
        @Parameterized.Parameters(name = "{0}")
        fun cases(): List<Array<Any>> =
            cases(table("list-added-up.json"), listOf("data", "list", "gives"), "tests/list-added-up.json")
    }

    @Test
    fun `a list adds up to what the table names`() {
        val result = addUp(data(case.text("data")), whole(case["list"], "list"))
        // As text, so that a failure shows the two lists whole.
        assertEquals(case["gives"].toString(), written(result).toString(), name)
    }
}

/** One test for each case of tests/list-tidied.json. */
@RunWith(Parameterized::class)
class ListTidiedTest(private val name: String, private val case: JsonObject) {
    companion object {
        @JvmStatic
        @Parameterized.Parameters(name = "{0}")
        fun cases(): List<Array<Any>> =
            cases(table("list-tidied.json"), listOf("data", "list", "gives"), "tests/list-tidied.json")
    }

    @Test
    fun `a list is tidied to what the table names`() {
        val data = data(case.text("data"))
        val tidy = tidy(whole(case["list"], "list"), data)
        assertEquals(whole(case["gives"], "gives"), tidy, name)
        // A tidy list stays as it is.
        assertEquals(tidy, tidy(tidy, data), name)
    }
}
