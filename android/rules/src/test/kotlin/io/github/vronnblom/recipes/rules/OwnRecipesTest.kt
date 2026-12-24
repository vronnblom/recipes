package io.github.vronnblom.recipes.rules

import java.io.File
import java.io.IOException
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue
import kotlin.test.fail
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject

// The comparison on the repository's own recipes (ADR 0021): the site's script and the Kotlin each
// add up the same lists, from the application's data that the build wrote, and this test compares
// what they give. The tables of cases hold the rules on names and amounts that someone thought of.
// This holds them on every ingredient and every store that the repository has.
//
// tests/js/own-recipes.js is the site's side: Node runs it here, so the machine needs Node, and
// the application's data in _app/. It makes the lists too, so that both sides add up the same.

private const val NO_DATA = "The application's data is not built. Run this in the repository's root first: python3 tools/build_site.py --app"

private fun folder(property: String): File =
    File(System.getProperty(property) ?: fail("$property is not set: run the tests with Gradle"))

private fun read(file: File): JsonObject {
    assertTrue(file.isFile, NO_DATA)
    return Json.parseToJsonElement(file.readText(Charsets.UTF_8)) as JsonObject
}

/** What the site's script gives for the lists it makes, for each language of the application's data. */
private fun theSites(data: File): JsonObject {
    val script = File(folder("recipes.repository"), "tests/js/own-recipes.js")
    val node = try {
        ProcessBuilder("node", script.path, data.path).redirectError(ProcessBuilder.Redirect.INHERIT).start()
    } catch (error: IOException) {
        fail("Node is not found. The comparison runs the site's script with it: $error")
    }
    val written = node.inputStream.readBytes().toString(Charsets.UTF_8)
    assertEquals(0, node.waitFor(), "node ${script.path} ${data.path} failed")
    return Json.parseToJsonElement(written) as JsonObject
}

class OwnRecipesTest {
    @Test
    fun `the site's script and the Kotlin make the same of the repository's own recipes`() {
        val folder = folder("recipes.data")
        val languages = (read(File(folder, "data.json")).getValue("languages") as JsonArray).map { (it as JsonObject).text("code") }
        val theSites = theSites(folder)
        assertEquals(languages, theSites.keys.toList())
        for (language in languages) {
            val file = read(File(folder, "$language.json")).getValue("list") as JsonObject
            val data = dataFile(file)
            val answers = rows(theSites[language], listOf("list", "added_up", "tidied", "text", "fragment"), "the site's answers in $language")
            for (answer in answers) {
                val list = whole(answer["list"], "list")
                val where = "$language, ${answer["list"]}"
                // As text, so that a failure shows the two whole.
                assertEquals(answer["added_up"].toString(), written(addUp(data, list)).toString(), where)
                assertEquals(whole(answer["tidied"], "tidied"), tidy(list, data), where)
                assertEquals(answer.text("text"), asText(data, list, "Shopping list"), where)
                assertEquals(answer.text("fragment"), toFragment(list), where)
            }
            // The site's side made the lists. Each recipe and each store of the data is in one, or
            // the comparison would pass on a script that makes none.
            val lists = answers.map { whole(it["list"], "list") }
            for (slug in data.recipes.keys) {
                assertTrue(lists.any { list -> list.recipes.map { it.slug } == listOf(slug) }, "$language: $slug is in no list alone")
            }
            assertTrue(lists.any { list -> list.recipes.map { it.slug } == data.recipes.keys.toList() }, "$language: no list has every recipe")
            for (store in data.stores.map { it.id } + null) {
                assertTrue(lists.any { it.store == store && it.added.isNotEmpty() && it.removed.isNotEmpty() && it.ticked.isNotEmpty() }, "$language: no list with $store")
            }
        }
    }
}
