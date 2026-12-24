package io.github.vronnblom.recipes.screens

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.consumeWindowInsets
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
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
import androidx.compose.material3.ripple
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.Saver
import androidx.compose.runtime.saveable.listSaver
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.saveable.rememberSaveableStateHolder
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.path
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.vronnblom.recipes.Kept
import io.github.vronnblom.recipes.Language
import io.github.vronnblom.recipes.Library
import io.github.vronnblom.recipes.Shown
import io.github.vronnblom.recipes.chosen
import io.github.vronnblom.recipes.rules.Answer
import io.github.vronnblom.recipes.rules.Linked
import io.github.vronnblom.recipes.rules.Search
import io.github.vronnblom.recipes.rules.ShoppingList
import io.github.vronnblom.recipes.rules.Timers
import io.github.vronnblom.recipes.rules.drop
import io.github.vronnblom.recipes.rules.linkAnswer
import io.github.vronnblom.recipes.rules.linkIn
import io.github.vronnblom.recipes.rules.parse
import io.github.vronnblom.recipes.rules.parseTimers
import io.github.vronnblom.recipes.rules.pick
import io.github.vronnblom.recipes.rules.same
import io.github.vronnblom.recipes.rules.servingsOf
import io.github.vronnblom.recipes.rules.startTimer
import io.github.vronnblom.recipes.rules.stopTimer
import io.github.vronnblom.recipes.rules.stringify
import io.github.vronnblom.recipes.rules.stringifyTimers
import io.github.vronnblom.recipes.rules.tagsOnly
import io.github.vronnblom.recipes.rules.tidy
import kotlinx.coroutines.delay

// The whole application: which screens are open, in which language, what the reader searches
// the index for, their shopping list and their timers. Everything it shows comes from the packed
// data, and what it is given here is all it knows of the phone. What a list is, what a link does
// to one, and when a timer is up are the rules' (rules/ShoppingList.kt, rules/Link.kt,
// rules/Timers.kt): nothing here decides any of them.

/** Loads a recipe's photo by the recipe's slug and the photo's file name, or gives null for a file that is no picture. */
typealias Photos = suspend (slug: String, name: String) -> ImageBitmap?

/** What a test finds the number of picked recipes by, beside the bar's way to the shopping list. */
const val LIST_COUNT_TAG = "list-count"

private const val INDEX = "index"
private const val LIST = "list"
private const val LICENCES = "licences"
private const val FIGURES = "figures"
private const val RECIPE = "recipe:"

/**
 * @param phone the phone's languages, the reader's first choice first, as `sv-FI`
 * @param packed the libraries that the application packs, a line for each as `group:name:version`
 * @param licence the text of the licence they are under
 * @param browse opens an address in the phone's browser. The application loads nothing from it.
 * @param shared the text that another application shared with this one, or null: Android's share
 * menu gave it. It is read once for a link that carries a shopping list.
 * @param copied what the reader last copied on the phone, as text, or null
 * @param copy copies a text for the reader to paste elsewhere, and says whether the phone took it
 * @param visits how many times the kept list is to be read anew: the window came to the front, or
 * the widget or another window of the application changed the list meanwhile.
 * @param atList whether the window was started for the shopping list, by the heading of the widget
 * @param asked how many times the widget's heading asked for the shopping list while the window was
 * open. The list is shown for each.
 * @param clock the phone's clock, in milliseconds. A timer ends by it (rules/Timers.kt).
 * @param canRing whether the phone lets the application show a notification. A timer rings by one.
 * @param askToRing asks the reader to let it, where a phone asks. The window comes back to the
 * front with the answer, which [visits] counts.
 */
