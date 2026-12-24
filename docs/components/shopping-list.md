<!-- last_reviewed: 2026-12-23; review_every: 180 -->
# Shopping list

The shopping list turns the recipes a reader picks into one list of items to buy ([ADR 0008](../adr/0008-the-shopping-list-lives-in-the-browser-with.md)). It runs in the reader's browser, from the data file the [build script](build-script.md#the-data-file) writes. The list is kept in that browser and leaves it only when the reader shares it. The scripts must never call a service on another host, and never put the list where a server sees it. [Use the shopping list](../guides/use-the-shopping-list.md) is the guide for readers. The Android [application](application.md#the-shopping-lists-screen) has the same list, by the same rules written again in Kotlin, and keeps it on the phone: a list moves between a browser and the application by [its link](#the-link).

## How it works

```text
an index or a recipe page ──► the button picks the recipe ──► local storage, under recipes.list
                                                                        │
<language>/shopping-list.html ◄─────────────────────────────────────────┤
        │                                                               │
        ├─ fetches <language>/shopping-list.json, the data file         │
        ├─ adds up the picked recipes: shopping-list.js                 │
        └─ shows the list, and writes every change back ────────────────┘
```

Two scripts do the work, and every page of a language loads both:

- **`shopping-list.js` is the list without the page.** It holds what a list is, how it adds up, how it follows a chosen store, how it is stored, put in a link and written as text, how an amount on a recipe page and a figure of its estimate are scaled, and how the day a store was checked is written. It never touches the document or the browser's storage, so Node tests all of it, against [tables of cases](#the-tables-of-cases).
- **`shopping-list-page.js` is the part a reader sees.** It shows the buttons, keeps the count in the header, scales the amounts and the whole recipe's figures on a recipe page, draws the list's page with its [choice of a store](#the-store-on-the-lists-page), and reads and writes local storage. No test runs it.

The page's words are not in the scripts. The build writes each [site text](build-script.md#the-sites-own-texts) into the page, and the repeated parts (a picked recipe, a store section, an item, a line of a store's walk, an item that is left off) as `<template>` elements. The script copies a template and fills in a name or an amount as text, never as markup. A store's name, a shelf and the words a store's terms ask for come from the data file, and are written as text too.

Without scripts, or with storage switched off, there is no list. The buttons and the control for the servings stay hidden, a recipe page keeps the recipe's own amounts, and the list's page says why.

