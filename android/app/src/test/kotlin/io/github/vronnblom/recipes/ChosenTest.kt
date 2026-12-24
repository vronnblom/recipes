package io.github.vronnblom.recipes

import kotlin.test.assertEquals
import org.junit.Test

/** Which language a reader gets, as the site's start page chooses one (site/static/language.js). */
class ChosenTest {
    private val site = listOf("sv", "fi", "en", "ru")

    @Test
    fun `the first of the phone's languages that is a site language is chosen`() {
        assertEquals("fi", chosen(null, listOf("de-DE", "fi-FI", "en-GB"), site))
        assertEquals("ru", chosen(null, listOf("ru"), site))
    }

    @Test
    fun `a language of a country asks for the language`() {
        assertEquals("sv", chosen(null, listOf("sv-FI"), site))
        assertEquals("en", chosen(null, listOf("EN-us"), site))
        assertEquals("fi", chosen(null, listOf("fi_FI"), site))
    }

    @Test
    fun `a phone with no site language gets the first site language`() {
        assertEquals("sv", chosen(null, listOf("de-DE", "fr"), site))
        assertEquals("sv", chosen(null, emptyList(), site))
        assertEquals("sv", chosen(null, listOf(""), site))
    }

    @Test
    fun `what a reader chose comes before the phone's languages`() {
        assertEquals("ru", chosen("ru", listOf("fi-FI", "en"), site))
    }

    @Test
    fun `a choice that is no site language any more is passed over`() {
        assertEquals("fi", chosen("de", listOf("fi-FI"), site))
        assertEquals("sv", chosen("de", listOf("fr"), site))
    }

    @Test
    fun `a language is not chosen by the start of another's code`() {
        // "fil" is Filipino, and is not Finnish.
        assertEquals("sv", chosen(null, listOf("fil-PH"), site))
    }
}
