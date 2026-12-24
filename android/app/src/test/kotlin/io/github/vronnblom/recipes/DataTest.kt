package io.github.vronnblom.recipes

import kotlin.test.assertContains
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertNull
import kotlin.test.assertTrue
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner

/**
 * The application's data as the application reads it (docs/reference/application-data.md):
 * everything is there from the install, and data of another form is refused.
 */
@RunWith(RobolectricTestRunner::class)
class DataTest {
    @Test
    fun `the packed data has the version that the code reads`() {
        // The contract's Versioning: the application's build refuses data of another version.
        assertEquals(DATA_VERSION, tree("data.json").getValue("version").jsonPrimitive.content.toInt())
        packedLibrary()
    }

    @Test
    fun `data of another version is refused`() {
        val other = JsonObject(tree("data.json") + ("version" to JsonPrimitive(DATA_VERSION + 1)))
        val error = assertFailsWith<DataError> { Library(Made(mapOf("data.json" to other.toString().toByteArray()))) }
        assertContains(error.message.orEmpty(), "version ${DATA_VERSION + 1}")
    }

    @Test
    fun `the languages are the site languages, in the site's order`() {
        val written = tree("data.json").objects("languages")
        assertTrue(written.isNotEmpty())
        assertEquals(written.map { Language(it.text("code"), it.text("name"), it.text("title")) }, packedLibrary().languages)
    }

    @Test
    fun `the food tables are there in every language, as the data has them`() {
        // AD-16: each food table that a figure comes from, with the words it asks to be named by.
        val library = packedLibrary()
        for (language in languages()) {
            val written = tree("$language.json").getValue("nutrition").jsonObject.objects("tables")
            assertTrue(written.isNotEmpty(), language)
            assertEquals(
                written.map { FoodTable(it.text("id"), it.text("name"), it.text("address"), it.text("credit"), it.text("edition"), it.text("licence"), it.text("licence_address")) },
                library.shown(language).tables,
                language,
            )
        }
    }

    @Test
    fun `every recipe is there in every language, as the data has it`() {
        val library = packedLibrary()
        for (language in languages()) {
            val file = tree("$language.json")
            val shown = library.shown(language)
            assertEquals(language, shown.language)
            assertEquals(file.text("decimal_mark"), shown.decimalMark)
            assertEquals(file.objects("tags").associate { it.text("id") to it.text("name") }, shown.tags)
            assertTrue(file.recipes().isNotEmpty(), language)
            assertEquals(file.recipes().map { it.text("slug") }, shown.recipes.map { it.slug }, language)
            for ((written, read) in file.recipes().zip(shown.recipes)) {
                val where = "$language/${read.slug}"
                assertEquals(written.text("title"), read.title, where)
                assertEquals(written.textOrNull("description"), read.description, where)
                assertEquals(written.getValue("servings").jsonPrimitive.content.toInt(), read.servings, where)
                assertEquals(written.text("servings_notice"), read.servingsNotice, where)
                assertEquals(written.textOrNull("active_time"), read.activeTime, where)
                assertEquals(written.textOrNull("total_time"), read.totalTime, where)
                assertEquals(written.texts("tags"), read.tags, where)
                assertEquals(written.texts("photos"), read.photos, where)
                assertEquals(written.texts("search"), read.search, where)
                assertEquals(written.objects("steps").map { it.text("text") }, read.steps, where)
                assertEquals(written.texts("notes"), read.notes, where)
                assertEquals(written.getValue("source").jsonObject.text("text"), read.source.text, where)
                assertEquals(written.getValue("source").jsonObject.textOrNull("url"), read.source.url, where)
                assertEquals(written.objects("ingredients").map { it.has("one_of") }, read.parts.map { it.oneOf }, where)
                assertEquals(
                    written.objects("ingredients").map { part -> part.objects("groups").map { it.textOrNull("heading") } },
                    read.parts.map { part -> part.groups.map { it.heading } },
                    where,
                )
                val lines = read.parts.flatMap { part -> part.groups.flatMap { it.lines } }
                assertEquals(written.lines().size, lines.size, where)
                for ((line, got) in written.lines().zip(lines)) {
                    assertEquals(line.text("id"), got.id, where)
                    assertEquals(line.text("name"), got.name, where)
                    assertEquals(line.has("optional"), got.optional, where)
                    assertEquals(line["quantity"]?.jsonPrimitive?.content?.toDouble(), got.quantity, where)
                    assertEquals(line.textOrNull("amount"), got.amount, where)
                    assertEquals(line.textOrNull("label"), got.label, where)
                    assertEquals(line.textOrNull("note"), got.note, where)
                }
            }
        }
    }

