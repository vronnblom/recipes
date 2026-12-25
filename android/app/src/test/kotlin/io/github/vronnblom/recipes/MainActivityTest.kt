package io.github.vronnblom.recipes

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.text.SpannableString
import android.text.Spanned
import android.text.style.URLSpan
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createAndroidComposeRule
import androidx.compose.ui.test.junit4.v2.createEmptyComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.lifecycle.Lifecycle
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import io.github.vronnblom.recipes.rules.Picked
import io.github.vronnblom.recipes.rules.parse
import io.github.vronnblom.recipes.screens.LIST_TAG
import io.github.vronnblom.recipes.screens.PICKED_SERVINGS_TAG
import io.github.vronnblom.recipes.screens.PICKED_TAG
import kotlin.test.assertEquals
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

/**
 * What the one window does with the phone for the shopping list (ADR 0021): it reads a text that
 * Android's share menu hands it, reads and writes what the reader copies, and shows the list that
 * another window of the application kept meanwhile.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = "en-rGB-$TALL")
class OnThePhoneTest {
    @get:Rule
    val screen = createEmptyComposeRule()

    private val phone: Context get() = ApplicationProvider.getApplicationContext()
    private val file = tree("en.json")
    private val recipes = file.recipes().take(2).map { it.text("slug") }
    private val clipboard: ClipboardManager get() = phone.getSystemService(ClipboardManager::class.java)

    private fun shared(type: String, text: CharSequence): Intent =
        Intent(phone, MainActivity::class.java).setAction(Intent.ACTION_SEND).setType(type).putExtra(Intent.EXTRA_TEXT, text)

    private fun kept() = parse(KeptOnPhone(phone).list)

    @Test
    fun `a text from the share menu is read for a list, and the window opens at the list`() {
        val link = file.text("list_address") + "#list=3&r=${recipes[0]}.5"
        ActivityScenario.launch<MainActivity>(shared("text/plain", "Our list: $link")).use {
            screen.onNodeWithTag(LIST_TAG).assertIsDisplayed()
            assertEquals(listOf(Picked(recipes[0], 5)), kept().recipes)
            assertEquals(listOf("5"), screen.onNodeWithTag(PICKED_SERVINGS_TAG + recipes[0]).fetchSemanticsNode().words())
        }
    }

    @Test
    fun `a text that is shared with its styles is read as any other`() {
        // Android's extra is a CharSequence: what a reader selects in a message or on a page may come with its links and its bold.
        val link = file.text("list_address") + "#list=3&r=${recipes[0]}.5"
        val styled = SpannableString("Our list: $link").apply { setSpan(URLSpan(link), 10, length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE) }
        ActivityScenario.launch<MainActivity>(shared("text/plain", styled)).use {
            screen.onNodeWithTag(LIST_TAG).assertIsDisplayed()
            assertEquals(listOf(Picked(recipes[0], 5)), kept().recipes)
        }
    }

    @Test
    fun `only a text is read, and a window that the phone starts reads none`() {
        val link = file.text("list_address") + "#list=3&r=${recipes[0]}.5"
        // What is shared as something else than a text is not read for a link.
        ActivityScenario.launch<MainActivity>(shared("image/png", link)).use {
            screen.onNodeWithTag(LIST_TAG).assertDoesNotExist()
            assertEquals(emptyList(), kept().recipes)
        }
        ActivityScenario.launch<MainActivity>(Intent(phone, MainActivity::class.java).setAction(Intent.ACTION_MAIN).setType("text/plain").putExtra(Intent.EXTRA_TEXT, link)).use {
            screen.onNodeWithTag(LIST_TAG).assertDoesNotExist()
            assertEquals(emptyList(), kept().recipes)
        }
    }

    @Test
    fun `the list is copied to the phone, and a copied link is read from it`() {
        KeptOnPhone(phone).list = stored(recipes = listOf(recipes[0] to 2))
        ActivityScenario.launch(MainActivity::class.java).use {
            screen.openList("en")
            screen.onNode(hasText(file.siteText("list_copy_link")) and hasClickAction()).performScrollTo().performClick()
            screen.waitForIdle()
            val link = file.text("list_address") + "#list=3&r=${recipes[0]}.2"
            assertEquals(link, clipboard.primaryClip?.getItemAt(0)?.text.toString())
            screen.onNodeWithText(file.siteText("list_copied")).assertExists()
            // The link of another list is copied in a browser, and read here: the reader is asked, and takes it.
            clipboard.setPrimaryClip(ClipData.newPlainText(null, file.text("list_address") + "#list=3&r=${recipes[1]}.7"))
            screen.onNode(hasText(file.siteText("app_list_read")) and hasClickAction()).performScrollTo().performClick()
            screen.onNode(hasText(file.siteText("list_link_use")) and hasClickAction()).performScrollTo().performClick()
            screen.waitForIdle()
            assertEquals(listOf(Picked(recipes[1], 7)), kept().recipes)
        }
    }

    @Test
    fun `a window that comes back to the front shows the list that another window kept meanwhile`() {
        ActivityScenario.launch(MainActivity::class.java).use { window ->
            screen.openList("en")
            screen.onNodeWithText(file.siteText("list_empty")).assertExists()
            // A shared link opens a window of its own, which keeps the link's list.
            window.moveToState(Lifecycle.State.STARTED)
            KeptOnPhone(phone).list = stored(recipes = listOf(recipes[1] to 3))
            window.moveToState(Lifecycle.State.RESUMED)
            screen.waitForIdle()
            assertEquals(listOf(recipes[1]), screen.onAllNodes(tagged(PICKED_TAG)).fetchSemanticsNodes().map { it.named(PICKED_TAG) })
            assertEquals(listOf("1"), screen.onNode(hasContentDescription(file.siteText("list_title"))).fetchSemanticsNode().words())
        }
    }
}
