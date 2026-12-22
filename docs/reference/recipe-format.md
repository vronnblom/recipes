# Recipe format

**Status: Stable.**

The files that hold the recipes: the site settings, the catalogue and one recipe file per recipe. Everything that reads or writes a recipe relies on this contract. [ADR 0007](../adr/0007-one-recipe-file-holds-every-language-ingredients-have.md) decided the shape, and this page is the home of the exact fields. The [recipe checker](../components/recipe-checker.md) fails on a file that breaks a requirement, and its message ends with the requirement's id. A requirement it can't check says so.

## Terms

The other words are in the [glossary](../glossary.md).

- **Text:** something a reader sees, written once for each site language. In a file it is a table with one key per language code.
- **Fact:** a value with no language, such as a quantity. It is written once.
- **Dimension:** what a unit measures: `volume`, `mass` or `count`.
- **Original language:** the site language a recipe was first written in. The other languages are translations of it.

## Files

```text
site.toml                     the settings
catalogue/sections.toml       the store sections, in the order of a shop
catalogue/tags.toml           the tags
catalogue/units.toml          the units
catalogue/ingredients.toml    the ingredient catalogue
recipes/<slug>/recipe.toml    one recipe file
recipes/<slug>/<photo>        the photos that recipe lists
```

- **RF-17.** Each of these files except a photo MUST be valid TOML in UTF-8. It MUST NOT hold a key in a place where this page does not name one. The settings file and the four catalogue files MUST exist.

## Settings

`site.toml` holds the settings that the recipes and the site depend on.

| Key | Needed | Holds |
|---|---|---|
| `languages` | yes | The site languages, as a list of language codes. The site offers them in this order, and the first is the one a reader gets whose browser asks for none of them. |
| `address` | no | The address the site is published at, such as `https://vronnblom.github.io/recipes/` |
| `photos.max_kb` | yes | The largest photo a recipe may list, in kilobytes |

- **RF-1.** `languages` MUST list at least one code. A code MUST be two or three lower-case letters, and MUST NOT appear twice.
- **RF-22.** `address`, where it is set, MUST be one address that starts with `https://` and ends with `/`, with no query, no fragment and no space in it. The site builds from it what needs a full address: the links between a page's languages, what a search engine or a shared link reads ([build script](../components/build-script.md#what-a-search-engine-reads)), and [the page for an address that does not exist](../components/build-script.md#the-page-for-an-address-that-does-not-exist). Without it the site is built without those.

## Ids and texts

- **RF-2.** A catalogue id MUST be lower-case ASCII: letters and digits, in words joined by single hyphens, such as `wheat-flour`. An id MUST NOT be renamed or reused, because recipes and saved shopping lists name it. The checker checks the form. It can't see a rename.
- **RF-3.** A text MUST have an entry for every site language, and for no other language. An entry MUST NOT be empty.

## The catalogue

Each catalogue file holds one table per entry, under the entry's id.

| File | An entry has | It may have |
|---|---|---|
| `sections.toml` | `name`, a text | — |
| `tags.toml` | `name`, a text | — |
| `units.toml` | `dimension`, `factor`, and `label`, a text | `show_as` |
| `ingredients.toml` | `name`, a text, and `section` | `staple` |

- **RF-4.** A store section and a tag MUST each have a `name`. The order of `sections.toml` is the order the shopping list shows the sections in.
- **RF-5.** An ingredient MUST have a `name`, and a `section` that `sections.toml` defines. `staple` MUST be `true` or `false`. Without it the ingredient is not a staple.
- **RF-6.** A unit MUST have a `dimension`, a `factor` and a `label`. The `dimension` MUST be `volume`, `mass` or `count`. The `factor` MUST be a number above zero: the size of the unit in millilitres for volume, in grams for mass, and in pieces for count.
- **RF-7.** A unit MAY have `show_as`: a table from a language code to the id of the unit that language shows it as. The code MUST be a site language. The unit MUST be in `units.toml` and MUST have the same dimension.

An ingredient's name is written as it stands at the head of a line, with no amount in front of it (RF-18). Russian and Finnish change a noun's form after an amount, and with the name first the catalogue needs one name per language.

### Units

The units a recipe may use. The docs checker fails on a unit in `catalogue/units.toml` that this page does not name. The factors and the labels are in that file.

