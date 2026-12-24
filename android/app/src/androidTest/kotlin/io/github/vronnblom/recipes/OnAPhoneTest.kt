package io.github.vronnblom.recipes

import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.test.performTextInput
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import io.github.vronnblom.recipes.rules.scaled
import io.github.vronnblom.recipes.screens.CARD_TAG
import io.github.vronnblom.recipes.screens.INDEX_TAG
import io.github.vronnblom.recipes.screens.LINE_TAG
import io.github.vronnblom.recipes.screens.SEARCH_TAG
import io.github.vronnblom.recipes.screens.SERVINGS_TAG
import io.github.vronnblom.recipes.screens.STATUS_TAG
import java.text.Normalizer
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/**
 * The application on an Android that runs: an emulator of the application's workflow, with the
 * oldest Android the application runs on. The tests on a plain JVM show what a screen does.
 * These show what they can't: that the installed application starts, reads its packed data
 * with Android's own code, and draws, and that its search folds a letter by Android's own
 * tables of Unicode.
 */
@RunWith(AndroidJUnit4::class)
class OnAPhoneTest {
    @get:Rule
    val screen = createAndroidComposeRule<MainActivity>()

    @Test
    fun the_installed_application_shows_its_recipes_and_scales_one() {
        val assets = InstrumentationRegistry.getInstrumentation().targetContext.assets
        val library = Library { path -> assets.open("$PACKED_DATA/$path") }
        // The emulator's language may be any. The application chooses as the code under test says.
        val locales = screen.activity.resources.configuration.locales
        val language = chosen(null, List(locales.size()) { locales[it].toLanguageTag() }, library.languages.map { it.code })
        val shown = library.shown(language)
        screen.onNodeWithText(shown.text("site_title")).assertIsDisplayed()

        val recipe = shown.recipes.last()
        val card = hasTestTag(CARD_TAG) and hasText(recipe.title)
        screen.onNodeWithTag(INDEX_TAG).performScrollToNode(card)
        screen.onNode(card).performClick()
        screen.onNodeWithTag(SERVINGS_TAG).assertIsDisplayed()

        screen.onNode(hasContentDescription(shown.text("list_more"))).performClick()
        val line = recipe.parts.flatMap { part -> part.groups.flatMap { it.lines } }.first { it.quantity != null }
        val amount = scaled(line.quantity!!, recipe.servings, recipe.servings + 1, shown.decimalMark)
        assertEquals(1, screen.onAllNodes(hasTestTag(LINE_TAG) and hasText("$amount\u00a0${line.label}")).fetchSemanticsNodes().size.coerceAtMost(1))
        screen.onNodeWithText(recipe.servingsNotice).assertExists()
    }

    @Test
    fun the_search_finds_a_recipe_by_its_title_typed_without_marks_and_in_capitals() {
        // On a plain JVM, lower case and the marks of a letter come from the JVM's tables of Unicode.
        // Here they come from Android's own, which a phone has.
        val assets = InstrumentationRegistry.getInstrumentation().targetContext.assets
        val library = Library { path -> assets.open("$PACKED_DATA/$path") }
        val locales = screen.activity.resources.configuration.locales
        val phones = chosen(null, List(locales.size()) { locales[it].toLanguageTag() }, library.languages.map { it.code })
        // A title with a letter that has a mark, such as å, ä, ö, ё or й, in the first language that has one.
        // The emulator's own language may have none, so the test chooses that language as a reader does.
        fun marked(title: String) = Normalizer.normalize(title, Normalizer.Form.NFD) != title
        val language = library.languages.firstOrNull { language -> library.shown(language.code).recipes.any { marked(it.title) } }?.code ?: phones
        if (language != phones) {
            val now = library.shown(phones)
            screen.onNode(hasContentDescription("${now.text("language_switcher")}: ${library.languages.first { it.code == phones }.name}")).performClick()
            screen.onNode(hasText(library.languages.first { it.code == language }.name) and SemanticsMatcher.keyIsDefined(SemanticsProperties.Selected)).performClick()
        }
        val shown = library.shown(language)
        val recipe = shown.recipes.firstOrNull { marked(it.title) } ?: shown.recipes.first()
        val typed = Normalizer.normalize(recipe.title, Normalizer.Form.NFD).replace(Regex("[\\u0300-\\u036f]"), "").uppercase()
        screen.onNodeWithTag(SEARCH_TAG).performTextInput(typed)
        screen.onNodeWithTag(INDEX_TAG).performScrollToNode(hasTestTag(CARD_TAG) and hasText(recipe.title))
        screen.onNode(hasTestTag(CARD_TAG) and hasText(recipe.title)).assertIsDisplayed()
        screen.onNodeWithTag(STATUS_TAG).assertExists()
    }
}