    private fun JsonObject.rows(key: String, number: (JsonObject) -> Any): List<Row<Any>> =
        objects(key).map { row -> Row(row.text("name"), row.has("part"), row.objects("numbers").map(number)) }

    @Test
    fun `every recipe's estimate is there in every language, as the data has it`() {
        // AD-15: the figures, with every paragraph of their notice.
        val library = packedLibrary()
        var some = 0
        for (language in languages()) {
            for ((written, read) in tree("$language.json").recipes().zip(library.shown(language).recipes)) {
                val where = "$language/${read.slug}"
                val estimate = written["estimate"]?.jsonObject
                if (estimate == null) {
                    assertNull(read.estimate, where)
                    continue
                }
                some++
                val counted = { number: JsonObject ->
                    Counted(number.text("serving"), number.text("recipe"), number.getValue("figure").jsonPrimitive.content.toDouble(), number.has("whole_number"), number.text("unit"))
                }
                assertEquals<Any?>(Estimate(estimate.rows("label", counted).typed(), estimate.rows("others", counted).typed(), estimate.texts("notice"), estimate.text("how")), read.estimate, where)
                assertTrue(estimate.texts("notice").size >= 2, where)
            }
        }
        assertTrue(some > 0, "no recipe of the repository has an estimate")
    }

    @Suppress("UNCHECKED_CAST")
    private fun <N> List<Row<Any>>.typed(): List<Row<N>> = this as List<Row<N>>

    @Test
    fun `every ingredient's figures are there in every language, as the data has them`() {
        // AD-16: every ingredient of the catalogue, with its figures where it has some, and its weights.
        val library = packedLibrary()
        for (language in languages()) {
            val written = tree("$language.json").getValue("nutrition").jsonObject.objects("ingredients")
            assertTrue(written.isNotEmpty(), language)
            val expected = written.map { food ->
                val figures = food["figures"]?.jsonObject
                val per100 = { number: JsonObject -> Per100(number.text("per_100g"), number.text("unit")) }
                Food(
                    id = food.text("id"),
                    name = food.text("name"),
                    figures = figures?.let {
                        val source = food.getValue("source").jsonObject
                        Figures(it.rows("label", per100).typed(), it.rows("others", per100).typed(), source.text("text"), source.text("table"))
                    },
                    weights = food.objects("weights").map { Weight(it.text("label"), it.text("amount"), it.text("unit"), it.text("origin")) },
                )
            }
            assertEquals(expected, library.shown(language).foods, language)
            assertTrue(expected.any { it.figures != null }, language)
        }
    }

    @Test
    fun `an estimate with no notice is refused`() {
        // ADR 0023: a recipe's figures never stand without the notice. Figures that came without one are shown nowhere.
        val language = languages().first()
        fun refused(change: (JsonObject) -> JsonObject): String {
            val library = Library(made(language) { recipes -> listOf(recipes.first { "estimate" in it }.let { it.with("estimate" to change(it.getValue("estimate").jsonObject)) }) })
            return assertFailsWith<DataError> { library.shown(language) }.message.orEmpty()
        }
        assertContains(refused { it.with("notice" to json("[]")) }, "notice")
        assertContains(refused { JsonObject(it - "notice") }, "notice")
        assertContains(refused { JsonObject(it - "how") }, "how")
        assertContains(refused { it.with("label" to json("""[{"name": "x", "numbers": [{"serving": "1", "recipe": "2", "unit": "g"}]}]""")) }, "figure")
        assertContains(refused { it.with("label" to json("""[{"name": "x", "numbers": [{"serving": "1", "recipe": "2", "figure": "3", "unit": "g"}]}]""")) }, "figure")
        assertContains(refused { it.with("others" to json("""[{"name": "x", "part": false, "numbers": []}]""")) }, "part")
    }

