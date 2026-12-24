package io.github.vronnblom.recipes

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollToNode
import io.github.vronnblom.recipes.screens.INDEX_TAG
import io.github.vronnblom.recipes.screens.PACKED_TAG
import kotlin.test.assertContains
import kotlin.test.assertEquals
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * What the application packs of other makers' work, and the screen that says so (ADR 0021,
 * ADR 0024). The list is the build's own, of what it packed into the file under test.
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
}
