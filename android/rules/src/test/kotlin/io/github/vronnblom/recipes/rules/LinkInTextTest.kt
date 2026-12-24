package io.github.vronnblom.recipes.rules

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull

/**
 * The list of a link in a text that a reader copied or shared: linkIn(). The site has no such
 * rule, because a browser hands its script the fragment of an address alone. So no table of the
 * site's holds it, and the cases are here. What a fragment holds is fromFragment()'s to say, which
 * tests/list-links.json holds.
 */
class LinkInTextTest {
    private val pancakes = ShoppingList(recipes = listOf(Picked("pannkakor", 4)), ticked = listOf("egg"), store = "corner-shop")
    private val fragment = toFragment(pancakes)
    private val link = "https://example.org/recipes/sv/shopping-list.html#$fragment"

    @Test
    fun `a link alone is read`() {
        assertEquals(Linked.Read(pancakes), linkIn(link))
        // An address of any page, host or language: the fragment is the list.
        assertEquals(Linked.Read(pancakes), linkIn("http://localhost:8000/en/shopping-list.html#$fragment"))
        assertEquals(Linked.Read(pancakes), linkIn("shopping-list.html#$fragment"))
        assertEquals(Linked.Read(pancakes), linkIn("#$fragment"))
    }

    @Test
    fun `a link with words around it is read, as a message that is shared whole has it`() {
        assertEquals(Linked.Read(pancakes), linkIn("Here is the list:\n$link\nSee you at six"))
        assertEquals(Linked.Read(pancakes), linkIn("  $link  "))
        assertEquals(Linked.Read(pancakes), linkIn("List\u00a0$link\u00a0thanks"))
        assertEquals(Linked.Read(pancakes), linkIn("List\t$link\r\n"))
    }

    @Test
    fun `a word with a # that holds no list is passed over`() {
        assertEquals(Linked.Read(pancakes), linkIn("#shopping for Saturday $link"))
        assertEquals(Linked.Read(pancakes), linkIn("https://example.org/page#top and $link"))
    }

    @Test
    fun `the first link that holds a list is the one that is read`() {
        val other = ShoppingList(recipes = listOf(Picked("artsoppa", 6)))
        assertEquals(Linked.Read(pancakes), linkIn("$link https://example.org/sv/shopping-list.html#${toFragment(other)}"))
        // One that can't be read is a link with a list all the same, and is not passed over for a later one.
        assertEquals(Linked.Refused(Refusal.VERSION), linkIn("https://example.org/#list=99&r=artsoppa.6 $link"))
    }

    @Test
    fun `a link that can't be read is refused as its fragment is`() {
        assertEquals(Linked.Refused(Refusal.VERSION), linkIn("https://example.org/sv/shopping-list.html#list=99&r=pannkakor.4"))
        assertEquals(Linked.Refused(Refusal.FORMAT), linkIn("https://example.org/sv/shopping-list.html#list=$LIST_VERSION&r=pannkakor"))
        // A full stop that a sentence ends with is part of the word, and so of the last id.
        assertEquals(Linked.Refused(Refusal.FORMAT), linkIn("Open $link."))
    }

    @Test
    fun `a link is read from its first #`() {
        assertEquals(fromFragment("$fragment#more"), linkIn("https://example.org/sv/shopping-list.html#$fragment#more"))
        assertEquals(Linked.Refused(Refusal.FORMAT), linkIn("https://example.org/sv/shopping-list.html#$fragment#more"))
    }

    @Test
    fun `a text with no link to a list holds none`() {
        assertNull(linkIn(""))
        assertNull(linkIn("   \n"))
        assertNull(linkIn("milk, eggs, flour"))
        assertNull(linkIn("https://example.org/recipes/sv/shopping-list.html"))
        assertNull(linkIn("https://example.org/recipes/sv/shopping-list.html#"))
        assertNull(linkIn("https://example.org/recipes/sv/#search=soppa"))
        // A fragment with no # before it is no link: nothing says where the address ends.
        assertNull(linkIn(fragment))
        // A list that is cut in two by a space is two words, and the first of them is the link.
        assertEquals(Linked.Read(ShoppingList(recipes = listOf(Picked("pannkakor", 4)))), linkIn("https://example.org/#list=$LIST_VERSION&r=pannkakor.4 &t=egg"))
    }

    @Test
    fun `an empty list is a list`() {
        assertEquals(Linked.Read(ShoppingList()), linkIn("https://example.org/sv/shopping-list.html#list=$LIST_VERSION"))
    }
}
