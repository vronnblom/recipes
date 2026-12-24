package io.github.vronnblom.recipes.rules

// The shopping list, without a screen: what a list is and what a reader does to it. It is
// site/static/shopping-list.js written again (ADR 0021): docs/components/shopping-list.md is the
// home of each rule, and tests/list-changes.json holds both to the same cases.

/**
 * The version of the stored list and of the link: VERSION of the site's script. The two rise
 * together, or the application refuses every link from a browser (ADR 0021).
 */
const val LIST_VERSION = 3

/** A recipe a reader picked, with the servings they cook it for. */
data class Picked(val slug: String, val servings: Int)

/**
 * A reader's shopping list, as the stored list holds it: the recipes they picked, the ingredients
 * they added, removed and ticked off, and the store they chose, each by its id. It holds no name,
 * no amount and no shelf: those come from the data file each time. A new list is ShoppingList().
 */
data class ShoppingList(
    val recipes: List<Picked> = emptyList(),
    val added: List<String> = emptyList(),
    val removed: List<String> = emptyList(),
    val ticked: List<String> = emptyList(),
    val store: String? = null,
)

// The form of a slug and of a catalogue id (RF-2, RF-8). Nothing else is read from a link or from
// what is stored, so neither can carry anything but a name of a recipe, an ingredient or a store.
private val ID = Regex("[a-z0-9]+(?:-[a-z0-9]+)*")

/** Whether a text has the form of a slug and of a catalogue id. */
fun isId(text: String): Boolean = ID.matches(text)

/** A store is named by its catalogue id, and null is none. Anything else is none too. */
fun storeId(value: String?): String? = value?.takeIf(::isId)

// Every change starts from the list as it may be stored: with a store that is an id, or none.
private fun ShoppingList.asStored(): ShoppingList = copy(store = storeId(store))

/** Servings are a whole number from 1 to MAX_SERVINGS, whatever is asked for. A half is rounded up. */
fun wholeServings(value: Double): Int {
    // Math.round() gives 0 for what is no number, and the largest whole number it has for more.
    val servings = Math.round(value)
    return if (servings < 1) 1 else minOf(servings, MAX_SERVINGS.toLong()).toInt()
}

/** The servings a recipe is picked for, or null: it is not on the list. */
fun servingsOf(list: ShoppingList, slug: String): Int? = list.recipes.firstOrNull { it.slug == slug }?.servings

// Changes. Each returns a new list and leaves the one it was given alone.

/** Picks a recipe, or sets the servings of one that is picked: it keeps its place among the recipes. */
fun pick(list: ShoppingList, slug: String, servings: Number): ShoppingList {
    val picked = Picked(slug, wholeServings(servings.toDouble()))
    val recipes = if (servingsOf(list, slug) == null) list.recipes + picked else list.recipes.map { if (it.slug == slug) picked else it }
    return list.asStored().copy(recipes = recipes)
}

/** Takes a recipe off the list. */
fun drop(list: ShoppingList, slug: String): ShoppingList =
    list.asStored().copy(recipes = list.recipes.filter { it.slug != slug })

/** Ticks an item off, or takes its tick away. */
fun tick(list: ShoppingList, id: String, on: Boolean): ShoppingList =
    list.asStored().copy(ticked = if (on) list.ticked.with(id) else list.ticked - id)

/**
 * The cross beside an item. It first takes back what the reader added: a staple, or the lines a
 * recipe leaves off, goes back under the list, and what the recipes need of the ingredient stays.
 * Only then does it remove the ingredient, all of it. tidy() keeps what was added to the ids that
 * add something, so the cross never seems to do nothing.
 */
fun remove(list: ShoppingList, id: String): ShoppingList =
    if (id in list.added) list.asStored().copy(added = list.added - id) else list.asStored().copy(removed = list.removed.with(id))

/**
 * Puts an ingredient on the list, all of it: a staple, one with lines that are left off, or one
 * the reader removed. tidy() forgets the id again when the ingredient is none of the first two.
 */
fun putOn(list: ShoppingList, id: String): ShoppingList =
    list.asStored().copy(removed = list.removed - id, added = list.added.with(id))

/** Chooses the store the list follows, by its id (ADR 0020). null, or anything that is no id, chooses none. */
fun chooseStore(list: ShoppingList, id: String?): ShoppingList = list.copy(store = storeId(id))

/** A list with no recipe has nothing to buy, whatever store it names. */
fun isEmpty(list: ShoppingList): Boolean = list.recipes.isEmpty()

private fun List<String>.with(id: String): List<String> = if (id in this) this else this + id
