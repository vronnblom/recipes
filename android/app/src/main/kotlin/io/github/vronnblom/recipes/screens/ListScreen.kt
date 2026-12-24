package io.github.vronnblom.recipes.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CheckboxDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.LocalMinimumInteractiveComponentSize
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.hideFromAccessibility
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.vronnblom.recipes.Shown
import io.github.vronnblom.recipes.rules.AddedUp
import io.github.vronnblom.recipes.rules.Item
import io.github.vronnblom.recipes.rules.LeftOff
import io.github.vronnblom.recipes.rules.MAX_SERVINGS
import io.github.vronnblom.recipes.rules.NamedStore
import io.github.vronnblom.recipes.rules.PickedRecipe
import io.github.vronnblom.recipes.rules.ShoppingList
import io.github.vronnblom.recipes.rules.addUp
import io.github.vronnblom.recipes.rules.asText
import io.github.vronnblom.recipes.rules.capital
import io.github.vronnblom.recipes.rules.chooseStore
import io.github.vronnblom.recipes.rules.dateText
import io.github.vronnblom.recipes.rules.drop
import io.github.vronnblom.recipes.rules.pick
import io.github.vronnblom.recipes.rules.putOn
import io.github.vronnblom.recipes.rules.remove
import io.github.vronnblom.recipes.rules.tick
import io.github.vronnblom.recipes.rules.toFragment

// The shopping list, as its page on the site reads (ADR 0008): the recipes a reader picked, what
// is to buy, by the walk of a chosen store (ADR 0020) or by store section, what is left off the
// list (ADR 0016), and the buttons that share the list. What a list adds up to, what each press
// does to it, its link and its text are the rules', which the site's script has too
// (rules/AddedUp.kt, rules/ShoppingList.kt, rules/Link.kt, rules/AsText.kt). This file asks them,
// and draws what they give. It holds no word of its own: each is a site text.

/** What a test finds the parts of the screen by. A tag that ends in a colon has a slug or an id after it. */
const val LIST_TAG = "list"
const val PICK_TAG = "pick:"
const val PICKED_TAG = "picked:"
const val PICKED_SERVINGS_TAG = "picked-servings:"
const val FEWER_TAG = "fewer:"
const val MORE_TAG = "more:"
const val DROP_TAG = "drop:"
const val STORE_TAG = "store"
const val STORE_CHOICE_TAG = "store-choice:"
const val STORE_CHECKED_TAG = "store-checked"
const val STORE_FROM_TAG = "store-from"
const val STORE_CREDIT_TAG = "store-credit"
const val ITEM_TAG = "item:"
const val REMOVE_TAG = "remove:"
const val REST_TAG = "list-rest"
const val SECTION_TAG = "section:"
const val OFF_TAG = "off:"
const val PUT_ON_TAG = "put-on:"
const val LINK_NOTICE_TAG = "link-notice"
const val COPY_STATUS_TAG = "copy-status"
const val COPY_MANUAL_TAG = "copy-manual"
const val CLEAR_TAG = "clear"
const val CLEAR_CONFIRM_TAG = "clear-confirm"

/** What a link did that the screen says: it held no list, could not be read, named no recipe, or waits for the reader's choice. */
enum class LinkNotice { NONE, UNREADABLE, EMPTY, FOUND }

private val Hint = TextStyle(fontSize = 15.sp, lineHeight = 22.sp)

/**
 * A button as the site draws one: filled with the site's accent, or [quiet], with a line around it.
 */
