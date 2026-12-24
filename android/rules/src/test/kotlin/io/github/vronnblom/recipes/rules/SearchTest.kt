package io.github.vronnblom.recipes.rules

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlinx.serialization.json.JsonObject
import org.junit.runner.RunWith
import org.junit.runners.Parameterized

// What a search finds. tests/js/search.test.js holds the site's script to the same table.
// The choice in an address is in no table: only a page in a browser has an address.

private const val WHERE = "tests/search.json"

private val searchTable: JsonObject by lazy {
    parts(table("search.json"), listOf("active", "cards", "folded", "found", "tags_only", "toggled"), WHERE)
}

/** The cards of an index, in the table's order: each recipe as the search sees it, by its slug. */
private val cards: Map<String, Entry> by lazy {
    val part = searchTable.getValue("cards") as JsonObject
    part.mapValues { (slug, card) ->
        card as JsonObject
        assertEquals(listOf("lines", "tags"), card.keys.toList(), slug)
        entry(card.texts("lines"), card.texts("tags"))
    }
}

/** One test for each case of "found". A case's name says what it shows. */
@RunWith(Parameterized::class)
class SearchFoundTest(private val name: String, private val case: JsonObject) {
    companion object {
        @JvmStatic
        @Parameterized.Parameters(name = "{0}")
        fun cases(): List<Array<Any>> {
            val found = rows(searchTable["found"], listOf("name", "rows"), "$WHERE, found")
            val names = found.map { it.text("name") }
            assertEquals(names.distinct(), names, "$WHERE, found has two cases of one name")
            return found.map { arrayOf(it.text("name"), it) }
        }
    }

    @Test
    fun `an index shows the recipes that the table names`() {
        for (row in rows(case["rows"], listOf("query", "tags", "shown"), name)) {
            val search = Search(row.text("query"), row.texts("tags"))
            assertEquals(row.texts("shown"), cards.filterValues { matches(it, search) }.keys.toList(), row.toString())
        }
    }
}

class SearchTest {
    @Test
    fun `text is compared in lower case and without its marks`() {
        for (row in rows(searchTable["folded"], listOf("text", "folded"), "$WHERE, folded")) {
            assertEquals(row.text("folded"), fold(row.text("text")), row.toString())
        }
    }

    @Test
    fun `a search with no word and no tag shows every recipe, and is none`() {
        for (row in rows(searchTable["active"], listOf("query", "tags", "active"), "$WHERE, active")) {
            assertEquals(row.mark("active"), active(Search(row.text("query"), row.texts("tags"))), row.toString())
        }
        assertFalse(active(Search()))
    }

    @Test
    fun `another language keeps the chosen tags and not the words`() {
        for (row in rows(searchTable["tags_only"], listOf("query", "tags", "keeps"), "$WHERE, tags_only")) {
            assertEquals(Search("", row.texts("keeps")), tagsOnly(Search(row.text("query"), row.texts("tags"))), row.toString())
        }
    }

    @Test
    fun `choosing a tag adds it, and choosing it again takes it away`() {
        for (row in rows(searchTable["toggled"], listOf("tags", "tag", "gives"), "$WHERE, toggled")) {
            val search = Search("lax", row.texts("tags"))
            assertEquals(Search("lax", row.texts("gives")), toggle(search, row.text("tag")), row.toString())
        }
    }
}
