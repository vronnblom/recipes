package io.github.vronnblom.recipes

import android.app.Application
import android.content.ComponentName
import androidx.activity.ComponentActivity
import androidx.compose.material3.LocalRippleConfiguration
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.semantics.SemanticsNode
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.semantics.getOrNull
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.text.TextLayoutResult
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.ComposeContentTestRule
import androidx.compose.ui.test.junit4.ComposeTestRule
import androidx.compose.ui.test.junit4.StateRestorationTester
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollToNode
import androidx.test.core.app.ApplicationProvider
import io.github.vronnblom.recipes.screens.App
import io.github.vronnblom.recipes.screens.CARD_TAG
import io.github.vronnblom.recipes.screens.INDEX_TAG
import io.github.vronnblom.recipes.rules.LIST_VERSION
import io.github.vronnblom.recipes.screens.Photos
import java.io.File
import java.io.FileNotFoundException
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.rules.ExternalResource
import org.robolectric.Shadows.shadowOf

// What the tests of the screens share. They run on a plain JVM, with Robolectric for Android,
// and read the application's data as the build packed it: the repository's own recipes.
// A test reads the data by itself, as a tree, and never through the code it tests.

/** The screen that the tests draw on: a phone held upright, in the first site language's light colours. */
const val PHONE = "w412dp-h915dp-xhdpi"

private val application: Application get() = ApplicationProvider.getApplicationContext()

/** A file that the build packed among the application's own, as bytes. */
fun packedFile(path: String): ByteArray = application.assets.open(path).use { it.readBytes() }

/** A file of the packed data as a tree: `data.json`, or a language's file. */
fun tree(name: String): JsonObject = Json.parseToJsonElement(packedFile("$PACKED_DATA/$name").toString(Charsets.UTF_8)).jsonObject

/** The site languages, by code, in the site's order. */
fun languages(): List<String> = tree("data.json").list("languages").map { it.jsonObject.text("code") }

fun JsonObject.text(key: String): String = getValue(key).jsonPrimitive.also { check(it.isString) { "$key is no text" } }.content

fun JsonObject.textOrNull(key: String): String? = get(key)?.jsonPrimitive?.content

fun JsonObject.list(key: String): JsonArray = getValue(key).jsonArray

fun JsonObject.objects(key: String): List<JsonObject> = list(key).map { it.jsonObject }

fun JsonObject.texts(key: String): List<String> = list(key).map { it.jsonPrimitive.content }

fun JsonObject.has(mark: String): Boolean = get(mark)?.jsonPrimitive?.content == "true"

/** A site text of a language's file. */
fun JsonObject.siteText(key: String): String = getValue("texts").jsonObject.text(key)

/** The recipes of a language's file. */
fun JsonObject.recipes(): List<JsonObject> = objects("recipes")

/** The lines of a recipe, in the order of the page. */
fun JsonObject.lines(): List<JsonObject> = objects("ingredients").flatMap { part -> part.objects("groups").flatMap { it.objects("lines") } }

/** The packed data, as the application reads it. */
fun packedLibrary(): Library = Library { path -> application.assets.open("$PACKED_DATA/$path") }

/** A folder of data that a test put together, each file under its path. */
class Made(private val files: Map<String, ByteArray>) : Folder {
    override fun open(path: String) = files[path]?.inputStream() ?: throw FileNotFoundException(path)
}

/**
 * The packed data with one language's recipes changed: for a case that the repository's own
 * recipes may not have, such as a photo. The form stays the contract's, because all else is the build's.
 */
fun made(language: String, files: Map<String, ByteArray> = emptyMap(), change: (List<JsonObject>) -> List<JsonObject>): Made {
    val file = tree("$language.json")
    val changed = JsonObject(file + ("recipes" to JsonArray(change(file.recipes()))))
    return Made(
        mapOf(
            "data.json" to packedFile("$PACKED_DATA/data.json"),
            "$language.json" to changed.toString().toByteArray(Charsets.UTF_8),
        ) + files,
    )
}

/** The packed data with one language's file changed: its recipes, its tags or its ingredients' figures. */
fun changed(language: String, change: (JsonObject) -> JsonObject): Made = Made(
    mapOf(
        "data.json" to packedFile("$PACKED_DATA/data.json"),
        "$language.json" to change(tree("$language.json")).toString().toByteArray(Charsets.UTF_8),
    ),
)

/**
 * One table of cases, by its file's name in tests/ of the repository, which the site's Node tests
 * read too (ADR 0021). tests/test_tables.py finds the tables that the Kotlin tests read by this
 * call, with the name written out.
 */