@Composable
internal fun PillButton(text: String, modifier: Modifier = Modifier, quiet: Boolean = false, onClick: () -> Unit) {
    val colours = LocalColours.current
    val padding = PaddingValues(horizontal = 16.dp, vertical = 8.dp)
    // A button is as tall as its words need. Material keeps 48 dp for a finger around each, which
    // parts two rows of them too far: 44 dp leaves them a finger's room.
    CompositionLocalProvider(LocalMinimumInteractiveComponentSize provides 44.dp) {
        if (quiet) {
            OutlinedButton(
                onClick = onClick,
                modifier = modifier.heightIn(min = 36.dp),
                shape = Pill,
                border = BorderStroke(1.dp, colours.line),
                colors = ButtonDefaults.outlinedButtonColors(contentColor = colours.ink),
                contentPadding = padding,
            ) { Text(text, fontSize = 14.sp, lineHeight = 20.sp, fontWeight = FontWeight.Normal) }
        } else {
            Button(
                onClick = onClick,
                modifier = modifier.heightIn(min = 36.dp),
                shape = Pill,
                colors = ButtonDefaults.buttonColors(containerColor = colours.accent, contentColor = colours.accentInk),
                contentPadding = padding,
            ) { Text(text, fontSize = 15.sp, lineHeight = 20.sp, fontWeight = FontWeight.SemiBold) }
        }
    }
}

/**
 * The button that picks a recipe for the shopping list, on a card of the index and on a recipe's
 * screen. Once the recipe is picked it is quiet, and takes the recipe off the list.
 */
@Composable
internal fun PickButton(shown: Shown, slug: String, picked: Boolean, modifier: Modifier = Modifier, onClick: () -> Unit) {
    PillButton(if (picked) shown.text("list_drop") else shown.text("list_add"), modifier.testTag(PICK_TAG + slug), quiet = picked, onClick = onClick)
}

/**
 * @param list the reader's list, tidied: without what the data no longer has
 * @param notice what a link did, or null while no link has anything to say
 * @param onChange keeps the list that a press of the reader's gave
 * @param onRecipe opens a picked recipe, by its slug
 * @param onBrowse leads to the index, from a list with no recipe
 * @param onUse takes the list of the link that waits for an answer, and [onKeep] keeps the reader's own
 * @param onRead reads a link from what the reader copied
 * @param copy copies a text for the reader to paste elsewhere, and says whether the phone took it
 * @param browse opens an address in the phone's browser
 */
