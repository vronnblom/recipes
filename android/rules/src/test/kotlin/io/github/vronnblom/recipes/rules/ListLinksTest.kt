package io.github.vronnblom.recipes.rules

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull
import kotlin.test.assertTrue
import kotlin.test.fail
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import org.junit.runner.RunWith
import org.junit.runners.Parameterized

// The link: toFragment(), fromFragment(), same() and linkAnswer(). The application reads and
// writes the site's link, and answers one as the site does (ADR 0021).
// tests/js/shopping-list.test.js holds the site's script to the same two tables.

private const val WHERE = "tests/list-links.json"

private val links: JsonObject by lazy {
    parts(table("list-links.json"), listOf("written", "read", "refused", "no_list", "same"), WHERE)
}

/** One test for each case of "written". */
@RunWith(Parameterized::class)
class ListLinksWrittenTest(private val name: String, private val case: JsonObject) {
    companion object {
        @JvmStatic
        @Parameterized.Parameters(name = "{0}")
        fun cases(): List<Array<Any>> = cases(links["written"], listOf("list", "fragment"), "$WHERE, written")
    }

    @Test
    fun `a list is written into a link as the table names`() {
        val list = whole(case["list"], "list")
        val fragment = case.text("fragment")
        assertEquals(fragment, toFragment(list), name)
        // The link reads back as the same list, with or without its #.
        for (text in listOf(fragment, "#$fragment")) {
            val read = fromFragment(text) as? Linked.Read ?: fail("$text is not read")
            assertTrue(same(read.list, list), text)
        }
    }
}

/** One test for each case of "read". */
@RunWith(Parameterized::class)
class ListLinksReadTest(private val name: String, private val case: JsonObject) {
    companion object {
        @JvmStatic
        @Parameterized.Parameters(name = "{0}")
        fun cases(): List<Array<Any>> = cases(links["read"], listOf("fragment", "list"), "$WHERE, read")
    }

    @Test
    fun `a link reads as the list that the table names`() {
        assertEquals(Linked.Read(whole(case["list"], "list")), fromFragment(case.text("fragment")), name)
    }
}

/** One test for each case of "same". */
@RunWith(Parameterized::class)
class ListLinksSameTest(private val name: String, private val case: JsonObject) {
    companion object {
        @JvmStatic
        @Parameterized.Parameters(name = "{0}")
        fun cases(): List<Array<Any>> = cases(links["same"], listOf("lists", "same"), "$WHERE, same")
    }

    @Test
    fun `two lists are the same when their links are`() {
        val lists = case["lists"] as JsonArray
        assertEquals(2, lists.size, name)
        val (a, b) = lists.map { whole(it, "lists") }
        assertEquals(case.mark("same"), same(a, b), name)
        assertEquals(case.mark("same"), same(b, a), name)
    }
}

class ListLinksTest {
    @Test
    fun `a link of another version, or one that is cut short or changed, is refused and not misread`() {
        for (row in rows(links["refused"], listOf("fragment", "error"), "$WHERE, refused")) {
            val refused = fromFragment(row.text("fragment")) as? Linked.Refused ?: fail("$row is not refused")
            assertEquals(row.text("error"), refused.why.name.lowercase(), row.toString())
        }
    }

    @Test
    fun `a fragment that is not a list is left alone`() {
        val fragments = links["no_list"] as JsonArray
        assertTrue(fragments.isNotEmpty())
        for (fragment in fragments) {
            assertTrue(fragment is JsonPrimitive && fragment.isString, "$fragment is no text")
            assertNull(fromFragment(fragment.content), fragment.content)
        }
    }
}

/** One test for each case of tests/list-link-answers.json: what is done with a link's list. */
@RunWith(Parameterized::class)
class ListLinkAnswersTest(private val name: String, private val case: JsonObject) {
    companion object {
        @JvmStatic
        @Parameterized.Parameters(name = "{0}")
        fun cases(): List<Array<Any>> = cases(
            table("list-link-answers.json"), listOf("data", "mine", "linked", "answer"), "tests/list-link-answers.json",
        )
    }

    @Test
    fun `a link's list is taken, asked about, or no list at all`() {
        val answer = linkAnswer(data(case.text("data")), whole(case["mine"], "mine"), whole(case["linked"], "linked"))
        assertEquals(case.text("answer"), answer.name.lowercase(), name)
    }
}