@Composable
fun App(
    library: Library,
    kept: Kept,
    phone: List<String>,
    photos: Photos,
    packed: String,
    licence: String,
    browse: (String) -> Unit,
    shared: String? = null,
    copied: () -> String? = { null },
    copy: (String) -> Boolean = { false },
    visits: Int = 0,
    atList: Boolean = false,
    asked: Int = 0,
    clock: () -> Long = System::currentTimeMillis,
    canRing: () -> Boolean = { true },
    askToRing: () -> Unit = {},
) {
    // A choice is kept on the phone. Until a reader makes one, the phone's languages decide,
    // each time anew: a reader who changes the phone's language gets the application in it.
    var choice by remember { mutableStateOf(kept.language) }
    val language = chosen(choice, phone, library.languages.map { it.code })
    val shown = remember(language) { library.shown(language) }
    // What the reader searches the index for. It lasts as long as this visit to the application:
    // it is no choice of the reader's, and is not kept on the phone as the language is.
    var search by rememberSaveable(stateSaver = SearchSaver) { mutableStateOf(Search()) }
    val choose = { code: String ->
        if (code != language) {
            // Another language keeps what the rule says: the site's language switcher carries the same.
            search = tagsOnly(search)
        }
        kept.language = code
        choice = code
    }

    // The reader's shopping list (ADR 0021). It is kept on the phone as the site's stored list is
    // kept in a browser, and every change is written there at once.
    var list by remember(visits) { mutableStateOf(parse(kept.list)) }
    val change = { next: ShoppingList ->
        kept.list = stringify(next)
        list = next
    }

    // The reader's timers (ADR 0021). They are kept on the phone, and whoever keeps them there sets
    // the phone's alarms by them (TimerBell.kt): a timer rings with the application closed.
    var timers by remember(visits) { mutableStateOf(parseTimers(kept.timers)) }
    val keep = { next: Timers ->
        kept.timers = stringifyTimers(next)
        timers = next
    }
    // What the clock says, for what is left of each timer. It is read each second while a timer
    // is kept, and not at all otherwise. The screens are handed a way to ask for it, so that a new
    // second draws the parts that show a clock anew, and nothing else.
    var now by remember { mutableLongStateOf(clock()) }
    val asNow = { now }
    val counting = timers.running.isNotEmpty()
    LaunchedEffect(counting, visits) {
        while (counting) {
            now = clock()
            delay(1000)
        }
    }
    // Without a notification no timer rings, and the reader is told so above the timers. It is
    // asked for when a timer is started, and looked at again when the window comes back.
    val silent = remember(visits, counting) { counting && !canRing() }
    val startTimerAt = { slug: String, step: Int, time: Int, minutes: Int ->
        now = clock()
        keep(startTimer(timers, slug, step, time, minutes, now))
        if (!canRing()) {
            askToRing()
        }
    }

    // The screens that are open, the one in view last. The arrow and the phone's Back close it.
    // A text that was shared with the application is an errand to the shopping list, and so is a
    // press on the heading of the widget.
    var open by rememberSaveable(stateSaver = ScreensSaver) { mutableStateOf(if (shared == null && !atList) listOf(INDEX) else listOf(INDEX, LIST)) }
    val screen = open.last()
    // What a screen holds is kept while it is open under another: a recipe's servings, while a reader
    // looks at the ingredients' figures. Closing a screen forgets it, so a recipe opens at its own servings each time,
    // or at the list's while it is picked.
    val holder = rememberSaveableStateHolder()
    // Shows a screen: a new one over the others, or the one that is already open under them, with
    // those above it closed. So no screen is open twice, and each has one place to keep what it holds.
    val show = { name: String ->
        val at = open.indexOf(name)
        if (at == -1) {
            open = open + name
        } else {
            open.drop(at + 1).forEach(holder::removeState)
            open = open.take(at + 1)
        }
    }

    // What a link did (ADR 0021): the notice that says so, and the link's list while the reader
    // chooses between it and their own. Both last over a turn of the phone, as the open screens do.
    var notice by rememberSaveable { mutableStateOf<LinkNotice?>(null) }
    var linked by rememberSaveable(stateSaver = ListSaver) { mutableStateOf<ShoppingList?>(null) }
    // A text is read for a link as the site's page reads its address. A link that is read while
    // another is undecided takes its place. It is read on the list's screen, where the answer shows.
    val read = { text: String? ->
        linked = null
        notice = when (val found = text?.let(::linkIn)) {
            null -> LinkNotice.NONE
            is Linked.Refused -> LinkNotice.UNREADABLE
            is Linked.Read -> when (linkAnswer(shown.list, list, found.list)) {
                Answer.EMPTY -> LinkNotice.EMPTY
                Answer.TAKE -> {
                    change(found.list)
                    null
                }
                Answer.ASK -> {
                    linked = found.list
                    LinkNotice.FOUND
                }
            }
        }
    }
    // The widget's heading asks an open window for the list. A window that Android makes anew, as
    // for a turn of the phone, counts from nothing again, and its screens are as they were.
    LaunchedEffect(asked) {
        if (asked > 0) {
            show(LIST)
        }
    }
    // The shared text is read once: a turn of the phone hands the same text over again.
    var answered by rememberSaveable { mutableStateOf(false) }
    LaunchedEffect(Unit) {
        if (shared != null && !answered) {
            answered = true
            read(shared)
        }
    }
    val close = {
        holder.removeState(screen)
        // A notice that asks nothing is read by then. The question of a link waits for its answer.
        if (screen == LIST && notice != LinkNotice.FOUND) {
            notice = null
        }
        open = open.dropLast(1).ifEmpty { listOf(INDEX) }
    }
    // Picks a recipe for the servings it is given, or sets the servings of a picked one.
    val pickRecipe = { slug: String, servings: Int -> change(pick(list, slug, servings)) }
    val dropRecipe = { slug: String -> change(drop(list, slug)) }
    // The index stays where a reader left it while they read a recipe. Another language has another
    // order, and a tag of a recipe leads to the top of the index narrowed by it.
    var fromTop by rememberSaveable { mutableIntStateOf(0) }
    val index = rememberSaveable(language, fromTop, saver = LazyListState.Saver) { LazyListState() }
    val recipe = if (screen.startsWith(RECIPE)) shown.recipe(screen.removePrefix(RECIPE)) else null
    BackHandler(enabled = open.size > 1, onBack = close)

    RecipesTheme {
        val back = if (open.size > 1) close else null
        val timersBar = @Composable {
            TimersBar(shown, timers, asNow, silent, onRecipe = { show(RECIPE + it) }, onStop = { keep(stopTimer(timers, it)) })
        }
        Screen(shown, library.languages, choose, back, picked = list.recipes.size, onList = { show(LIST) }, timers = timersBar) {
            holder.SaveableStateProvider(screen) {
                when {
                    recipe != null -> RecipeScreen(
                        shown, recipe, photos, browse,
                        picked = servingsOf(list, recipe.slug),
                        onPick = { servings -> pickRecipe(recipe.slug, servings) },
                        onDrop = { dropRecipe(recipe.slug) },
                        onTag = { tag ->
                            open.forEach(holder::removeState)
                            open = listOf(INDEX)
                            search = Search(tags = listOf(tag))
                            fromTop++
                        },
                        onFigures = { open = open + FIGURES },
                        timers = timers,
                        now = asNow,
                        onStart = { step, time, minutes -> startTimerAt(recipe.slug, step, time, minutes) },
                        onStop = { keep(stopTimer(timers, it)) },
                    )
                    screen == FIGURES -> FiguresScreen(shown, browse)
                    screen == LIST -> {
                        // What the list no longer holds goes first, as on the site's page: a recipe
                        // or a store that the data lacks, and a mark for an ingredient that no picked
                        // recipe uses. The cross beside an item relies on it (rules/AddedUp.kt).
                        val tidied = remember(list, shown) { tidy(list, shown.list) }
                        SideEffect {
                            if (!same(tidied, list)) {
                                change(tidied)
                            }
                        }
                        ListScreen(
                            shown, tidied, notice,
                            onChange = change,
                            onRecipe = { show(RECIPE + it) },
                            onBrowse = {
                                open.forEach(holder::removeState)
                                notice = null
                                open = listOf(INDEX)
                            },
                            onUse = {
                                linked?.let(change)
                                linked = null
                                notice = null
                            },
                            onKeep = {
                                linked = null
                                notice = null
                            },
                            onRead = { read(copied()) },
                            copy = copy,
                            browse = browse,
                        )
                    }
                    screen == LICENCES -> LicencesScreen(shown, packed, licence, browse)
                    else -> IndexScreen(
                        shown, photos, index, search, list,
                        onPick = { picked -> if (servingsOf(list, picked.slug) == null) pickRecipe(picked.slug, picked.servings) else dropRecipe(picked.slug) },
                        onSearch = { search = it },
                        onRecipe = { open = open + (RECIPE + it) },
                        onFigures = { open = open + FIGURES },
                        onLicences = { open = open + LICENCES },
                    )
                }
            }
        }
    }
}

