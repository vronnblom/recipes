package io.github.vronnblom.recipes

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.v2.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithText
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** The application as a phone starts it: its own window, with the packed data and the phone's language. */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class MainActivityTest {
    @get:Rule
    val screen = createAndroidComposeRule<MainActivity>()

    @Test
    @Config(qualifiers = "fi-rFI-$PHONE")
    fun `it opens at the index, in the phone's language`() {
        val file = tree("fi.json")
        screen.onNodeWithText(file.siteText("site_title")).assertIsDisplayed()
        screen.onNode(card(file.recipes().first().text("title"))).assertIsDisplayed()
        screen.openRecipe(file.recipes().first().text("title"))
        screen.onNodeWithText(file.siteText("method")).assertExists()
    }

    @Test
    @Config(qualifiers = "de-rDE-$PHONE")
    fun `a phone in no site language gets the first site language`() {
        val file = tree("${languages().first()}.json")
        screen.onNodeWithText(file.siteText("site_title")).assertIsDisplayed()
    }
}
