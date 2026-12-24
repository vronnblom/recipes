package io.github.vronnblom.recipes

import android.app.Application
import android.content.Context
import androidx.compose.material3.LocalRippleConfiguration
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performScrollToNode
import androidx.test.core.app.ApplicationProvider
import io.github.vronnblom.recipes.rules.Picked
import io.github.vronnblom.recipes.rules.ShoppingList
import io.github.vronnblom.recipes.rules.parse
import io.github.vronnblom.recipes.rules.stringify
import io.github.vronnblom.recipes.screens.App
import io.github.vronnblom.recipes.screens.INDEX_TAG
import io.github.vronnblom.recipes.screens.ITEM_TAG
import io.github.vronnblom.recipes.screens.PICKED_SERVINGS_TAG
import io.github.vronnblom.recipes.screens.PICKED_TAG
import io.github.vronnblom.recipes.screens.PICK_TAG
import kotlin.test.assertEquals
import kotlin.test.assertNull
import kotlin.test.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * The list as the phone keeps it: in the application's own files, in the form of the site's
 * stored list (ADR 0021). A list that is written and read back is the same list, and the
 * application that is opened again shows what the one before it kept.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = TALL)
class ListKeptTest {
    @get:Rule(order = 0)
    val window = PlainWindow()

    @get:Rule(order = 1)
    val screen = createComposeRule()

    private val phone: Application get() = ApplicationProvider.getApplicationContext()

    @Test
    fun `a list that is written to the phone and read back is the same list`() {
        assertNull(KeptOnPhone(phone).list)
        assertEquals(ShoppingList(), parse(KeptOnPhone(phone).list))
        val list = ShoppingList(
            recipes = listOf(Picked("artsoppa", 6), Picked("pannkakor", 99)),
            added = listOf("salt"),
            removed = listOf("milk", "wheat-flour"),
            ticked = listOf("egg"),
            store = "corner-shop",
        )
        KeptOnPhone(phone).list = stringify(list)
        // Read by another reader of the same file, as the application that is opened again reads it.
        assertEquals(list, parse(KeptOnPhone(phone).list))
        // The text is the site's stored list, key for key: a browser's script reads the same.
        assertEquals(
            """{"v":3,"recipes":[{"slug":"artsoppa","servings":6},{"slug":"pannkakor","servings":99}],"added":["salt"],"removed":["milk","wheat-flour"],"ticked":["egg"],"store":"corner-shop"}""",
            KeptOnPhone(phone).list,
        )
        // It is kept beside the language, in the file that the manifest keeps out of Android's backup, and neither loses the other.
        KeptOnPhone(phone).language = "fi"
        assertEquals(list, parse(KeptOnPhone(phone).list))
        assertEquals(setOf("language", "list"), phone.getSharedPreferences("reader", Context.MODE_PRIVATE).all.keys)
    }

    @Test
    fun `the application that is opened again shows the list that the one before it kept`() {
        val language = languages().first()
        val file = tree("$language.json")
        val recipe = file.recipes().first()
        val slug = recipe.text("slug")
        var opened by mutableIntStateOf(0)
        screen.setContent {
            // Each is an application of its own, which knows nothing of the one before it but what the phone kept.
            key(opened) {
                CompositionLocalProvider(LocalRippleConfiguration provides null) {
                    App(packedLibrary(), KeptOnPhone(phone), listOf(language), { _, _ -> null }, "", "", {})
                }
            }
        }
        screen.onNodeWithTag(INDEX_TAG).performScrollToNode(hasTestTag(PICK_TAG + slug))
        screen.onNode(hasTestTag(PICK_TAG + slug) and hasText(file.siteText("list_add"))).performClick()
        screen.openList(language)
        screen.onNodeWithTag(io.github.vronnblom.recipes.screens.MORE_TAG + slug).performScrollTo().performClick()
        val item = screen.onAllNodes(tagged(ITEM_TAG)).fetchSemanticsNodes().first().named(ITEM_TAG)
        screen.onNodeWithTag(ITEM_TAG + item).performScrollTo().performClick()
        screen.waitForIdle()
        val servings = recipe.getValue("servings").toString().toInt() + 1
        assertEquals(ShoppingList(recipes = listOf(Picked(slug, servings)), ticked = listOf(item)), parse(KeptOnPhone(phone).list))

        opened++
        screen.waitForIdle()
        // It opens at the index, with the count, and the list is as it was left.
        screen.onNodeWithTag(INDEX_TAG).assertExists()
        screen.onNodeWithTag(INDEX_TAG).performScrollToNode(hasTestTag(PICK_TAG + slug))
        screen.onNode(hasTestTag(PICK_TAG + slug) and hasText(file.siteText("list_drop"))).assertExists()
        screen.openList(language)
        assertEquals(listOf(slug), screen.onAllNodes(tagged(PICKED_TAG)).fetchSemanticsNodes().map { it.named(PICKED_TAG) })
        assertEquals(listOf("$servings"), screen.onNodeWithTag(PICKED_SERVINGS_TAG + slug).fetchSemanticsNode().words())
        assertTrue(screen.onNodeWithTag(ITEM_TAG + item).fetchSemanticsNode().config[androidx.compose.ui.semantics.SemanticsProperties.ToggleableState] == androidx.compose.ui.state.ToggleableState.On)
    }
}