| Unit | Dimension | What it is |
|---|---|---|
| `ml` | volume | millilitre |
| `tsp` | volume | teaspoon |
| `tbsp` | volume | tablespoon |
| `dl` | volume | decilitre |
| `l` | volume | litre |
| `g` | mass | gram |
| `kg` | mass | kilogram |
| `pcs` | count | pieces |

## The recipe file

| Key | Needed | Holds |
|---|---|---|
| `original_language` | yes | The code of the site language the recipe was first written in |
| `servings` | yes | How many servings the quantities make |
| `active_minutes` | no | The minutes of work |
| `total_minutes` | no | The minutes from start to table, with soaking, resting and oven time |
| `tags` | no | A list of tag ids |
| `photos` | no | A list of file names. The first is the recipe's main photo. |
| `source` | yes | Where the recipe came from, as a table |
| `title` | yes | A text |
| `description` | no | A text: one or two sentences about the dish |
| `groups` | no | A table of the groups the ingredients are listed under, such as a crust and a filling. Some of them may be alternatives that the cook chooses one of (RF-26). |
| `ingredients` | yes | A list of tables, in the order they are used. In a recipe with groups, each group's stand together (RF-23). |
| `steps` | yes | A list of texts, in order |
| `notes` | no | A list of texts: tips, variations, how to store it |

- **RF-8.** The slug is the name of the recipe's folder. It MUST be lower-case ASCII, in the form of RF-2. It SHOULD be the title in the original language, such as `artsoppa` for "Ärtsoppa". It MUST NOT change once the recipe is published, because it is the recipe's address in every language. The checker checks only the form.
- **RF-9.** `recipes/` MUST hold only recipe folders. A recipe's folder MUST hold its `recipe.toml` and the photos that file lists, and nothing else. Anything else would be source material, which is never committed ([ADR 0010](../adr/0010-source-material-is-never-committed-web-recipes-are.md)).
- **RF-10.** `original_language` MUST be a site language. `servings`, `active_minutes` and `total_minutes` MUST be whole numbers above zero. `active_minutes` MUST NOT be more than `total_minutes`.
- **RF-11.** Each tag MUST be an id in `tags.toml`, and MUST NOT appear twice.
- **RF-12.** `source` MUST have a `kind` from the table below, with the fields that kind needs and no others. A field MUST NOT be empty. `url` MUST be one web address that starts with `http://` or `https://` and names a host, with no space in it.

  | `kind` | For | Needs | May have |
  |---|---|---|---|
  | `own` | A recipe of your own | — | — |
  | `person` | A recipe a person gave you | — | `name`, a name they agreed to |
  | `book` | A recipe from a book | `title`, `author` | — |
  | `web` | A recipe from a website | `url` | `title`, the name of the site or the page |

- **RF-13.** A recipe MUST have a `title` and at least one step. The `title`, the `description`, each step and each note MUST be a text.
- **RF-14.** A recipe MUST have at least one ingredient. Each MUST have an `id` that `ingredients.toml` defines. It MUST NOT name the ingredient in any other way.
- **RF-15.** An ingredient MAY have a `quantity` and a `unit`, and MUST have both or neither. The `quantity` MUST be a number above zero. It MUST NOT be so small that a page would show it as `0`: two decimals hold nothing under 0.005 (RF-21). That holds in the unit it is written in and in each unit a language shows it in (RF-20). The `unit` MUST be an id in `units.toml`. An ingredient without them is one you add to taste, or serve with the dish.
- **RF-16.** A photo MUST be a file in the recipe's folder. Its name MUST be lower-case ASCII in the form of RF-2, ending in `.jpg`, `.jpeg`, `.png` or `.webp`. It MUST NOT appear twice, and MUST NOT be larger than `photos.max_kb`, which MUST be a whole number above zero.

- **RF-23.** A recipe MAY have `groups`: one table for each group of ingredients, under a key that names the group in this recipe file only. The key MUST have the form of RF-2. A group MUST have a `heading`, which is a text. It MAY have a `one_of` (RF-26), and MUST NOT have another key. An ingredient MAY have a `group`, which MUST be a key in `groups`. Every group MUST have at least one ingredient. A group's ingredients MUST stand together in the list, and an ingredient with no group MUST come before the first one that has a group. Otherwise a page would show a line under a heading that is not its own.