@Composable
fun ListScreen(
    shown: Shown,
    list: ShoppingList,
    notice: LinkNotice?,
    onChange: (ShoppingList) -> Unit,
    onRecipe: (String) -> Unit,
    onBrowse: () -> Unit,
    onUse: () -> Unit,
    onKeep: () -> Unit,
    onRead: () -> Unit,
    copy: (String) -> Boolean,
    browse: (String) -> Unit,
) {
    val colours = LocalColours.current
    val data = shown.list
    val result = remember(data, list) { addUp(data, list) }
    // What the last press of a button that copies gave: null for none, an empty text for a copy
    // that the phone took, and the text itself for one that it refused.
    var copied by remember { mutableStateOf<String?>(null) }
    var asking by rememberSaveable { mutableStateOf(false) }
    val share = { text: String -> copied = if (copy(text)) "" else text }

    Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 32.dp).testTag(LIST_TAG)) {
        Text(shown.text("list_title"), style = Heading1, modifier = Modifier.semantics { heading() })
        notice?.let { LinkNoticeBox(shown, it, onUse, onKeep) }

        Heading(shown.text("list_recipes"))
        if (result.recipes.isEmpty()) {
            Text(shown.text("list_empty"), color = colours.muted)
            Text(
                shown.text("list_browse"),
                color = colours.accent,
                textDecoration = TextDecoration.Underline,
                modifier = Modifier.clickable(role = Role.Button, onClick = onBrowse).padding(vertical = 10.dp),
            )
        }
        for (recipe in result.recipes) {
            PickedRow(shown, recipe, onRecipe, set = { onChange(pick(list, recipe.slug, it)) }, drop = { onChange(drop(list, recipe.slug)) })
            HorizontalDivider(color = colours.line)
        }

        // With a store chosen, the items that have a shelf there come first, as one run in the
        // order of its walk. The rest follow under their store sections, with a heading that says
        // why they show no shelf (ADR 0020). Both are counted: a list can have the one alone.
        if (result.walk.isNotEmpty() || result.sections.isNotEmpty()) {
            Heading(shown.text("list_to_buy"))
            // A site with no store offers no choice of one.
            if (data.stores.isNotEmpty()) {
                StoreChoice(shown, result.store, browse) { onChange(chooseStore(list, it)) }
            }
            val widest = shelfWidth(result.walk)
            if (result.walk.isNotEmpty()) {
                Column(Modifier.padding(top = 4.dp)) {
                    for (item in result.walk) {
                        ItemRow(shown, item, widest, tick = { onChange(tick(list, item.id, it)) }, remove = { onChange(remove(list, item.id)) })
                    }
                }
            }
            val rest = result.store != null && result.sections.isNotEmpty()
            if (rest) {
                Text(shown.text("list_store_rest"), fontSize = 16.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.padding(top = 28.dp).testTag(REST_TAG).semantics { heading() })
            }
            result.sections.forEachIndexed { index, section ->
                Text(
                    section.name,
                    color = colours.muted,
                    style = Small,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.padding(top = if (index == 0 && (rest || data.stores.isEmpty())) 8.dp else 22.dp).testTag(SECTION_TAG + section.id).semantics { heading() },
                )
                for (item in section.items) {
                    ItemRow(shown, item, null, tick = { onChange(tick(list, item.id, it)) }, remove = { onChange(remove(list, item.id)) })
                }
            }
        }

        if (result.off.isNotEmpty()) {
            Heading(shown.text("list_off"))
            Text(shown.text("list_off_hint"), color = colours.muted, style = Hint, modifier = Modifier.padding(bottom = 6.dp))
            for (item in result.off) {
                OffRow(shown, item) { onChange(putOn(list, item.id)) }
            }
        }

        if (result.recipes.isNotEmpty()) {
            Buttons(Modifier.padding(top = 36.dp)) {
                // In the fragment of the address, which a browser never sends to the site's host (AD-17).
                PillButton(shown.text("list_copy_link")) { share(shown.listAddress + "#" + toFragment(list)) }
                PillButton(shown.text("list_copy_text")) { share(asText(data, list, shown.text("list_title"))) }
                PillButton(shown.text("list_clear"), Modifier.testTag(CLEAR_TAG), quiet = true) { asking = true }
            }
            copied?.let { Copied(shown, it) }
        }

        // A list moves here from a browser by its link, whether or not the reader has a list (ADR 0021).
        Text(shown.text("app_list_read_hint"), color = colours.muted, style = Hint, modifier = Modifier.padding(top = 36.dp, bottom = 10.dp))
        PillButton(shown.text("app_list_read"), quiet = true, onClick = onRead)
    }

    if (asking) {
        AlertDialog(
            onDismissRequest = { asking = false },
            text = { Text(shown.text("list_clear_confirm")) },
            confirmButton = {
                TextButton(
                    onClick = {
                        asking = false
                        copied = null
                        // The question is about the recipes. The store stays chosen, as it does when
                        // the recipes are removed one by one.
                        onChange(chooseStore(ShoppingList(), list.store))
                    },
                    modifier = Modifier.testTag(CLEAR_CONFIRM_TAG),
                ) { Text(shown.text("list_clear")) }
            },
            dismissButton = { TextButton(onClick = { asking = false }) { Text(shown.text("app_cancel")) } },
            containerColor = colours.surface,
            textContentColor = colours.ink,
        )
    }
}

