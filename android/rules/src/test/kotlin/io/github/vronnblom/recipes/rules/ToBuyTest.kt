package io.github.vronnblom.recipes.rules

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import org.junit.runner.RunWith
import org.junit.runners.Parameterized

// What is still to buy, under its headings: toBuy(). It is what the application's widget is given
// (ADR 0021), and what asText() writes under the recipes. The site's script has it inside its
// asText(), which tests/list-as-text.json holds. These hold it to what a list adds up to.

private const val WHERE = "tests/list-added-up.json"

private fun JsonObject.objects(key: String): List<JsonObject> = (getValue(key) as JsonArray).map { it as JsonObject }

/** An item as a line of the widget has it: its id, its shelf where it has one, its name and its amount. */
private fun line(id: String, shelf: String?, name: String, amount: String): String = listOfNotNull(id, shelf?.let { "[$it]" }, name, amount).joinToString(" | ")

/** The blocks that a case of the table names: the walk under the store's name, then each store section, without what is ticked. */
private fun named(gives: JsonObject): List<Pair<String, List<String>>> {
    fun left(items: List<JsonObject>) = items.filter { !it.mark("ticked") }.map { line(it.text("id"), it["shelf"]?.let { _ -> it.text("shelf") }, it.text("name"), it.text("amount")) }
    val store = gives["store"] as? JsonObject
    val walk = if (store == null) emptyList() else listOf(store.text("name") to left(gives.objects("walk")))
    return (walk + gives.objects("sections").map { it.text("name") to left(it.objects("items")) }).filter { it.second.isNotEmpty() }
}

private fun given(blocks: List<Block>): List<Pair<String, List<String>>> =
    blocks.map { block -> block.heading to block.items.map { line(it.id, it.shelf, it.name, it.amount) } }

/** One test for each case of tests/list-added-up.json: what is still to buy of the list that the case adds up. */
@RunWith(Parameterized::class)
class ToBuyTest(private val name: String, private val case: JsonObject) {
    companion object {
        @JvmStatic
        @Parameterized.Parameters(name = "{0}")
        fun cases(): List<Array<Any>> = cases(table("list-added-up.json"), listOf("data", "list", "gives"), WHERE)
    }

    @Test
    fun `what is still to buy is the walk and then the store sections, without what is ticked`() {
        val blocks = toBuy(addUp(data(case.text("data")), whole(case["list"], "list")))
        assertEquals(named(case["gives"] as JsonObject), given(blocks), name)
        // Nothing that is ticked, and no heading with nothing under it.
        assertTrue(blocks.none { it.items.isEmpty() }, name)
        assertTrue(blocks.none { block -> block.items.any { it.ticked } }, name)
    }
}

class ToBuyHeldTest {
    private val cases = rows(table("list-added-up.json"), listOf("name", "data", "list", "gives"), WHERE)

    private fun JsonObject.gives(): JsonObject = getValue("gives") as JsonObject

    private fun JsonObject.items(): List<JsonObject> = gives().objects("walk") + gives().objects("sections").flatMap { it.objects("items") }

    private fun blocks(case: JsonObject): List<Block> = toBuy(addUp(data(case.text("data")), whole(case["list"], "list")))

    @Test
    fun `the table holds each kind of list that the widget is given`() {
        // The order with a store and with none, a ticked item gone, and what is left off absent: a
        // table that lost one of them would hold toBuy() to less than it seems to.
        val withStore = cases.filter { it.gives()["store"] is JsonObject && it.gives().objects("walk").isNotEmpty() && it.gives().objects("sections").isNotEmpty() }
        val withNone = cases.filter { it.gives()["store"] !is JsonObject && it.gives().objects("sections").size > 1 }
        val ticked = cases.filter { case -> case.items().any { it.mark("ticked") } && case.items().any { !it.mark("ticked") } }
        val off = cases.filter { it.gives().objects("off").isNotEmpty() }
        for ((kind, found) in listOf("a store's walk and a rest" to withStore, "no store" to withNone, "a ticked item beside one that is not" to ticked, "something left off" to off)) {
            assertTrue(found.size >= 3, "$WHERE has ${found.size} cases with $kind")
        }
    }

    @Test
    fun `a chosen store's walk comes first, under the store's name, each item with its shelf`() {
        var held = 0
        for (case in cases) {
            val store = case.gives()["store"] as? JsonObject ?: continue
            val walk = case.gives().objects("walk").filter { !it.mark("ticked") }
            if (walk.isEmpty()) {
                continue
            }
            held++
            val first = blocks(case).first()
            assertEquals(store.text("name"), first.heading, case.text("name"))
            assertEquals(walk.map { it.text("shelf") }, first.items.map { it.shelf }, case.text("name"))
            // No item under a store section has a shelf.
            assertTrue(blocks(case).drop(1).all { block -> block.items.all { it.shelf == null } }, case.text("name"))
        }
        assertTrue(held >= 3, "$held cases with a walk")
    }

    @Test
    fun `what is left off the list is not to buy`() {
        var held = 0
        for (case in cases) {
            val onList = case.items().map { it.text("id") }.toSet()
            // An ingredient may be on the list and under it: what the recipes need, and what a recipe leaves off.
            val offOnly = case.gives().objects("off").map { it.text("id") }.filter { it !in onList }
            if (offOnly.isEmpty()) {
                continue
            }
            held++
            val given = blocks(case).flatMap { block -> block.items.map { it.id } }
            assertEquals(emptyList(), offOnly.filter { it in given }, case.text("name"))
        }
        assertTrue(held >= 3, "$held cases with something left off alone")
    }

    @Test
    fun `a list with everything ticked, and a list with no recipe, has nothing to buy`() {
        val data = data("en")
        assertEquals(emptyList(), toBuy(addUp(data, ShoppingList())))
        val list = ShoppingList(recipes = data.recipes.keys.map { Picked(it, 4) })
        val all = addUp(data, list)
        val ids = all.walk.map { it.id } + all.sections.flatMap { section -> section.items.map { it.id } }
        assertFalse(ids.isEmpty())
        assertEquals(emptyList(), toBuy(addUp(data, list.copy(ticked = ids))))
        // With one item left, its heading is the only one.
        val left = toBuy(addUp(data, list.copy(ticked = ids.drop(1))))
        assertEquals(listOf(listOf(ids.first())), left.map { block -> block.items.map { it.id } })
    }
}