- **RF-25.** An ingredient MAY have `optional`, which MUST be `true` or `false`. With `true` the cook may leave the ingredient out. Without it the ingredient is needed.
- **RF-26.** A group MAY have `one_of`: the name of a choice, which it shares with other groups of the recipe. The groups that share a name are alternatives, and the cook chooses one of them, such as one of three toppings. The name MUST have the form of RF-2, and names the choice in this recipe file only. At least two groups MUST share a name. They MUST stand together in the list, with no other group between them. Otherwise a page would show a group inside a choice that is not its own.

An ingredient MAY also have a `note`: a text shown after the amount, such as "finely chopped" or "to serve". A group's heading says which part of the dish an ingredient is for, so a note does not repeat it. Neither does a note say that the cook may leave the ingredient out, which `optional` says. A choice between two single ingredients, such as butter or margarine, has no key of its own: one of them is the ingredient, and its note names the other.

## How an ingredient is shown

The recipe checker can't check these. They bind whatever shows an ingredient to a reader, and its tests.

- **RF-18.** An ingredient line MUST show the name first, then the quantity and the unit's label, then the note. Where a line says that the ingredient is optional (RF-27), it MUST say so after the name and before the quantity.
- **RF-19.** A unit's label MUST be an abbreviation that reads the same after any number, such as `dl`. A label that changes with the number would need a second form.
- **RF-20.** Where the unit has `show_as` for the language of the page, the line MUST show the quantity converted into that unit by the two factors. A quantity MUST NOT be converted between two dimensions.
- **RF-21.** A quantity MUST be shown with the decimal mark of the page's language, a comma or a point: `2,5` in Swedish, `2.5` in English. It MUST be rounded to at most two decimals, and one that lies exactly between two MUST be rounded up: 0.625 is `0.63`. It MUST NOT end in a zero after the decimal mark: `2,5`, not `2,50`. An amount above zero MUST NOT be shown as `0`: one that would round to it MUST be shown as the smallest amount two decimals hold, `0,01` or `0.01`. Only an amount for other servings than the recipe's own gets there, because RF-15 refuses a quantity that small. Each language's mark is the `decimal_mark` in the site's own texts, which the [build script](../components/build-script.md#the-sites-own-texts) reads.
- **RF-24.** A page that shows a recipe's ingredients MUST show each group's `heading`, in the language of the page, above the lines of that group. The groups come in the order of the list, after the ingredients with no group. A recipe with no groups MUST be shown as one list with no heading.

- **RF-27.** A recipe page MUST say on the line of an optional ingredient (RF-25) that the cook may leave it out. Above the first of the groups that share a `one_of` name (RF-26) it MUST say that the cook chooses one of them, and it MUST show where those groups end. Both are said in the language of the page, with the texts `optional` and `one_of` of the site's own texts ([build script](../components/build-script.md#the-sites-own-texts)).

The shopping list shows the sum of several recipes' lines, so it follows these and differs in four ways:

- it shows no note;
- it shows no group, and says of no ingredient that it is optional;
- it rounds a count up to whole pieces;
- it leaves off a line that is optional, or in a group that is one of several, until the reader adds its ingredient ([ADR 0016](../adr/0016-the-shopping-list-leaves-off-what-a-cook.md)).

The [shopping list](../components/shopping-list.md#adding-up) page says how it adds up.

A recipe page MAY show the amounts for other servings than the recipe's own. Those amounts follow RF-18 to RF-21 too, in the same unit, and a count is not rounded up. The page MUST then show the servings they are for.

## Versioning

The format carries no version number. Every file that uses it is in this repository and changes in the same commit as the checker.

- **A breaking change** needs an ADR, and changes every recipe file with it:
  - removing or renaming a key, or changing what it means;
  - making an optional key needed;
  - removing a unit, or changing a unit's factor.
- **Not a breaking change:**
  - a new optional key;
  - a new ingredient, store section or tag;
  - removing an ingredient that no recipe names. Its id is not used again (RF-2);
  - a new unit, with its row in the table above.
- **A new site language** is one code in `languages` and one more entry in every text. The checker lists every text that lacks it. The site's own texts need the entry too, and the [build script](../components/build-script.md#the-sites-own-texts) lists those.

## Examples

A complete recipe file, for the site languages in `site.toml`. A test checks it against the repository's catalogue.

```toml
original_language = "sv"
servings = 4
active_minutes = 10
total_minutes = 30
tags = ["vegetarian"]
photos = ["dillpotatis.jpg"]

[source]
kind = "web"
url = "https://example.com/dillpotatis"
title = "Example"

[title]
sv = "Dillpotatis"
fi = "Tilliperunat"
en = "Potatoes with dill"
ru = "Картофель с укропом"

[description]
sv = "Kokt potatis med smör och dill."
fi = "Keitettyjä perunoita, voita ja tilliä."
en = "Boiled potatoes with butter and dill."
ru = "Отварной картофель со сливочным маслом и укропом."

[[ingredients]]
id = "potato"
quantity = 800
unit = "g"

[[ingredients]]
id = "salt"
quantity = 1
unit = "tsp"

[[ingredients]]
id = "butter"
quantity = 1
unit = "tbsp"

[[ingredients]]
id = "fresh-dill"

[ingredients.note]
sv = "några kvistar"
fi = "muutama oksa"
en = "a few sprigs"
ru = "несколько веточек"

[[steps]]
sv = "Koka potatisen i saltat vatten i ungefär 20 minuter, tills den är mjuk."
fi = "Keitä perunoita suolalla maustetussa vedessä noin 20 minuuttia, kunnes ne ovat kypsiä."
en = "Boil the potatoes in salted water for about 20 minutes, until they are soft."
ru = "Варите картофель в подсоленной воде около 20 минут, до мягкости."

[[steps]]
sv = "Häll av vattnet. Vänd ner smöret och den hackade dillen."
fi = "Kaada vesi pois. Sekoita joukkoon voi ja hienonnettu tilli."
en = "Pour off the water. Stir in the butter and the chopped dill."
ru = "Слейте воду. Добавьте масло и нарезанный укроп и перемешайте."

[[notes]]
sv = "Godast med färskpotatis."
fi = "Parhaimmillaan uusista perunoista."
en = "Best with new potatoes."
ru = "Вкуснее всего с молодым картофелем."
```

The ingredients of a recipe with two groups. A `group` stands with the ingredient's other keys, above its `[ingredients.note]`: below that line it would be read as a language of the note.

```toml
[groups.crust]
heading = { sv = "Botten", fi = "Pohja", en = "Crust", ru = "Основа" }

[groups.filling]
heading = { sv = "Fyllning", fi = "Täyte", en = "Filling", ru = "Начинка" }

[[ingredients]]
id = "wheat-flour"
quantity = 3
unit = "dl"
group = "crust"

[[ingredients]]
id = "butter"
quantity = 0.5
unit = "dl"
group = "crust"

[ingredients.note]
sv = "smält"
fi = "sulatettuna"
en = "melted"
ru = "растопленное"

[[ingredients]]
id = "minced-meat"
quantity = 400
unit = "g"
group = "filling"
```

The ingredients of a recipe with a choice. The cook makes the dough and one of the two toppings (RF-26), and may leave out the salt flakes (RF-25). `optional` stands with the ingredient's other keys, as `group` does.

```toml
[groups.dough]
heading = { sv = "Deg", fi = "Taikina", en = "Dough", ru = "Тесто" }

[groups.garlic-topping]
heading = { sv = "Vitlökstopping", fi = "Valkosipulipäällinen", en = "Garlic topping", ru = "Топпинг с чесноком" }
one_of = "topping"

[groups.tomato-topping]
heading = { sv = "Tomattopping", fi = "Tomaattipäällinen", en = "Tomato topping", ru = "Топпинг с помидорами" }
one_of = "topping"

[[ingredients]]
id = "bread-flour"
quantity = 250
unit = "g"
group = "dough"

[[ingredients]]
id = "sea-salt-flakes"
group = "dough"
optional = true

[ingredients.note]
sv = "till ytan"
fi = "pinnalle"
en = "for the top"
ru = "для посыпки"

[[ingredients]]
id = "garlic-clove"
quantity = 5
unit = "pcs"
group = "garlic-topping"

[[ingredients]]
id = "cherry-tomato"
quantity = 12
unit = "pcs"
group = "tomato-topping"
```

A catalogue entry for an ingredient, and one for a unit:

```toml
[salt]
section = "spices"
staple = true
name = { sv = "salt", fi = "suola", en = "salt", ru = "соль" }
```

```toml
[dl]
dimension = "volume"
factor = 100
label = { sv = "dl", fi = "dl", en = "dl", ru = "дл" }
show_as = { ru = "ml" }
```
