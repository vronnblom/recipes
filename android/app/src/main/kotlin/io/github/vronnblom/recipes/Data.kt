package io.github.vronnblom.recipes

import java.io.InputStream
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive

// The application's data, as the build script writes it and the application's build packs it
// (ADR 0021). docs/reference/application-data.md is the contract: the rules it names as AD-n.
// What is read here is what a screen shows today. A screen that needs another key reads it here.

/** The version of the data's form that this code reads. Data of another version is refused. */
const val DATA_VERSION = 1

/** A site language: its code, its name in the language itself, and the site's title in it. */
data class Language(val code: String, val name: String, val title: String)

/** Everything the application shows in one site language. */
data class Shown(
    val language: String,
    val decimalMark: String,
    private val texts: Map<String, String>,
    /** The name of each tag that a recipe carries, by its id. */
    val tags: Map<String, String>,
    /** The recipes in the order of the language's index (AD-9). */
    val recipes: List<Recipe>,
    /** The food tables that the ingredients' figures come from, in the catalogue's order (AD-16). */
    val tables: List<FoodTable>,
) {
    /** A site text, by its key. A key that the data lacks is a fault of the build, and is named. */
    fun text(key: String): String = texts[key] ?: throw DataError("$language.json has no text $key")

    fun recipe(slug: String): Recipe? = recipes.firstOrNull { it.slug == slug }
}

data class Recipe(
    val slug: String,
    val title: String,
    val description: String?,
    val servings: Int,
    val servingsNotice: String,
    val activeTime: String?,
    val totalTime: String?,
    val tags: List<String>,
    /** The file names of the photos, the main one first (AD-18). */
    val photos: List<String>,
    val parts: List<Part>,
    val steps: List<String>,
    val notes: List<String>,
    val source: Source,
)

/** A run of groups. With [oneOf] they are the alternatives of one choice (AD-11). */
data class Part(val oneOf: Boolean, val groups: List<Group>)

data class Group(val heading: String?, val lines: List<Line>)

/** An ingredient line (AD-12). A line that has a quantity has all three of [quantity], [amount] and [label]. */
data class Line(
    val id: String,
    val name: String,
    val optional: Boolean,
    val quantity: Double?,
    val amount: String?,
    val label: String?,
    val note: String?,
)

data class Source(val text: String, val url: String?)

/** A food table: its name and address, the words it asks to be named by, its edition and its licence (AD-16). */
data class FoodTable(
    val id: String,
    val name: String,
    val address: String,
    val credit: String,
    val edition: String,
    val licence: String,
    val licenceAddress: String,
)

/** The data is not what the contract says. The message names the file and the key. */
class DataError(message: String) : Exception(message)

/** Where the data's files are: the application's own files on a phone, and a folder in a test. */
fun interface Folder {
    /** Opens a file by its path in the data's folder, such as `photos/pannkakor/pannkakor.jpg`. */
    fun open(path: String): InputStream
}

/** The packed data: what it is, and each language's file once a reader has chosen the language. */
class Library(private val folder: Folder) {
    /** The site languages, in the site's order (AD-3). */
    val languages: List<Language>

    init {
        val data = Read(DATA, parse(DATA))
        val version = data.whole("version")
        // One commit writes the data and reads it, so another version means that the build script
        // changed the form and this file did not follow. Nothing is shown from such data.
        if (version != DATA_VERSION) {
            throw DataError("$DATA has version $version, and the application reads version $DATA_VERSION")
        }
        languages = data.objects("languages").map { Language(it.text("code"), it.text("name"), it.text("title")) }
        if (languages.isEmpty()) {
            throw DataError("$DATA names no language")
        }
    }

    // A language's file is read whole, and the last one is kept: a reader seldom changes language.
    private var last: Shown? = null

    /** What the application shows in a language. The code is one of [languages]. */
    fun shown(code: String): Shown {
        last?.takeIf { it.language == code }?.let { return it }
        val name = "$code.json"
        val file = Read(name, parse(name))
        return Shown(
            language = file.text("language"),
            decimalMark = file.text("decimal_mark"),
            texts = file.objectOf("texts").texts(),
            tags = file.objects("tags").associate { it.text("id") to it.text("name") },
            recipes = file.objects("recipes").map(::recipe),
            // The figures themselves are read when a screen shows them. Whose they are is said now,
            // because the application packs them now (ADR 0017).
            tables = file.objectOf("nutrition").objects("tables").map {
                FoodTable(it.text("id"), it.text("name"), it.text("address"), it.text("credit"), it.text("edition"), it.text("licence"), it.text("licence_address"))
            },
        ).also { last = it }
    }

