# Recipe format

**Status: Stable.**

The files that hold the recipes: the site settings, the catalogue and one recipe file per recipe. Everything that reads or writes a recipe relies on this contract. [ADR 0007](../adr/0007-one-recipe-file-holds-every-language-ingredients-have.md) decided the shape, and this page is the home of the exact fields. The [recipe checker](../components/recipe-checker.md) fails on a file that breaks a requirement, and its message ends with the requirement's id. A requirement it can't check says so.

## Terms

The other words are in the [glossary](../glossary.md).

- **Text:** something a reader sees, written once for each site language. In a file it is a table with one key per language code.
- **Fact:** a value with no language, such as a quantity. It is written once.
- **Dimension:** what a unit measures: `volume`, `mass` or `count`.
- **Original language:** the site language a recipe was first written in. The other languages are translations of it.
- **Table:** on this page, a TOML table: a set of keys under one header, or between braces. A food composition table is called a food table here, and never a table alone.

## Files

```text
site.toml                     the settings
catalogue/sections.toml       the store sections, in the order of a shop
catalogue/tags.toml           the tags
catalogue/units.toml          the units
catalogue/food-tables.toml    the food tables
catalogue/ingredients.toml    the ingredient catalogue
catalogue/stores.toml         the stores, each with its walk and its shelves
recipes/<slug>/recipe.toml    one recipe file
recipes/<slug>/<photo>        the photos that recipe lists
```

- **RF-17.** Each of these files except a photo MUST be valid TOML in UTF-8. It MUST NOT hold a key in a place where this page does not name one. The settings file and the six catalogue files MUST exist.

## Settings

`site.toml` holds the settings that the recipes and the site depend on.

| Key | Needed | Holds |
|---|---|---|
| `languages` | yes | The site languages, as a list of language codes. The site offers them in this order, and the first is the one a reader gets whose browser asks for none of them. |
| `address` | no | The address the site is published at, such as `https://vronnblom.github.io/recipes/` |
| `application` | no | The address where the Android application is, such as `https://github.com/vronnblom/recipes/releases/latest` |
| `photos.max_kb` | yes | The largest photo a recipe may list, in kilobytes |

