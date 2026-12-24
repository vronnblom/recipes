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
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.LocalMinimumInteractiveComponentSize
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.hideFromAccessibility
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.vronnblom.recipes.Recipe
import io.github.vronnblom.recipes.Shown
import io.github.vronnblom.recipes.rules.Search
import io.github.vronnblom.recipes.rules.ShoppingList
import io.github.vronnblom.recipes.rules.active
import io.github.vronnblom.recipes.rules.entry
import io.github.vronnblom.recipes.rules.matches
import io.github.vronnblom.recipes.rules.servingsOf
import io.github.vronnblom.recipes.rules.toggle

// The index: every recipe of the language, in the order of the site's index, under the search
// that narrows it. A card has the button that picks its recipe for the shopping list. Which recipes a search shows is the rule of rules/Search.kt, which the site's
// script has too (ADR 0012). What a reader types is compared with the packed recipes, and is
// written to no file and sent nowhere.

/** What a test finds the list of recipes and a recipe's card by. */
const val INDEX_TAG = "index"
const val CARD_TAG = "card"

/** What a test finds the search's box by, a tag's button, with the tag's id after it, and the line that counts the recipes shown. */
const val SEARCH_TAG = "search"
const val FILTER_TAG = "filter:"
const val STATUS_TAG = "search-status"

private val CardShape = RoundedCornerShape(12.dp)

/**
 * @param search what the reader searches for. It is kept above this screen, so that the index is
 * as they left it when they come back from a recipe.
 * @param list the reader's shopping list: a card's button says whether its recipe is picked
 * @param onPick picks a recipe for its own servings, or takes a picked one off the list
 */
@Composable
fun IndexScreen(
    shown: Shown,
    photos: Photos,
    state: LazyListState,
    search: Search,
    list: ShoppingList,
    onPick: (Recipe) -> Unit,
    onSearch: (Search) -> Unit,
    onRecipe: (String) -> Unit,
    onFigures: () -> Unit,
    onLicences: () -> Unit,
) {
    val colours = LocalColours.current
    // Each recipe as the search sees it, from what the data has it found by (AD-10).
    val entries = remember(shown) { shown.recipes.associate { it.slug to entry(it.search, it.tags) } }
    val found = remember(shown, search) { shown.recipes.filter { matches(entries.getValue(it.slug), search) } }
    LazyColumn(
        state = state,
        modifier = Modifier.fillMaxSize().testTag(INDEX_TAG),
        contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 24.dp),
    ) {
        if (shown.recipes.isEmpty()) {
            item { Text(shown.text("no_recipes"), color = colours.muted) }
        } else {
            // An index with no recipe has nothing to search, as on the site.
            item(key = SEARCH_TAG) { SearchBox(shown, search, found.size, onSearch) }
        }
        if (found.isEmpty() && shown.recipes.isNotEmpty()) {
            item { Text(shown.text("search_none"), color = colours.muted, modifier = Modifier.padding(top = 8.dp)) }
        }
        // Under the search, its last line is most of the space above the first card. A slug never has a colon, so no recipe's key is the search's.
        itemsIndexed(found, key = { _, recipe -> "recipe:${recipe.slug}" }) { place, recipe ->
            Box(Modifier.padding(top = if (place == 0) 8.dp else 20.dp)) {
                Card(shown, recipe, photos, picked = servingsOf(list, recipe.slug) != null, onPick = { onPick(recipe) }, onClick = { onRecipe(recipe.slug) })
            }
        }
        item {
            Column(Modifier.padding(top = 20.dp)) {
                Link(shown.text("nutrition_title"), onFigures)
                Link(shown.text("app_licences"), onLicences)
            }
        }
    }
}

/** A line under the recipes that leads to another screen. */
@Composable
private fun Link(text: String, onClick: () -> Unit) {
    Text(text, color = LocalColours.current.accent, style = Small, modifier = Modifier.clickable(role = Role.Button, onClick = onClick).padding(vertical = 10.dp))
}

/** The shape of a button and of a tag, as the site rounds both. */
internal val Pill = RoundedCornerShape(50)