    /** A photo of a recipe, as the recipe's folder has it (AD-18). */
    fun photo(slug: String, name: String): InputStream = folder.open("photos/$slug/$name")

    private fun parse(name: String): JsonElement =
        folder.open(name).use { Json.parseToJsonElement(it.readBytes().toString(Charsets.UTF_8)) }

    private fun recipe(read: Read) = Recipe(
        slug = read.text("slug"),
        title = read.text("title"),
        description = read.textOrNull("description"),
        servings = read.whole("servings"),
        servingsNotice = read.text("servings_notice"),
        activeTime = read.textOrNull("active_time"),
        totalTime = read.textOrNull("total_time"),
        tags = read.textList("tags"),
        photos = read.textList("photos"),
        parts = read.objects("ingredients").map { part ->
            Part(
                oneOf = part.mark("one_of"),
                groups = part.objects("groups").map { group ->
                    Group(heading = group.textOrNull("heading"), lines = group.objects("lines").map(::line))
                },
            )
        },
        // A step's times are read by the timers, which are not written yet.
        steps = read.objects("steps").map { it.text("text") },
        notes = read.textList("notes"),
        source = read.objectOf("source").let { Source(it.text("text"), it.textOrNull("url")) },
    )

    private fun line(read: Read) = Line(
        id = read.text("id"),
        name = read.text("name"),
        optional = read.mark("optional"),
        // Written 250 or 250.0: both are the number a page of the site holds as data-quantity.
        quantity = read.numberOrNull("quantity"),
        amount = read.textOrNull("amount"),
        label = read.textOrNull("label"),
        note = read.textOrNull("note"),
    )

    private companion object {
        const val DATA = "data.json"
    }
}

/**
 * One object of the data, read by the type the contract gives each key. A key of another type is
 * refused and named: read more kindly, a text would show as "null" on a phone that no test saw.
 */
private class Read(private val where: String, element: JsonElement?) {
    private val keys: JsonObject = element as? JsonObject ?: throw DataError("$where is no object")

    private fun primitive(key: String): JsonPrimitive? = when (val value = keys[key]) {
        null -> null
        is JsonPrimitive -> value
        else -> throw DataError("$key of $where is no plain value")
    }

    fun textOrNull(key: String): String? =
        primitive(key)?.let { if (it.isString) it.content else throw DataError("$key of $where is no text") }

    fun text(key: String): String = textOrNull(key) ?: throw DataError("$where has no $key")

    fun numberOrNull(key: String): Double? = primitive(key)?.let {
        (if (it.isString) null else it.content.toDoubleOrNull()) ?: throw DataError("$key of $where is no number")
    }

    fun whole(key: String): Int {
        val value = primitive(key) ?: throw DataError("$where has no $key")
        return (if (value.isString) null else value.content.toIntOrNull()) ?: throw DataError("$key of $where is no whole number")
    }

    /** A mark is true or left out (AD-4). */
    fun mark(key: String): Boolean {
        val value = primitive(key) ?: return false
        if (value.isString || value.content != "true") {
            throw DataError("$key of $where is no mark")
        }
        return true
    }

    private fun list(key: String): JsonArray = keys[key] as? JsonArray ?: throw DataError("$where has no list $key")

    fun objects(key: String): List<Read> = list(key).mapIndexed { index, item -> Read("$key[$index] of $where", item) }

    fun textList(key: String): List<String> = list(key).map { item ->
        if (item is JsonPrimitive && item.isString) item.content else throw DataError("$key of $where holds what is no text")
    }

    fun objectOf(key: String): Read = Read("$key of $where", keys[key] ?: throw DataError("$where has no $key"))

    fun texts(): Map<String, String> = keys.mapValues { (key, value) ->
        if (value is JsonPrimitive && value.isString) value.content else throw DataError("$key of $where is no text")
    }
}