    @Test
    fun `an ingredient with figures and no source, or a source and no figures, is refused`() {
        val language = languages().first()
        fun refused(change: (JsonObject) -> JsonObject): String {
            val library = Library(
                changed(language) { file ->
                    val nutrition = file.getValue("nutrition").jsonObject
                    val food = nutrition.objects("ingredients").first { "figures" in it }
                    file.with("nutrition" to nutrition.with("ingredients" to JsonArray(listOf(change(food)))))
                },
            )
            return assertFailsWith<DataError> { library.shown(language) }.message.orEmpty()
        }
        assertContains(refused { JsonObject(it - "source") }, "source")
        assertContains(refused { JsonObject(it - "figures") }, "figures")
        assertContains(refused { JsonObject(it - "weights") }, "weights")
    }

    @Test
    fun `a text that the data lacks is named`() {
        val shown = packedLibrary().shown(languages().first())
        assertEquals(tree("${shown.language}.json").siteText("site_title"), shown.text("site_title"))
        val error = assertFailsWith<DataError> { shown.text("no_such_text") }
        assertContains(error.message.orEmpty(), "no_such_text")
    }

    @Test
    fun `a key of another type than the contract's is refused and named`() {
        val language = languages().first()
        fun refused(change: (JsonObject) -> JsonObject): String {
            val library = Library(made(language) { recipes -> listOf(change(recipes.first())) + recipes.drop(1) })
            return assertFailsWith<DataError> { library.shown(language) }.message.orEmpty()
        }
        assertContains(refused { it.with("title" to JsonPrimitive(7)) }, "title")
        assertContains(refused { it.with("servings" to JsonPrimitive("4")) }, "servings")
        assertContains(refused { it.with("servings" to JsonPrimitive(2.5)) }, "servings")
        assertContains(refused { JsonObject(it - "steps") }, "steps")
        assertContains(refused { JsonObject(it - "source") }, "source")
        assertContains(refused { it.with("notes" to json("[1]")) }, "notes")
        assertContains(refused { it.with("ingredients" to json("""[{"one_of": false, "groups": []}]""")) }, "one_of")
        assertContains(refused { it.with("ingredients" to json("""[{"groups": [{"lines": [{"id": "x", "name": "x", "quantity": "2"}]}]}]""")) }, "quantity")
    }

    @Test
    fun `a key with nothing to hold is left out, and is read as nothing`() {
        val language = languages().first()
        val bare = Library(
            made(language) { recipes ->
                listOf(JsonObject(recipes.first() - "description" - "active_time" - "total_time").with("ingredients" to json("""[{"groups": [{"lines": [{"id": "x", "name": "x"}]}]}]""")))
            },
        ).shown(language).recipes.single()
        assertNull(bare.description)
        assertNull(bare.activeTime)
        assertNull(bare.totalTime)
        val line = bare.parts.single().groups.single().lines.single()
        assertEquals(Line("x", "x", optional = false, quantity = null, amount = null, label = null, note = null), line)
        assertNull(bare.parts.single().groups.single().heading)
    }

    @Test
    fun `a photo is the file of the recipe's folder`() {
        val language = languages().first()
        val slug = tree("$language.json").recipes().first().text("slug")
        val library = Library(made(language, mapOf("photos/$slug/one.png" to byteArrayOf(1, 2, 3))) { it })
        assertEquals(listOf<Byte>(1, 2, 3), library.photo(slug, "one.png").use { it.readBytes() }.toList())
    }
}
