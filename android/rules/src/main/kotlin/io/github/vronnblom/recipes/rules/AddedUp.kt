package io.github.vronnblom.recipes.rules

import kotlin.math.ceil

// Adding up: what a reader sees of a list, from the data file. It is addUp() and tidy() of
// site/static/shopping-list.js written again (ADR 0021). docs/components/shopping-list.md is the
// home of each rule, and tests/list-added-up.json and tests/list-tidied.json hold both to the
// same cases. The arithmetic is the site's, in doubles and in the same order, or a sum would
// differ in its last digit.

data class PickedRecipe(val slug: String, val title: String, val servings: Int)

/** An item to buy. It has a shelf only in the walk of a chosen store. */
data class Item(val id: String, val name: String, val amount: String, val ticked: Boolean, val shelf: String?)

data class SectionItems(val id: String, val name: String, val items: List<Item>)

/** What is under the list, with a button that adds it: an ingredient, or the lines of one that a recipe leaves off. */
data class LeftOff(val id: String, val name: String, val amount: String, val staple: Boolean)

/**
 * What a screen says of the chosen store: its name, the day its shelves were last checked whole,
 * and where they come from. A store whose shelves are from its own site has the site's address,
 * and the words its terms ask it to be named by where they ask for any (RF-36).
 */
data class NamedStore(
    val id: String,
    val name: String,
    val checked: String,
    val from: String,
    val address: String?,
    val credit: String?,
)

/**
 * The list a reader sees: the picked recipes, the items to buy, and what is left off.
 *
 * With a store chosen (ADR 0020), `store` names it, and `walk` holds the items that have a shelf
 * there, each with its shelf: one run in the order of the store's walk, the items of one shelf by
 * name. `sections` then holds the items with no shelf there, by store section in the order of the
 * shop (RF-4). With no store chosen, `store` is null, `walk` is empty and every item is in
 * `sections`. Nothing else differs: what is on the list and what is left off are decided by
 * ingredient, before any store is looked at.
 */
data class AddedUp(
    val recipes: List<PickedRecipe>,
    val store: NamedStore?,
    val walk: List<Item>,
    val sections: List<SectionItems>,
    val off: List<LeftOff>,
)

/** The sum of one ingredient in one dimension, in that dimension's base unit, with the unit it is shown in. */
private class Sum(val dimension: String, var base: Double, var unit: String)

/**
 * What the picked recipes use of one ingredient, as three sets of sums: `all` for every line,
 * `needed` for the lines every cook needs, and `extra` for the lines a recipe leaves off the list
 * (ADR 0016). hasNeeded and hasExtra say whether there is a line of the kind, because a line with
 * no quantity has no sum.
 */
private class Total(val id: String) {
    val all = mutableListOf<Sum>()
    val needed = mutableListOf<Sum>()
    val extra = mutableListOf<Sum>()
    var hasNeeded = false
    var hasExtra = false
}

private fun addTo(sums: MutableList<Sum>, data: DataFile, quantity: Double, id: String, unit: Measure, scale: Double) {
    // Quantities add up within a dimension and are never converted between two (RF-20):
    // 2 tbsp and 50 g of butter stay two amounts.
    val sum = sums.firstOrNull { it.dimension == unit.dimension } ?: Sum(unit.dimension, 0.0, id).also(sums::add)
    sum.base += quantity * unit.factor * scale
    // Written in two units, the sum is shown in the larger: 2.5 dl and 1 tbsp are 2.65 dl, not 17.67 tbsp.
    if (unit.factor > data.units.getValue(sum.unit).factor) {
        sum.unit = id
    }
}

/** The totals of every ingredient that a picked recipe uses, in the order the recipes first name them. */
private fun totals(data: DataFile, list: ShoppingList): List<Total> {
    val byId = LinkedHashMap<String, Total>()
    for (picked in list.recipes) {
        // A recipe that the data does not have is no longer on the site.
        val recipe = data.recipes[picked.slug] ?: continue
        val scale = picked.servings / recipe.servings
        for (line in recipe.lines) {
            if (line.id !in data.ingredients) {
                continue
            }
            val total = byId.getOrPut(line.id) { Total(line.id) }
            if (line.off) total.hasExtra = true else total.hasNeeded = true
            // To taste, or to serve: the name alone (RF-15).
            val quantity = line.quantity ?: continue
            val unit = line.unit?.let(data.units::get) ?: continue
            addTo(total.all, data, quantity, line.unit, unit, scale)
            addTo(if (line.off) total.extra else total.needed, data, quantity, line.unit, unit, scale)
        }
    }
    return byId.values.toList()
}

