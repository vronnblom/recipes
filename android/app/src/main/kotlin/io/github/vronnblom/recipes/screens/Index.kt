package io.github.vronnblom.recipes.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.vronnblom.recipes.Recipe
import io.github.vronnblom.recipes.Shown

// The index: every recipe of the language, in the order of the site's index.

/** What a test finds the list of recipes and a recipe's card by. */
const val INDEX_TAG = "index"
const val CARD_TAG = "card"

private val CardShape = RoundedCornerShape(12.dp)

@Composable
fun IndexScreen(shown: Shown, photos: Photos, state: LazyListState, onRecipe: (String) -> Unit, onLicences: () -> Unit) {
    val colours = LocalColours.current
    LazyColumn(
        state = state,
        modifier = Modifier.fillMaxSize().testTag(INDEX_TAG),
        contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 24.dp),
        verticalArrangement = Arrangement.spacedBy(20.dp),
    ) {
        if (shown.recipes.isEmpty()) {
            item { Text(shown.text("no_recipes"), color = colours.muted) }
        }
        items(shown.recipes, key = { it.slug }) { recipe -> Card(shown, recipe, photos, onClick = { onRecipe(recipe.slug) }) }
        item {
            TextButton(onClick = onLicences, contentPadding = PaddingValues(0.dp)) {
                Text(shown.text("app_licences"), style = Small)
            }
        }
    }
}

/** A recipe on the index: its main photo, its title, its description, its total time and its tags. All of it opens the recipe. */
@Composable
private fun Card(shown: Shown, recipe: Recipe, photos: Photos, onClick: () -> Unit) {
    val colours = LocalColours.current
    Surface(
        color = colours.surface,
        contentColor = colours.ink,
        shape = CardShape,
        border = BorderStroke(1.dp, colours.line),
        modifier = Modifier.fillMaxWidth().testTag(CARD_TAG).clip(CardShape).clickable(role = Role.Button, onClick = onClick),
    ) {
        Column {
            recipe.photos.firstOrNull()?.let { name ->
                // The title beside it says what it shows, so a screen reader passes over the photo, as on the site.
                Photo(photos, recipe.slug, name, description = null, modifier = Modifier.fillMaxWidth().aspectRatio(3f / 2f), crop = true)
            }
            Column(Modifier.padding(start = 18.dp, end = 18.dp, top = 16.dp, bottom = 18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(recipe.title, style = Heading2)
                recipe.description?.let { Text(it, color = colours.muted, fontSize = 15.sp, lineHeight = 22.sp) }
                recipe.totalTime?.let { Text(it, fontSize = 15.sp, lineHeight = 22.sp, fontWeight = FontWeight.SemiBold) }
                Tags(shown, recipe)
            }
        }
    }
}

/** A recipe's tags by their names, in the order of the recipe file. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun Tags(shown: Shown, recipe: Recipe) {
    if (recipe.tags.isEmpty()) {
        return
    }
    val colours = LocalColours.current
    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        for (tag in recipe.tags) {
            Text(
                // Every tag of a recipe is among the language's tags (AD-8). The id is shown if one is not.
                shown.tags[tag] ?: tag,
                color = colours.muted,
                fontSize = 13.sp,
                lineHeight = 18.sp,
                modifier = Modifier.border(1.dp, colours.line, RoundedCornerShape(50)).padding(horizontal = 10.dp, vertical = 3.dp),
            )
        }
    }
}

/**
 * A photo of a recipe. It is read off the main thread, and its place is kept meanwhile where
 * the caller gives it a size.
 */
@Composable
fun Photo(photos: Photos, slug: String, name: String, description: String?, modifier: Modifier, crop: Boolean) {
    val picture by produceState<ImageBitmap?>(initialValue = null, slug, name) { value = photos(slug, name) }
    Box(modifier) {
        picture?.let {
            Image(
                bitmap = it,
                contentDescription = description,
                contentScale = if (crop) ContentScale.Crop else ContentScale.FillWidth,
                modifier = if (crop) Modifier.fillMaxSize() else Modifier.fillMaxWidth(),
            )
        }
    }
}
