package io.github.vronnblom.recipes

import io.github.vronnblom.recipes.rules.DataFile
import io.github.vronnblom.recipes.rules.dataFile
import java.io.InputStream
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive

// The application's data, as the build script writes it and the application's build packs it
// (ADR 0021). docs/reference/application-data.md is the contract: the rules it names as AD-n.
// What is read here is what a screen shows today. A screen that needs another key reads it here.
// What the shopping list adds up from is read by the rules, which add it up (rules/DataFile.kt).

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
    /** Every ingredient of the catalogue with its figures, in the order of the names in the language (AD-16). */
    val foods: List<Food>,
    /** What the shopping list adds up from: the site's data file, whole (AD-17). */
    val list: DataFile,
    /** The address of the shopping list's page in this language on the published site. A list's link is this, a # and the list (AD-17). */
    val listAddress: String,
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
    /** What a search finds the recipe by: its title, then each ingredient's name (AD-10). */
    val search: List<String>,
    val parts: List<Part>,
    val steps: List<Step>,
    val notes: List<String>,
    val source: Source,
    /** Null for a recipe with no counted line: such a recipe shows no figure and no notice (AD-15). */
    val estimate: Estimate?,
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

/** A step: its words, and the times that its recipe file states for it, which may be none (AD-13). */
data class Step(val text: String, val times: List<StepTime>)

/**
 * A time of a step, which a reader starts a timer from: its minutes as the recipe file has them
 * (RF-39), and the same as the build writes a time. The servings change neither.
 */
data class StepTime(val minutes: Int, val text: String)

data class Source(val text: String, val url: String?)

/**
 * A recipe's estimate: its figures, and the notice that says what they are. They are one object
 * here as in the data, so that no screen gets the figures without the notice (AD-15, ADR 0023).
 */
data class Estimate(
    /** The figures of a food label, in a label's order. */
    val label: List<Row<Counted>>,
    /** The vitamins and the minerals. */
    val others: List<Row<Counted>>,
    /** The paragraphs of the notice, in order. There are always some. */
    val notice: List<String>,
    /** The words of the way from the notice to the ingredients' figures. */
    val how: String,
)

/** A figure by its name, with its numbers: two for the energy, one for any other. With [part] it is part of the row above it. */
data class Row<N>(val name: String, val part: Boolean, val numbers: List<N>)

/**
 * A number of an estimate: for one serving and for the whole recipe as the build wrote them, and
 * what the whole recipe's is scaled from at other servings.
 */
data class Counted(val serving: String, val recipe: String, val figure: Double, val whole: Boolean, val unit: String)

/** An ingredient of the catalogue: its figures where it has some, and what a decilitre and a piece of it weigh (AD-16). */
data class Food(val id: String, val name: String, val figures: Figures?, val weights: List<Weight>)

/** What 100 g of an ingredient holds, and the food of a food table that the figures are of. */
data class Figures(val label: List<Row<Per100>>, val others: List<Row<Per100>>, val source: String, val table: String)

data class Per100(val text: String, val unit: String)

/** What a measure of an ingredient weighs: the words before the weight, the weight, and where it came from. */
data class Weight(val label: String, val amount: String, val unit: String, val origin: String)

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
        val nutrition = file.objectOf("nutrition")
        return Shown(
            language = file.text("language"),
            decimalMark = file.text("decimal_mark"),
            texts = file.objectOf("texts").texts(),
            tags = file.objects("tags").associate { it.text("id") to it.text("name") },
            recipes = file.objects("recipes").map(::recipe),
            tables = nutrition.objects("tables").map {
                FoodTable(it.text("id"), it.text("name"), it.text("address"), it.text("credit"), it.text("edition"), it.text("licence"), it.text("licence_address"))
            },
            foods = nutrition.objects("ingredients").map(::food),
            list = file.objectOf("list").let { list ->
                try {
                    dataFile(list.keys)
                } catch (wrong: IllegalArgumentException) {
                    // The rules name what has not the form the build writes. The file is named here.
                    throw DataError("${list.where}: ${wrong.message}")
                }
            },
            listAddress = file.text("list_address"),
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
        search = read.textList("search"),
        parts = read.objects("ingredients").map { part ->
            Part(
                oneOf = part.mark("one_of"),
                groups = part.objects("groups").map { group ->
                    Group(heading = group.textOrNull("heading"), lines = group.objects("lines").map(::line))
                },
            )
        },
        steps = read.objects("steps").map { step ->
            Step(text = step.text("text"), times = step.objects("times").map { time(it) })
        },
        notes = read.textList("notes"),
        source = read.objectOf("source").let { Source(it.text("text"), it.textOrNull("url")) },
        estimate = read.objectOrNull("estimate")?.let(::estimate),
    )

    private fun time(read: Read): StepTime {
        val minutes = read.whole("minutes")
        // A timer of no minutes would ring at once. The recipe check refuses such a time (RF-39).
        if (minutes < 1) {
            throw DataError("minutes of ${read.where} is not above zero")
        }
        return StepTime(minutes, read.text("text"))
    }

    private fun estimate(read: Read): Estimate {
        val notice = read.textList("notice")
        // The figures never stand without their notice (ADR 0023). An estimate that came with none is
        // a fault of the build, and nothing is shown from it.
        if (notice.isEmpty()) {
            throw DataError("${read.where} has figures and no notice")
        }
        return Estimate(label = read.objects("label").map { row(it, ::counted) }, others = read.objects("others").map { row(it, ::counted) }, notice = notice, how = read.text("how"))
    }

    private fun <N> row(read: Read, number: (Read) -> N) = Row(name = read.text("name"), part = read.mark("part"), numbers = read.objects("numbers").map(number))

    private fun counted(read: Read) = Counted(
        serving = read.text("serving"),
        recipe = read.text("recipe"),
        // Written 15 or 15.0: both are the number a page of the site holds as data-figure.
        figure = read.numberOrNull("figure") ?: throw DataError("${read.where} has no figure"),
        whole = read.mark("whole_number"),
        unit = read.text("unit"),
    )

    private fun food(read: Read): Food {
        val figures = read.objectOrNull("figures")
        val source = read.objectOrNull("source")
        // An ingredient has both or neither: figures that name no food table could not be credited (ADR 0017).
        if ((figures == null) != (source == null)) {
            throw DataError("${read.where} has figures or their source, and not both")
        }
        return Food(
            id = read.text("id"),
            name = read.text("name"),
            figures = if (figures == null || source == null) null else Figures(
                label = figures.objects("label").map { row(it, ::per100) },
                others = figures.objects("others").map { row(it, ::per100) },
                source = source.text("text"),
                table = source.text("table"),
            ),
            weights = read.objects("weights").map { Weight(it.text("label"), it.text("amount"), it.text("unit"), it.text("origin")) },
        )
    }

    private fun per100(read: Read) = Per100(read.text("per_100g"), read.text("unit"))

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
private class Read(val where: String, element: JsonElement?) {
    /** The object as it was read: for a part that the rules read by themselves. */
    val keys: JsonObject = element as? JsonObject ?: throw DataError("$where is no object")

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

    fun objectOrNull(key: String): Read? = keys[key]?.let { Read("$key of $where", it) }

    fun objectOf(key: String): Read = objectOrNull(key) ?: throw DataError("$where has no $key")

    fun texts(): Map<String, String> = keys.mapValues { (key, value) ->
        if (value is JsonPrimitive && value.isString) value.content else throw DataError("$key of $where is no text")
    }
}
