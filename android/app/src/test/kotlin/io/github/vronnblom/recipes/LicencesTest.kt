package io.github.vronnblom.recipes

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasAnyAncestor
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollToNode
import io.github.vronnblom.recipes.screens.INDEX_TAG
import io.github.vronnblom.recipes.screens.PACKED_TAG
import io.github.vronnblom.recipes.screens.TABLE_TAG
import kotlin.test.assertContains
import kotlin.test.assertEquals
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonObject
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * What the application packs of other makers' work, and the screen that says so: the libraries
 * (ADR 0021, ADR 0024), whose list is the build's own, of what it packed into the file under
 * test, and the food tables that the ingredients' figures come from (ADR 0017).
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = PHONE)
class LicencesTest {
    @get:Rule(order = 0)
    val window = PlainWindow()

    @get:Rule(order = 1)
    val screen = createComposeRule()

    private val libraries = packed(packedFile(PACKED_LIBRARIES).toString(Charsets.UTF_8))

    @Test
    fun `the build lists what it packs`() {
        assertTrue(libraries.size > 20, "${libraries.size} libraries")
        assertEquals(libraries.sortedWith(compareBy({ it.group }, { it.name })), libraries)
        assertEquals(libraries.size, libraries.map { it.group to it.name }.toSet().size)
        val names = libraries.map { "${it.group}:${it.name}" }
        for (needed in listOf("androidx.compose.ui:ui", "androidx.activity:activity-compose", "org.jetbrains.kotlin:kotlin-stdlib", "org.jetbrains.kotlinx:kotlinx-serialization-json")) {
            assertContains(names, needed)
        }
        // What only a test or the build uses is not packed.
        for (library in libraries) {
            assertTrue(listOf("robolectric", "roborazzi", "junit", "test").none { it in "${library.group}:${library.name}" }, "$library")
        }
    }

    @Test
    fun `every packed library is of a maker that a decision names`() {
        // ADR 0021: Google's AndroidX and Kotlin's makers. ADR 0024: the two that AndroidX itself needs.
        // A library of anyone else fails here, before a reader gets it.
        val others = libraries.filter { makerOf(it.group) == null }
        assertEquals(emptyList(), others)
        for (library in libraries) {
            val known = library.group.startsWith("androidx.") || library.group == "org.jetbrains" || library.group.startsWith("org.jetbrains.kotlin") ||
                "${library.group}:${library.name}" in listOf("com.google.guava:listenablefuture", "org.jspecify:jspecify")
            assertTrue(known, "$library")
            assertEquals(APACHE_2, makerOf(library.group)?.licence, "$library")
        }
        assertNull(makerOf("com.example"))
        assertNull(makerOf("com.google.android.gms"))
        assertNull(makerOf("com.google.firebase"))
        assertNull(makerOf("androidxx.other"))
        assertNotNull(makerOf("androidx.core"))
    }

    @Test
    fun `the licence's text is packed`() {
        val text = packedFile(PACKED_LICENCE).toString(Charsets.UTF_8)
        assertContains(text, "Apache License")
        assertContains(text, "Version 2.0, January 2004")
        assertContains(text, "END OF TERMS AND CONDITIONS")
    }

    @Test
    fun `the screen names each library with its maker and its licence, and shows the licence's text`() {
        val language = languages().first()
        val file = tree("$language.json")
        screen.show(phone = listOf(language))
        screen.onNodeWithTag(INDEX_TAG).performScrollToNode(hasText(file.siteText("app_licences")))
        screen.onNodeWithText(file.siteText("app_licences")).performClick()
        screen.waitForIdle()
        screen.onNodeWithTag(INDEX_TAG).assertDoesNotExist()
        screen.onNodeWithText(file.siteText("app_licences_text")).assertIsDisplayed()
        val list = screen.onNodeWithTag(PACKED_TAG)
        for (library in libraries) {
            list.performScrollToNode(hasText("${library.group}:${library.name} ${library.version}"))
        }
        for (maker in libraries.map { makerOf(it.group)!! }.toSet()) {
            list.performScrollToNode(hasText("${maker.name}\n${maker.licence}"))
        }
        list.performScrollToNode(hasText("TERMS AND CONDITIONS FOR USE", substring = true))
        screen.back(language)
        screen.onNodeWithTag(INDEX_TAG).assertIsDisplayed()
    }