@Composable
private fun Heading(text: String) {
    Text(text, style = Heading2, modifier = Modifier.padding(top = 36.dp, bottom = 8.dp).semantics { heading() })
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Buttons(modifier: Modifier = Modifier, content: @Composable () -> Unit) {
    FlowRow(modifier, horizontalArrangement = Arrangement.spacedBy(8.dp), content = { content() })
}

/**
 * What a link did. A link that carries another list than the reader's asks which of the two they
 * want: opening a link must not lose a list (ADR 0008). The others ask nothing.
 */
@Composable
private fun LinkNoticeBox(shown: Shown, notice: LinkNotice, onUse: () -> Unit, onKeep: () -> Unit) {
    val text = when (notice) {
        LinkNotice.NONE -> shown.text("app_list_no_link")
        LinkNotice.UNREADABLE -> shown.text("list_link_unreadable")
        LinkNotice.EMPTY -> shown.text("app_list_link_empty")
        LinkNotice.FOUND -> shown.text("list_link_found")
    }
    NoticeBox(Modifier.padding(top = 20.dp)) {
        Text(text, fontSize = 15.sp, lineHeight = 23.sp, modifier = Modifier.testTag(LINK_NOTICE_TAG))
        if (notice == LinkNotice.FOUND) {
            Buttons(Modifier.padding(top = 8.dp)) {
                PillButton(shown.text("list_link_use"), onClick = onUse)
                PillButton(shown.text("list_link_keep"), quiet = true, onClick = onKeep)
            }
        }
    }
}

/** A picked recipe: its title, which opens it, its servings with the buttons that change them, and the button that takes it off the list. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun PickedRow(shown: Shown, recipe: PickedRecipe, onRecipe: (String) -> Unit, set: (Int) -> Unit, drop: () -> Unit) {
    val colours = LocalColours.current
    Column(Modifier.fillMaxWidth().padding(top = 6.dp, bottom = 8.dp)) {
        Text(
            recipe.title,
            color = colours.accent,
            fontWeight = FontWeight.SemiBold,
            textDecoration = TextDecoration.Underline,
            modifier = Modifier.testTag(PICKED_TAG + recipe.slug).clickable(role = Role.Button) { onRecipe(recipe.slug) }.padding(vertical = 6.dp),
        )
        FlowRow(horizontalArrangement = Arrangement.spacedBy(16.dp), verticalArrangement = Arrangement.Center, itemVerticalAlignment = Alignment.CenterVertically) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(shown.text("servings"), color = colours.muted, style = Small, modifier = Modifier.padding(end = 10.dp))
                StepButton("−", shown.text("list_fewer"), enabled = recipe.servings > 1, modifier = Modifier.testTag(FEWER_TAG + recipe.slug)) { set(recipe.servings - 1) }
                Text(
                    "${recipe.servings}",
                    fontWeight = FontWeight.SemiBold,
                    textAlign = TextAlign.Center,
                    modifier = Modifier.width(44.dp).testTag(PICKED_SERVINGS_TAG + recipe.slug).semantics { liveRegion = LiveRegionMode.Polite },
                )
                StepButton("+", shown.text("list_more"), enabled = recipe.servings < MAX_SERVINGS, modifier = Modifier.testTag(MORE_TAG + recipe.slug)) { set(recipe.servings + 1) }
            }
            PillButton(shown.text("list_remove"), Modifier.testTag(DROP_TAG + recipe.slug), quiet = true, onClick = drop)
        }
    }
}

/**
 * The choice of a store, and what the screen says of the chosen one: the day its shelves were
 * last checked whole, where they come from, and the words its terms ask for where they ask for
 * any (RF-35, RF-36).
 */
@Composable
private fun StoreChoice(shown: Shown, chosen: NamedStore?, browse: (String) -> Unit, choose: (String?) -> Unit) {
    val colours = LocalColours.current
    var open by remember { mutableStateOf(false) }
    val label = shown.text("list_store")
    val none = shown.text("list_store_none")
    val name = chosen?.name ?: none
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        Text(label, color = colours.muted, style = Hint, modifier = Modifier.semantics { hideFromAccessibility() })
        Box {
            OutlinedButton(
                onClick = { open = true },
                shape = Pill,
                border = BorderStroke(1.dp, colours.line),
                colors = ButtonDefaults.outlinedButtonColors(containerColor = colours.surface, contentColor = colours.ink),
                contentPadding = PaddingValues(horizontal = 16.dp, vertical = 6.dp),
                modifier = Modifier.testTag(STORE_TAG).semantics { contentDescription = "$label: $name" },
            ) { Text(name, fontWeight = FontWeight.Normal) }
            DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
                // "No store" first, then the stores in the data's order.
                for ((id, entry) in listOf<Pair<String?, String>>(null to none) + shown.list.stores.map { it.id to it.name }) {
                    val current = id == chosen?.id
                    DropdownMenuItem(
                        text = { Text(entry, fontWeight = if (current) FontWeight.SemiBold else FontWeight.Normal) },
                        onClick = {
                            open = false
                            choose(id)
                        },
                        modifier = Modifier.testTag(STORE_CHOICE_TAG + id.orEmpty()).semantics { selected = current },
                    )
                }
            }
        }
    }
    if (chosen == null) {
        return
    }
    Column(Modifier.padding(top = 8.dp, bottom = 4.dp)) {
        // The day as the rules write it for the language of the data, where {date} stands (AD-7).
        Text(shown.text("list_store_checked").replace("{date}", dateText(chosen.checked, shown.list.language)), color = colours.muted, style = Hint, modifier = Modifier.testTag(STORE_CHECKED_TAG))
        // One sentence for each place that a store's shelves come from (RF-36). The one for a
        // store's own site leads to that site, which the phone's browser opens. The recipe check
        // holds the address to a web address, and nothing else is handed to the phone.
        val address = chosen.address?.takeIf { it.startsWith("https://") || it.startsWith("http://") }
        when (chosen.from) {
            "walk" -> Text(shown.text("list_store_from_walk"), color = colours.muted, style = Hint, modifier = Modifier.testTag(STORE_FROM_TAG))
            "site" -> Text(
                shown.text("list_store_from_site"),
                color = if (address == null) colours.muted else colours.accent,
                style = Hint,
                textDecoration = if (address == null) null else TextDecoration.Underline,
                modifier = Modifier.testTag(STORE_FROM_TAG).let { if (address == null) it else it.clickable(role = Role.Button) { browse(address) } },
            )
        }
        chosen.credit?.let { Text(it, color = colours.muted, style = Hint, modifier = Modifier.testTag(STORE_CREDIT_TAG)) }
    }
}