On paper the list's page keeps each item with its box to tick. It leaves out the items that are left off the list, every button, the cross that removes an item among them, and the notices. The stylesheet's `@media print` part has the rules, and [a chosen store](#the-store-on-the-lists-page) is printed with its walk.

The list's page fetches the data file each time it opens. Once a page of the language has been opened on the device, the service worker answers that from the copy it keeps, so the list works without a connection: [offline use](offline.md).

## Adding up

`addUp(data, state)` makes the list from the data file and the reader's choices:

- **An ingredient appears once,** by its catalogue id, however many recipes use it.
- **Servings scale a recipe.** Each quantity is multiplied by the servings the reader chose, divided by the recipe's own.
- **Quantities add up within a dimension,** by the units' factors: 2.5 dl and 1 tbsp are 265 ml.
- **They are never converted between two dimensions** (RF-20). Butter written as 2 tbsp in one recipe and 50 g in another is shown as `2 tbsp + 50 g`.
- **A sum is shown in the unit the recipes wrote it in.** When they wrote it in two, it is shown in the larger: `2.65 dl`. Where the language shows that unit as another, it is converted, as on a recipe page (RF-20).
- **A number is written as on a recipe page** (RF-21), by `number()` in the script and in `tools/recipe_check.py`, which the build script uses. The two must write the same text, because a recipe page shows both. `tests/numbers.json` is one table of numbers and their texts, and the tests of each read it.
- **An amount above zero is never written as `0`.** A recipe scaled far down still needs a little of each ingredient, so a sum under 0.005 is written as `0.01`, the smallest amount two decimals hold (RF-21).
- **A count is rounded up to whole pieces.** Three eggs for four servings are five eggs for six.
- **An ingredient with no quantity shows its name alone** (RF-15).
- **A line shows the name first, then the amount** (RF-18). It shows no note and no group: a note such as "for frying" and a group such as a crust belong to one recipe, and the line is the sum of several.
- **The items are grouped by store section,** in the order of `catalogue/sections.toml` (RF-4), and sorted by name inside a section. With a [store chosen](#a-chosen-store), that holds for the items with no shelf there.

Three kinds of item are left off the list, and shown under it with their amount and a button that adds them:

- a staple, until the reader adds it (ADR 0008);
- a line that a recipe says the cook may do without, until the reader adds its ingredient ([ADR 0016](../adr/0016-the-shopping-list-leaves-off-what-a-cook.md)). That is an optional ingredient (RF-25) and an ingredient in a group that is one of several to choose from (RF-26). The data file marks such a line with [`off`](build-script.md#the-data-file). A recipe's [estimate](nutrients.md#the-estimate-on-a-recipe-page) leaves the same lines out;
- an item the reader removed.

What is left off, and what the button does:

- **Adding is by ingredient.** One addition puts every line of the ingredient on the list, from every picked recipe: a staple's, and those a recipe leaves off.
- **An ingredient can be in both places.** `focaccia` has olive oil in its dough, for its tin and in one of its toppings. The list has the oil with what every cook needs, and the oil is under the list with what the topping needs. Once added, it is one line with the whole amount.
- **A staple is under the list whole,** whether or not a recipe leaves a line of it off.
- **The cross beside an item first takes back an addition.** An added staple, or the lines a recipe leaves off, go back under the list, and what the recipes need stays on it. The cross beside an item with nothing added removes the ingredient: all of it is under the list, as one line.
- **The button under the list always adds the whole ingredient,** a removed one too.

The list's page tidies the list before it draws it. It drops a recipe the site no longer has, and a [store](#a-chosen-store) the site no longer has. It drops a tick, a removal or an addition for an ingredient that no picked recipe uses. So a tick does not come back with the next recipe that uses the ingredient. It also drops an addition that adds nothing: one for an ingredient that is no staple and that no picked recipe leaves a line of off.

## A chosen store

A list can name one store, by its catalogue id ([ADR 0020](../adr/0020-the-list-follows-a-chosen-store-s-shelves.md)). `chooseStore()` sets it, and `null` chooses none. The stores, each with its walk and its shelves, are in the [data file](build-script.md#the-data-file). The list's page [offers the choice](#the-store-on-the-lists-page).

With a store chosen, `addUp()` gives the items in two parts, and names the store:

- **`walk` holds the items that have a shelf in the store,** each with its `shelf`. It is a list of items, where the data file's `walk` is a list of shelves. They are one run in the order of the store's walk, with no store section over them. The items of one shelf are sorted by name.
- **`sections` holds the items with no shelf there,** grouped by store section as with no store chosen.
- **`store` is the store as the [data file](build-script.md#the-data-file) has it,** without its `walk` and its `shelves`: what a page says of the store.

What holds with any store:

- **The order of the walk is the store's own list** (RF-37). The script never sorts by a shelf's label: `B4` and `12` have no order of their own.
- **Nothing else changes with the store.** The amounts, what is ticked, what is removed, what the reader added and what is left off are by ingredient. They are the same with any store and with none.
- **A ticked item stays where it stands in the walk.**
- **What is left off shows no shelf.** It is not to be bought yet. Once the reader adds it, it stands in the walk if it has a shelf there.
- **With no store chosen, `store` is `null`, `walk` is empty and every item is in `sections`.** The list is then the same whether or not the data file has a store.
- **A store the site no longer has is no store.** `tidy()` drops it and keeps the rest of the list. `addUp()` reads a list that still names it as one with no store chosen. The page says nothing of it.
- **An item whose shelf the store's walk does not list** is shown under its store section, so no item is lost. The recipe check refuses such a store (RF-38).

## The store on the list's page

The list's page has a choice of store above the items, under the heading of what is to buy (ADR 0020). `list.html` holds the choice with "no store" alone. `shopping-list-page.js` adds the stores of the data file, in its order, once the file has loaded.

- **A site with no store shows no choice.** The build writes the choice hidden, and the script shows it only when the data file has a store. A data file from before the stores has none.
- **Choosing stores the choice and draws the list again.** `chooseStore()` takes the value of the `<select>`. "No store" has the empty value, which chooses none.
- **Under the choice the page says what it knows of the chosen store:** the day its shelves were last checked whole (RF-35), and where they come from (RF-36). There is one site text for each value of a store's `from`. For a store's own site the text is a link to the site's `address`, which is a web address (RF-36), and the store's `credit` follows where it has one. The link loads nothing from the store's site, and does not tell the site which page it was followed from.
- **`dateText()` in `shopping-list.js` writes the day,** as the browser writes one for the page's language, and asks for the month in letters: `Dec 20, 2026`. In numbers alone English writes the month first, and `3/4/2026` is then another day to most readers. Finnish gets numbers all the same, `20.12.2026`, which reads one way there. It writes the data file's day in every time zone. Text that is no day is written as it is. `tests/store-dates.json` holds every month in each site language.
- **The walk is one list with no heading.** A line of it is a line of the list with its shelf in a box, in front of the name. A screen reader says the site text `list_shelf` before the shelf. The shelves stand in one column, as wide as the longest label of the walk.
- **The items with no shelf follow under a heading,** the site text `list_store_rest`, each under its store section. The store sections are then marked as one level under that heading.
- **The choice stands with the items.** A list with nothing to buy shows neither, and keeps its store.
- **Emptying the list keeps the store,** as removing the recipes one by one does. The question the browser asks first is about the recipes.
- **On paper the list keeps the walk and its shelves.** The choice is printed as the chosen store's name, with the day and the source under it and the address of a store's site written out. With no store chosen the choice is left out.

## The servings on a recipe page

A recipe page has a control for the servings, the stepper, beside the button that picks the recipe. It sets the servings of the whole page, whether or not the recipe is on the list:

- **The amounts, the servings among the facts, the stepper and what the estimate says the whole recipe holds always agree.** So the facts say which servings the amounts are for. On paper the first three agree, and the estimate is left out.
- **A picked recipe opens at the list's servings.** A change on its page changes the list, and the other way round.
- **A recipe that is not on the list opens at its own servings.** A change to them is kept in the browser's history entry for that visit, and nowhere else. So it survives a reload, which the page can do by itself ([offline use](offline.md#how-it-works)), and the Back button. Opening the recipe again starts from its own servings.

`scaled()` writes each amount from what the [build wrote onto it](build-script.md#what-the-script-scales-from). It writes a number as the list does (RF-21):

- **A count is not rounded up,** as it is on the list. Three eggs for four are `1.5` for two: half an egg matters to a cook.
- **An amount keeps its unit.** Three times 4 tsp is `12 tsp`, not `4 tbsp`.
- **For the recipe's own servings** the amount is what the build wrote.
- **An amount scaled far down is `0.01`, never `0`.** 0.1 tsp for 24 servings is `0.01 tsp` for one.

`scaledFigure()` writes each figure of the whole recipe in the page's [estimate](nutrients.md#the-whole-recipe-at-other-servings) the same way, as a figure is written and not as an amount: a trace is `0` there.

Nothing else on the page is scaled. The estimate's figures for one serving are the same at any servings. A step, a note of the recipe and a note on an ingredient are texts (RF-13), and keep the amounts they were written with: at twice its servings, `focaccia` lists 250 g of potato, and its first step still says to weigh out 125 g. So the page has a notice above the method, the site text `servings_notice`. It says that the ingredients' amounts are changed and that an amount in such a text is not, and names the recipe's own servings.

- **The notice shows while the servings differ from the recipe's own,** and at no other time. `isScaled()` decides it, and `scaled()` and `scaledFigure()` go by the same answer, so the notice is there whenever an amount has changed.
- **The build writes it hidden.** Without scripts the page keeps the recipe's own amounts, and has nothing to say.
- **A scaled recipe is printed with it.**

## The stored list

The list is kept in the browser's local storage, under `recipes.list`, as JSON:

| Key | Holds |
|---|---|
| `v` | The version of the format: `3` |
| `recipes` | The picked recipes in the order they were picked, each with its `slug` and its `servings` |
| `added` | The ids of the ingredients the reader added: a staple, or one with a line that a recipe leaves off |
| `removed` | The ids of the items the reader removed |
| `ticked` | The ids of the items the reader ticked off |
| `store` | The id of the [store the reader chose](#a-chosen-store), or `null` for none |

```json
{"v":3,"recipes":[{"slug":"artsoppa","servings":6},{"slug":"pannkakor","servings":4}],"added":["salt"],"removed":["milk"],"ticked":["egg"],"store":"example-market"}
```

Servings are a whole number from 1 to 99. A slug and an id have the form the [recipe format](../reference/recipe-format.md#ids-and-texts) gives them, and an entry in any other form is dropped. A `store` in any other form reads as none. Text that is not a list, and a list of a version that `parse()` does not read, read as an empty list.

`parse()` reads a list of versions 1 and 2 too. The next change writes it back as version 3:

- **Version 2 has no `store`.** Its list reads as the same list, with no store chosen.
- **Version 1 has no `store` either, and has `staples` where the later versions have `added`:** the ids of the staples the reader added. They are ingredients the reader added, so the list reads as the same list.
- **A key that a list's version does not have is not read:** `store` in a list of version 1 or 2, and `added` in one of version 1.

The list holds no name, no amount and no shelf. Those come from the data file each time, in the language of the page. So one list is the same list in every language, and a corrected recipe corrects the list.

## The link

A shared link is the address of the list's page with the list in its fragment:

```text
…/sv/shopping-list.html#list=3&r=artsoppa.6,pannkakor.4&w=example-market&a=salt&x=milk&t=egg
```

| Key | Holds |
|---|---|
| `list` | The version of the format: `3`. A fragment without it is not a list. |
| `r` | The recipes, as `slug.servings`, joined by commas |
| `w` | The [store the reader chose](#a-chosen-store), as its id |
| `a` | The ingredients the reader added, joined by commas |
| `x` | The items the reader removed |
| `t` | The items the reader ticked off |

A key with nothing to hold is left out. The list is in the fragment because a browser never sends the fragment to the server.

A link of version 1 or 2 is read too, as a list with no store chosen. Version 1 has `s`, the staples the reader added, where the later versions have `a`. Only version 3 has `w`. Each version has only its own keys. `a` or `w` in a link of version 1, `w` in one of version 2, and `s` in one of version 2 or 3, is a link that was changed.

`fromFragment()` reads a link whole or not at all. It never skips an entry it can't read:

- **A version it does not read is refused.** That is every version but 1, 2 and 3. The page says that the link can't be read, and the reader's own list stays.
- **A link that no longer has the form above is refused** in the same way: a key the format does not have, a key that appears twice, an entry that is not a slug with its servings or an id, a store that is not one id. That is what most changes and most cuts leave.
- **A link cut between two entries reads as a shorter list.** The format has no length and no checksum, so `fromFragment()` can't tell that an entry is missing.
- **A cut inside an entry can leave another entry.** `artsoppa.12` cut to `artsoppa.1` is the soup for one, and `t=egg` cut to `t=eg` ticks an id that no ingredient has, which the page then drops.

A link with no recipe reads as an empty list: `#list=3` alone is one. Whether a recipe or a store is still on the site is not `fromFragment()`'s to say, because only the data file knows.

`linkAnswer()` decides what opening a link does, once the data file has loaded. It tidies both lists first, so a recipe or a store that the site no longer has decides nothing:

- **The link names no recipe the site has:** it holds no list. The page says so and asks nothing, and the reader's own list stays, whether or not they have one. That is an empty list, a list whose recipes are all gone, and a store with no recipe.
- **The reader has no list, or the same one:** the link's list becomes theirs. A list with no recipe is no list, whatever store it names: the store that an emptied list kept gives way to the link's.
- **The reader has another:** the page asks. They use the list from the link, or keep their own. The store is part of the list, so a list that differs from the reader's by its store alone is another list.

Until a link is answered and the reader has chosen, the language switcher carries it, so that choosing a language first does not lose it.

Once a list is taken or kept, the page takes the link's list out of its address. A link gives a copy: the two lists do not stay in step. A link that holds no list, or that can't be read, stays in the address, and its notice shows again after a reload.

## The list as text

`asText()` writes the list for pasting into a message or a note. It names each recipe with its servings, then what is still to buy, by store section. It leaves out what is ticked off. Nothing reads the text back, so it carries no version.

With a [store chosen](#a-chosen-store) the text follows it (ADR 0020):

```text
Shopping list
Pancakes (4)

Example Market
- B4: Wheat flour 2.5 dl
- 12: Eggs 3 pcs
- 12: Milk 6 dl

Dairy
- Butter 2 tbsp
```

The store is the first of the [recipe format's examples](../reference/recipe-format.md#examples), where the butter has no shelf.

- **The store's name stands over the walk,** as a store section's name stands over its items.
- **A line of the walk has its shelf in front, then a colon.** Without the colon, `12 Eggs 3 pcs` would read as twelve eggs.
- **The items with no shelf in the store follow,** by store section.
- **With nothing left to buy in the walk, the store's name is left out,** as a store section with nothing left to buy is.
- **The text has less of the store than the page.** It leaves out the day the shelves were checked, where they come from, the words a store's terms ask for, and the heading over the items with no shelf.

## Changing a format

The stored list and the link each carry the version, `VERSION` in `shopping-list.js`.

- **Raise it** when either changes shape: a key is added, removed or renamed, or what a value means changes.
- **The new version reads the old one, or refuses it.** It never misreads it. A reader has lists in storage and links in old messages.
- **Version 3 reads versions 1 and 2.** Version 3 added the store, and version 2 renamed one key, which the sections above name. The comment at the top of `shopping-list.js` says what each version does with an older one.
- **A table holds each case.** `tests/list-stored.json` and `tests/list-links.json` hold a list and a link of the current version and of each earlier one, and one of the next version, which is refused. A test fails when a version has none.
- **The application has the version too, and lists of its own on readers' phones.** It keeps a reader's list in the form of the stored list, and reads it back by its own `parse()`: a list that an installed release kept is read by the next release as a browser reads an older list. `LIST_VERSION` in `ShoppingList.kt` of `android/rules/` is `VERSION`, and `READ` in `Stored.kt` there names the versions that are read, as `READ` of the script does. Raise and change both sides together, or the application refuses every link from a browser ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)). `tests/test_android.py` fails when the two differ.
- **Every list in the [tables of cases](#the-tables-of-cases) carries the version,** and the Node tests refuse one that carries another. Raising `VERSION` changes each of them.
- **Two more places write a link out with its version:** the links that `tests/test_build_site.py` adds up, and the steps of [Preview the site](../guides/preview-the-site.md#5-check-the-shopping-list). Change them with `VERSION`.
- **A catalogue id and a slug never change** ([recipe format](../reference/recipe-format.md#ids-and-texts)). A list names both. One that names an id the site no longer has skips it.

## The tables of cases

The cases of each rule of `shopping-list.js` are in a table: a JSON file in `tests/`. The [application](application.md) writes these rules again in Kotlin, and its tests read the same files, so the two are held to the same cases ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)). `tests/js/shopping-list.test.js` reads each table and runs the script on it. The application's page lists [the rules it has](application.md#the-rules-in-kotlin), with the tables that its tests read. A case says what goes in and what comes out, and nothing of how.

| Table | Rule | One row or case |
|---|---|---|
| `tests/numbers.json` | `number()`: how a quantity is written (RF-21). The build's tests read it too. | `value`, `mark`, and the `text` |
| `tests/figures.json` | `figure()`: how a [figure is written](nutrients.md#how-a-figure-is-written). The build's tests read it too. | `value`, `mark`, `whole` for an energy, and the `text` |
| `tests/scaled-amounts.json` | `scaled()` and `isScaled()`: an amount on a recipe page [at other servings](#the-servings-on-a-recipe-page) | `quantity`, the recipe's `own` servings, the `servings` set, `mark`, the `text`, and `scaled`: whether the page is scaled at all |
| `tests/scaled-figures.json` | `scaledFigure()`: a figure of the whole recipe at other servings | `value`, `own`, `servings`, `mark`, `whole`, and the `text` |
| `tests/list-data.json` | No rule: the data files that the tables below add up from | A name, and a data file as the [build writes one](build-script.md#the-data-file) |
| `tests/list-changes.json` | `pick()`, `drop()`, `tick()`, `remove()`, `putOn()` and `chooseStore()` | A `list`, the changes to `do` in order, the list that this `gives`, and whether it is `empty`: has no recipe |
| `tests/list-added-up.json` | `addUp()`: [adding up](#adding-up), what is left off, and [a chosen store](#a-chosen-store) | The `data` file's name, a `list`, and all that `addUp()` `gives` |
| `tests/list-tidied.json` | `tidy()` | `data`, a `list`, and the list that tidying `gives` |
| `tests/list-stored.json` | `empty()`, `stringify()` and `parse()`: [the stored list](#the-stored-list) | `new` is a new list. `written` has a `list` and what is `stored`, as JSON. `read` has a stored `text`, or `null` where nothing is stored, and the list it `gives`. |
| `tests/list-links.json` | `toFragment()`, `fromFragment()` and `same()`: [the link](#the-link) | `written` has a `list` and its `fragment`. `read` has a `fragment` and its `list`. `refused` has a `fragment` and its `error`. `no_list` has fragments that hold no list. `same` has two `lists`, and whether they are the `same`. |
| `tests/list-link-answers.json` | `linkAnswer()` | `data`, the reader's list as `mine`, the link's as `linked`, and the `answer` |
| `tests/list-as-text.json` | `capital()` and `asText()`: [the list as text](#the-list-as-text) | `capital` has a name `as_written` in the data file, a `language` and the `text`. `text` has `data`, a `list`, a `title`, and the `lines` of the text. |
| `tests/store-dates.json` | `dateText()`: the day a [store was checked](#the-store-on-the-lists-page) | `checked`, `language`, and the `text` |

What holds for every table:

- **A case with a `name` is one test,** and the name says what the case shows. A table without names is rows, and one test reads them all.
- **A list is written whole, as [the stored list](#the-stored-list) holds it,** with its version and every key.
- **A data file is named, and never written into a case.** A file of `tests/list-data.json` with `like` is the file of that name with the changes of `but` laid over it: an object is merged key by key, and any other value takes the place of the old one. `en` has no stores, as a data file from before the stores, and `stocked` is `en` with two.
- **`do` holds each change as a list:** the function's name, then what it is given after the list. `["tick", "egg", true]` ticks the eggs.
- **A text is its `lines`, joined by a line feed.** The last line is empty, because the text ends with a line feed.
- **The data files are in each site language,** with names that start with å, ä, ö, ё and й. The order of the names on a list and a name's capital letter are the browser's for the language, and another implementation has rules of its own for both. `en-marks`, `en-letters`, `sv-marks`, `fi-marks` and `ru-latin` hold names that tell such rules apart: with a mark, a hyphen, a digit, a capital, a letter of another language, and a letter of another script.
- **The repository's own recipes are cases too,** though no table holds them. The application's tests add them up with this script and with the Kotlin, and [compare](application.md#the-comparison-on-the-repositorys-own-recipes) the two. `tests/js/own-recipes.js` is this script's side of it.
- **The test file keeps what tests JavaScript itself:** a slug, an id or a store called `constructor`, a store or servings of a type that JSON can't write, and the time zone of the machine.

## Settings

These are constants in `shopping-list.js`. No file sets them.

| Setting | Default | Meaning |
|---|---|---|
| `VERSION` | `3` | The version of the stored list and of the link |
| `STORAGE_KEY` | `recipes.list` | Where the list is kept in local storage. The start page's script keeps the language under `recipes.language`. The list's script writes `recipes.probe` and removes it at once, to learn whether storage works. |
| `MAX_SERVINGS` | `99` | The most servings a reader can set for a recipe, on its page or on the list |

## Files

| Path | What |
|---|---|
| `site/static/shopping-list.js` | The list without the page: adding up, following a chosen store, scaling an amount and a figure, the stored list, the link, the text, and the day a store was checked |
| `site/static/shopping-list-page.js` | The buttons, the count in the header, the servings, the amounts and the whole recipe's figures on a recipe page, and the list's page |
| `site/templates/list.html` | The list's page, with its texts, the choice of a store and its `<template>` elements |
| `site/static/site.css` | The look of the list's page: the shelves as one column, and the list on paper |
| `site/templates/pick.html` | The button that picks a recipe, on an index and on a recipe page |
| `site/templates/stepper.html` | The control that sets a recipe's servings, on its page and on the list's |
| `tests/js/shopping-list.test.js` | The Node tests of `shopping-list.js`: they run the script on each table of cases, and hold what tests JavaScript itself |
| `tests/js/own-recipes.js`, `tests/js/own-recipes.test.js` | The script's side of the application's [comparison](application.md#the-comparison-on-the-repositorys-own-recipes): the lists that are made from a data file, with what the script gives for each. It is no test. Its Node test holds the lists it makes. |
| `tests/numbers.json`, `tests/figures.json`, `tests/scaled-….json`, `tests/list-….json`, `tests/store-dates.json` | [The tables of cases](#the-tables-of-cases) |
| `tests/test_tables.py` | The test that every table is read by the Node tests and by the application's tests in Kotlin, and named on this page or the [search](search.md#the-table-of-cases)'s. Its `NOT_YET` lists the tables of a rule that the application does not have yet, and is empty today. |
| `tests/test_build_site.py` | The list's page as the build writes it, and the script run on the built data file. The cases that run the script are skipped where Node is not installed. |
| `tests/test_app_data.py` | The data file as the application's data holds it, held to the file of the same build (AD-17) |

Run the Node tests from the repository root. They use Node's own test runner and install nothing:

```bash
node --test tests/js/*.test.js
```

## Pitfalls

- **A rule changes in its table first** (ADR 0021). Add the case to the table, see the Node tests fail, then change the script, and the Kotlin where the application has the rule. A case written into the test file holds the script alone, and the application is never held to it.
- **A row holds the keys its test reads, and no other.** The Node tests fail on a key that they do not read, on a part of a table that they do not know, and on a table with no row. So a case that is written in a new form fails until a test reads it. The Kotlin tests refuse the same. `tests/test_tables.py` fails on a table that no Node test reads, and on one that no Kotlin test reads unless its `NOT_YET` names it.
- **A scaled amount is the number its float holds, not the one a reader works out by hand.** 0.75 for ten servings is `0.07` for one and `0.23` for three, though 0.075 and 0.225 are both ties. `scaled()` and `scaledFigure()` multiply before they divide, and `tests/scaled-amounts.json` and `tests/scaled-figures.json` hold rows that the other order gets wrong. Another implementation does the arithmetic in the same order, or differs in the last digit.
- **The order of names, a capital letter and a store's day are Node's in the tables.** Node writes them as a browser does, from the language rules it was built with. A newer Node may write a month another way: the row then fails with no change to the script, and the table changes first. The application asks no browser: it has the order of names and a store's day [written out](application.md#the-rules-in-kotlin) in Kotlin, which then change with the table.
- **The data file and the script change together** (ADR 0008). The [application's data](../reference/application-data.md#the-shopping-list) holds the data file whole, as its `list` (AD-17), so a change to the file's form is a change to that contract too. `test_the_data_file_is_what_the_shopping_list_script_reads` adds up a built data file with the script, and fails when one moves without the other. It is skipped where Node is not installed, and CI runs it.
- **No test runs `shopping-list-page.js`.** Check the list in a browser when you change it, a template or the stylesheet: [Preview the site](../guides/preview-the-site.md#5-check-the-shopping-list).
- **The script and a template name the same attributes.** The script finds its parts by `data-` attributes, such as `data-pick` and `data-list-template`. Rename one in both places. A part the script can't find stops the script. `test_the_shopping_list_s_script_finds_its_parts_on_the_pages` reads the names out of the script and looks for each on a page. It can't tell whether the script fills the part.
- **The notice on a scaled recipe must not get the class `notice`.** The stylesheet leaves that class off paper, and a scaled recipe is printed with its notice. Its class is `servings-notice`.
- **A part that is `hidden` must stay out of sight.** The stylesheet has a rule for `[hidden]` that beats a class's `display`. Without it the buttons show before the script runs, and without scripts.
- **A link is answered only once the data file has loaded.** `readLink()` in `shopping-list-page.js` runs before that, and can't know which recipes the site has. It keeps the link until `answerLink()` can ask `linkAnswer()`. Answered earlier, a link whose recipes are gone would ask a reader to give up their list for an empty one. When the data file can't be fetched, the link stays in the address and nothing is stored.
- **Look a slug or an id up with `own()`,** never as `table[key]`. A link can name any slug of the right form, and `constructor` is one: every object answers to that name with a function. Read as a recipe, it stops the list's page each time it opens. A Node test holds a link that names it. The same goes for an ingredient's shelf in a store. A store is found by going through the data file's list of them, which answers to no such name.
- **The page draws the walk before the store sections, and counts both.** `addUp()` gives a chosen store's items in `walk` and the rest in `sections`. A page that draws `sections` alone, or hides the items when `sections` is empty, loses every item that has a shelf.
- **A new place a store's shelves come from needs its sentence on the list's page.** The build asks for a site text `list_store_from_…` for each value of `from` in the recipe check (RF-36), and `list.html` has a part for each. A test holds the parts to the recipe check's list.
- **The sentence with the day must read with any date after it.** The browser writes the day where `{date}` stands. A Russian date ends in "г.", so the Russian `list_store_checked` has no full stop of its own.
- **The shelves' column needs subgrid.** In a browser without it each line lays itself out: labels of one length still line up, and a longer one pushes its own line's name to the right. Nothing is lost.
- **A rule for the lines of the walk comes after the rules for every line of the list.** `.list li` and `.list-walk li` weigh the same in the stylesheet, so the later one wins. Moved above, the walk's lines lose their column.
- **The script makes three addresses the build can't check:** the data file's, which the page names in `data-list`, a recipe's, which is its slug and a `/`, and the `address` of a chosen store's own site, which the recipe check holds to a web address (RF-36). The last is a link to another host. It loads nothing until a reader follows it. The [link check](build-script.md#links) reads only `href` and `src` in the built pages.
- **Copying needs a page served over https, or from `localhost`.** Elsewhere the browser refuses, and the page shows the text to copy by hand.
- **A new word on the list's page is a site text.** It needs the [three places](build-script.md#pitfalls) every site text needs, and its `$name` in `list.html`. The build fills `list.html` with every text whose key starts with `list_`. Never write a word in a script.
- **The list is sorted by the browser's rules for the page's language,** not by letter code as the [index](build-script.md#pitfalls) is. So the two can order the same names differently. `tests/list-added-up.json` holds the order in each site language: å, ä and ö after z in Swedish, ä and ö after z and w after v in Finnish, ё with е and й after и in Russian, and a name of two words before a longer word that starts like it.
- **A sum in two units is rounded to two decimals of the larger.** 1 l and 1 tsp are shown as `1 l`, and the teaspoon is gone. That is close enough to shop by, and not to cook by.
- **`0.01` can stand for less.** Two decimals hold nothing under 0.005, and an amount scaled below that is written as `0.01`, on the list and on a recipe page (RF-21). The page then shows more than the recipe needs, and never nothing. Both `number()` functions write it, and `tests/numbers.json` holds the case for the two. No recipe on the site gets there at any servings a reader can set.
- **The list can't tell two alternatives apart.** Adding is by ingredient, so an ingredient in two alternatives of one choice is added with the amounts of both. `focaccia` has dried oregano in two of its toppings, and the list then shows twice what one topping needs (ADR 0016).
- **A line with no mark is needed.** `totals()` takes a line for one that is left off only when the data file says `off` is `true`. A build that stops writing the mark puts every topping back on the list, and no error shows it. `test_the_shopping_list_script_leaves_off_what_the_data_file_marks` adds up a built data file.
- **The cross relies on a tidy list.** `remove()` takes back an addition before it removes anything. An addition that adds nothing would make the first press of the cross seem to do nothing, so `tidy()` drops such an addition, and the page tidies the list before each time it draws it.
- **A page with the old script reads a list of version 3 as empty.** That is a page that was open when the site changed. It reloads by itself when the new [service worker](offline.md#how-it-works) takes over, so the two meet only for that moment. A recipe picked on such a page in that moment starts a new list.
- **A list of version 1 looks different once read.** A line that a recipe now leaves off was on that list, and is under it now. Its tick is kept, and shows again when the reader adds the ingredient.
- **A step and a note are not scaled.** Each is a text, so an amount in it stays that of the recipe's own servings. Backlog item 018 is about it.