- **RF-1.** `languages` MUST list at least one code. A code MUST be two or three lower-case letters, and MUST NOT appear twice.
- **RF-22.** `address`, where it is set, MUST be one address that starts with `https://` and ends with `/`, with no query, no fragment and no space in it. The site builds from it what needs a full address: the links between a page's languages, what a search engine or a shared link reads ([build script](../components/build-script.md#what-a-search-engine-reads)), and [the page for an address that does not exist](../components/build-script.md#the-page-for-an-address-that-does-not-exist). Without it the site is built without those. The [application's data](application-data.md#the-folder) is not written without it (AD-3).
- **RF-40.** `application`, where it is set, MUST be one address that starts with `https://`, with no space in it. Each index of the site links to it, as the place where a reader gets the Android application ([ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md)). Without it no page has such a link.

## Ids and texts

- **RF-2.** A catalogue id MUST be lower-case ASCII: letters and digits, in words joined by single hyphens, such as `wheat-flour`. An id MUST NOT be renamed or reused, because recipes, a store's shelves and saved shopping lists name it. The checker checks the form. It can't see a rename.
- **RF-3.** A text MUST have an entry for every site language, and for no other language. An entry MUST NOT be empty.

## The catalogue

Each catalogue file holds one table per entry, under the entry's id.

| File | An entry has | It may have |
|---|---|---|
| `sections.toml` | `name`, a text | — |
| `tags.toml` | `name`, a text | — |
| `units.toml` | `dimension`, `factor`, and `label`, a text | `show_as` |
| `food-tables.toml` | The fields under [Food tables](#food-tables) | `pieces` |
| `ingredients.toml` | `name`, a text, and `section` | `staple`; `food` and `per_100g` ([Figures](#figures)); `weights` ([Weights](#weights)) |
| `stores.toml` | The fields under [Stores](#stores) | Where its shelves are from its site: `address` and `terms_read`, which it then needs, and `credit` |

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

### Food tables

`food-tables.toml` holds one entry for each food table an ingredient may take its figures from, in the order they are tried: an ingredient takes its figures from the first one that has its food ([ADR 0017](../adr/0017-nutrient-figures-come-from-open-food-tables-a.md)). A food table's fields are facts: each is written once, as the food table writes it.

| Key | Needed | Holds |
|---|---|---|
| `name` | yes | The food table's name |
| `address` | yes | Its address on the web |
| `licence` | yes | The name of the licence its figures are published under, such as `CC BY 4.0` |
| `licence_address` | yes | The address of that licence's text |
| `licence_read` | yes | The day the licence was read on the food table's own site |
| `credit` | yes | The words the food table asks to be named by |
| `edition` | yes | The edition the figures were taken from |
| `pieces` | no | What the food table's weight of a piece is of: `eaten` or `whole` (RF-33) |

- **RF-28.** A food table MUST have every key that is marked as needed above. `licence_read` MUST be a date, such as `2026-12-22`. Each other one MUST be a string that is not empty, and `address` and `licence_address` MUST each be one web address in the form of a `url` (RF-12). `pieces`, where it is set, MUST be `eaten` or `whole`. A food table MUST NOT be listed before its licence was read on its own site and found to allow copying its figures into a public repository. The checker can't check that, nor that `credit` holds what the food table asks for.

The food tables. The docs checker fails on one in `catalogue/food-tables.toml` that this page does not name. Each one's licence, credit and edition are in that file.

| Food table | Whose | The weights it gives |
|---|---|---|
| `matvaretabellen` | The Norwegian Food Safety Authority | Of a decilitre and of a piece, for most foods. Its piece is of what is eaten. |
| `livsmedelsdatabasen` | The Swedish Food Agency, Livsmedelsverket | None |
| `fooddata-central` | The US Department of Agriculture | For many foods, in US measures. What a piece is of is read for each food. |

### Figures

An ingredient MAY have figures: the energy and the nutrients of 100 g of its food, without what is not eaten of it, such as a shell or a skin. Whatever shows them, and whatever adds them up for a recipe, follows [ADR 0023](../adr/0023-the-estimate-counts-what-every-cook-needs-on.md).

- **RF-29.** An ingredient MUST have both `food` and `per_100g`, or neither. `food` MUST have a `table`, which MUST be the id of an entry in `food-tables.toml`, and an `id`: the food table's own id of the food, as a string that is not empty, also where the food table numbers its foods. It MUST NOT have another key. All of an ingredient's figures MUST come from that one food. The checker can't check that they do.
- **RF-30.** `per_100g` MUST have every figure of the list below, and no other. Each MUST be a number, zero or above, in the unit the list gives. A figure in grams MUST NOT be above 100.
- **RF-31.** An ingredient's figures MUST be possible together:
  - `energy_kj` and `energy_kcal` MUST agree. With 4.184 kJ for a kcal, they MUST NOT differ by more than a twentieth of `energy_kj`, or by more than 10 kJ where that is more.
  - `energy_kj` MUST fit what the grams give, at 37 kJ for a gram of `fat`, 17 kJ for a gram of `carbohydrate` or of `protein`, and 8 kJ for a gram of `fibre`. The two MUST NOT differ by more than a quarter of the larger, or by more than 100 kJ where that is more.
  - `saturated_fat` MUST NOT be more than 0.5 g above `fat`, and `sugars` MUST NOT be more than 2 g above `carbohydrate`.

The figures. The list is closed: no other figure of a food table is committed (ADR 0017).

| Figure | Unit | What it is |
|---|---|---|
| `energy_kj` | kJ | Energy, in kilojoules |
| `energy_kcal` | kcal | Energy, in kilocalories |
| `fat` | g | Fat |
| `saturated_fat` | g | Saturated fatty acids, which are part of the fat |
| `carbohydrate` | g | Carbohydrate, without the fibre |
| `sugars` | g | Sugars, which are part of the carbohydrate |
| `fibre` | g | Dietary fibre |
| `protein` | g | Protein |
| `salt` | g | Salt: the sodium of the food, times 2.5 |
| `vitamin_a` | µg RAE | Vitamin A, in retinol activity equivalents: retinol, and a twelfth of the beta-carotene |
| `vitamin_d` | µg | Vitamin D |
| `vitamin_b12` | µg | Vitamin B12 |
| `vitamin_c` | mg | Vitamin C |
| `folate` | µg | Folate, in all |
| `calcium` | mg | Calcium |
| `iron` | mg | Iron |
| `potassium` | mg | Potassium |

A figure is written as its food table rounds it. Where a food table lacks a figure, an entry MAY work it out from other figures of the same food, such as `salt` from sodium, or `carbohydrate` from a carbohydrate that counts the fibre (ADR 0017). [Add a recipe](../guides/add-a-recipe.md#look-up-an-ingredients-figures) says which figure of each food table is which.

The margins of RF-31 are wide, because each food table works its energy out in its own way, and rounds. They were set from the three food tables' own foods, so that nearly all of those pass. They catch a decimal mark in the wrong place, not a wrong last digit. The [recipe checker](../components/recipe-checker.md#pitfalls)'s page names the foods they refuse.

### Weights

An ingredient MAY have `weights`: what a decilitre and a piece of it weigh. A weight serves the estimate of a recipe's nutrients, and nothing else (ADR 0017). No amount is shown, added up or converted by it: RF-20 holds whatever weights the catalogue has. The site and the application show a weight itself, beside the ingredient's figures ([nutrients](../components/nutrients.md#how-it-works)).

| Key | Holds |
|---|---|
| `weights.dl` | What one decilitre of the ingredient weighs |
| `weights.pcs` | What one piece of the ingredient weighs |

Each of the two is a table:

| Key | Needed | Holds |
|---|---|---|
| `g` | yes | The weight, in grams |
| `from` | yes | Where the weight came from: `table` or `scale` |
| `eaten` | no | The percent of a piece that is eaten, where `g` includes what is not (RF-33) |

- **RF-32.** `weights` MUST NOT have a weight for another measure than `dl` and `pcs`. Each weight MUST have a `g`, which MUST be a number above zero, and a `from`, which MUST be `table` or `scale`. `table` says that the ingredient's food table gives the weight, or gives the weight of another measure of volume, which it is worked out from. It MUST NOT stand in an ingredient with no `food`. `scale` says that the repository's owner weighed it. A weight MUST NOT be a guess, a usual figure from memory, or a figure from a website that is not the ingredient's food table. The checker can't check that.
- **RF-33.** The weight of a piece MUST be of what is eaten of it: an onion without its skin, an egg without its shell. Where `g` includes what is not eaten, the weight MUST have `eaten`: the percent of the food that is eaten, as the ingredient's food table gives it. `eaten` MUST be a number above zero and at most 100, and the piece then weighs `g` × `eaten` / 100. `eaten` MUST NOT stand in `weights.dl`, nor in an ingredient with no `food`. A weight from a food table whose `pieces` is `eaten` MUST NOT have it, and one from a food table whose `pieces` is `whole` MUST have it.

Every volume follows from the weight of a decilitre, by the unit's `factor`: a tablespoon of 15 ml weighs 0.15 of it. So a spoon has no weight of its own. A quantity that is a mass needs no weight. The weight of a decilitre is of the ingredient as a recipe measures it, such as chopped onion.

A piece the owner weighed whole is written with the part that is eaten, such as `pcs = { g = 170, from = "scale", eaten = 93 }`: that piece weighs 158.1 g. A food table that says what its piece is of has `pieces`, and the checker then holds an entry to it. `matvaretabellen` gives the weight of an egg without its shell, so an entry with that weight has no `eaten`.

### Stores

`stores.toml` holds one entry for each store a reader may choose on the shopping list, in the order the list offers them ([ADR 0020](../adr/0020-the-list-follows-a-chosen-store-s-shelves.md)). It MAY hold no store. A store's fields are facts: its name and its shelves are written once, as the store writes them, and are not translated.

| Key | Needed | Holds |
|---|---|---|
| `name` | yes | The store's name, as the store writes it |
| `checked` | yes | The day the store's shelves were last checked whole |
| `from` | yes | Where the shelves come from: `walk` or `site` |
| `address` | with `site` | The address of the store's own website |
| `terms_read` | with `site` | The day the site's terms were read on it |
| `credit` | no, and with `site` only | The words the site's terms ask the store to be named by |
| `walk` | yes | A list of the store's shelves, in the order a shopper passes them |
| `shelves` | yes | A table: under an ingredient's id, the shelf it is taken from |

- **RF-34.** A store MUST have a `name`: a string on one line that is not empty, with no space at either end. Each character MUST be one that a page shows, as in a shelf (RF-37). It MUST NOT be a text in the sense of RF-3: a store has one name, in every site language. Two stores MUST NOT have the same name, because a store is chosen by it. A store's id MUST NOT be used again for another store (RF-2). The checker can't see that.
- **RF-35.** A store MUST have `checked`, which MUST be a date, such as `2026-12-22`: the day of the last walk through the whole store, or the day its shelves were last taken whole from its site. It MUST NOT change when one shelf is added or corrected. A store that was rearranged MUST be checked again whole, and its `walk`, its `shelves` and `checked` then change together. The checker checks only that it is a date.
- **RF-36.** A store MUST have `from`, which MUST be `walk` or `site`.
  - `walk` says that the repository's owner walked through the store and wrote its shelves down. Such a store MUST NOT have `address`, `terms_read` or `credit`.
  - `site` says that the shelves were taken from the store's own website. Such a store MUST have `address`, which MUST be one web address in the form of a `url` (RF-12), and `terms_read`, which MUST be a date. It MAY have `credit`, which MUST be a string that is not empty.
  - A store's site MUST NOT be a source before its terms were read on that site and the repository's owner found nothing in them against copying its shelves into a public repository. Terms that forbid it, or that can't be read, leave the walk. A store that asks for its shelves to be taken away MUST have them taken away: from the catalogue, and so from the site and from the application's next release, with the files of the older releases deleted ([Make a release](../guides/make-a-release.md#when-a-stores-shelves-are-taken-away)). [Use the store's own website](../guides/add-a-recipe.md#use-the-stores-own-website) says what a session reads of a site. A shelf MUST NOT come from a chain's application, a map of the store, a photo of its signs or a screenshot, and MUST NOT be a guess. The checker can't check where a shelf came from, nor that `credit` holds what the terms ask for.
- **RF-37.** A shelf is a label as the store's signs or its own site write it, such as `12` or `B4`. It MUST be a string of 1 to 12 characters on one line, with no space at either end. Each character MUST be one that a page shows, or a plain space inside the label: a tab, a no-break space and a zero-width space are neither. A store MUST have a `walk`, which MUST list at least one shelf and MUST NOT list a shelf twice. Its order MUST be the order a shopper passes the shelves in. It MUST NOT be worked out from the labels: `B4` and `12` have no order of their own. The checker can't check the order.
- **RF-38.** A store MUST have `shelves`, which MUST be a table. Each key MUST be the id of an entry in `ingredients.toml`. Its value MUST be one shelf, which the store's `walk` MUST list: the shelf the ingredient is taken from, also where the store keeps it in two places. The table MAY be empty.

A shelf is never needed. An ingredient that has none in a store is one the owner did not find there, or one the store's site shows no one place for, and a new ingredient may wait for its shelf. A `walk` may list a shelf that no ingredient stands on.

A shelf is written in quotes, also where it is a number: `"12"`. Without them TOML reads a number, which is no label.

ADR 0020 says what the shopping list does with the store a reader chooses. The build script writes the stores into the [data file](../components/build-script.md#the-data-file), and the list's script [follows the chosen one](../components/shopping-list.md#a-chosen-store). The list's page [offers the stores](../components/shopping-list.md#the-store-on-the-lists-page) in the order of the file. What may be committed of a store is in [SECURITY.md](../../SECURITY.md#what-must-never-be-committed), and [Write down a store's shelves](../guides/add-a-recipe.md#write-down-a-stores-shelves) says how an entry is made.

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
| `steps` | yes | A list of texts, in order. A step may also have its times, as `minutes` (RF-39). |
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

- **RF-13.** A recipe MUST have a `title` and at least one step. The `title`, the `description`, each step and each note MUST be a text. A step's `minutes` stand beside its text (RF-39).
- **RF-39.** A step MAY have `minutes`, beside its entries for the site languages: the times that its words name, as facts that are written once.
  - `minutes` MUST be a list of at least one time. Each MUST be a whole number of minutes above zero: an hour and a half is `90`.
  - The times come in the order the words name them, and the same one MAY stand twice. A range in the words, such as 25–30 minutes, MUST be written as its shorter end: that is when a cook looks.
  - A step whose words give no number for a time, such as "a few minutes", MUST NOT have `minutes`. A time MUST NOT be a guess.
  - The checker can't hold the times to the words.
- **RF-14.** A recipe MUST have at least one ingredient. Each MUST have an `id` that `ingredients.toml` defines. It MUST NOT name the ingredient in any other way.
- **RF-15.** An ingredient MAY have a `quantity` and a `unit`, and MUST have both or neither. The `quantity` MUST be a number above zero. It MUST NOT be so small that a page would show it as `0`: two decimals hold nothing under 0.005 (RF-21). That holds in the unit it is written in and in each unit a language shows it in (RF-20). The `unit` MUST be an id in `units.toml`. An ingredient without them is one you add to taste, or serve with the dish.
- **RF-16.** A photo MUST be a file in the recipe's folder. Its name MUST be lower-case ASCII in the form of RF-2, ending in `.jpg`, `.jpeg`, `.png` or `.webp`. It MUST NOT appear twice, and MUST NOT be larger than `photos.max_kb`, which MUST be a whole number above zero.

- **RF-23.** A recipe MAY have `groups`: one table for each group of ingredients, under a key that names the group in this recipe file only. The key MUST have the form of RF-2. A group MUST have a `heading`, which is a text. It MAY have a `one_of` (RF-26), and MUST NOT have another key. An ingredient MAY have a `group`, which MUST be a key in `groups`. Every group MUST have at least one ingredient. A group's ingredients MUST stand together in the list, and an ingredient with no group MUST come before the first one that has a group. Otherwise a page would show a line under a heading that is not its own.

- **RF-25.** An ingredient MAY have `optional`, which MUST be `true` or `false`. With `true` the cook may leave the ingredient out. Without it the ingredient is needed.
- **RF-26.** A group MAY have `one_of`: the name of a choice, which it shares with other groups of the recipe. The groups that share a name are alternatives, and the cook chooses one of them, such as one of three toppings. The name MUST have the form of RF-2, and names the choice in this recipe file only. At least two groups MUST share a name. They MUST stand together in the list, with no other group between them. Otherwise a page would show a group inside a choice that is not its own.

An ingredient MAY also have a `note`: a text shown after the amount, such as "finely chopped" or "to serve". A group's heading says which part of the dish an ingredient is for, so a note does not repeat it. Neither does a note say that the cook may leave the ingredient out, which `optional` says. A choice between two single ingredients, such as butter or margarine, has no key of its own: one of them is the ingredient, and its note names the other.

A step's times are for the [timers](../components/application.md#the-timers) of the Android application: a step has a button for each ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)). The build script writes them into the [application's data](application-data.md#a-recipe) (AD-13). No page of the site shows them, because the step's words already say them. They are the same whatever servings a reader sets. Only a step has them: a time that a note or an ingredient's note names stays in its words.

## How an ingredient is shown

The recipe checker can't check these. They bind whatever shows an ingredient to a reader, and its tests.

- **RF-18.** An ingredient line MUST show the name first, then the quantity and the unit's label, then the note. Where a line says that the ingredient is optional (RF-27), it MUST say so after the name and before the quantity.
- **RF-19.** A unit's label MUST be an abbreviation that reads the same after any number, such as `dl`. A label that changes with the number would need a second form.
- **RF-20.** Where the unit has `show_as` for the language of the page, the line MUST show the quantity converted into that unit by the two factors. A quantity MUST NOT be converted between two dimensions.
- **RF-21.** A quantity MUST be shown with the decimal mark of the page's language, a comma or a point: `2,5` in Swedish, `2.5` in English. It MUST be rounded to at most two decimals, and one that lies exactly between two MUST be rounded up: 0.625 is `0.63`. It MUST NOT end in a zero after the decimal mark: `2,5`, not `2,50`. An amount above zero MUST NOT be shown as `0`: one that would round to it MUST be shown as the smallest amount two decimals hold, `0,01` or `0.01`. Only an amount for other servings than the recipe's own gets there, because RF-15 refuses a quantity that small. Each language's mark is the `decimal_mark` in the site's own texts, which the [build script](../components/build-script.md#the-sites-own-texts) reads.
- **RF-24.** A page that shows a recipe's ingredients MUST show each group's `heading`, in the language of the page, above the lines of that group. The groups come in the order of the list, after the ingredients with no group. A recipe with no groups MUST be shown as one list with no heading.

- **RF-27.** A recipe page MUST say on the line of an optional ingredient (RF-25) that the cook may leave it out. Above the first of the groups that share a `one_of` name (RF-26) it MUST say that the cook chooses one of them, and it MUST show where those groups end. Both are said in the language of the page, with the texts `optional` and `one_of` of the site's own texts ([build script](../components/build-script.md#the-sites-own-texts)).

The shopping list shows the sum of several recipes' lines, so it follows these and differs in five ways:

- it shows no note;
- it shows no group, and says of no ingredient that it is optional;
- it rounds a count up to whole pieces;
- it leaves off a line that is optional, or in a group that is one of several, until the reader adds its ingredient ([ADR 0016](../adr/0016-the-shopping-list-leaves-off-what-a-cook.md));
- for a reader who chose a store, an item's line has its [shelf](#stores) in that store in front of the name ([ADR 0020](../adr/0020-the-list-follows-a-chosen-store-s-shelves.md)).

The [shopping list](../components/shopping-list.md#adding-up) page says how it adds up.

A recipe page MAY show the amounts for other servings than the recipe's own. Those amounts follow RF-18 to RF-21 too, in the same unit, and a count is not rounded up. The page MUST then show the servings they are for.

## Versioning

The format carries no version number. Every file that uses it is in this repository and changes in the same commit as the checker.

- **A breaking change** needs an ADR, and changes every recipe file with it:
  - removing or renaming a key, or changing what it means;
  - making an optional key needed;
  - removing a unit, or changing a unit's factor;
  - a new figure, or removing one: every ingredient that has figures gets it, or loses it (RF-30);
  - removing a food table that an ingredient names;
  - a shelf that may be longer, or may hold another kind of character, than RF-37 allows: whatever shows a shelf relies on its form.
- **Not a breaking change:**
  - a new optional key;
  - a new ingredient, store section or tag;
  - times for a step that had none, or a time that is corrected (RF-39);
  - figures or a weight for an ingredient that had none, or a figure renewed from a later edition of its food table;
  - a new food table, with its row under [Food tables](#food-tables);
  - removing an ingredient that no recipe names, with its shelf in each store. Its id is not used again (RF-2);
  - a new store, or a shelf that is added or corrected;
  - a store's shelves checked again whole, with its `walk` and its `checked` (RF-35);
  - removing a store. Its id is not used again (RF-2);
  - a new unit, with its row under [Units](#units).
- **A new site language** is one code in `languages` and one more entry in every text. The checker lists every text that lacks it. The site's own texts need the entry too, and the [build script](../components/build-script.md#the-sites-own-texts) lists those. The application needs more for it, which its [pitfalls](../components/application.md#pitfalls) name.

## Examples

A complete recipe file, for the site languages in `site.toml`. Its first step has a time (RF-39). A test checks it against the repository's catalogue.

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
minutes = [20]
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

A catalogue entry for an ingredient that has no figures, one for an ingredient with its figures and its weights, and one for a unit:

```toml
[whole-allspice]
section = "spices"
name = { sv = "hel kryddpeppar", fi = "kokonainen maustepippuri", en = "whole allspice", ru = "душистый перец горошком" }
```

```toml
[egg]
section = "dairy"
name = { sv = "ägg", fi = "kananmunat", en = "eggs", ru = "яйца" }
food = { table = "matvaretabellen", id = "02.001" }
per_100g = { energy_kj = 620, energy_kcal = 149, fat = 10.7, saturated_fat = 3, carbohydrate = 0.3, sugars = 0.3, fibre = 0, protein = 13, salt = 0.4, vitamin_a = 175, vitamin_d = 2.5, vitamin_b12 = 1.3, vitamin_c = 0, folate = 68, calcium = 55, iron = 2, potassium = 140 }
weights = { dl = { g = 100, from = "table" }, pcs = { g = 55, from = "table" } }
```

```toml
[dl]
dimension = "volume"
factor = 100
label = { sv = "dl", fi = "dl", en = "dl", ru = "дл" }
show_as = { ru = "ml" }
```

A food table:

```toml
[matvaretabellen]
name = "Matvaretabellen"
address = "https://www.matvaretabellen.no"
licence = "CC BY 4.0"
licence_address = "https://creativecommons.org/licenses/by/4.0/"
licence_read = 2026-12-22
credit = "Matvaretabellen 2026. Norwegian Food Safety Authority."
edition = "2026"
pieces = "eaten"
```

Two stores with made-up names, one for each source of its shelves. A test checks them against the repository's ingredients. The first one's `walk` is the order of that store, and not the order of its labels:

```toml
[example-market]
name = "Example Market"
checked = 2026-12-20
from = "walk"
walk = ["1", "2", "B4", "12", "7"]

[example-market.shelves]
onion = "1"
wheat-flour = "B4"
sugar = "B4"
egg = "12"
milk = "12"

[example-hypermarket]
name = "Example Hypermarket"
checked = 2026-11-02
from = "site"
address = "https://example.com/hypermarket"
terms_read = 2026-11-01
credit = "Shelves: Example Hypermarket."
walk = ["A", "B"]

[example-hypermarket.shelves]
egg = "B"
```
