<!-- last_reviewed: 2026-12-24; review_every: 180 -->
# Application

The Android [application](../glossary.md) and its build, in `android/`. It is written natively, in Kotlin, and packs the recipes when it is built ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)). It has what ADR 0021 names of the site: it lists the recipes, finds one by a search and by tag, shows it in each site language with its estimate, scales it to the servings a reader sets, and shows the ingredients' figures. It has the shopping list: a reader picks recipes, shops by the list, and moves a list to and from a browser by its link. It leaves out printing, and has no address to share a recipe or a search by. It has three things that the site lacks. All of it is on the phone from the install. Its widget shows what is still to buy on the phone's home screen, and ticks an item off there. A step of a recipe starts a timer, which rings with the screen off. A reader gets it as a file from a [release](releases.md) of this repository ([ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md)), by the guide [Install the application](../guides/install-the-application.md), and uses it by [Use the application](../guides/use-the-application.md). The application must never ask for the permission to use the network, never hold a rule in a screen, and never work out a sum of energy or nutrients ([ADR 0023](../adr/0023-the-estimate-counts-what-every-cook-needs-on.md)).

## How it works

`android/` is one Gradle project with two parts:

| Part | What it holds | Tested by |
|---|---|---|
| `rules` | The rules that follow from what a reader does: those that the site's scripts have too, and when a timer is up. It is plain Kotlin, with nothing of Android in it. | Tests on a plain JVM, which read the site's [tables of cases](shopping-list.md#the-tables-of-cases), and one that [compares](#the-comparison-on-the-repositorys-own-recipes) the Kotlin with the site's script on the repository's own recipes |
| `app` | The application itself: its screens, the reader of the [application's data](../reference/application-data.md), its manifest and its icon, its widget and its timers. It reads the rules. | Tests on a plain JVM, with Robolectric for Android, pictures of the screens and of the widget, and four tests on an emulator |

A rule that the site has too is written twice: in a script of the site, and in `rules`. The site is the first of the two. Both are held to the same cases:

```text
tests/<table>.json ──► tests/js/*.test.js ─────────► site/static/*.js       node --test, in the four checks
        │
        └────────────► android/rules/src/test/ ────► android/rules/src/main/   Gradle, in the application's workflow
```

`tests/test_tables.py` fails when one side reads a table that the other does not. Its `NOT_YET` names the tables of a rule that the site has and the application is still to write again. It names none today: the application has every rule. The rules of [the timers](#the-timers) exist once, in `rules`: the site has no timer.

Everything a screen shows comes from the application's data, which the application's build packs:

```text
recipes/, catalogue/, site/texts.toml
        │  python3 tools/build_site.py --app
        ▼
_app/  data.json, <language>.json, photos/
        │  ./gradlew build       the tasks pack…Data, write…Name and list…Packed
        ▼
the built file ──► data/ among its own files ──► Data.kt ──► the screens
               ──► its name under the icon, and the widget's name, in each site language
               ──► licences/packed.txt: every library it packs
```

## The screens

`app` has one window, `MainActivity`, which draws one screen at a time under a bar. While a reader has a timer, [the timers](#the-timers) stand between the bar and the screen. The bar has the site's title, a basket that leads to the shopping list, with the number of picked recipes on it while there is one, the language switcher and, off the index, the arrow that leads back. The arrow and the phone's Back close the screen in view and show the one it was opened from: from the ingredients' figures a reader comes back to the recipe they left.

| Screen | In `screens/` | What it shows |
|---|---|---|
| The index | `Index.kt` | The search, and under it every recipe of the language that the search shows, in the order of the site's index (AD-9): its main photo, its title, its description, its total time, its tags and the button that picks it for the shopping list. Under them, the links to the ingredients' figures and to the licences. |
| A recipe | `RecipeScreen.kt`, `Estimate.kt` | What the recipe's page on the site shows: the facts with the servings, the button that picks it for the shopping list, the ingredients in their groups and choices (AD-11, AD-12), the steps, the notes, the photos, the estimate with its notice (AD-15) and the source (AD-14). Under a step, what the site's page lacks: a button for each of the step's times, which starts a [timer](#the-timers) (AD-13). |
| The shopping list | `ListScreen.kt` | What the list's page on the site shows ([shopping list](shopping-list.md)): the picked recipes with their servings, what is to buy, by the walk of a chosen store or by store section, what is left off the list, and the buttons that copy the list as a link and as text and that empty it. Under them, the button that reads a link from what the reader copied. [The shopping list's screen](#the-shopping-lists-screen) says how. |
| The ingredients' figures | `IngredientFigures.kt` | What the site's page of the [ingredients' figures](nutrients.md) shows (AD-16): how a recipe's figures are estimated, the food tables with their credits, the names of the ingredients, each of which leads to its entry, and an entry for each ingredient with its figures for 100 g, their source and its weights |
| The licences | `Licences.kt` | What the application packs of others' work. First the food tables that the ingredients' figures come from, as the screen of the figures names them ([ADR 0017](../adr/0017-nutrient-figures-come-from-open-food-tables-a.md), AD-16). Then every library, under its maker and its licence, and the licence's text ([ADR 0024](../adr/0024-the-application-also-packs-the-two-small-libraries.md)). |

- **The language** is the first of the phone's languages that is a site language, else the first site language, as the site's start page chooses. `chosen()` in `Chosen.kt` decides it. A reader may choose another by the language switcher. That choice is kept on the phone.
- **Every text is the data's.** A screen asks for a site text by its key, and `tests/test_android.py` fails on a key that the data does not hold. The texts of the application alone are the site texts `app_…` ([build script](build-script.md#the-sites-own-texts)).
- **The servings** open at the recipe's own each time a recipe is opened, or at the list's for a picked recipe, and go from 1 to `MAX_SERVINGS`. At the recipe's own servings a line shows the build's `amount`. At others it shows `scaled()` of the rules, with the same unit. While they differ, the notice above the steps says that the steps and the notes are not changed (AD-9).
- **A catalogue name gets a capital at the head of a line,** as the site's stylesheet gives it: on an ingredient line, and at the head of an ingredient's entry among the figures. A screen asks `capital()` of the rules for it.
- **The search is the site's** ([what a search finds](search.md#what-a-search-finds)). The index has a box under its label, and a button for each tag that a recipe carries (AD-8). `matches()` of the rules decides which cards show, from each recipe's `search` and `tags` (AD-10). While the search narrows the index, a line says how many recipes are shown, beside the button that shows all again. A search that finds nothing says so. An index with no recipe has no search.
- **A search lasts as long as the visit.** It is kept while a reader looks at a recipe, so the index is as they left it. It is written to no file of the application's: Android keeps it with the window, as it keeps where a screen is scrolled to, and forgets it when the application is closed. Nothing a reader types leaves the application ([ADR 0012](../adr/0012-the-search-runs-in-the-browser-and-sends.md)). Another language keeps the chosen tags and not the words, by `tagsOnly()` of the rules, as the site's language switcher does.
- **A tag on a recipe's screen leads to the index with that tag alone,** from its top, as a tag on a recipe's page does.
- **The estimate is drawn by one function with its notice.** `EstimateBox` in `Estimate.kt` draws the figures of a food label, the vitamins and the minerals, which are closed until a reader opens them, and every paragraph of the notice under them. The last line of the notice leads to the ingredients' figures. `Data.kt` reads the figures and the notice as one `Estimate`, and refuses an estimate that came with no notice ([ADR 0023](../adr/0023-the-estimate-counts-what-every-cook-needs-on.md)). A recipe with no estimate shows nothing of one.
- **A figure's name stands on a line of its own in the estimate, with its two numbers under it,** each under the heading of its column: for one serving, and for the whole recipe. The site lays the rows out so in a narrow window.
- **The whole recipe's figures follow the servings.** At the recipe's own servings a number is the build's `recipe`. At others it is `scaledFigure()` of the rules, from the build's `figure`. The figures for one serving never change. The application adds nothing up (ADR 0023).
- **No figure is marked.** Every number of the estimate and of an ingredient's entry is in the screen's ink, with its unit beside it, and none has a colour, a bar or a claim (ADR 0023). `FigureStyle` in `Estimate.kt` is how each is written.
- **The colours and the fonts are the site's,** for a light and a dark phone: `screens/Theme.kt` holds the colours of `site/static/site.css` by their names there, and `tests/test_android.py` holds the two to each other. The application follows the phone's setting.
- **A link opens in the phone's browser.** The application hands the address over, and loads nothing from it (ADR 0021). A recipe's source, a food table's name, a food table's licence and the site of a store whose shelves come from it are links.
- **The credit of a food table is never more than one step from a figure** (AD-16). The screen of the ingredients' figures names the food tables itself, above the entries. A recipe's estimate leads there by the last line of its notice.
- **The screen of licences names the food tables too.** The application packs the ingredients' figures, and a licence that asks to be named asks it of whoever passes the figures on. `FoodTables` in `IngredientFigures.kt` draws them on both screens. A collection with no figure has no food table, and the screen of licences then starts with the libraries.
- **A photo is read off the main thread,** from the packed data. A card of the index keeps the photo's place meanwhile.

## The shopping list's screen

The list is the site's ([ADR 0008](../adr/0008-the-shopping-list-lives-in-the-browser-with.md)): what it adds up to, what each press does to it, how it is kept, its link and its text are the [rules](#the-rules-in-kotlin), which the site's script has too. `ListScreen.kt` and `App.kt` ask the rules and draw what they give.

```text
a card of the index, a recipe ──► the button picks the recipe ──► App.kt: change() ──► the file reader, key list
                                                                       ▲                    │
the bar's basket ──► ListScreen.kt ──► tick, cross, add, servings, store, empty ────────────┤
        ▲                 │                                                                 │
        │                 └─ addUp() of the list, tidied, from the data's `list` ◄──────────┘
        │
a text from the share menu, or what the reader copied ──► linkIn() ──► linkAnswer() ──► taken, asked about, or a notice
```

- **The list is kept on the phone, in the form of the [site's stored list](shopping-list.md#the-stored-list)** (ADR 0021): `stringify()` of the rules writes it and `parse()` reads it. It is the key `list` of the file `reader`, beside the language, which `KeptOnPhone` in `Chosen.kt` reads and writes. Every change is written at once. The manifest keeps the file out of Android's backup.
- **A list of an earlier version is read as a browser reads one,** by the same `parse()`. So a release that raises the version still finds the list that the release before it kept.
- **A recipe is picked on a card of the index and on its own screen,** by a button that then takes it off the list. A card picks the recipe for its own servings, and a recipe's screen for the servings it shows. The servings of a picked recipe are the list's: its screen opens at them, and the buttons beside them change the list, on that screen and on the list's.
- **The list is tidied when its screen is shown,** by `tidy()`, as the site's page does before it draws: a recipe or a store that the data lacks, and a mark for an ingredient that no picked recipe uses, leave the kept list. The cross beside an item [relies on it](shopping-list.md#pitfalls). The bar counts the picked recipes of the list as it is kept.
- **The screen draws the walk before the store sections, and counts both,** as the [shopping list's pitfalls](shopping-list.md#pitfalls) say. The choice of a store stands above the items, where the data has a store, with the day its shelves were checked, by `dateText()`, where they come from and the words its terms ask for. A store's own site opens in the phone's browser when its address is a web address, and is no link otherwise.
- **The shelves stand in one column,** as wide as the longest label of the walk. A screen reader says the site text `list_shelf` before a shelf.
- **A name gets its capital by `capital()`,** as on a recipe's screen.
- **A link that the application writes is a link to the published site** (ADR 0021): the `list_address` of the language, a `#` and `toFragment()` of the list (AD-17). It opens in any browser.
- **Copying hands the text to the phone.** When the phone does not take it, the screen says so and shows the text to select and copy, as the site's page does.
- **Emptying the list asks first,** in a window of the application's own, and keeps the store.

A list moves to the application by its link, in two ways (ADR 0021):

- **Through Android's share menu.** The manifest offers the window for a text that is shared, and `MainActivity` hands the text to `App`, without the styles that it may come with. The window then opens at the list's screen.
- **By the button that reads what the reader copied.** A phone tells its owner that the application read it.

`linkIn()` of the rules finds the link in the text: the first word with a `#` whose fragment holds a list. `linkAnswer()` then decides, as on the [site's page](shopping-list.md#the-link):

| What the text holds | What the screen does |
|---|---|
| No link to a list | It says so, by the site text `app_list_no_link`. The reader's list stays. |
| A list that can't be read: of a version that is not read, or cut short or changed | It says so, by `list_link_unreadable`. The reader's list stays. |
| A list that names no recipe of the data | It says so, by `app_list_link_empty`. The reader's list stays. |
| A list, and the reader has none, or the same one | The link's list is the reader's. Nothing is said. |
| A list, and the reader has another | It asks, by `list_link_found`: the reader uses the list from the link, or keeps their own. |

- **A notice that asks nothing is gone when the screen is closed.** The question of a link waits for its answer, also over a turn of the phone: the link's list is saved with the window, as a stored list.
- **A shared text is read once.** A turn of the phone hands the same text to the window again, and a saved mark says that it was read.
- **A link may name a recipe that the application lacks,** because the site gained it after the application was built. Such a recipe is dropped when the list is tidied, as a recipe that the site no longer has is. A link with no other recipe holds no list. So the notice of the application says that the recipes may be newer than the application, where the site's says that they may be gone.
- **A text that is shared opens a window of its own,** above the application that shared it, as Android does for a share. The application may then have two windows. Each reads the kept list anew when it comes back to the front: `MainActivity` counts its `onResume`, and `App` reads the list again for each. Without that, the window that was left behind would write its old list over the one that the link gave. A window is also told when another one, or [the widget](#the-widget), changes the list while it is open.
- **A link that is tapped in a message opens in the browser** (ADR 0021). The window takes a text, and no address.

## The widget

The widget puts the shopping list on a phone's home screen (ADR 0021): what is still to buy, in the list's order, and a press on an item ticks it off. It shows no figure of energy or of a nutrient (ADR 0023). `ListWidget.kt` hands the home screen what to draw, and holds no rule: `toBuy()` of the [rules](#the-rules-in-kotlin) says what is still to buy.

```text
KeptOnPhone writes a list or a language ─────────────┐
the phone: the widget is placed, the phone started,  ├─► ListWidget.refresh() ─► widgetViews() ─► the home screen draws it
  the application was updated, a new language ───────┘            ▲                  tidy(), addUp(), toBuy()
                                                                  │
a press on an item ────► the phone ─► ListWidget ─► tick() ─► the file reader, key list
a press on the heading ► the phone ─► MainActivity, with ACTION_LIST ─► App shows the list's screen
```

- **A home screen draws the widget, and the application need not be running while it is shown.** The application hands the phone a description of the widget, and the home screen draws that until it is handed another. So whoever changes what the widget shows has it drawn anew: `KeptOnPhone` does, for every list and every language that it writes. The phone asks for the widget when it is placed, when the phone has started and when the application was updated. Nothing wakes the widget by the clock.
- **It shows the kept list as the list's screen does,** tidied by `tidy()`, and writes nothing of that back. A recipe that the data lacks is not shown, and stays in the kept list until the list's screen is opened.
- **Its lines are `toBuy()` of the list added up.** With a store chosen, the store's name stands over the items of its walk, each with its shelf in a box. Then each store section's name stands over its items. A ticked item is on no line, a heading with nothing left under it is left out, and what is left off the list is on no line ([ADR 0016](../adr/0016-the-shopping-list-leaves-off-what-a-cook.md)). A name gets its capital by `capital()`. A screen reader says the site text `list_shelf` before a shelf.
- **With no line it says why,** by a site text: `list_empty` while no recipe is picked, and `app_widget_done` while recipes are picked and nothing is left to buy.
- **A press on an item ticks it, and changes nothing else of the kept list.** The press comes back to `ListWidget` as a message of the application's own, which names the receiver and carries the item's id. Only the id of an item that is still to buy is ticked: a home screen may hand over a press on a line that the list no longer has. Such a press draws the widget anew. The ticked item leaves the widget, and the list's screen shows it ticked. Nothing on the widget takes a tick away: the list's screen does.
- **A press on the heading opens the list's screen,** and so does a press on the sentence that stands in the list's place. `MainActivity` gets the action `ACTION_LIST`: a window that is started for it opens at the list, and a window that is open already shows the list: over the screens it has, or, where the list is open under another screen, with the screens above it closed. The phone starts no second window. The message carries nothing of the list.
- **A window that is open shows the widget's tick at once.** A phone can show the home screen beside the application. `KeptOnPhone.watch()` tells a window when the kept list is no longer the one that the window last read or wrote, and `App` then reads it anew, as it does when the window comes to the front. Without that the window would write its old list over the widget's tick.
- **The widget is in the application's language:** the reader's choice, else the phone's, by `chosen()`. The phone tells the receiver when it has a new language.
- **Its name is the shopping list's title,** where a phone lists its widgets, in the phone's language. The build writes it from the site text `list_title` of each language's file, as it writes the application's name. The widget's own heading is the same text until the application has drawn the widget the first time.
- **Its colours are the site's,** for a light and a dark phone. A home screen draws the widget from the application's files, and never from `Theme.kt`: the colours are in `res/values/widget.xml` and `res/values-night/widget.xml`, beside how round its corners are, which `res/values-v31/widget.xml` takes from the phone on Android 12 and later, with the paper behind it in `themes.xml` of the same folders, and `tests/test_android.py` holds them to `site/static/site.css`.
- **It is three cells wide and three tall at first,** and a reader may make it any size from two cells by two. Its list scrolls.
- **The lines reach the home screen by AndroidX's library `core-remoteviews`,** in one of two ways. On Android 12L and later they go to the home screen with the widget. On Android 10, 11 and 12 the library keeps them in a file of the application's own, `androidx.core.widget.prefs.RemoteViewsCompat`, and its service hands them to the home screen when it asks. That file holds the lines as they are handed over: the headings, the chosen store's name among them, and each item with its name, its amount, its shelf and its id. It is no part of Android's backup, as nothing of the application's is.
- **The widget is not written with Glance,** AndroidX's library for widgets that are written as the screens are. Glance packs WorkManager, which asks for four permissions that ADR 0021 does not name, the state of the network among them.

## The timers

A step of a recipe has a button for each time that its recipe file states (RF-39), and the button starts a timer (ADR 0021). A timer is named after its recipe. It rings with the screen off, with another application open and with this one closed. When a timer is up, what is left of one and how the timers are kept are `Timers.kt` of the [rules](#the-rules-in-kotlin). `screens/Timers.kt` draws the timers, and `TimerBell.kt` has the phone ring.

```text
a step's button ─► App.kt: startTimer() ─► KeptOnPhone.timers ─► the file reader, key timers
                                                 │
the window comes to the front ───────────────────┼─► TimerBell.sync() ─► the phone's alarm at the timer's end
the phone's alarm, at that minute ─► TimerBell ──┘                    ─► a quiet notification that counts down
                                                                      ─► at the end: the notification that rings
a notification's button, or a swipe of the one that rings ─► TimerBell ─► stopTimer() ─► KeptOnPhone.timers
```

- **A time is the data's.** `Data.kt` reads a step's `times`, each with its minutes and the text that the build wrote for it (AD-13). Nothing reads a time out of a step's words, and the servings change none. A step that states no time has no button.
- **A timer is kept on the phone,** as the key `timers` of the file `reader`, beside the list and the language: its recipe's slug, its step, which of the step's times it is, the minutes, the moment it ends by the phone's clock, and its id. `stringifyTimers()` of the rules writes them and `parseTimers()` reads them. Only the application reads them, so their form is its own, with a version. The manifest keeps the file out of Android's backup.
- **A time has one timer.** While it runs, its step shows what is left where the button stood, and the button that stops it. Two times of one step are two timers, and so are the times of two recipes.
- **A timer that is up stays until the reader stops it.** Its step and its row say that the time is up, and the phone rings. An id is never given twice, so a message of a stopped timer that comes late stops no other.
- **The timers stand above every screen while there is one,** under the bar: `TimersBar` draws each under its recipe's title, with its step and its time, what is left of it or that its time is up, and the button that stops it. A row leads to its recipe. With many timers the rows scroll.
- **What is left is read from the phone's clock each second,** while a timer is kept and a window is open, and written by `leftText()`. With no timer nothing reads the clock.
- **The application is not running while a timer counts.** A kept timer is two things that the phone itself holds: an alarm at the minute the timer ends, and a notification that counts down to it by the phone's own clock. The application has no service for its timers, and asks for no permission to run in the foreground or to keep the phone awake.
- **`TimerBell.sync()` sets the phone to the kept timers,** and may be called at any time: an alarm and a quiet notification for each timer that runs, the notification that rings for each whose time is up, and nothing of a timer that is kept no longer. `KeptOnPhone` calls it for every timers and every language that it writes, the window when it comes to the front, and the receiver when the phone's alarm comes.
- **The alarm is an alarm clock's,** by `setAlarmClock`: the phone holds it to its minute while it sleeps, and shows that an alarm is set. Android 12 lets its owner take that away from an application. The alarm is then one that the phone may hand over some minutes late.
- **It rings by a notification.** The kind of notification `timers-ring` plays the phone's own alarm sound, at the alarms' volume. Whether a phone that is set to vibrate or to mute plays it is the phone's to decide: a Samsung phone with Android 16 that is set to vibrate only vibrates, where its own clock rings (backlog item 027). The sound goes on until the reader stops the timer, swipes the notification away, which stops the timer too, or opens the phone's notifications. The kind `timers`, of a running timer, makes no sound. Each has its name in the phone's settings, by the site texts `app_timers` and `app_timers_ring`, and a reader may silence either there.
- **The notification's button stops its timer.** It comes to `TimerBell` as the application's own message, which names the receiver and carries the timer's id, and which nobody who sends it can change. A window that is open is told, by `KeptOnPhone.watch()`, and reads the timers anew. A tap on the notification shows the application's window.
- **A phone that restarts forgets every alarm,** and the application asks for no permission to be started with the phone. The kept timers are set again when the window next comes to the front, and one that ended meanwhile rings then.
- **Where the phone shows no notification, no timer rings.** Android 13 and later ask the reader, and the window asks them when a timer is started. On every Android a reader may turn the notifications off in the phone's settings. The timers then say so above the rows, by the site text `app_timer_silent`, and count down on the screen all the same. The window looks again each time it comes to the front.
- **A timer is named from the data** by `timerName()`: its recipe's title, and the time as the build wrote it. A release may change a recipe while a timer of it is kept. A time that the data no longer has is then written as a clock writes its minutes, a recipe that is gone gives the site's title, and the timer rings all the same.
- **A notification is in the application's language.** A running timer's is drawn anew for a new choice of the reader, and for a new language of the phone when the window next comes to the front. One that rings stays as it was shown.
- **The clock is `phoneClock`,** in `TimerBell.kt`: the screens and the receiver ask it, and a test sets it.

## What a phone lets it do

The manifest decides it, and a test reads it from the built file:

- **It asks for what the timers need, and for no other permission** (ADR 0021). To show a notification is `POST_NOTIFICATIONS`, which Android 13 and later ask the reader for. To ring at the right minute has two names: `SCHEDULE_EXACT_ALARM`, which is asked of Android 12 alone, and `USE_EXACT_ALARM`, which Android 13 and later give an application that is a timer without asking. Android 10 and 11 know neither, and need none. `BuiltFileTest` holds the written list, which never has the network.
- **The built file has one more,** which AndroidX adds to every application under the application's own identifier: `DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`. It lets the application alone send to its own receivers, and reaches nothing outside ([ADR 0025](../adr/0025-the-built-file-keeps-the-permission-that-androidx.md)).
- **Nothing a reader keeps goes into Android's backup.** `allowBackup` and `fullBackupContent` say so for Android 10 and 11. From Android 12 on, `res/xml/data_extraction_rules.xml` leaves everything out of the backup, and lets a direct move from phone to phone take everything.
- **Other applications start the one window, and nothing else of the application's own.** The phone's list of applications starts it, and Android's share menu, which hands it a text. The window reads that text for a [link that carries a shopping list](#the-shopping-lists-screen), and for nothing else. It takes no address: a link that is tapped in a message opens in the browser.
- **The widget's receiver is closed to other applications.** The phone itself asks `ListWidget` to draw [the widget](#the-widget) and tells it of a new language, and a press on the widget is the application's own message, which names the receiver. The service of the widget's library asks whoever calls it for a permission that only the phone itself holds.
- **The timers' receiver is closed too, and names no action.** The phone's alarm and the button of a timer's notification come to `TimerBell` as the application's own messages, by its name.
- **It reads what the reader copied only when they press the button that says so,** and writes there only what they copy on the list's screen. Neither needs a permission.
- **Its name under the icon is the site's title** in the phone's language, and the first site language's on a phone in no site language. The build writes it from `data.json`, and the widget's name beside it. A build that is no release has ` (debug)` after it, and `.debug` after its identifier, so that it stands beside a released application on a phone ([ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md)).
- **Its icon** is a pot with its lid on and steam above it, in the site's paper on the site's accent. It is one drawing, `res/drawable/ic_launcher_foreground.xml`, which a phone draws at any size and tints where it tints its icons.

## The rules in Kotlin

| In `android/rules/` | The site's | Table |
|---|---|---|
| `number()` in `Written.kt` | `number()` in `shopping-list.js`, and the build's (RF-21) | `tests/numbers.json` |
| `figure()` in `Written.kt` | `figure()` in `shopping-list.js`, and the build's ([how a figure is written](nutrients.md#how-a-figure-is-written)) | `tests/figures.json` |
| `isScaled()`, `scaled()` and `MAX_SERVINGS` in `Scaled.kt` | The same in `shopping-list.js` ([the servings](shopping-list.md#the-servings-on-a-recipe-page)) | `tests/scaled-amounts.json` |
| `scaledFigure()` in `Scaled.kt` | `scaledFigure()` in `shopping-list.js` | `tests/scaled-figures.json` |
| `fold()`, `words()`, `entry()`, `active()`, `matches()`, `toggle()` and `tagsOnly()` in `Search.kt` | The same in `search.js` ([what a search finds](search.md#what-a-search-finds)) | `tests/search.json` |
| `ShoppingList`, `pick()`, `drop()`, `tick()`, `remove()`, `putOn()`, `chooseStore()`, `isEmpty()`, `servingsOf()` and `wholeServings()` in `ShoppingList.kt` | The same in `shopping-list.js`, where a new list is `empty()` | `tests/list-changes.json` |
| `isId()` and `storeId()` in `ShoppingList.kt` | The pattern `ID` and `storeId()` in `shopping-list.js`, which the script keeps to itself: what has the form of a slug or a catalogue id, and a store that is an id or none | None of their own: the tables of the rules that ask them hold them, `tests/list-changes.json`, `tests/list-stored.json` and `tests/list-links.json` |
| `dataFile()` in `DataFile.kt` | No rule: it reads the [data file](build-script.md#the-data-file) that a list adds up from | `tests/list-data.json` |
| `addUp()` and `tidy()` in `AddedUp.kt` | The same in `shopping-list.js` ([adding up](shopping-list.md#adding-up), [a chosen store](shopping-list.md#a-chosen-store)) | `tests/list-added-up.json`, `tests/list-tidied.json` |
| `nameOrder()` in `Names.kt` | The browser's own order of names in the page's language, which `addUp()` of `shopping-list.js` asks it for | `tests/list-added-up.json` |
| `stringify()` and `parse()` in `Stored.kt` | The same in `shopping-list.js` ([the stored list](shopping-list.md#the-stored-list)) | `tests/list-stored.json` |
| `toFragment()`, `fromFragment()`, `same()` and `linkAnswer()` in `Link.kt` | The same in `shopping-list.js` ([the link](shopping-list.md#the-link)) | `tests/list-links.json`, `tests/list-link-answers.json` |
| `linkIn()` in `Link.kt` | None. A browser parts an address from what stands around it, and hands the script the fragment alone. The application gets a text, from the share menu or from what was copied. | None: `LinkInTextTest` has its cases. What a fragment holds is `fromFragment()`'s, which the tables hold. |
| `capital()` and `asText()` in `AsText.kt` | The same in `shopping-list.js` ([the list as text](shopping-list.md#the-list-as-text)) | `tests/list-as-text.json` |
| `toBuy()` in `AsText.kt` | The part of `asText()` in `shopping-list.js` that says what is still to buy, and under which heading. The site's script has it inside `asText()`. The application gives it a name, because [the widget](#the-widget) shows the same. | `tests/list-as-text.json`, by `asText()`, which writes what `toBuy()` gives. `ToBuyTest` also holds it to each case of `tests/list-added-up.json`. |
| `dateText()` in `StoreDay.kt` | `dateText()` in `shopping-list.js`, which asks the browser to write the day ([the store on the list's page](shopping-list.md#the-store-on-the-lists-page)) | `tests/store-dates.json` |
| `Timers`, `startTimer()`, `stopTimer()`, `timerAt()`, `leftOf()`, `isUp()`, `leftText()`, `stringifyTimers()`, `parseTimers()` and `TIMERS_VERSION` in `Timers.kt` | None. The site has no timer ([the timers](#the-timers)). They are in `rules` so that a test sets the clock. | None: `TimersTest` has their cases. |

- **The search's choice in an address is not written again.** Only a page in a browser has an address. `tagsOnly()` is written again: the site asks it for the address of another language, and the application for what another language keeps.
- **`entry()` takes a recipe's `search` and `tags` as lists,** as the [application's data](../reference/application-data.md#a-recipe) holds them (AD-10).
- **A screen calls a rule and holds none.** The index asks `entry()`, `matches()`, `active()`, `toggle()` and `servingsOf()`, a recipe's screen `isScaled()`, `scaled()`, `scaledFigure()` and `capital()`, and the screen of the ingredients' figures `capital()`. `App.kt` asks `tagsOnly()`, and for the list `parse()`, `stringify()`, `pick()`, `drop()`, `servingsOf()`, `tidy()`, `same()`, `linkIn()` and `linkAnswer()`. The list's screen asks `addUp()`, `pick()`, `drop()`, `tick()`, `remove()`, `putOn()`, `chooseStore()`, `toFragment()`, `asText()`, `dateText()` and `capital()`. The widget asks `parse()`, `tidy()`, `addUp()`, `toBuy()`, `isEmpty()`, `capital()`, `tick()` and `stringify()`. For the timers, `App.kt` asks `parseTimers()`, `stringifyTimers()`, `startTimer()` and `stopTimer()`, the screens `timerAt()`, `isUp()`, `leftOf()` and `leftText()`, `TimerBell.kt` `parseTimers()`, `stringifyTimers()`, `stopTimer()`, `isUp()` and `leftText()`, and `KeptOnPhone` `parseTimers()`.
- **A Kotlin test reads a table by `table("<name>.json")`,** with the name written out. `tests/test_tables.py` finds what the Kotlin tests read by that call. The tests of the screens read a table the same way, to hold a screen to it.
- **A row holds the keys its test reads, and no other,** as for the Node tests. A value is read with the type the table writes it with.

What holds for the shopping list's rules:

- **A list is a `ShoppingList`,** with the keys of [the stored list](shopping-list.md#the-stored-list) but for its version. `LIST_VERSION` is the version, which `stringify()` and `toFragment()` write. `tests/test_android.py` holds it to `VERSION` of the site's script, and the versions that are read to the script's `READ`, on a machine with no SDK.
- **A change gives a new list,** and leaves the one it was given alone. A list that a change gives can be stored: its store is an id or none.
- **`dataFile()` reads a data file from a tree of JSON:** the `list` of the application's data (AD-17). `Data.kt` hands it that, and so does the comparison. It refuses a file that has not the form the build writes. It reads as the site's script does where the script takes more than that form: a file with no `stores`, a shelf that is no text, and a line whose `off` is anything but `true`.
- **`fromFragment()` gives `Linked.Read` with the list, `Linked.Refused` with a `Refusal`, or nothing** for a fragment that holds no list. `linkAnswer()` gives an `Answer`. The tables write a `Refusal` and an `Answer` in lower case.
- **A link is read as a browser's `URLSearchParams` reads it,** which the site's script asks: an escape in a key or a value, an empty pair, a key with no `=`, and a `?` in front of the keys.
- **`parse()` refuses text that is not JSON.** The library that reads JSON for it takes a bare word and a number with a zero in front for a value, and a browser takes neither. `parse()` looks at every value of what was read, and reads text with such a value as an empty list.
- **The order of names is written out,** in `Names.kt`. The site's script asks the browser, which orders two names by Unicode's rules for the page's language. A JVM's own `Collator` has other rules: it passes over a space, and it has its own for w, ё and й. The tests run on a JVM and the application on a phone, so `nameOrder()` asks neither. It compares two names by their letters, then by the marks of the letters, then by their case, as a browser does.
- **`nameOrder()` has the letters of the site languages:** a to z with any mark, å, ä and ö after z in Swedish and Finnish, the foreign letters that those two order as a variant of their own, æ, œ, ø and ß, the Russian letters with ё and й, the digits, and white space and punctuation in a browser's order. Latin comes before Cyrillic but in Russian.
- **A store's day is written out too,** in `StoreDay.kt`: one line for each site language, with the months as a browser writes them. A phone writes a day by the rules of its own Android, and a JVM by others. A language with no line gets the day as the data has it, `2026-12-20`. `tests/test_android.py` fails on a site language with no line.

## The comparison on the repository's own recipes

One test adds up the repository's own recipes with the site's script and with the Kotlin, and compares what the two give (ADR 0021). The tables hold the cases that someone thought of. The comparison holds every ingredient and unit that a recipe of the repository uses, and every store, in each site language.

```text
_app/<language>.json ─► list ─┬─► node tests/js/own-recipes.js ─► site/static/shopping-list.js ─► the site's answers ─┐
                              └─► dataFile() ─► addUp(), tidy(), asText(), toFragment() ──────────────────────────────┴─► OwnRecipesTest
```

- **The site's side makes the lists,** so both add up the same. `tests/js/own-recipes.js` picks each recipe alone, for its own servings, for one, for one more and for the most a reader can set. Then it picks every recipe together, for their own servings and for servings that differ from recipe to recipe: as it is, with every ingredient added, and with some removed, some ticked and some added. It does that with no store chosen and with each store. Today that is 28 lists in each language.
- **`OwnRecipesTest` in `android/rules/` runs that script with Node,** on the application's data in `_app/`, and holds the Kotlin to each answer: all that `addUp()` gives, the list tidied, the list as text and the list's link. It fails when a recipe or a store of the data is in no list.
- **It runs with the rules' other tests,** in `./gradlew :rules:test`, and so in the application's workflow, which has Node for it. The four checks do not run it. `tests/js/own-recipes.test.js` holds the lists that the script makes, on a data file of the tables, so that the four checks find a script that makes too few.
- **A new recipe can fail it,** and then the failure is true: the application would show another list than the site. The likely cause is an ingredient's name with a letter that `nameOrder()` does not have. Write the letter into `Names.kt`, with a case in `tests/list-added-up.json` first.

## Build and test it

A machine needs Java 21, the Android SDK, and Node 22 or later for one test, the [comparison](#the-comparison-on-the-repositorys-own-recipes). [Set up the Android build](../guides/set-up-the-android-build.md) says how a session installs the SDK. The four checks of [AGENTS.md](../../AGENTS.md#checks) need neither, and do not run Gradle.

Write the application's data first, in the repository's root. The application's build packs what is in `_app/`, and stops when it is not there:

```bash
python3 tools/build_site.py --app
```

Build both parts and run every test, from `android/`:

```bash
./gradlew build
```

It leaves two built files: `app/build/outputs/apk/debug/app-debug.apk`, which installs on a phone, and the release's file, `app/build/outputs/apk/release/app-release-unsigned.apk`, which nothing has signed and no phone takes. The [release workflow](releases.md) builds such a file and signs it. No build on a session's machine or in this workflow is ever signed with the release's key.

Run the tests of the rules alone. They need no SDK. They need Node and the application's data, for the [comparison](#the-comparison-on-the-repositorys-own-recipes):

```bash
./gradlew :rules:test
```

Always run the wrapper, `./gradlew`. It fetches the Gradle that is pinned, and a machine's own may be another.

The workflow `.github/workflows/android.yml` runs on every pull request and on every push to `main`. Its first job:

1. It sets up Java and Node, and holds `gradle-wrapper.jar` to the checksum that Gradle published for the pinned version.
2. It writes the application's data with `python3 tools/build_site.py --app`, and throws the site of that run away.
3. It runs `./gradlew build`: both parts are built, every test on a JVM runs, the comparison among them, and Android's lint reads `app`.
4. It keeps the build that is no release as the artifact `recipes-debug`, for 14 days, and the pictures that differ when a test of them failed.

Its second job, `emulator`, starts an emulator with Android 10 and runs the tests of `android/app/src/androidTest/` on it. One test of `OnAPhoneTest` starts the installed application, reads its packed data and scales a recipe. The other finds a recipe by its title, typed in capitals and without the marks of its letters, in a language that has such a title. `WidgetOnAPhoneTest` is a home screen of its own: it places [the widget](#the-widget), reads its lines and presses one. On Android 10 the lines come through the service of the widget's library, and the press comes back through the phone itself, which no test on a JVM shows. `TimerOnAPhoneTest` keeps a [timer](#the-timers) that ends in ten seconds, with no window open: the phone's own alarm comes, the notification that rings is shown, and its button stops the timer.

The site never waits for it. The site's checks and the Pages workflow name nothing of the application, which `tests/test_android.py` holds.

## The tests of the screens

They are in `android/app/src/test/`, and run on a plain JVM with `./gradlew :app:testDebugUnitTest`. Robolectric gives them Android, and Compose's own test library presses and reads a screen.

| Test | What it holds |
|---|---|
| `DataTest` | The reader of the data: every recipe with its steps' times and its estimate, every ingredient's figures, every food table and what the shopping list adds up from in every language as the data has it, a key of another type refused, an estimate with no notice refused, a list's data of another form refused, and data of another version refused |
| `ChosenTest`, `LanguageTest` | Which language a reader gets, and that a choice is kept |
| `IndexTest` | Every recipe of the repository on the index, in each language, in the data's order |
| `IndexSearchTest` | The search on the index: the cards of `tests/search.json` narrowed by each of its rows that an index has the buttons for, the line that counts, the button that shows all, what the box holds of what was typed, and what is kept of a search after a recipe, in another language and over a turn of the phone |
| `RecipeTest` | Every recipe in each language as the data has it, line by line, and the servings: they change every amount and no step |
| `EstimateTest` | A recipe's estimate in each language as the data has it: the figures never without every paragraph of the notice, a recipe with no estimate shows nothing of one, the whole recipe's figures at other servings, each row of `tests/figures.json` on the screen, and no figure in a colour of its own |
| `IngredientFiguresTest` | The screen of the ingredients' figures in each language as the data has it: the food tables with their credits, each ingredient's entry, an ingredient with no figures, and the names that lead to the entries |
| `ListTablesTest` | The list's screen, held to the tables of the rules: each case of `tests/list-added-up.json` as a reader sees it, part by part and in order; each case of `tests/list-link-answers.json` as a shared link, which is taken, asked about or holds no list; and each text of `tests/list-as-text.json` as the button copies it |
| `ListTest` | The shopping list as a reader uses it: the buttons that pick a recipe and the bar's count, the servings of a picked recipe, a tick, the cross, the button under the list, the choice of a store, emptying the list, copying, a link that is read from what was copied or shared with each of its answers, a turn of the phone while a link waits, and the list read anew when the window comes back |
| `ListKeptTest` | The list as the phone keeps it: written and read back it is the same list, in the form of the site's stored list, and the application that is opened again shows what the one before it kept |
| `LicencesTest` | What the build packs: each library is of a maker that a decision names (ADR 0021, ADR 0024), and the screen names each. The screen names each food table of the data in each language, above the libraries, and opens its two addresses in the phone's browser. |
| `WidgetTablesTest`, in `ListWidgetTest.kt` | What the widget is given, held to the tables of the rules: each case of `tests/list-added-up.json` drawn as a home screen draws it, line by line and in order, with its heading, what it says with no line, and what a screen reader says of a shelf |
| `ListWidgetTest` | The widget on a home screen, with the repository's own recipes: it shows the kept list, a press on an item ticks it and changes nothing else, a press that comes late ticks nothing, the heading's message, the language, and that a reader of the kept list is told of another's change |
| `WidgetAndWindowTest`, in `ListWidgetTest.kt` | The widget and the window together: a tick, a picked and a dropped recipe on a screen reach the widget, a tick on the widget shows on a screen that is in front, and the heading opens a window at the list or shows the list in the open one |
| `StepTimersTest` | The timers on the screens, with a clock that the test sets: a button for each time of each step as the data has it, which the servings do not change, a timer kept with the minute it ends, what is left on its step and above every screen, a time that is up, several timers at once, the kept timers shown again and over a turn of the phone, a timer that is stopped elsewhere, a phone that shows no notification, and a timer whose recipe the data lacks |
| `TimerBellTest` | The timers on a phone, with Robolectric in the phone's place: the alarm at a timer's end, the notification that counts down, the one that rings and its kind, the button and the swipe that stop a timer, two timers, timers set again after the phone forgot them, the application's language, and a phone that does not let the application ring at the exact minute |
| `TimersAndWindowTest`, in `TimerBellTest.kt` | The timers and the window together: a press on a step sets the phone's alarm, a timer that its notification stops leaves the screen at once, a window that comes to the front sets the kept timers again, and the window asks for the notification |
| `BuiltFileTest` | Both built files, read with the SDK's `aapt2`: the identifier, the permissions, the backup, Android 10, the icon, the name in each site language, that the window takes a shared text and no address, the widget: its receiver closed, its sizes, and its name in each site language, and the timers' receiver, closed and with no action. The release's file is read before anything signs it. |
| `MainActivityTest` | The application as a phone starts it: its own window, in the phone's language |
| `OnThePhoneTest`, in `MainActivityTest.kt` | What the window does with the phone for the list: a text from the share menu is read and nothing else is, the list is copied to the phone and a copied link is read from it, and a window that comes back to the front shows the list that another window kept |
| `PicturesTest` | The pictures of the screens and of the widget |

- **A test reads the data by itself,** as a tree, and compares it with what the screen says. It never reads the data through the code it tests.
- **A test of the list's screen draws a data file of the tables,** with a list of the tables as the kept one, and compares the screen with what the table names. So no recipe or store of the repository decides what it sees. A test may ask a rule that its own table holds what an input is, such as `tidy()` of a kept list, and never what the screen is to show.
- **The tests read the repository's own recipes,** as the build packed them. A new recipe is tested with no change to a test. A case that the recipes may not have, such as a photo, is a recipe that the test makes from the packed data.
- **A screen is found by what a reader gets:** its texts, and what a screen reader calls a button. A few parts have a tag for the tests, such as `LINE_TAG` on an ingredient line.
- **A test of the widget draws it as a home screen does,** from what `widgetViews()` hands over, inside the part of Android's own that holds a widget, and reads the texts that show on each line. Robolectric stands in for the home screen where a test needs the receiver: it asks `ListWidget` for the widget, and delivers a press to it.
- **A test of the timers sets the clock,** by the rule `TestClock` of `TimerBellTest.kt`, which gives `phoneClock` the test's own time. Robolectric's phone has the test machine's clock, which no test moves. A test lets time pass by `pass()`, which moves the clock and fires each alarm whose minute has come, as a phone does. A test of a screen hands `App` a clock, and lets a second of Compose's own clock pass for the screen to look at it.
- **Robolectric fetches nothing by itself.** Gradle fetches the Android that the tests run on, as one pinned file, and the tests are told where it is.

## The pictures of the screens

`android/app/src/test/pictures/` holds a picture of each screen, as `PicturesTest` drew it: the index on a light and on a dark phone, and narrowed by a search and a tag; a recipe with its estimate in each site language, and at twice its servings on a dark phone; a recipe with a choice; an estimate with its vitamins and minerals open, on a light and on a dark phone; the ingredients' figures and one entry of them; the licences with the food tables; the shopping list with no recipe, by store section, by a store's shelves, with a link that waits for its answer on a dark phone, with the question before it is emptied, and with a copy that the phone did not take; the widget with a store's shelves, by store section in Russian on a dark phone, and with no recipe picked; and the timers: two above a recipe, one of which is up, with the recipe's own on its step, and one on a dark phone that shows no notification, in Russian. They are committed, so a pull request that changes a screen shows the old picture beside the new.

`./gradlew build` fails when a screen no longer looks like its picture, and leaves both with their difference in `app/build/outputs/roborazzi/`. Take the pictures anew, and look at each before you commit it:

```bash
./gradlew :app:testDebugUnitTest -Precipes.pictures=record
```

- **The pictures of the shopping list and of the widget show data files of the [tables of cases](shopping-list.md#the-tables-of-cases),** which no recipe, ingredient or store of the repository changes. A site text changes them.
- **The pictures show recipes and ingredients that `PicturesTest` names,** with the tags that those recipes carry. So a new recipe changes none, and neither does a new ingredient or a new tag. A change to one of those recipes changes some. So does a change to the figures or a weight of one of their ingredients, which their estimates count, and to a site text, a tag's name or a food table.
- **A picture shows a screen, not a phone.** It has no status bar, and the fonts are Robolectric's own. What only a phone shows is looked at on a phone.
- **A picture of the widget shows it on a wallpaper of one colour,** three cells wide and four tall. A home screen has its own wallpaper, and may cut the widget's corners rounder or less round.

## Try a change on a phone

No session can run the application. The owner looks at a change on a phone, with the build that is no release:

1. Open the pull request on GitHub, signed in, and its checks. Open the workflow `android`, and download the artifact `recipes-debug`. It is a zip with `app-debug.apk` in it.
2. Open the file on the phone. The phone asks once to let the browser, or the file manager, install applications.
3. An earlier build of a pull request must be uninstalled first. Each is signed with a key that its machine made and threw away, and Android installs a file over an application only when both have one key.

It installs as another application than a released one, with ` (debug)` after its name. The released one comes from a release's page, and installs over the release before it ([Install the application](../guides/install-the-application.md)).

## Settings

Every version is pinned exactly, and a raise is a pull request (ADR 0021).

| Setting | Where | Meaning |
|---|---|---|
| The versions of the plugins and the libraries | `android/gradle/libs.versions.toml` | The Android Gradle plugin, Kotlin, the libraries that the application packs, and what the tests use. No build file writes the version of a plugin or a library. |
| Gradle's version, with its checksum | `android/gradle/wrapper/gradle-wrapper.properties` | The Gradle that `./gradlew` fetches |
| `compileSdk`, `targetSdk` | `android/app/build.gradle.kts` | The Android that the application is built against: the platform `37.1`, which the Compose libraries ask for, and Android 17 |
| `org.gradle.jvmargs` | `android/gradle.properties` | The memory of the JVM that runs the build: 2 GiB. Gradle's own 512 MiB does not put the application together. |
| `versionCode`, `versionName` | `android/app/build.gradle.kts` | The version of a release. A pull request raises both with the version's section of the CHANGELOG ([releases](releases.md#how-it-works)). A build that is no release has them too. |
| `DATA_VERSION` | `Data.kt` in `android/app/` | The version of the application's data that the code reads. It is `APP_VERSION` of `tools/build_site.py`, which `tests/test_android.py` holds. |
| `recipes.pictures` | A property of Gradle, given as `-Precipes.pictures=record` | Takes the pictures of the screens anew. Without it they are compared. |
| `robolectric-android` | `android/gradle/libs.versions.toml` | The Android that the tests of the screens run on, by Robolectric's name for its file. A raise of Robolectric may want another. |
| `minSdk` | `android/app/build.gradle.kts` | `29`, which is Android 10: the oldest Android the application runs on (ADR 0021) |
| `applicationId` | `android/app/build.gradle.kts` | `io.github.vronnblom.recipes`. It never changes (ADR 0021). A build that is no release has `.debug` after it, so that it installs beside a released application and never replaces one ([ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md)). |
| The repositories | `android/settings.gradle.kts` | Where Gradle may download from: Google's host, `dl.google.com`, for Google's own groups, and Maven Central for everything else. Gradle itself comes from `services.gradle.org`, which the wrapper's settings name. |
| The Java that builds | `.github/workflows/android.yml` | `21`. Both parts are built for Java 17. |
| The Node of the comparison | `.github/workflows/android.yml` | `22`, as the site's checks have it. `tests/test_android.py` holds the two together. |
| `recipes.tables` | `android/rules/build.gradle.kts`, `android/app/build.gradle.kts` | Where the Kotlin tests find the tables of cases: `tests/` of the repository |
| `recipes.data`, `recipes.repository` | `android/rules/build.gradle.kts` | Where the comparison finds the application's data, `_app/`, and the repository, whose script it runs |
| `recipes.built.debug`, `recipes.built.release`, `recipes.aapt2` | `android/app/build.gradle.kts` | Where `BuiltFileTest` finds the two built files, and the SDK's tool that reads them |
| The widget's sizes | `android/app/src/main/res/xml/list_widget.xml` | Three cells by three at first, which is 180 dp by 180 dp on Android 10 and 11, and down to two by two, 110 dp. `updatePeriodMillis` is `0`: nothing wakes the widget by the clock. `BuiltFileTest` holds each. |
| `LIST_VERSION` | `ShoppingList.kt` in `android/rules/` | The version of the stored list and of the link. It is `VERSION` of `site/static/shopping-list.js`, which `tests/test_android.py` holds. |
| `TIMERS_VERSION` | `Timers.kt` in `android/rules/` | The version of the kept timers' form, which only the application reads. Timers of another version are read as none. |

## Files

| Path | What |
|---|---|
| `android/settings.gradle.kts` | The two parts, and the repositories |
| `android/build.gradle.kts` | The plugins that the parts share |
| `android/gradle/libs.versions.toml` | The pinned versions |
| `android/gradlew`, `android/gradlew.bat`, `android/gradle/wrapper/` | Gradle's wrapper: two scripts, its settings and `gradle-wrapper.jar`, a small file of Gradle's own that the scripts run |
| `android/rules/src/main/` | The rules in Kotlin |
| `android/rules/src/test/` | Their tests, with `Tables.kt`, which reads a table of cases, `Lists.kt`, which reads a data file and a list of the shopping list's tables, and `OwnRecipesTest.kt`, the comparison |
| `tests/js/own-recipes.js` | The site's side of the comparison: the lists it adds up, and what the site's script gives for each. `tests/js/own-recipes.test.js` holds the lists. |
| `android/gradle.properties` | The memory of the build's JVM |
| `android/rules/build.gradle.kts` | The rules' part: plain Kotlin for a JVM, and what its tests are told of the tables, the application's data and the repository |
| `android/app/build.gradle.kts` | The application's identifier, the Android it is built for, and the tasks that pack the data, write the application's and the widget's name and list the packed libraries |
| `android/app/src/main/AndroidManifest.xml` | The manifest: the permissions that the timers need, nothing in Android's backup, the one window, which the phone starts and the share menu hands a text, and the widget's and the timers' receivers, which are closed to other applications |
| `android/app/src/main/kotlin/…/Data.kt` | The reader of the application's data: `Library`, and what a screen shows as `Shown`, with each recipe's steps and their times, its `Estimate`, the ingredients' figures, the food tables, and what the shopping list adds up from with the address of the list's page |
| `android/app/src/main/kotlin/…/Chosen.kt` | The choice of a language, and where it, the shopping list and the timers are kept: `KeptOnPhone`, which has the widget drawn anew and the phone's alarms set for what it writes, and tells a window of another's change. `Kept` is what the screens ask of it, and `shownOn()` gives the widget and a timer's notification the language that the window would have. `packedData()` reads the packed data once for the window, the widget and the timers' receiver. |
| `android/app/src/main/kotlin/…/ListWidget.kt` | [The widget](#the-widget): its receiver, what a home screen draws it from, and the two messages of a press |
| `android/app/src/main/kotlin/…/TimerBell.kt` | [The timers](#the-timers) on the phone: the receiver, `sync()`, which sets the phone's alarms and notifications to the kept timers, `timerName()`, and `phoneClock` |
| `android/app/src/main/kotlin/…/Licences.kt` | `makerOf()`: whose work a packed library is |
| `android/app/src/main/kotlin/…/MainActivity.kt` | The one window, which gives the screens the packed data and what they need of the phone: its languages, its browser, a text from the share menu, what the reader copied, a press on the widget's heading, and whether it shows the notification that a timer rings by |
| `android/app/src/main/kotlin/…/screens/` | The screens, `App.kt`, which holds the screens that are open, the search, the reader's shopping list, what a link did and the reader's timers, `Timers.kt`, which draws a step's times and the timers above the screens, and `Theme.kt` with the site's colours |
| `android/app/src/main/assets/licences/apache-2.0.txt` | The text of the licence of what is packed, which the screen of licences shows |
| `android/app/src/main/res/` | The icon, the window's colour before the first screen is drawn, the rules for Android's backup, the widget: its three layouts, its shapes, its colours and its sizes, and the sign of a timer's notification |
| `android/app/src/test/` | The tests of the screens, and `pictures/` |
| `android/app/src/androidTest/` | `OnAPhoneTest`, `WidgetOnAPhoneTest` and `TimerOnAPhoneTest`, which the workflow runs on an emulator |
| `.github/workflows/android.yml` | The application's workflow. The release workflow is another file, on the [releases](releases.md#files) page. |
| `tests/test_android.py` | What a machine without the SDK can hold: the pinned versions, the repositories, the wrapper, the rules without Android, the version of the stored list, a store's day in each site language, the manifest, the version of the data, the site texts and the colours of the screens and of the widget, the pictures' names, and the workflows |
| `tests/test_tables.py` | The test that both implementations read every table |

Gradle writes `android/.gradle/`, `android/.kotlin/` and a `build/` folder in each part. Git ignores them, and `android/local.properties` too.

## Pitfalls

- **A rule changes in its table first,** then in the site's script and in Kotlin, in one pull request (ADR 0021). The Stop hook runs the Node tests and not Gradle: a change to a table that the Kotlin breaks on shows in the application's workflow, or when you run Gradle yourself. So does a change to `site/static/shopping-list.js` alone: the [comparison](#the-comparison-on-the-repositorys-own-recipes) runs that script, and fails when it no longer gives what the Kotlin gives.
- **A table that only one side reads holds the other to nothing.** `tests/test_tables.py` fails on it. On the Kotlin side the reader must be a test of the rule itself, in `rules`: a test of a screen may read the table too, and alone it holds the rule to nothing. A table of a rule that the site gains first is named in `NOT_YET` until the rule is written in Kotlin. It leaves the list in that change, and the test fails on a table that is still listed when a Kotlin test reads it.
- **The tables are an input of the tests' task,** in both parts. Each build file names them. Without that, Gradle takes the tests for up to date when only a table changed, and runs none. The rules' build file names the application's data, the site's script and `tests/js/own-recipes.js` too, for the comparison.
- **A number is rounded as the double it is.** `BigDecimal(value)` holds what the double holds. `BigDecimal.valueOf(value)` and a decimal type hold what its shortest form says, and write `1.5` where the site writes `1.4`. The arithmetic of `scaled()` is in doubles too, the product first. `tests/numbers.json`, `tests/figures.json` and the two `scaled-` tables each hold rows that the other ways get wrong.
- **White space is the site's, not Kotlin's.** A browser parts the words of a search at a no-break space, and Kotlin's `\s` does not. `Search.kt` names the characters, and `tests/search.json` holds a search with them.
- **The tests run on a JVM, not on a phone.** Lower case and the marks of a letter come from the JVM's own tables of Unicode there, and from Android's on a phone. The letters of the site languages are the same in both. `OnAPhoneTest` holds one search to Android's own tables, on the workflow's emulator, and no test of a session's machine can.
- **Google's host is asked for Google's own groups alone.** `android/settings.gradle.kts` lists them, twice: for plugins and for libraries. A library of Google's from a group that is not listed is looked for on Maven Central, and not found. Add the group in both places.
- **The Android Gradle plugin and `compileSdk` decide which SDK packages a build needs:** the plugin the build tools, and `compileSdk` the platform, which the Compose libraries ask for. After a raise of either the build names a package that a machine lacks, and a session installs it by the [guide](../guides/set-up-the-android-build.md#3-install-the-platform-and-the-build-tools). GitHub's machine has an SDK of its own, and the workflow has passed with the packages of today.
- **A raise of Gradle runs the wrapper task twice.** The first run changes the version, and the second, run by the new Gradle, writes its own `gradle-wrapper.jar`. The workflow fails while the file is another version's. Give the task the checksum of the distribution too: `--gradle-distribution-sha256-sum`.
- **A library that the application packs is a decision.** It packs only libraries of Google's AndroidX and of Kotlin's makers (ADR 0021), and the two of ADR 0024. What only a test or the build uses is not packed: `testImplementation` and a plugin.
- **No session can run the application.** A session's machine has no emulator that stays up. What a screen does is shown by a test on a JVM, and what only a phone shows by the owner [on a phone](#try-a-change-on-a-phone).
- **Gradle packs the data that is in `_app/`, and does not write it.** After a change to a recipe, a site text or the build script, run `python3 tools/build_site.py --app` again, or the tests read the old data. The workflow always writes it first.
- **A new recipe must not fail the application's workflow.** A test that names a recipe, or counts them, fails the pull request of the next recipe, whose session has no SDK. The tests read whatever the data holds, and the pictures name their recipes. The [comparison](#the-comparison-on-the-repositorys-own-recipes) fails on a new recipe only when the application would add it up in another way than the site.
- **A pressed button ripples, and no two ripples are alike.** The tests draw the screens without the ripple, or a picture taken after a press differs each time.
- **A part that is scrolled out of view has no bounds.** A test that compares where two parts are reads `positionInRoot`, not `boundsInRoot`, unless both are in view, as two cards of the index that follow each other are in `IndexTest`.
- **The built file is far larger than what it packs of the repository.** The libraries are packed whole, in a release too: nothing shrinks the code ([releases](releases.md#how-it-works)). The four languages' data is under half a megabyte of it.
- **A release names its files anew.** `res/xml/data_extraction_rules.xml` is `res/4j.xml` or the like in the release's file. `BuiltFileTest` asks the file where a resource is.
- **A name's capital is the rules' on a screen.** `capital()` writes the first letter by the language's own rules for a capital. The site's pages get theirs from the stylesheet, and the site's list as text from its own `capital()`. The tests of the screens write the capital by themselves, with `headed()` in their `Support.kt`.
- **A name with a letter that `nameOrder()` does not have comes after every name it has,** by the letter's code. That is not where a browser has it: ð stands near d there, and a Greek letter between Latin and Cyrillic. The comparison fails when a recipe's ingredient has such a name. The cases of `tests/list-added-up.json` in each language show the letters that the order has.
- **A new site language needs its day and may need its letters.** Its line in `StoreDay.kt` and its months in `tests/store-dates.json` come first. `Names.kt` needs the letters that the language orders in its own way, and the name of the language where its script comes before Latin.
- **The sum of an amount is worked out in the site's order:** the quantity times the size of its unit, and that times the servings over the recipe's own. In another order the last digit differs, and a case of `tests/list-added-up.json` holds one that does.
- **A digit is `[0-9]` in a rule, and never `\d`.** A phone's `\d` has the digits of every script, and a JVM's has these ten alone. A test on a JVM can't tell.
- **A rule matches a whole text by `matchEntire()`.** Java's `$` also matches before a line feed at the end, where a browser's does not. `tests/list-links.json` holds a link that ends in one.
- **A case's name is shown in ASCII.** Gradle writes a file for each test, named after it. A machine whose locale is not UTF-8 can't write a name with å or ё, and the tests then fail with every case passed. `cases()` in `Tables.kt` writes such a letter as its code.
- **A turn of the phone is a test's `StateRestorationTester`.** Android throws the window away and makes it anew, and the frame reads the open screens and the search back by savers of its own in `App.kt`. `show(restoring = …)` in the tests' `Support.kt` draws the application so that a test can do the same. A saver that no test restores from is tried first on a reader's phone.
- **A test draws the application once.** Compose's test rule takes one `setContent`. A test that needs each language chooses it by the language switcher, and a test that needs data of its own makes one collection for every language it visits.
- **A figure's colour is read from how its text was laid out.** `colour()` in the tests' `Support.kt` asks a text for the style it was drawn with. A figure that is given another colour than the screen's ink fails `EstimateTest` or `IngredientFiguresTest`. A background behind a figure is seen only in a picture.
- **A row of `tests/search.json` with a tag that no card carries is not held to the screen.** An index has no button for such a tag. The rule's own test in `rules` holds those rows.
- **A screen that is opened from another is kept in a `SaveableStateHolder`,** by `App.kt`. Closing a screen forgets what it held, so a recipe opens at its own servings each time, or at the list's while it is picked. A new screen needs its name there, and a way back is then its own.
- **A test of a screen hangs when the data lacks a site text.** A screen that asks for a text that `_app/` does not hold stops while it is drawn, and Compose's test then waits for a screen that never comes to rest. After a new site text, write the data again before Gradle. A run that says nothing for minutes is this.
- **A screen names a site text by its key, written out:** `shown.text("list_add")`. `tests/test_android.py` reads the keys from the code by that form, and a key that is put together is one it can't hold to the data.
- **A row of buttons that wraps is not asked for its height before it is laid out.** A part that is as tall as its box asks the box's content for a height first, and a row that wraps answers with the height of one row: the second row is then not drawn, and a press on it lands on the first. `NoticeBox` draws its edge behind its content for that reason.
- **The bar's basket is no `IconButton`,** which cuts what it holds to a circle: the number of picked recipes stands on the basket's corner.
- **A change to the list is written before the screen is drawn again,** in `change()` of `App.kt`. A window that is left behind while another changes the list reads the list anew when it comes back, by `visits`, and so does a window that `KeptOnPhone.watch()` tells of a change. A new place that keeps something of the list in the window must do the same.
- **Whatever writes the kept list or the language goes through `KeptOnPhone`.** It has the widget drawn anew. A new place that writes the file `reader` in another way leaves the widget showing the old list until the next change.
- **A layout of the widget holds only the kinds of part that a home screen draws:** `LinearLayout`, `FrameLayout`, `TextView`, `ImageView`, `ListView` and a few more. A plain `View` is none of them, and a home screen then shows that the widget can't be loaded. The line under the widget's heading is a `FrameLayout` for that reason. No test on a JVM refuses such a layout.
- **A list of the widget is drawn only inside Android's own part for a widget.** Handed to any other part, the widget comes out with no line and no error. The tests draw it inside an `AppWidgetHostView`, and tell Robolectric's home screen to draw each update from nothing: it would otherwise apply an update to a widget that stands in no such part.
- **A line of the widget is pressed through its list.** The line has no listener of its own: the list is told which of its lines was pressed, and sends the line's message. A test calls `press()` of `ListWidgetTest.kt`, and never `performClick()` on a line.
- **Robolectric delivers a press as it is made.** A test that reads what a press sends has ticked the item too.
- **An item with no amount has a name alone, as a heading has.** A test tells the two apart by `isItem()`, and never by how many texts a line shows.
- **The widget's lines go to the phone in one message,** which Android keeps under about a megabyte. A line is under a kilobyte, so a list of every recipe of today is far below it. A collection that grows a hundredfold may need the lines handed over a few at a time.
- **The two ways that the widget's lines reach a home screen are the library's,** and which one a phone takes is decided by its Android. The tests on a JVM run on the newest Android, and `WidgetOnAPhoneTest` on Android 10. A raise of `core-remoteviews` may move the line between the two.
- **A new place that a store's shelves come from needs its sentence on the list's screen,** as on the [site's page](shopping-list.md#pitfalls). `tests/test_android.py` fails until `ListScreen.kt` names the site text `list_store_from_…` of each value that the recipe check has.
- **Whatever writes the kept timers goes through `KeptOnPhone`.** It sets the phone's alarms and notifications by them, and takes a stopped timer's off the phone. Timers that are written to the file `reader` in another way neither ring nor stop ringing until the window next comes to the front.
- **What a kind of notification sounds like is decided when it is first made.** The phone lets no application change the sound or the weight of a kind that exists, on a phone that has it. Another sound is a new kind, with a new id in `TimerBell.kt`, and the old one deleted.
- **A notification that rings is never drawn anew.** `sync()` leaves it as it is: drawn again, it would ring again each time the window comes to the front.
- **A timer ends by the phone's clock,** as the phone's own alarm clock does. An hour that the summer adds or takes moves no timer. A clock that its owner sets forward by hand ends a timer early.
- **Robolectric lets no application ring at the exact minute until a test says so,** by `ShadowAlarmManager.setCanScheduleExactAlarms(true)`. A phone with Android 13 or later lets this one. Without that line every test sets the alarm that may come late, and none sets an alarm clock's.
- **Robolectric's phone has the test machine's clock,** which no test can move. The timers ask `phoneClock`, and a test of them sets it.
- **No test on a JVM hears a timer.** Robolectric keeps the alarms and the notifications that the application hands it, and plays nothing. `TimerOnAPhoneTest` shows that Android 10 hands the alarm over and shows the notification. Whether it sounds is the owner's to hear on a phone. On a Samsung phone with Android 16 it sounds with the screen off and with another application open, and not when the phone is set to vibrate.
- **A screen that counts must not hang a test.** The clock is read in a loop that waits a second each time, and only while a timer is kept. A loop that asked for every frame would never let Compose's test come to rest.
- **A photo is decoded whole.** A photo may be 400 kB (RF-16), and no recipe has one today. A collection with many photos may need them read smaller for the index.