/** The amounts of one ingredient as a reader sees them: "2 tbsp + 50 g". */
private fun amountText(data: DataFile, sums: List<Sum>): String = sums.joinToString(" + ") { sum ->
    val unit = data.units.getValue(sum.unit)
    // The unit the language shows this one as, by the two factors (RF-20).
    val shown = unit.showAs?.let(data.units::get) ?: unit
    var quantity = sum.base / shown.factor
    if (sum.dimension == "count") {
        // A shop sells whole pieces: 3.67 onions are 4. The small step back keeps a sum that is 4
        // but for the arithmetic from becoming 5.
        quantity = ceil(quantity - 1e-9)
    }
    number(quantity, data.decimalMark) + " " + shown.label
}

/** The store a list names, as the data file has it, or null: for no store, and for one the site does not have. */
private fun storeOf(data: DataFile, list: ShoppingList): Store? = list.store?.let { id -> data.stores.firstOrNull { it.id == id } }

/** By name in the language's order, and two of one name by their ids. */
private fun <T> byName(data: DataFile, name: (T) -> String, id: (T) -> String): Comparator<T> =
    Comparator.comparing(name, nameOrder(data.language)).thenComparing(id)

/**
 * Adds a list up. Under the list, each with a button that adds it (ADR 0008, ADR 0016):
 *  - an ingredient the reader removed, whole;
 *  - a staple the reader has not added, whole;
 *  - the lines a recipe leaves off, of an ingredient the reader has not added. What the recipes
 *    need of that ingredient is on the list meanwhile, so it can be in both places. Once added it
 *    is on the list whole, as one line.
 */
fun addUp(data: DataFile, list: ShoppingList): AddedUp {
    val store = storeOf(data, list)
    val walk = mutableListOf<Pair<Int, Item>>()
    val bySection = HashMap<String, MutableList<Item>>()
    val off = mutableListOf<LeftOff>()
    for (total in totals(data, list)) {
        val ingredient = data.ingredients.getValue(total.id)
        fun leaveOff(sums: List<Sum>) {
            off += LeftOff(total.id, ingredient.name, amountText(data, sums), ingredient.staple)
        }
        fun putOnList(sums: List<Sum>) {
            // Where the ingredient stands in the walk, or -1: it has no shelf in the store, or one
            // that the walk does not list, which the recipe check refuses (RF-38).
            val place = store?.shelves?.get(total.id)?.let(store.walk::indexOf) ?: -1
            val item = Item(total.id, ingredient.name, amountText(data, sums), total.id in list.ticked, store?.walk?.getOrNull(place))
            if (place == -1) bySection.getOrPut(ingredient.section, ::mutableListOf) += item else walk += place to item
        }
        val added = total.id in list.added
        when {
            total.id in list.removed || (ingredient.staple && !added) -> leaveOff(total.all)
            added || !total.hasExtra -> putOnList(total.all)
            else -> {
                if (total.hasNeeded) {
                    putOnList(total.needed)
                }
                leaveOff(total.extra)
            }
        }
    }
    val items = byName<Item>(data, Item::name, Item::id)
    return AddedUp(
        recipes = list.recipes.mapNotNull { picked -> data.recipes[picked.slug]?.let { PickedRecipe(picked.slug, it.title, picked.servings) } },
        store = store?.let { NamedStore(it.id, it.name, it.checked, it.from, it.address, it.credit) },
        // The order of the walk is the store's own list, and never the labels': B4 and 12 sort no
        // way a shopper walks.
        walk = walk.sortedWith(Comparator.comparing<Pair<Int, Item>, Int> { it.first }.thenComparing({ it.second }, items)).map { it.second },
        sections = data.sections.mapNotNull { section -> bySection[section.id]?.let { SectionItems(section.id, section.name, it.sortedWith(items)) } },
        off = off.sortedWith(byName(data, LeftOff::name, LeftOff::id)),
    )
}

/**
 * The list without what it no longer holds: a recipe the site has dropped, and a tick, a removal
 * or an addition for an ingredient that no picked recipe uses. Without this, a tick would come
 * back with the next recipe that uses the ingredient. An addition is also dropped when it adds
 * nothing: the ingredient is no staple, and no picked recipe leaves a line of it off. remove()
 * relies on that. A store the site no longer has is dropped too, and the list then has no store
 * chosen (ADR 0020).
 */
fun tidy(list: ShoppingList, data: DataFile): ShoppingList {
    val recipes = list.recipes.filter { it.slug in data.recipes }
    val used = totals(data, list.copy(recipes = recipes)).associateBy { it.id }
    return ShoppingList(
        recipes = recipes,
        added = list.added.filter { id -> used[id]?.let { data.ingredients.getValue(id).staple || it.hasExtra } ?: false },
        removed = list.removed.filter { it in used },
        ticked = list.ticked.filter { it in used },
        store = storeOf(data, list)?.id,
    )
}