private val ShelfStyle = TextStyle(fontSize = 14.sp, lineHeight = 20.sp, fontWeight = FontWeight.SemiBold, fontFeatureSettings = "tnum")

/** The width of the shelves' column: as wide as the longest label of the walk, so that the names start under each other. */
@Composable
private fun shelfWidth(walk: List<Item>): Dp? {
    val measurer = rememberTextMeasurer()
    val density = LocalDensity.current
    return remember(walk, density) {
        walk.mapNotNull { it.shelf }.distinct().maxOfOrNull { measurer.measure(it, ShelfStyle, maxLines = 1).size.width }?.let { with(density) { it.toDp() } + 13.dp }
    }
}

/**
 * A line of the list: the item with a box that ticks it off, and a cross that removes it. The
 * whole line ticks the item off, which a thumb finds in a shop. A line of a store's walk has the
 * item's shelf in a box in front of the name: "12" must not read as twelve of the item.
 */
@Composable
private fun ItemRow(shown: Shown, item: Item, shelf: Dp?, tick: (Boolean) -> Unit, remove: () -> Unit) {
    val colours = LocalColours.current
    val ink = if (item.ticked) colours.muted else colours.ink
    val struck = if (item.ticked) TextDecoration.LineThrough else null
    Row(verticalAlignment = Alignment.CenterVertically) {
        Row(
            Modifier.weight(1f).testTag(ITEM_TAG + item.id).toggleable(value = item.ticked, role = Role.Checkbox, onValueChange = tick).heightIn(min = 48.dp).padding(vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            // The line is the control. The box only shows its state.
            Checkbox(
                checked = item.ticked,
                onCheckedChange = null,
                colors = CheckboxDefaults.colors(checkedColor = colours.accent, checkmarkColor = colours.accentInk, uncheckedColor = colours.muted),
            )
            item.shelf?.let { label ->
                val shape = RoundedCornerShape(6.dp)
                Text(
                    label,
                    color = ink,
                    style = ShelfStyle,
                    textAlign = TextAlign.Center,
                    maxLines = 1,
                    modifier = Modifier.defaultMinSize(minWidth = 40.dp).let { if (shelf == null) it else it.widthIn(min = shelf) }
                        .border(1.dp, if (item.ticked) colours.line else colours.muted, shape).padding(horizontal = 6.dp)
                        // A screen reader says "Shelf 12", not "12 eggs".
                        .semantics { contentDescription = "${shown.text("list_shelf")} $label" },
                )
            }
            Text(capital(item.name, shown.language), color = ink, textDecoration = struck, modifier = Modifier.weight(1f))
            if (item.amount.isNotEmpty()) {
                Text(item.amount, color = ink, textDecoration = struck, fontWeight = FontWeight.SemiBold, style = Body.copy(fontFeatureSettings = "tnum"), textAlign = TextAlign.End)
            }
        }
        // The cross is for the eye. A screen reader gets what it removes.
        val label = shown.text("list_remove")
        TextButton(onClick = remove, modifier = Modifier.testTag(REMOVE_TAG + item.id).semantics { contentDescription = "$label: ${item.name}" }, contentPadding = PaddingValues(0.dp)) {
            Text("×", color = colours.muted, fontSize = 22.sp, modifier = Modifier.semantics { hideFromAccessibility() })
        }
    }
    HorizontalDivider(color = colours.line)
}

/** A line under the list: what is left off, with its amount and the button that puts it on the list. */
@Composable
private fun OffRow(shown: Shown, item: LeftOff, putOn: () -> Unit) {
    val colours = LocalColours.current
    Row(Modifier.padding(vertical = 2.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        Row(Modifier.weight(1f).testTag(OFF_TAG + item.id).semantics(mergeDescendants = true) {}, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Text(capital(item.name, shown.language), modifier = Modifier.weight(1f).alignByBaseline())
            if (item.amount.isNotEmpty()) {
                Text(item.amount, fontWeight = FontWeight.SemiBold, style = Body.copy(fontFeatureSettings = "tnum"), textAlign = TextAlign.End, modifier = Modifier.alignByBaseline())
            }
        }
        PillButton(shown.text("list_put_on"), Modifier.testTag(PUT_ON_TAG + item.id), quiet = true, onClick = putOn)
    }
    HorizontalDivider(color = colours.line)
}

/**
 * What the screen says after a copy. When the phone did not take the text, the reader gets it to
 * select and copy themselves, as on the site.
 */
@Composable
private fun Copied(shown: Shown, text: String) {
    val colours = LocalColours.current
    Text(
        if (text.isEmpty()) shown.text("list_copied") else shown.text("list_copy_manual"),
        color = colours.muted,
        style = Hint,
        modifier = Modifier.padding(top = 10.dp).testTag(COPY_STATUS_TAG).semantics { liveRegion = LiveRegionMode.Polite },
    )
    if (text.isNotEmpty()) {
        val shape = RoundedCornerShape(8.dp)
        SelectionContainer(Modifier.padding(top = 8.dp)) {
            Text(text, style = Hint, modifier = Modifier.fillMaxWidth().border(1.dp, colours.line, shape).padding(horizontal = 12.dp, vertical = 10.dp).testTag(COPY_MANUAL_TAG))
        }
    }
}
