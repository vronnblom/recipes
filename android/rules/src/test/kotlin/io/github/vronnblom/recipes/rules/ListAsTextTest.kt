package io.github.vronnblom.recipes.rules

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlinx.serialization.json.JsonObject
import org.junit.runner.RunWith
import org.junit.runners.Parameterized

// The list as text, and the day a store's shelves were checked: capital(), asText() and
// dateText(). tests/js/shopping-list.test.js holds the site's script to the same two tables.

private const val WHERE = "tests/list-as-text.json"

private val asText: JsonObject by lazy { parts(table("list-as-text.json"), listOf("capital", "text"), WHERE) }

/** One test for each case of "text". */
@RunWith(Parameterized::class)
class ListAsTextTest(private val name: String, private val case: JsonObject) {
    companion object {
        @JvmStatic
        @Parameterized.Parameters(name = "{0}")
        fun cases(): List<Array<Any>> = cases(asText["text"], listOf("data", "list", "title", "lines"), "$WHERE, text")
    }

    @Test
    fun `a list is written as the text that the table names`() {
        // The text is its lines with a line feed between them. The last line is empty: the text ends with a line feed.
        val lines = case.texts("lines")
        assertEquals("", lines.last(), name)
        val text = asText(data(case.text("data")), whole(case["list"], "list"), case.text("title"))
        assertEquals(lines.joinToString("\n"), text, name)
    }
}

class WrittenOutTest {
    @Test
    fun `a name at the head of a line gets a capital`() {
        // A catalogue name is written in lower case: "as_written" is the name as the data file has it.
        for (row in rows(asText["capital"], listOf("as_written", "language", "text"), "$WHERE, capital")) {
            assertEquals(row.text("text"), capital(row.text("as_written"), row.text("language")), row.toString())
        }
    }

    @Test
    fun `the day a store was checked is written in the language, and text that is no day as it is`() {
        for (row in rows(table("store-dates.json"), listOf("checked", "language", "text"), "tests/store-dates.json")) {
            assertEquals(row.text("text"), dateText(row.text("checked"), row.text("language")), row.toString())
        }
    }

    @Test
    fun `a day in a language that is no site language is written as the data has it`() {
        // The site's script asks the browser, which knows more languages than the site has. The
        // application is only ever asked for a site language.
        assertEquals("2026-12-20", dateText("2026-12-20", "not a language"))
        assertEquals("2026-12-20", dateText("2026-12-20", "de"))
    }
}
