<!-- last_reviewed: 2026-12-23; review_every: 180 -->
# Build script

`tools/build_site.py` turns the recipe files into the website: a start page, and for each site language an index, a page per recipe with the [estimate](nutrients.md#the-estimate-on-a-recipe-page) of what a serving and the whole recipe hold, the [shopping list](shopping-list.md)'s page and the page of the [ingredients' figures](nutrients.md) ([ADR 0006](../adr/0006-build-the-site-with-a-standard-library-python.md)). It also writes [the page for an address that does not exist](#the-page-for-an-address-that-does-not-exist), [the notice for a page that is not kept](#the-notice-for-a-page-that-is-not-kept), what the [search](search.md) finds a recipe by, and the service worker that keeps the site [in a reader's browser](offline.md). The Pages workflow runs it on every push to `main` and publishes what it writes ([ADR 0005](../adr/0005-publish-from-a-public-repository-to-a-public.md)). It needs only Python 3.11 or later. It writes to the output folder, and to a temporary folder beside it that it removes. A build that fails leaves the output folder as it was, so half a site is never published. When it is asked to, it also writes [the application's data](#the-applications-data), which is no part of the site, into a folder of its own ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)).

## How it works

```text
recipe_check.load ───► the collection, or its problems: stop
        │
site/texts.toml ─────► the site's own texts, checked for every site language: stop on a gap
site/templates/ ─────► the page templates
        │
        ▼
a new folder beside the output folder:
    index.html                       the start page
    404.html                         the page for an address that does not exist
    not-kept.html                    the notice for a page that is not kept offline
    <language>/index.html            the index of a language
    <language>/<slug>/index.html     a recipe in a language
    <language>/shopping-list.html    the shopping list's page
    <language>/shopping-list.json    the shopping list's data file
    <language>/nutrition.html        the page of the ingredients' figures
    photos/<slug>/<photo>            each photo a recipe lists, copied as it is
    static/                          site/static/, copied as it is
    sw.js                            the service worker, which names every file above
        │
        ▼
every link in every page is checked: stop on a broken one, and delete the new folder
        │
        ▼
with --app, a second new folder gets the application's data: nothing of it is in the first
        │
        ▼
each new folder takes the place of its own: the output folder, and the folder of the application's data
```

Run it from the repository root:

```bash
python3 tools/build_site.py
```

[Preview the site](../guides/preview-the-site.md) says how to look at the result in a browser.

What a page shows:

- **The same recipe has the same address in every language** but for the language's folder: `sv/artsoppa/` and `fi/artsoppa/` ([ADR 0007](../adr/0007-one-recipe-file-holds-every-language-ingredients-have.md)). The language switcher on a recipe leads to that recipe in each language. On an index it leads to the other indexes, and on the shopping list's page and on the page of the ingredients' figures to that page.
- **Every page of a language** has a link to the shopping list in its header. It loads the script that remembers a chosen language, the list's two scripts, and the script that registers the [service worker](offline.md).
- **An index** lists the recipes by title in its language, each with its main photo, its description, its total time, its tags and the button that picks it for the shopping list. Above them it has the [search](search.md): a box, and a button for each tag that a recipe carries. Each recipe's card holds what the search finds it by. Under them it has a link to the page of the ingredients' figures and, where the settings have `application` (RF-40), a link to where the Android application is ([ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md)). That link leads to another host, and the page loads nothing from it.
- **A recipe page** shows its main photo under the heading, and any other photo after the notes. Under its facts it has the same button, with a control for the servings, which also sets the servings and the amounts [the page shows](shopping-list.md#the-servings-on-a-recipe-page). The build writes the recipe's own, and a page without scripts keeps them. Above the method it has a notice that the method and the notes are written for the recipe's own servings. The build writes it hidden, and the script shows it while the page's servings differ. Each of its tags is a link to the index, filtered by that tag. Under the recipe, above its source, it has the estimate of the energy and the nutrients of one serving and of the whole recipe, with the notice that says what the figures are: [nutrients](nutrients.md#the-estimate-on-a-recipe-page). The whole recipe's figures follow the servings on the page, as the amounts do. A recipe with no line that can be counted has none.
- **The shopping list's page** holds the list's texts and no list. The list's script draws the list in the reader's browser: [shopping list](shopping-list.md#how-it-works).
- **The page of the ingredients' figures** shows what 100 g of each ingredient of the catalogue holds, and names the food tables the figures come from: [nutrients](nutrients.md#how-it-works). It shows no figure of a recipe: a recipe's own page has those.
- **The page for an address that does not exist** says in every site language that the page was not found, and links to each index: [below](#the-page-for-an-address-that-does-not-exist).
- **The notice for a page that is not kept** says so in every site language, and links to each index: [below](#the-notice-for-a-page-that-is-not-kept).
- **An ingredient line** shows the name, then the amount, then the note, in the unit and with the decimal mark of the language. The rules are RF-18 to RF-21 in the [recipe format](../reference/recipe-format.md#how-an-ingredient-is-shown).
- **An optional ingredient** says so in brackets after its name, with the site text `optional` (RF-25, RF-27). The words stand inside the name's element, so that they wrap with the name on a narrow screen.
- **A group of ingredients** has its heading above its lines, as a list of its own under the section's heading (RF-23, RF-24). On the site the groups show on the recipe page only: the recipe data, the search and the [data file](#the-data-file) hold the ingredients as one list. The application's data holds the groups as the page lays them out (AD-11).
- **The groups a cook chooses one of** stand together in a box, under the site text `one_of` (RF-26, RF-27). A rule down the side of the box shows where the choice ends, on paper too. A screen reader gets the box as a group with that text for its name.
- **A time** is shown in hours and minutes: 840 minutes is `14 h`. A step's own times (RF-39) are on no page and in no file of the site (ADR 0021). They are in the application's data.
- **On paper** every page of a language leaves out the header and the buttons. A recipe keeps its main photo and no other, shows the ingredients beside the method, and writes out a web source's address. A recipe at other servings than its own keeps the notice that says so. A recipe's estimate is left out, with its notice. The page of the ingredients' figures writes out the address of each food table and of its licence, and starts its entries on a sheet of their own. The shopping list's page has [its own](shopping-list.md#how-it-works). The rules are the `@media print` part of the stylesheet.
- **The source** stands at the end of every recipe page ([ADR 0010](../adr/0010-source-material-is-never-committed-web-recipes-are.md)). A web recipe links to its address, and the link's words are the source's `title`, or the host's name without one.

## Links

Every address inside the site is relative to the page it is on: `../../static/site.css`, never `/static/site.css`. So the site works at whatever path it is served under (ADR 0005).

Two things need a full address, and the build writes it from `address` in `site.toml` (RF-22):

- **A page's head** names pages and photos for a search engine and for a shared link: [What a search engine reads](#what-a-search-engine-reads). Of these the link check reads the `<link rel="canonical">` and the `<link rel="alternate">`.
- **The page for an address that does not exist** is served at any depth, so a relative link on it would lead somewhere else each time. Its links, its stylesheet and its script all have full addresses.

The build checks every `href` and `src` of the pages it wrote, and fails on:

- an address that starts with `/`;
- an address that leaves the built tree, or leads to no file in it;
- anything but a link (`<a>`) that points at another host, because a page loads nothing from one;
- a `canonical` or `alternate` address that is not under `address`, or that names no page of the built tree;
- anything in `404.html` that is not under `address`, or that names no file of the built tree. So a relative link is refused there.

## What the script scales from

A recipe page holds what the shopping list's script needs to write its amounts, and the whole recipe's figures in its [estimate](nutrients.md#the-whole-recipe-at-other-servings), for other servings:

| Attribute | On | Holds |
|---|---|---|
| `data-own-servings` | The recipe | The recipe's own servings |
| `data-decimal-mark` | The recipe | The language's decimal mark |
| `data-servings-fact` | The servings among the facts | Nothing: it marks the number that follows the control |
| `data-servings-notice` | The notice above the method | Nothing: it marks what the script shows while the servings differ from the recipe's own. It is `hidden` as the build writes it. |
| `data-quantity` | The number of an amount | The quantity in the unit the language shows it in (RF-20), not rounded, with a point whatever the language |
| `data-figure` | Each number of the whole recipe in the estimate | The sum of the whole recipe at its own servings, not rounded, as a script reads a number: never with the language's decimal mark. It is a float that is written as the sum is ([nutrients](nutrients.md#pitfalls)). |
| `data-whole-number` | The same element, for the energy's two numbers | Nothing: it marks a figure that is written as a whole number whatever its size |

The unit's label and the no-break space stand outside the number, so the script never writes them. An ingredient with no quantity carries nothing, and neither do the estimate's figures for one serving, which the servings on the page do not change. All that the script reads of the estimate is inside the estimate's own element. The recipe data always holds the recipe's own servings and amounts.

## The start page

`index.html` at the site's address belongs to no language. Its script, `static/language.js`, sends the reader on to:

1. the language they chose last, if there is one;
2. else the first language their browser asks for that is a site language;
3. else the first site language in `site.toml`.

A click on a language's link is a choice, on the start page, in the language switcher, on the page for an address that does not exist or on the notice for a page that is not kept. It is kept in the browser's local storage, under `recipes.language`, and nowhere else. Opening a page in another language is not a choice. Without scripts the start page lists the languages as links.

## The page for an address that does not exist

GitHub Pages answers with `404.html`, at the top of the site, for every address under the site's path that leads nowhere. The page belongs to no language, like the start page. It shows the site's name and the text `not_found` in every site language, and a link to each index. It loads `static/language.js` only to remember a language the reader chooses, and never sends the reader on by itself.

When the settings have no `address`, the build writes no `404.html`, and the reader gets GitHub Pages' own page.

## The notice for a page that is not kept

Without a connection, the [service worker](offline.md#how-it-works) answers with `not-kept.html` for a page that the reader's browser does not keep. The notice belongs to no language. It shows the site's name and the text `not_kept` in every site language, and a link to each index. Like the page for an address that does not exist, it loads `static/language.js` only to remember a choice.

Its links are relative to the top of the site, where the file is, so the build writes it with or without an `address`. The worker makes them hold [at any depth](offline.md#pitfalls).

## What a search engine reads

The head of a page holds what a program reads and a reader does not see. Its full addresses are built from `address` in `site.toml` (RF-22). When the settings have none, the two kinds of `<link>` and every `og:` tag are left out.

| In the head | On | Holds |
|---|---|---|
| `<link rel="canonical">` | The start page, an index, a recipe page, the page of the ingredients' figures | The page's own address |
| `<link rel="alternate" hreflang="…">` | The same pages | The page's address in each site language. `x-default` is the page for a reader whose language the site lacks: the start page for the start page and an index, and the page in the first site language for a recipe and for the ingredients' figures. |
| `<meta property="og:…">` | An index, a recipe page, the page of the ingredients' figures | What a link shows when it is sent in a message: the title, the description, the site's name, the address and, on a recipe, the main photo |
| `<script type="application/ld+json">` | A recipe page | The recipe as schema.org's `Recipe`. It is written without `address` too, and then lacks its `url` and `image`. |
| `<meta name="robots" content="noindex">` | The shopping list's page, the notice for a page that is not kept | Nothing to find: a reader's list is in their own browser, and the notice is for a reader without a connection |

The recipe data holds the title, the description, the servings, the total time, the tags' names, the steps, and each ingredient as a line of text in the order a page shows it (RF-18, RF-20, RF-21). It holds every ingredient, and does not say which one is optional or which groups are alternatives. It holds no figure of energy or of a nutrient ([ADR 0023](../adr/0023-the-estimate-counts-what-every-cook-needs-on.md)). It names the source as the page does ([ADR 0010](../adr/0010-source-material-is-never-committed-web-recipes-are.md)): a web recipe's address or a book as `isBasedOn`, and a person who is named as `author`.

A browser does not run the recipe data. The build writes `<`, `>` and `&` in it as JSON escapes, so no text of a recipe can end the script.

## Output

- Each problem is one line. A problem in a recipe is the [recipe checker](recipe-checker.md#output)'s own line. A problem in a site text or a template starts with `<path>:<line>:`, and a broken link with the page it is on. The two that only `--app` brings end with the id of a rule of the [application data](../reference/application-data.md#the-folder), `(AD-1)` or `(AD-3)`.
- The last line is `build_site: OK (<n> page(s), <m> recipe(s), <k> language(s)) in <folder>`, or `build_site: <n> error(s), nothing built`.
- With `--app`, the line before the last is `build_site: the application's data, version <v>, in <folder>`.
- The exit code is 0 when the site was built and 1 when it was not. It is 2 when the script itself failed, with the message on standard error.

## Settings

| Setting | Default | Meaning |
|---|---|---|
| `--root DIR` | the repository the script is in | The folder that holds `site.toml`, `catalogue/`, `recipes/` and `site/`. The tests use it. |
| `--out DIR` | `_site/` in the root | The output folder. The build empties it first, and refuses a folder that holds files it did not write. |
| `--app [DIR]` | not written | Also write [the application's data](#the-applications-data). Without `DIR` it goes to `_app/` in the root. The build empties that folder first, as it does the output folder, and refuses one that is the output folder, inside it or around it. |

The site languages, their order, the site's `address` and the address where the application is, `application`, come from `site.toml`, which the [recipe format](../reference/recipe-format.md#settings) describes.

## The site's own texts

`site/texts.toml` holds every word on a page that comes from neither a recipe file nor the catalogue. Each key is a table with one entry per site language, like a text in a recipe file. The build stops on a key the script does not know (`TEXT_KEYS`), on a known key that is missing, and on an entry that is missing, empty or in a language the site lacks.

| Key | Where it is shown |
|---|---|
| `language_name` | The language's own name, in the language switcher, on the start page, on the page for an address that does not exist and on the notice for a page that is not kept. The entry for `fi` is "Suomi", in every language. |
| `site_title` | The header, the browser's tab and the heading of the index. The start page, the page for an address that does not exist and the notice for a page that is not kept show the entries of every site language. |
| `language_switcher` | What a screen reader calls the language switcher |
| `skip_to_content` | The link a keyboard reaches first, which jumps over the header |
| `no_recipes` | An index with no recipe on it |
| `application_link` | The link under an index's recipes to where the Android application is (RF-40). Only a page of the site shows it (AD-7). |
| `not_found` | The page for an address that does not exist, which shows the entries of every site language |
| `not_kept` | The notice for a page that is not kept, which shows the entries of every site language |
| `servings`, `active_time`, `total_time` | The labels of a recipe's facts. The number follows the label, so no word changes its form with it. `servings` also labels the control for the servings, on a recipe page and on the shopping list's page. |
| `servings_notice` | What a recipe page says above the method while its servings differ from the recipe's own: the ingredients' amounts are changed, and an amount in a step, in a note of the recipe or in a note on an ingredient is for the recipe's own servings. The build puts those servings where `{servings}` stands, and stops on an entry without it. |
| `hours_short`, `minutes_short` | The abbreviations after a time |
| `decimal_mark` | How the language writes a number: `,` or `.` (RF-21) |
| `ingredients`, `method`, `notes` | The headings on a recipe page. `ingredients` is also the heading above the entries on the page of the ingredients' figures. |
| `optional` | What an ingredient line says, in brackets after the name, when the cook may leave the ingredient out (RF-27) |
| `one_of` | The sentence above the groups of ingredients that a cook chooses one of (RF-27) |
| `source` | The label before a recipe's source |
| `source_own` | The source of a recipe of your own |
| `source_person` | The source of a recipe a person gave you. The build puts the name where `{name}` stands, and stops on an entry without it. |
| `source_person_unnamed` | The same, when the recipe names no one |
| `source_book` | The source of a recipe from a book, with `{title}` and `{author}` in the same way |
| `list_title` | The link to the shopping list in the header, and the heading and the tab of the list's page. The application's build also writes it as the name and the first heading of the [widget](application.md#the-widget). |
| `list_add`, `list_drop` | The button that picks a recipe, and what it reads once the recipe is picked |
| `list_fewer`, `list_more` | What a screen reader calls the two buttons beside the servings |
| `list_unavailable` | The list's page until its script takes over: without scripts or storage there is no list |
| `list_recipes`, `list_to_buy`, `list_off` | The headings on the list's page: the picked recipes, the items, and what is left off |
| `list_empty`, `list_browse` | A list with no recipe, and the link beside it that leads to the index |
| `list_remove` | The button beside a picked recipe, and what a screen reader calls the cross beside an item |
| `list_store`, `list_store_none` | The label of the [choice of a store](shopping-list.md#the-store-on-the-lists-page) on the list's page, and the choice that is no store |
| `list_store_checked` | Under the choice: the day the chosen store's shelves were last checked whole. The reader's browser writes the day where `{date}` stands, and the build stops on an entry without it. |
| `list_store_from_walk`, `list_store_from_site` | After that sentence: where the chosen store's shelves come from. The build asks for one for each value of a store's `from` (RF-36). The one for a store's own site is a link to the site. |
| `list_store_rest` | The heading over the items that have no shelf in the chosen store |
| `list_shelf` | What a screen reader says before an item's shelf |
| `list_off_hint` | The sentences under the heading of what is left off. They name each kind: a staple, what a recipe says the cook may leave out or chooses between, and what the reader removed. |
| `list_put_on` | The button that puts on the list an item that is left off |
| `list_copy_link`, `list_copy_text` | The two buttons that share the list |
| `list_copied`, `list_copy_manual` | What the page says after copying, and when the browser refused to copy |
| `list_clear`, `list_clear_confirm` | The button that empties the list, and what the browser asks first |
| `list_link_found`, `list_link_use`, `list_link_keep` | What a reader with a list of their own sees on opening a shared link, and the two choices |
| `list_link_unreadable` | A shared link that can't be read |
| `list_link_empty` | A shared link that names no recipe the site has |
| `list_load_failed` | The data file could not be fetched |
| `app_back` | In the [application](application.md#the-screens) alone, as each `app_…` text: what a screen reader calls the arrow that leads back from a screen. No page of the site shows one, and the build fills none into a page. |
| `app_licences`, `app_licences_text` | The link under the application's index and the heading of the screen it opens, and the sentence above the libraries that the application packs |
| `app_list_read_hint`, `app_list_read` | On the application's [screen of the shopping list](application.md#the-shopping-lists-screen): the sentence that says how a list moves there from a browser, and the button that reads a link from what the reader copied |
| `app_list_no_link` | What the application says when what was copied, or shared with it, holds no list |
| `app_list_link_empty` | What the application says of a link that names no recipe it has, where the site says `list_link_empty`: a recipe of the link may be newer than the application |
| `app_cancel` | The button that answers no when the application asks before it empties the list |
| `app_widget_done` | What the application's [widget](application.md#the-widget) says in the place of its list when recipes are picked and nothing is left to buy |
| `app_timer_start` | The button under a step that starts one of the application's [timers](application.md#the-timers). The time, as the build writes one, stands where `{time}` is. |
| `app_timer_left` | What is left of a running timer, on its step and among the timers above the screens. A clock that counts down stands where `{left}` is. |
| `app_timer_stop` | The button that stops a timer: on its step, among the timers and in its notification |
| `app_timer_step`, `app_timer_up` | Which time a timer is for, under its recipe's title, among the timers and in its notification: while it runs, and once its time is up, when its step says so too. The step's number stands where `{step}` is, and the time where `{time}` is. |
| `app_timers`, `app_timers_ring` | The heading of the timers above the screens, and the names that the phone's settings give the two kinds of notification: of a timer that runs, and of one that rings |
| `app_timer_silent` | What the timers say while the phone lets the application show no notification: a timer rings by one |
| `search_label` | The label above the search box on an index, which is also what a screen reader calls the box |
| `search_tags` | What a screen reader calls the buttons that filter by tag |
| `search_shown` | The label before the number of recipes that a search shows. The number follows the label, as in a recipe's facts. |
| `search_reset` | The button that ends a search and shows every recipe |
| `search_none` | A search that no recipe matches |
| `nutrition_title` | The title and the heading of the page of the [ingredients' figures](nutrients.md), and the link to it under an index's recipes |
| `nutrition_intro` | The sentences under that heading: what the figures are of. They are also the page's description for a search engine. |
| `nutrition_how` | The heading above how the figures of a recipe are estimated |
| `nutrition_how_sum`, `nutrition_how_left_out`, `nutrition_how_estimate` | The three paragraphs under it: how an amount becomes a weight and the weights a sum, what the sum leaves out, and that it is an estimate and not dietary advice (ADR 0023) |
| `nutrition_sources`, `nutrition_sources_text` | The heading above the food tables, and the sentences that say the figures are the food tables' own, rounded and worked out ([ADR 0017](../adr/0017-nutrient-figures-come-from-open-food-tables-a.md)) |
| `nutrition_edition`, `nutrition_licence` | The labels before a food table's edition and its licence |
| `nutrition_per_100g` | What stands above an ingredient's figures: that they are for 100 g |
| `nutrition_none` | The entry of an ingredient that has no figures |
| `nutrition_source` | Where an ingredient's figures come from. The build puts the food table's name where `{table}` stands and the food's id where `{id}` stands, and stops on an entry without either. |
| `nutrition_weight_dl`, `nutrition_weight_pcs` | The words before what a decilitre and a piece of an ingredient weigh. The weight follows them. The Russian entry names the decilitre as 100 ml. |
| `nutrition_from_table`, `nutrition_from_scale` | Where a weight came from, in brackets after it: the ingredient's food table, or the owner's scale |
| `estimate_title` | The heading above the [estimate](nutrients.md#the-estimate-on-a-recipe-page) on a recipe page |
| `estimate_per_serving` | The heading of the first column of figures: that they are for one serving |
| `estimate_whole_recipe` | The heading of the second column: that its figures are for the whole recipe. It names no number of servings, because the column follows the servings on the page. |
| `estimate_more` | What a reader chooses to open the vitamins and the minerals, which are closed at first |
| `estimate_notice` | The start of the notice under the figures: that they are an estimate, worked out from the raw ingredients, and that cooking changes some of them. It covers both columns, so it names neither ([ADR 0023](../adr/0023-the-estimate-counts-what-every-cook-needs-on.md)) |
| `estimate_not_counted` | The ingredients that the estimate leaves out for lack of a quantity, of figures or of a weight, on a recipe that has one. The build puts their names where `{names}` stands, with a comma between them, and stops on an entry without it. |
| `estimate_do_without` | That an optional ingredient and the alternatives of a choice are not counted. Only a recipe that has one of them shows it. |
| `estimate_no_advice` | The notice's last sentence: that the estimate is not dietary advice |
| `estimate_how` | The link that ends the notice, to the page of the ingredients' figures, which says how the figures are worked out |
| `figure_energy` | The name of the energy, which a page shows on one line in both units. The `figure_…` and `unit_…` texts serve the page of the ingredients' figures and a recipe's estimate alike. |
| `figure_fat`, `figure_carbohydrate`, `figure_fibre`, `figure_protein`, `figure_salt` | The names of the figures of a food label |
| `figure_saturated_fat`, `figure_sugars` | The names of the two figures that are part of another. Each says so, and stands under fat or under carbohydrate. |
| `figure_vitamin_a`, `figure_vitamin_d`, `figure_vitamin_b12`, `figure_vitamin_c`, `figure_folate` | The names of the vitamins |
| `figure_calcium`, `figure_iron`, `figure_potassium` | The names of the minerals |
| `unit_kj`, `unit_kcal`, `unit_g`, `unit_mg`, `unit_ug`, `unit_ug_rae` | The units of the figures: kilojoules, kilocalories, grams, milligrams, micrograms, and micrograms of retinol activity equivalents for vitamin A. `unit_g` also follows a weight. |

The build asks for a `figure_…` text that names each figure of the [recipe format](../reference/recipe-format.md#figures), where the two energies share one, for one `unit_…` text for each of their units, and one text for each measure that has a weight and for each place a weight comes from. So a figure the format gains stops the build until it has its name.

The docs checker fails on a key in `site/texts.toml` that this page does not name.

## The data file

`<language>/shopping-list.json` holds what the shopping list adds up from, in that language ([ADR 0008](../adr/0008-the-shopping-list-lives-in-the-browser-with.md)). It changes together with the script that reads it, `site/static/shopping-list.js`, and with `DataFile.kt` of the [application](application.md#the-rules-in-kotlin)'s rules, which reads the same file from the application's data. The [shopping list](shopping-list.md#adding-up) page says how the script adds it up. The [application's data](#the-applications-data) holds the same file whole, as `list` in each language's file (AD-17).

| Key | Holds |
|---|---|
| `language` | The language's code |
| `decimal_mark` | The language's decimal mark |
| `sections` | A list of the store sections in the order of the shop, each with its `id` and its `name` |
| `units` | Each unit by id: its `dimension`, its `factor`, its `label`, and `show_as` where the language shows it as another unit |
| `ingredients` | Each ingredient by id: its `name`, its `section` and whether it is a `staple` |
| `recipes` | Each recipe by slug: its `title`, its `servings` and its `ingredients`, each with its `id` and, where it has them, its `quantity` and `unit` as the recipe file has them. A line the list leaves off has `off`, which is `true`. |
| `stores` | A list of the [stores](../reference/recipe-format.md#stores) in the order of `catalogue/stores.toml`, each as the table below has it. A site with no store has an empty list. |

`Site.left_off` decides which lines get `off`: one whose ingredient is optional (RF-25), and one in a group that is one of several (RF-26). The script reads only the mark, and leaves such a line off the list until the reader adds its ingredient ([ADR 0016](../adr/0016-the-shopping-list-leaves-off-what-a-cook.md)). A line without the mark is one every cook needs.

`Site.store` writes a store. The list's page [offers every store](shopping-list.md#the-store-on-the-lists-page), and the script follows the one a reader's list names ([ADR 0020](../adr/0020-the-list-follows-a-chosen-store-s-shelves.md), [A chosen store](shopping-list.md#a-chosen-store)):

| Key | Holds |
|---|---|
| `id` | The store's catalogue id, which a stored list and a link name |
| `name`, `from`, `shelves` | As the store's entry has them |
| `checked` | The entry's date, as text: `2026-12-22` |
| `address`, `credit` | As the entry has them. A store whose entry has none has no such key. |
| `walk` | As the entry has it, in the same order. The build never sorts it (RF-37). |

The [recipe format](../reference/recipe-format.md#stores) says what each field means. A store's fields are facts, and not translated (RF-34), so every language's data file holds the same stores. `terms_read` stays in the catalogue: no page shows the day a site's terms were read.

## The application's data

The Android application packs the recipes when it is built, and shows no page of the site (ADR 0021). So the build writes everything a page shows a second time, as data: the application's data. Its form is a contract, and [application data](../reference/application-data.md) is its home. This section says how the build writes it.

Ask for it from the repository root:

```bash
python3 tools/build_site.py --app
```

The build then writes the site as always, and `_app/` beside it:

```text
_app/
    data.json                the version of the form, the site's address and the languages
    <language>.json          everything the application shows in a language
    photos/<slug>/<photo>    each photo a recipe lists, copied as it is
```

- **The site is the same with it and without it.** Nothing of the data is in the output folder, and the service worker's lists name none of it (AD-1). The Pages workflow runs the build with no argument, so it never writes the data.
- **The data needs the site's `address`** (AD-3). The application writes a shopping list's link to the published site. Without `address` in `site.toml` the build stops, and writes no site either.
- **A page and the data come from the same function.** What a reader of the site sees and what a reader of the application sees must not differ, so neither is worked out twice:

  | In a language's file | Written by | With what a page uses |
  |---|---|---|
  | `texts` | `Site.app` | The site texts but for `APP_WRITTEN` and `SITE_ONLY` (AD-7) |
  | `tags` | `Site.app` | `Site.used_tags`, which gives an index its buttons |
  | A recipe | `Site.app_recipe` | `Site.time`, and `Site.found_by`, which gives a card what a search finds it by |
  | A recipe's `ingredients` | `Site.app_recipe`, `Site.app_line` | `Site.parts`, which lays the lines out in groups and choices, and `Site.amount` |
  | A recipe's `source` | `Site.app_source` | The site texts that `Site.source` fills |
  | A recipe's `estimate` | `Site.app_estimate` | `Site.sum`, `Site.serving`, `Site.figure_rows` and `Site.left_out` |
  | `nutrition` | `Site.app_food` | `Site.tables`, `Site.foods`, `Site.figure_rows` and `Site.weights` |
  | `list` | `Site.app` | `Site.data`: the [data file](#the-data-file) as it is |

- **A text is plain there.** A page escapes a text, and the data holds it as the files write it (AD-5). `filled()` fills a site text's placeholders as plain text, where `fill()` does it for a page.
- **`APP_VERSION` is the version of the form.** [Versioning](../reference/application-data.md#versioning) says when it rises.

## Files

| Path | What |
|---|---|
| `tools/build_site.py` | The build script |
| `site/texts.toml` | The site's own texts |
| `site/templates/page.html` | The shell of every page in a language: the head, the header and the language switcher |
| `site/templates/start.html` | The start page |
| `site/templates/not-found.html` | The page for an address that does not exist, which the build writes as `404.html` |
| `site/templates/not-kept.html` | The notice for a page that is not kept, which the service worker shows |
| `site/templates/index.html`, `site/templates/card.html` | The index, and one recipe on it |
| `site/templates/search.html` | The search on an index ([search](search.md#files)) |
| `site/templates/sw.js` | The service worker. The build fills in its version and its lists of files, and writes it as `sw.js` at the top of the site ([offline use](offline.md#files)). |
| `site/templates/recipe.html` | A recipe page |
| `site/templates/estimate.html` | The estimate on a recipe page, with its notice ([nutrients](nutrients.md#files)) |
| `site/templates/list.html`, `site/templates/pick.html`, `site/templates/stepper.html` | The shopping list's page, the button that picks a recipe, and the control for the servings ([shopping list](shopping-list.md#files)) |
| `site/templates/nutrition.html`, `site/templates/food.html` | The page of the ingredients' figures, and one ingredient's entry on it ([nutrients](nutrients.md#files)) |
| `site/static/site.css` | The stylesheet |
| `site/static/language.js` | The start page's script, which also remembers a chosen language |
| `site/static/shopping-list.js`, `site/static/shopping-list-page.js` | The shopping list's scripts. The build copies them and never runs them. |
| `site/static/search.js`, `site/static/search-page.js` | The search's scripts, which only an index loads |
| `site/static/offline.js` | The script that registers the service worker |
| `_site/` | The output folder. Git ignores it. |
| `_app/` | The folder of the application's data, which only `--app` writes. Git ignores it. |
| `.github/workflows/pages.yml` | The Pages workflow: it builds, uploads `_site/` and deploys |
| `tests/test_build_site.py` | The build exercised on a small collection with two site languages, and on the repository's own recipes |
| `tests/test_app_data.py` | The application's data, rule by rule, held to the pages of the same build, and the examples of its contract page |
| `tests/numbers.json` | Numbers and how a page writes them, which the Node tests and the application's read too ([tables of cases](shopping-list.md#the-tables-of-cases)) |
| `tests/figures.json` | Figures of energy and of nutrients, and how a page writes them, which the Node tests and the application's read too ([nutrients](nutrients.md#how-a-figure-is-written)) |

A template is filled by Python's `string.Template`: `$name` is a place the script fills. The script escapes every text it puts there, and builds the repeated parts (the lists of ingredients with their groups' headings and the box around a choice, a step, a tag, a line of an ingredient's figures, a row of a recipe's estimate, a food table's credit) itself. The service worker's template is filled the same way, with JSON.

## Pitfalls

- **`number()` stands in `tools/recipe_check.py` and in `site/static/shopping-list.js`,** and a recipe page shows both. The [application](application.md#the-rules-in-kotlin) has a third, in Kotlin. An exact tie goes up in each, where Python's own rounding goes to the even digit, and an amount above zero is never written as `0` (RF-21). Add a case to `tests/numbers.json`, which the tests of all three read. The build's own stands with the [recipe checker](recipe-checker.md#pitfalls), which judges a quantity by the same rounding.
- **A link that starts with `/` works on a preview and breaks on the published site,** which is served under `/recipes/`. The build fails on one, and `test_every_link_resolves_under_the_base_path` resolves every link under that path.
- **A page beside the recipes needs a dot in its name.** A slug is any lower-case word, so a page at `<language>/list/` would take the address of a recipe called `list`. A slug can't hold a dot, so `<language>/shopping-list.html`, `<language>/shopping-list.json` and `<language>/nutrition.html` are safe.
- **A new site text needs three places:** `site/texts.toml`, `TEXT_KEYS` in the script, and the table above. The build names the first two when they disagree, and the docs checker the third. It is in the application's data from then on. A text that the application must not get as it is, because the build fills it in or because only a page in a browser shows it, also needs its place in `APP_WRITTEN` or `SITE_ONLY`, and in AD-7.
- **A `$` in a template starts a placeholder.** Write `$$` for a dollar sign. A placeholder the script does not fill stops the build.
- **The output folder is emptied before each build,** and so is the folder of the application's data. The script leaves a `.build_site` file in a folder it wrote, and refuses to empty a folder without one. Never point `--out` or `--app` at a folder you keep things in.
- **A build that is killed leaves its temporary folder,** `_site.<letters>/`, beside the output folder, and `_app.<letters>/` where it was writing the application's data. Git ignores both. Delete them.
- **The link check reads only `href` and `src`.** It can't see what a script fetches, or what the stylesheet loads with `url()` or `@import`. Whether a page loads nothing from another host (ADR 0005) stays with review for those. The shopping list's script fetches the data file, and links to a recipe and to a chosen store's own site: [shopping list](shopping-list.md#pitfalls). The notice's links are checked as they stand at the top of the site, and only a browser tests them deeper down. The address of the service worker is in a `data-worker` attribute, which `test_every_page_of_a_language_registers_the_service_worker` resolves instead.
- **The site's address is written in other places beside `site.toml`:** the README, the [preview guide](../guides/preview-the-site.md#4-check-it-under-the-sites-path) and, as an example, the recipe format. The tests have another host and the same path, `/recipes/`, as this page has. Change them together when the address changes, with a new ADR that supersedes ADR 0005, which names the address. A wrong `address` misleads a search engine, and leaves `404.html` without its stylesheet and with links that lead away from the site. No other page depends on it. The application's data holds the address too, and the address of each language's shopping list page under it (AD-3, AD-17): a shopping list's link that the application writes leads there.
- **Where the application is, is written in other places beside `site.toml`:** the [guide to installing it](../guides/install-the-application.md#2-find-the-newest-release), the README and, as an example, the recipe format. `application` names the newest release that is no pre-release, so the link leads nowhere until the owner has made one ([releases](releases.md#pitfalls)). Change them together, with a new ADR that supersedes [ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md), which says where the application is published.
- **The link check does not read an `og:` tag or the recipe data.** Their addresses are in `content` and in a script. `test_a_recipe_page_describes_the_recipe_to_a_search_engine` holds them to the site's address.
- **A printer leaves out a background,** so on paper nothing may be told by one. A step's number is white on the accent colour on a screen, and gets a ring in the `@media print` part of the stylesheet. Check a change to the stylesheet in the browser's print preview: [Preview the site](../guides/preview-the-site.md#7-check-offline-use-and-print).
- **A page's head and its switcher name the other languages twice,** once with a full address and once with a relative one. `test_each_page_links_its_other_languages` and `test_the_language_switcher_stays_on_the_same_recipe` hold each.
- **A file the build writes after the service worker is not kept for offline use.** `Site.worker` lists what is in the output folder when it runs, so it runs last. `test_the_service_workers_file_list_matches_the_built_tree` compares its lists with the tree.
- **A `$` in the service worker's template starts a placeholder too.** Write `$$`, in a comment as well.
- **The output folder, `.gitignore` and the Pages workflow name the same folder** (ADR 0006). `test_the_output_folder_is_ignored_and_is_what_pages_uploads` holds them together.
- **The application's data must never reach the folder that Pages serves** (ADR 0021). There it would be published, and kept by every reader's service worker. The build refuses a folder for it that is the output folder, inside it or around it, and `test_the_datas_folder_is_ignored_and_pages_does_not_ask_for_it` holds the site's two workflows to asking for none.
- **A change to what a page shows is a change to the application's data.** Change the function that both read, and the data follows. A page that works something out in its own markup gives the application nothing: the tests in `tests/test_app_data.py` hold the data to the pages, and each rule of the contract to a case.
- **A folder given to `--app` or `--out` that is not a whole path is read from where the script is run,** not from the root. With no folder, `--app` writes to `_app/` in the root.
- **The index sorts by letter code, not by a language's alphabet.** That puts å, ä and ö after z, as Swedish and Finnish do, but ä before å, and Russian ё after я.
- **The tests use two site languages, not the site's four.** A build that names a language in the code passes on the repository and fails there.
- **No test runs the start page's script.** Check it by hand in a browser when you change it: [Preview the site](../guides/preview-the-site.md#3-check-the-start-page). The same holds for `shopping-list-page.js`, `search-page.js`, `offline.js` and the service worker, each with its own steps in that guide.
- **A recipe page shows every ingredient, and the list does not.** An optional ingredient and each alternative of a choice have their lines on the page, and the page's script scales them all. Only the data file marks them, for the list. `test_an_optional_ingredient_and_a_choice_change_nothing_a_search_reads` holds the recipe data and the search to the whole list.
- **A placeholder of a template can't be called `name`.** `Site.template` takes the template's own name by that word, so the build fails with an internal error. The entry of an ingredient has `$ingredient`.
- **A recipe page is the same with and without the catalogue's figures, but for its estimate.** No amount, no line and nothing in its head changes with them ([ADR 0017](../adr/0017-nutrient-figures-come-from-open-food-tables-a.md), ADR 0023). `test_the_repositorys_figures_change_no_amount_and_nothing_a_program_reads` builds the site both ways and compares.
- **A template can hide a part with `hidden`,** for a script to show. The stylesheet's rule for `[hidden]` keeps it hidden whatever its class says.
- **The build can't tell whether a page looks right.** Look at it in a browser before you merge a change to a template or the stylesheet.
