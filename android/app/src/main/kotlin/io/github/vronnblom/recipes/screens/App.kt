package io.github.vronnblom.recipes.screens

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.path
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import io.github.vronnblom.recipes.Kept
import io.github.vronnblom.recipes.Language
import io.github.vronnblom.recipes.Library
import io.github.vronnblom.recipes.Shown
import io.github.vronnblom.recipes.chosen

// The whole application: which screen is open and in which language. Everything it shows comes
// from the packed data, and what it is given here is all it knows of the phone.

/** Loads a recipe's photo by the recipe's slug and the photo's file name, or gives null for a file that is no picture. */
typealias Photos = suspend (slug: String, name: String) -> ImageBitmap?

private const val INDEX = "index"
private const val LICENCES = "licences"
private const val RECIPE = "recipe:"

/**
 * @param phone the phone's languages, the reader's first choice first, as `sv-FI`
 * @param packed the libraries that the application packs, a line for each as `group:name:version`
 * @param licence the text of the licence they are under
 * @param open opens an address in the phone's browser. The application loads nothing from it.
 */
@Composable
fun App(
    library: Library,
    kept: Kept,
    phone: List<String>,
    photos: Photos,
    packed: String,
    licence: String,
    open: (String) -> Unit,
) {
    // A choice is kept on the phone. Until a reader makes one, the phone's languages decide,
    // each time anew: a reader who changes the phone's language gets the application in it.
    var choice by remember { mutableStateOf(kept.language) }
    val language = chosen(choice, phone, library.languages.map { it.code })
    val shown = remember(language) { library.shown(language) }
    val choose = { code: String ->
        kept.language = code
        choice = code
    }

    var screen by rememberSaveable { mutableStateOf(INDEX) }
    // The index stays where a reader left it while they read a recipe. Another language has another order.
    val index = rememberSaveable(language, saver = LazyListState.Saver) { LazyListState() }
    val recipe = if (screen.startsWith(RECIPE)) shown.recipe(screen.removePrefix(RECIPE)) else null
    BackHandler(enabled = screen != INDEX) { screen = INDEX }

    RecipesTheme {
        when {
            recipe != null -> Screen(shown, library.languages, choose, back = { screen = INDEX }) {
                // A recipe opens at its own servings each time: the key forgets what an earlier visit set.
                androidx.compose.runtime.key(recipe.slug) { RecipeScreen(shown, recipe, photos, open) }
            }
            screen == LICENCES -> Screen(shown, library.languages, choose, back = { screen = INDEX }) {
                LicencesScreen(shown, packed, licence, open)
            }
            else -> Screen(shown, library.languages, choose, back = null) {
                IndexScreen(shown, photos, index, onRecipe = { screen = RECIPE + it }, onLicences = { screen = LICENCES })
            }
        }
    }
}

/** A screen under the bar that every screen has: the way back, the site's title and the choice of a language. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun Screen(
    shown: Shown,
    languages: List<Language>,
    choose: (String) -> Unit,
    back: (() -> Unit)?,
    content: @Composable () -> Unit,
) {
    val colours = LocalColours.current
    Scaffold(
        containerColor = colours.paper,
        topBar = {
            TopAppBar(
                title = { Text(shown.text("site_title"), style = Heading2) },
                navigationIcon = {
                    if (back != null) {
                        IconButton(onClick = back) { Icon(BackArrow, contentDescription = shown.text("app_back")) }
                    }
                },
                actions = { LanguageMenu(shown, languages, choose) },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = colours.paper,
                    scrolledContainerColor = colours.paper,
                    titleContentColor = colours.ink,
                    navigationIconContentColor = colours.ink,
                ),
            )
        },
    ) { inner -> Box(Modifier.padding(inner)) { content() } }
}

/** The language switcher: the language's own name, which opens the list of the site languages. */
@Composable
private fun RowScope.LanguageMenu(shown: Shown, languages: List<Language>, choose: (String) -> Unit) {
    var open by remember { mutableStateOf(false) }
    val current = languages.first { it.code == shown.language }
    val label = shown.text("language_switcher")
    Box {
        TextButton(onClick = { open = true }, modifier = Modifier.semantics { contentDescription = "$label: ${current.name}" }) {
            Text(current.name, style = Small, fontWeight = FontWeight.SemiBold)
        }
        DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
            for (language in languages) {
                DropdownMenuItem(
                    text = { Text(language.name, fontWeight = if (language == current) FontWeight.SemiBold else FontWeight.Normal) },
                    onClick = {
                        open = false
                        choose(language.code)
                    },
                    modifier = Modifier.semantics { selected = language == current },
                )
            }
        }
    }
}

// An arrow drawn here, so that no library of icons is packed for one arrow.
private val BackArrow: ImageVector = ImageVector.Builder(
    name = "back", defaultWidth = 24.dp, defaultHeight = 24.dp, viewportWidth = 24f, viewportHeight = 24f, autoMirror = true,
).apply {
    path(
        stroke = SolidColor(androidx.compose.ui.graphics.Color.Black),
        strokeLineWidth = 2f,
        strokeLineCap = StrokeCap.Round,
        strokeLineJoin = StrokeJoin.Round,
    ) {
        moveTo(20f, 12f)
        lineTo(5f, 12f)
        moveTo(11f, 6f)
        lineTo(5f, 12f)
        lineTo(11f, 18f)
    }
}.build()
