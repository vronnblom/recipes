# 014. Settle how a recipe counts a tin, a packet or a tub

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-22

A source often gives an amount as a tin, a packet or a tub, with no size. The `add-recipe` skill says that an ingredient counted in pieces is named for the piece, and no more. So the first recipes went two ways. `tacopaj` has `creme-fraiche` as 200 g, after the skill asked how large the tub is. `chili-con-carne` has `crushed-tomatoes-tin` and `baked-beans-tin`, and `tacopaj` has `taco-seasoning-packet`, each counted in pieces with no size.

Both pass the recipe check. The trouble comes with the next recipe: one that asks for 400 g of crushed tomatoes needs a second catalogue entry for what a shop sells as the same thing, and the [shopping list](../../components/shopping-list.md) then shows two lines. A count of tins also says nothing about their size, which differs between shops and countries.

**What would close it:** the skill, `.claude/skills/add-recipe/SKILL.md`, says which of the two a recipe uses and when the skill asks for the size, and [Add a recipe](../../guides/add-a-recipe.md) says the same for a recipe added by hand. The catalogue entries and recipes that go the other way are changed to match, or the item says why they stay. An id that a published recipe uses is never renamed (RF-2), so a changed entry is a new id. There is no test: the recipe check can't tell a tin from a tomato.
