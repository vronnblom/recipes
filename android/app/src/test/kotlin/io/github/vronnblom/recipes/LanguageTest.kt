package io.github.vronnblom.recipes

import android.content.Context
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.test.core.app.ApplicationProvider
import kotlin.test.assertEquals
import kotlin.test.assertNull
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** The language of the screens: the phone's at first, and then the one a reader chose, which is kept on the phone. */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = PHONE)
class LanguageTest {
    @get:Rule(order = 0)
    val window = PlainWindow()

    @get:Rule(order = 1)
    val screen = createComposeRule()

    private fun title(language: String) = tree("$language.json").siteText("site_title")

    private fun firstRecipe(language: String) = tree("$language.json").recipes().first().text("title")

    @Test
    fun `the phone's first language that is a site language decides`() {
        val second = languages()[1]
        val kept = Memory()
        screen.show(kept = kept, phone = listOf("xx-XX", "$second-XX", languages().first()))
        screen.onNodeWithText(title(second)).assertIsDisplayed()
        screen.onNode(card(firstRecipe(second))).assertIsDisplayed()
        // Reading in the phone's language is no choice: nothing is kept until a reader makes one.
        assertNull(kept.language)
    }

    @Test
    fun `a phone with no site language gets the first site language`() {
        screen.show(phone = listOf("xx-XX"))
        screen.onNodeWithText(title(languages().first())).assertIsDisplayed()
    }

    @Test
    fun `a reader chooses each language, and the choice is kept`() {
        val kept = Memory()
        var now = languages().first()
        screen.show(kept = kept, phone = listOf(now))
        for (language in languages().reversed()) {
            screen.choose(language, now)
            now = language
            assertEquals(language, kept.language)
            screen.onNodeWithText(title(language)).assertIsDisplayed()
            screen.onNode(card(firstRecipe(language))).assertIsDisplayed()
        }
    }

    @Test
    fun `what a reader chose comes before the phone's language`() {
        val last = languages().last()
        screen.show(kept = Memory(last), phone = listOf(languages().first()))
        screen.onNodeWithText(title(last)).assertIsDisplayed()
    }

    @Test
    fun `a recipe stays open when its reader chooses another language`() {
        val (first, second) = languages()
        val slug = tree("$first.json").recipes().first().text("slug")
        val other = tree("$second.json").recipes().first { it.text("slug") == slug }
        screen.show(phone = listOf(first))
        screen.openRecipe(firstRecipe(first))
        screen.choose(second, first)
        screen.onNode(hasText(other.objects("steps").first().text("text"))).assertExists()
    }

    @Test
    fun `the choice is kept in the application's own files`() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        assertNull(KeptOnPhone(context).language)
        KeptOnPhone(context).language = "fi"
        assertEquals("fi", KeptOnPhone(context).language)
    }
}