// A search as a list of texts: the words, then the chosen tags.
private val SearchSaver = listSaver<Search, String>(save = { listOf(it.query) + it.tags }, restore = { Search(it.first(), it.drop(1)) })

private val ScreensSaver = listSaver<List<String>, String>(save = { it.toList() }, restore = { it })

// A list as the rules store one, and an empty text for none: a link's list has only what a stored list holds.
private val ListSaver = Saver<ShoppingList?, String>(save = { it?.let(::stringify).orEmpty() }, restore = { it.ifEmpty { null }?.let(::parse) })

/**
 * A screen under the bar that every screen has: the way back, the site's title, the way to the
 * shopping list with the number of picked recipes, and the choice of a language. The reader's
 * timers stand between the bar and the screen, on every screen, while there is one.
 */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun Screen(
    shown: Shown,
    languages: List<Language>,
    choose: (String) -> Unit,
    back: (() -> Unit)?,
    picked: Int,
    onList: () -> Unit,
    timers: @Composable () -> Unit,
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
                actions = {
                    ListButton(shown, picked, onList)
                    LanguageMenu(shown, languages, choose)
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = colours.paper,
                    scrolledContainerColor = colours.paper,
                    titleContentColor = colours.ink,
                    navigationIconContentColor = colours.ink,
                    actionIconContentColor = colours.ink,
                ),
            )
        },
    ) { inner ->
        // The keyboard of the search covers the foot of the window. The screen ends above it, so
        // that a reader can scroll to every card while they type.
        Column(Modifier.padding(inner).consumeWindowInsets(inner).imePadding()) {
            timers()
            Box(Modifier.weight(1f)) { content() }
        }
    }
}