fun table(name: String): JsonElement {
    val folder = checkNotNull(System.getProperty("recipes.tables")) { "recipes.tables is not set: run the tests with Gradle" }
    return Json.parseToJsonElement(File(folder, name).readText(Charsets.UTF_8))
}

/** A recipe with some of its keys replaced. */
fun JsonObject.with(vararg keys: Pair<String, JsonElement>): JsonObject = JsonObject(this + keys)

fun json(text: String): JsonElement = Json.parseToJsonElement(text)

fun jsonText(text: String): JsonElement = JsonPrimitive(text)

/** What a reader chose, their shopping list as it is stored and their timers as they are kept, for as long as a test runs. */
class Memory(override var language: String? = null, override var list: String? = null, override var timers: String? = null) : Kept

/**
 * Lets a test draw a screen in a plain window. A phone starts only a window that the
 * application's manifest names, and the manifest names the application's own alone. Naming the
 * plain one there would pack it into the application, so Robolectric is told of it here.
 */
class PlainWindow : ExternalResource() {
    override fun before() {
        shadowOf(application.packageManager).addActivityIfNotPresent(ComponentName(application.packageName, ComponentActivity::class.java.name))
    }
}

/** What a test's screen was asked to open in the phone's browser. */
class Opened : (String) -> Unit {
    val addresses = mutableListOf<String>()

    override fun invoke(address: String) {
        addresses += address
    }
}

/** Draws the whole application, with the packed data unless the test made its own. */
fun ComposeContentTestRule.show(
    library: Library = packedLibrary(),
    kept: Kept = Memory(),
    phone: List<String> = listOf("en"),
    photos: Photos = { _, _ -> null },
    open: (String) -> Unit = {},
    restoring: StateRestorationTester? = null,
    shared: String? = null,
    copied: () -> String? = { null },
    copy: (String) -> Boolean = { true },
    visits: () -> Int = { 0 },
    clock: () -> Long = { 0 },
    canRing: () -> Boolean = { true },
    askToRing: () -> Unit = {},
) {
    val packed = packedFile(PACKED_LIBRARIES).toString(Charsets.UTF_8)
    val licence = packedFile(PACKED_LICENCE).toString(Charsets.UTF_8)
    // A pressed button ripples for a moment, and Android draws the ripple with a sparkle that is
    // never the same twice. No test is about it, and a picture must come out the same each time.
    val content = @Composable { CompositionLocalProvider(LocalRippleConfiguration provides null) { App(library, kept, phone, photos, packed, licence, open, shared, copied, copy, visits(), clock = clock, canRing = canRing, askToRing = askToRing) } }
    // With `restoring`, a test can have Android throw the window away and make it anew, as it does when a phone is turned.
    if (restoring == null) setContent(content) else restoring.setContent(content)
}

/** Chooses a language as a reader does: by the language switcher in the bar. `now` is the language shown. */
fun ComposeContentTestRule.choose(language: String, now: String) {
    val names = tree("data.json").objects("languages").associate { it.text("code") to it.text("name") }
    onNode(hasContentDescription("${tree("$now.json").siteText("language_switcher")}: ${names.getValue(now)}")).performClick()
    onNode(hasText(names.getValue(language)) and SemanticsMatcher.keyIsDefined(SemanticsProperties.Selected)).performClick()
    waitForIdle()
}

/** The card of a recipe on the index, by the recipe's title. */
fun card(title: String): SemanticsMatcher = hasTestTag(CARD_TAG) and hasText(title)

/** Opens a recipe from the index, as a reader does. */
fun ComposeTestRule.openRecipe(title: String) {
    onNodeWithTag(INDEX_TAG).performScrollToNode(card(title))
    onNode(card(title)).performClick()
    waitForIdle()
}

/** Goes back one screen by the arrow in the bar. */
fun ComposeTestRule.back(language: String) {
    onNode(hasContentDescription(tree("$language.json").siteText("app_back"))).performClick()
    waitForIdle()
}

/** The texts that a reader, or a screen reader, gets from one part of a screen, in order. */
fun SemanticsNode.words(): List<String> = config.getOrNull(SemanticsProperties.Text).orEmpty().map { it.text }

/** A catalogue name at the head of a line, as the site's stylesheet writes it. */
fun headed(name: String): String = name.replaceFirstChar { it.uppercase() }

/** A picture that a test made, of any colour. */
fun picture(): ImageBitmap = ImageBitmap(30, 20)