    private fun openLicences(language: String, library: Library = packedLibrary(), opened: Opened = Opened()) {
        val file = tree("$language.json")
        screen.show(library = library, phone = listOf(language), open = opened)
        screen.onNodeWithTag(INDEX_TAG).performScrollToNode(hasText(file.siteText("app_licences")))
        screen.onNodeWithText(file.siteText("app_licences")).performClick()
        screen.waitForIdle()
    }

    @Test
    fun `the screen names each food table with its credit, its edition and its licence, in each language`() {
        // The application packs the ingredients' figures, so it says whose they are (ADR 0017),
        // whether or not a screen shows a figure.
        for (language in languages()) {
            val file = tree("$language.json")
            val tables = file.getValue("nutrition").jsonObject.objects("tables")
            assertTrue(tables.isNotEmpty(), language)
            val opened = Opened()
            if (language == languages().first()) openLicences(language, opened = opened) else screen.choose(language, now = languages()[languages().indexOf(language) - 1])
            val list = screen.onNodeWithTag(PACKED_TAG)
            list.performScrollToNode(hasText(file.siteText("nutrition_sources")))
            list.performScrollToNode(hasText(file.siteText("nutrition_sources_text")))
            for (table in tables) {
                val own = hasAnyAncestor(hasTestTag(TABLE_TAG + table.text("id")))
                list.performScrollToNode(hasTestTag(TABLE_TAG + table.text("id")))
                screen.onNode(own and hasText(table.text("credit"))).assertIsDisplayed()
                screen.onNode(own and hasText("${file.siteText("nutrition_edition")}: ${table.text("edition")}")).assertIsDisplayed()
                // The table's name and its licence each lead to an address, which the phone's browser opens.
                if (language == languages().first()) {
                    screen.onNode(own and hasText(table.text("name")) and hasClickAction()).performClick()
                    screen.onNode(own and hasText("${file.siteText("nutrition_licence")}: ${table.text("licence")}") and hasClickAction()).performClick()
                } else {
                    screen.onNode(own and hasText(table.text("name"))).assertIsDisplayed()
                    screen.onNode(own and hasText("${file.siteText("nutrition_licence")}: ${table.text("licence")}")).assertIsDisplayed()
                }
            }
            if (language == languages().first()) {
                assertEquals(tables.flatMap { listOf(it.text("address"), it.text("licence_address")) }, opened.addresses)
            }
        }
    }

    @Test
    fun `the food tables stand above the libraries`() {
        val language = languages().first()
        val file = tree("$language.json")
        openLicences(language)
        val heading = screen.onNodeWithText(file.siteText("nutrition_sources")).fetchSemanticsNode().positionInRoot.y
        val libraries = screen.onNodeWithText(file.siteText("app_licences_text")).fetchSemanticsNode().positionInRoot.y
        assertTrue(heading < libraries, "$heading, $libraries")
    }

    @Test
    fun `a collection with no figure names no food table`() {
        val language = languages().first()
        val file = tree("$language.json")
        val nutrition = JsonObject(file.getValue("nutrition").jsonObject + ("tables" to JsonArray(emptyList())))
        val none = Made(
            mapOf(
                "data.json" to packedFile("$PACKED_DATA/data.json"),
                "$language.json" to JsonObject(file + ("nutrition" to nutrition)).toString().toByteArray(Charsets.UTF_8),
            ),
        )
        openLicences(language, library = Library(none))
        screen.onNodeWithText(file.siteText("app_licences_text")).assertIsDisplayed()
        screen.onNodeWithText(file.siteText("nutrition_sources")).assertDoesNotExist()
        screen.onNodeWithText(file.siteText("nutrition_sources_text")).assertDoesNotExist()
    }
}