/**
 * The search: a box under its label, a button for each tag that a recipe carries (AD-8), and,
 * while the search narrows the index, how many recipes it shows and the button that shows all.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun SearchBox(shown: Shown, search: Search, count: Int, onSearch: (Search) -> Unit) {
    val colours = LocalColours.current
    val focus = LocalFocusManager.current
    val label = shown.text("search_label")
    Column {
        // The label stands above the box, where it wraps on a narrow screen, as on the site.
        Text(label, color = colours.muted, fontSize = 15.sp, lineHeight = 22.sp, modifier = Modifier.padding(bottom = 6.dp).semantics { hideFromAccessibility() })
        OutlinedTextField(
            value = search.query,
            onValueChange = { onSearch(search.copy(query = it)) },
            singleLine = true,
            shape = Pill,
            textStyle = Body,
            colors = OutlinedTextFieldDefaults.colors(
                focusedContainerColor = colours.surface,
                unfocusedContainerColor = colours.surface,
                focusedBorderColor = colours.accent,
                unfocusedBorderColor = colours.line,
                focusedTextColor = colours.ink,
                unfocusedTextColor = colours.ink,
                cursorColor = colours.accent,
            ),
            // The cards already show what was typed. The key only puts the keyboard away.
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
            keyboardActions = KeyboardActions(onSearch = { focus.clearFocus() }),
            modifier = Modifier.fillMaxWidth().testTag(SEARCH_TAG).semantics { contentDescription = label },
        )
        if (shown.tags.isNotEmpty()) {
            FlowRow(
                modifier = Modifier.padding(top = 8.dp).semantics { contentDescription = shown.text("search_tags") },
                horizontalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                // A button is 32 dp tall. Material keeps 48 dp for a finger around each, which parts two rows
                // of them too far: 40 dp leaves a row's height between two rows' buttons.
                for ((tag, name) in shown.tags) CompositionLocalProvider(LocalMinimumInteractiveComponentSize provides 40.dp) {
                    val chosen = tag in search.tags
                    FilterChip(
                        selected = chosen,
                        onClick = { onSearch(toggle(search, tag)) },
                        label = { Text(name, fontSize = 14.sp, lineHeight = 20.sp, fontWeight = FontWeight.Normal) },
                        shape = Pill,
                        colors = FilterChipDefaults.filterChipColors(
                            containerColor = Color.Transparent,
                            labelColor = colours.ink,
                            selectedContainerColor = colours.accent,
                            selectedLabelColor = colours.accentInk,
                        ),
                        border = FilterChipDefaults.filterChipBorder(
                            enabled = true,
                            selected = chosen,
                            borderColor = colours.line,
                            selectedBorderColor = colours.accent,
                        ),
                        modifier = Modifier.testTag(FILTER_TAG + tag),
                    )
                }
            }
        }
        // The line keeps its height while it is empty, so that the cards do not jump at the first letter of a search.
        Row(Modifier.heightIn(min = 40.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(16.dp)) {
            if (active(search)) {
                // The label, then the number, so that no word changes its form with it.
                Text(
                    "${shown.text("search_shown")} $count",
                    color = colours.muted,
                    fontSize = 15.sp,
                    lineHeight = 22.sp,
                    modifier = Modifier.testTag(STATUS_TAG).semantics { liveRegion = LiveRegionMode.Polite },
                )
                TextButton(onClick = { onSearch(Search()) }, contentPadding = PaddingValues(horizontal = 4.dp)) {
                    Text(shown.text("search_reset"), fontSize = 15.sp, lineHeight = 22.sp)
                }
            }
        }
    }
}

/**
 * A recipe on the index: its main photo, its title, its description, its total time and its tags.
 * All of it opens the recipe, but for the button that picks the recipe for the shopping list.
 */
@Composable
private fun Card(shown: Shown, recipe: Recipe, photos: Photos, picked: Boolean, onPick: () -> Unit, onClick: () -> Unit) {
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
                PickButton(shown, recipe.slug, picked, Modifier.padding(top = 4.dp), onPick)
            }
        }
    }
}

/**
 * A recipe's tags by their names, in the order of the recipe file. Given [onTag], each leads to
 * the index narrowed by it, as a tag on a recipe's page of the site does.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun Tags(shown: Shown, recipe: Recipe, onTag: ((String) -> Unit)? = null) {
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
                modifier = Modifier.clip(Pill).border(1.dp, colours.line, Pill)
                    .let { if (onTag == null) it else it.clickable(role = Role.Button) { onTag(tag) } }
                    .padding(horizontal = 10.dp, vertical = 3.dp),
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