/** The texts of every part of a screen that matches, in the order of the screen. */
fun ComposeContentTestRule.wordsOf(matcher: SemanticsMatcher): List<List<String>> = onAllNodes(matcher).fetchSemanticsNodes().map { it.words() }

/** The numbers of a row of figures as a screen writes them: each with its unit, which a no-break space keeps beside it. */
fun JsonObject.written(number: (JsonObject) -> String): String = objects("numbers").joinToString(" / ") { "${number(it)}\u00a0${it.text("unit")}" }

/** The ingredients' figures of a language's file. */
fun JsonObject.nutrition(): JsonObject = getValue("nutrition").jsonObject

/** The same phone with its dark setting on. */
const val DARK_PHONE = "w412dp-h915dp-night-xhdpi"

/** The colour that a text of a screen is drawn in. */
fun SemanticsNode.colour(): Color {
    val drawn = mutableListOf<TextLayoutResult>()
    config[SemanticsActions.GetTextLayoutResult].action?.invoke(drawn)
    return drawn.single().layoutInput.style.color
}

/** A window as tall as a whole short recipe, or a whole small index, so that a test reads all of it at once. */
const val TALL = "w412dp-h1700dp-xhdpi"

// The shopping list. A list of a table of cases is written as the stored list holds it, so a test
// keeps one as it stands in the table, and reads what the application kept in the same form.

/** A part of a screen whose tag starts so: the tag of a picked recipe, an item or a button ends in a slug or an id. */
fun tagged(start: String): SemanticsMatcher = SemanticsMatcher("has a tag that starts with $start") { it.config.getOrNull(SemanticsProperties.TestTag)?.startsWith(start) == true }

/** What follows the start of a part's tag: a slug or an id. */
fun SemanticsNode.named(start: String): String = config[SemanticsProperties.TestTag].removePrefix(start)

/** Opens the shopping list by the bar, as a reader does. */
fun ComposeTestRule.openList(language: String) {
    onNode(hasContentDescription(tree("$language.json").siteText("list_title"))).performClick()
    waitForIdle()
}

/** A stored list, as the tables of cases write one. */
fun stored(recipes: List<Pair<String, Int>> = emptyList(), added: List<String> = emptyList(), removed: List<String> = emptyList(), ticked: List<String> = emptyList(), store: String? = null): String =
    JsonObject(
        mapOf(
            "v" to JsonPrimitive(LIST_VERSION),
            "recipes" to JsonArray(recipes.map { (slug, servings) -> JsonObject(mapOf("slug" to JsonPrimitive(slug), "servings" to JsonPrimitive(servings))) }),
            "added" to JsonArray(added.map(::JsonPrimitive)),
            "removed" to JsonArray(removed.map(::JsonPrimitive)),
            "ticked" to JsonArray(ticked.map(::JsonPrimitive)),
            "store" to (store?.let(::JsonPrimitive) ?: JsonNull),
        ),
    ).toString()

/** The fragment of a link that carries a stored list, as the site's page writes it. The test writes it by itself. */
fun fragment(stored: JsonObject): String {
    val parts = mutableListOf("list=${stored.getValue("v")}")
    stored.objects("recipes").takeIf { it.isNotEmpty() }?.let { recipes -> parts += "r=" + recipes.joinToString(",") { "${it.text("slug")}.${it.getValue("servings")}" } }
    (stored.getValue("store") as? JsonPrimitive)?.takeIf { it.isString }?.let { parts += "w=${it.content}" }
    for ((key, name) in listOf("a" to "added", "x" to "removed", "t" to "ticked")) {
        stored.texts(name).takeIf { it.isNotEmpty() }?.let { parts += "$key=" + it.sorted().joinToString(",") }
    }
    return parts.joinToString("&")
}

private val dataFiles: JsonObject by lazy { table("list-data.json").jsonObject }

private fun laidOver(base: JsonElement, but: JsonElement): JsonElement =
    if (base !is JsonObject || but !is JsonObject) but else JsonObject(base + but.mapValues { (key, value) -> base[key]?.let { laidOver(it, value) } ?: value })

/** A data file of tests/list-data.json, which a list adds up from. One with "like" is the file of that name with the changes of "but". */
fun listData(name: String): JsonObject {
    val file = dataFiles.getValue(name).jsonObject
    return if ("like" in file) laidOver(listData(file.text("like")), file.getValue("but")).jsonObject else file
}

/** The packed data of a data file's language, with that data file as what its shopping list adds up from. */
fun withList(file: JsonObject): Library = Library(changed(file.text("language")) { it.with("list" to file) })