/**
 * The way to the shopping list, as the link in the header of the site's pages: a basket, and the
 * number of recipes picked while there is one.
 */
@Composable
private fun ListButton(shown: Shown, picked: Int, onClick: () -> Unit) {
    val colours = LocalColours.current
    // No IconButton: it cuts what it holds to a circle, and the number stands on the basket's corner.
    Box(
        Modifier.size(48.dp)
            .clickable(interactionSource = remember { MutableInteractionSource() }, indication = ripple(bounded = false, radius = 20.dp), role = Role.Button, onClick = onClick)
            .semantics { contentDescription = shown.text("list_title") },
        contentAlignment = Alignment.Center,
    ) {
        Icon(Basket, contentDescription = null, tint = colours.ink)
        if (picked > 0) {
            Box(
                Modifier.align(Alignment.TopEnd).padding(top = 4.dp, end = 2.dp).defaultMinSize(minWidth = 18.dp).height(18.dp)
                    .background(colours.accent, Pill).padding(horizontal = 5.dp),
                contentAlignment = Alignment.Center,
            ) {
                Text("$picked", color = colours.accentInk, fontSize = 12.sp, lineHeight = 14.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.testTag(LIST_COUNT_TAG))
            }
        }
    }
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

// A basket, drawn here for the same reason.
private val Basket: ImageVector = ImageVector.Builder(
    name = "basket", defaultWidth = 24.dp, defaultHeight = 24.dp, viewportWidth = 24f, viewportHeight = 24f,
).apply {
    path(
        stroke = SolidColor(androidx.compose.ui.graphics.Color.Black),
        strokeLineWidth = 2f,
        strokeLineCap = StrokeCap.Round,
        strokeLineJoin = StrokeJoin.Round,
    ) {
        // The rim, the body under it, and the handle over it.
        moveTo(3f, 10f)
        lineTo(21f, 10f)
        moveTo(5f, 10f)
        lineTo(6.5f, 20f)
        lineTo(17.5f, 20f)
        lineTo(19f, 10f)
        moveTo(8f, 10f)
        lineTo(12f, 4f)
        lineTo(16f, 10f)
    }
}.build()
