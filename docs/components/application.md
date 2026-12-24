<!-- last_reviewed: 2026-12-24; review_every: 180 -->
# Application

The Android [application](../glossary.md) and its build, in `android/`. It is written natively, in Kotlin, and packs the recipes when it is built ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)). What exists is an application that installs: it lists the recipes, finds one by a search and by tag, shows it in each site language with its estimate, scales it to the servings a reader sets, and shows the ingredients' figures. It has no shopping list, no widget and no timer yet. A reader gets it as a file from a [release](releases.md) of this repository ([ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md)). The application must never ask for the permission to use the network, never hold a rule in a screen, and never work out a sum of energy or nutrients ([ADR 0023](../adr/0023-the-estimate-counts-what-every-cook-needs-on.md)).

## How it works

`android/` is one Gradle project with two parts:

| Part | What it holds | Tested by |
|---|---|---|
| `rules` | The rules that follow from what a reader does. It is plain Kotlin, with nothing of Android in it. | Tests on a plain JVM, which read the site's [tables of cases](shopping-list.md#the-tables-of-cases) |
| `app` | The application itself: its screens, the reader of the [application's data](../reference/application-data.md), its manifest and its icon, and what is to be its widget and its timers. It reads the rules. | Tests on a plain JVM, with Robolectric for Android, pictures of the screens, and two tests on an emulator |

A rule that the application has is written twice: in a script of the site, and in `rules`. The site is the first of the two. Both are held to the same cases:

```text
tests/<table>.json ──► tests/js/*.test.js ─────────► site/static/*.js       node --test, in the four checks
        │
        └────────────► android/rules/src/test/ ────► android/rules/src/main/   Gradle, in the application's workflow
```

`tests/test_tables.py` fails when one side reads a table that the other does not. Its `NOT_YET` names the tables whose rules the application does not have yet.

Everything a screen shows comes from the application's data, which the application's build packs:

```text
recipes/, catalogue/, site/texts.toml
        │  python3 tools/build_site.py --app
        ▼
_app/  data.json, <language>.json, photos/
        │  ./gradlew build       the tasks pack…Data, write…Name and list…Packed
        ▼
the built file ──► data/ among its own files ──► Data.kt ──► the screens
               ──► its name under the icon, in each site language
               ──► licences/packed.txt: every library it packs
```

## The screens

`app` has one window, `MainActivity`, which draws one screen at a time under a bar. The bar has the site's title, the language switcher and, off the index, the arrow that leads back. The arrow and the phone's Back close the screen in view and show the one it was opened from: from the ingredients' figures a reader comes back to the recipe they left.

| Screen | In `screens/` | What it shows |
|---|---|---|
| The index | `Index.kt` | The search, and under it every recipe of the language that the search shows, in the order of the site's index (AD-9): its main photo, its title, its description, its total time and its tags. Under them, the links to the ingredients' figures and to the licences. |
| A recipe | `RecipeScreen.kt`, `Estimate.kt` | What the recipe's page on the site shows, but for the button that picks it: the facts with the servings, the ingredients in their groups and choices (AD-11, AD-12), the steps, the notes, the photos, the estimate with its notice (AD-15) and the source (AD-14) |
| The ingredients' figures | `IngredientFigures.kt` | What the site's page of the [ingredients' figures](nutrients.md) shows (AD-16): how a recipe's figures are estimated, the food tables with their credits, the names of the ingredients, each of which leads to its entry, and an entry for each ingredient with its figures for 100 g, their source and its weights |
| The licences | `Licences.kt` | What the application packs of others' work. First the food tables that the ingredients' figures come from, as the screen of the figures names them ([ADR 0017](../adr/0017-nutrient-figures-come-from-open-food-tables-a.md), AD-16). Then every library, under its maker and its licence, and the licence's text ([ADR 0024](../adr/0024-the-application-also-packs-the-two-small-libraries.md)). |

- **The language** is the first of the phone's languages that is a site language, else the first site language, as the site's start page chooses. `chosen()` in `Chosen.kt` decides it. A reader may choose another by the language switcher. Only that is a choice, and it is kept on the phone.
- **Every text is the data's.** A screen asks for a site text by its key, and `tests/test_android.py` fails on a key that the data does not hold. The texts of the application alone are the site texts `app_…` ([build script](build-script.md#the-sites-own-texts)).
- **The servings** open at the recipe's own each time a recipe is opened, and go from 1 to `MAX_SERVINGS`. At the recipe's own servings a line shows the build's `amount`. At others it shows `scaled()` of the rules, with the same unit. While they differ, the notice above the steps says that the steps and the notes are not changed (AD-9).
- **A catalogue name gets a capital at the head of a line,** as the site's stylesheet gives it: on an ingredient line, and at the head of an ingredient's entry among the figures.
- **The search is the site's** ([what a search finds](search.md#what-a-search-finds)). The index has a box under its label, and a button for each tag that a recipe carries (AD-8). `matches()` of the rules decides which cards show, from each recipe's `search` and `tags` (AD-10). While the search narrows the index, a line says how many recipes are shown, beside the button that shows all again. A search that finds nothing says so. An index with no recipe has no search.
- **A search lasts as long as the visit.** It is kept while a reader looks at a recipe, so the index is as they left it. It is written to no file of the application's: Android keeps it with the window, as it keeps where a screen is scrolled to, and forgets it when the application is closed. Nothing a reader types leaves the application ([ADR 0012](../adr/0012-the-search-runs-in-the-browser-and-sends.md)). Another language keeps the chosen tags and not the words, by `tagsOnly()` of the rules, as the site's language switcher does.
- **A tag on a recipe's screen leads to the index with that tag alone,** from its top, as a tag on a recipe's page does.
- **The estimate is drawn by one function with its notice.** `EstimateBox` in `Estimate.kt` draws the figures of a food label, the vitamins and the minerals, which are closed until a reader opens them, and every paragraph of the notice under them. The last line of the notice leads to the ingredients' figures. `Data.kt` reads the figures and the notice as one `Estimate`, and refuses an estimate that came with no notice ([ADR 0023](../adr/0023-the-estimate-counts-what-every-cook-needs-on.md)). A recipe with no estimate shows nothing of one.
- **A figure's name stands on a line of its own in the estimate, with its two numbers under it,** each under the heading of its column: for one serving, and for the whole recipe. The site lays the rows out so in a narrow window.
- **The whole recipe's figures follow the servings.** At the recipe's own servings a number is the build's `recipe`. At others it is `scaledFigure()` of the rules, from the build's `figure`. The figures for one serving never change. The application adds nothing up (ADR 0023).
- **No figure is marked.** Every number of the estimate and of an ingredient's entry is in the screen's ink, with its unit beside it, and none has a colour, a bar or a claim (ADR 0023). `FigureStyle` in `Estimate.kt` is how each is written.
- **The colours and the fonts are the site's,** for a light and a dark phone: `screens/Theme.kt` holds the colours of `site/static/site.css` by their names there, and `tests/test_android.py` holds the two to each other. The application follows the phone's setting.
- **A link opens in the phone's browser.** The application hands the address over, and loads nothing from it (ADR 0021). A recipe's source, a food table's name and a food table's licence are links.
- **The credit of a food table is never more than one step from a figure** (AD-16). The screen of the ingredients' figures names the food tables itself, above the entries. A recipe's estimate leads there by the last line of its notice.
- **The screen of licences names the food tables too.** The application packs the ingredients' figures, and a licence that asks to be named asks it of whoever passes the figures on. `FoodTables` in `IngredientFigures.kt` draws them on both screens. A collection with no figure has no food table, and the screen of licences then starts with the libraries.
- **A photo is read off the main thread,** from the packed data. A card of the index keeps the photo's place meanwhile.

## What a phone lets it do

The manifest decides it, and a test reads it from the built file:

- **It asks for no permission.** The built file has one all the same, which AndroidX adds to every application under the application's own identifier: `DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`. It lets the application alone send to its own receivers, and reaches nothing outside ([ADR 0025](../adr/0025-the-built-file-keeps-the-permission-that-androidx.md)). `BuiltFileTest` holds the written list, which has that one and never the network (ADR 0021).
- **Nothing a reader keeps goes into Android's backup.** `allowBackup` and `fullBackupContent` say so for Android 10 and 11. From Android 12 on, `res/xml/data_extraction_rules.xml` leaves everything out of the backup, and lets a direct move from phone to phone take everything.
- **Other applications start the one window, and nothing else of the application's own.** The window takes no address: a link that is tapped in a message opens in the browser.
- **Its name under the icon is the site's title** in the phone's language, and the first site language's on a phone in no site language. The build writes it from `data.json`. A build that is no release has ` (debug)` after it, and `.debug` after its identifier, so that it stands beside a released application on a phone ([ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md)).
- **Its icon** is a pot with its lid on and steam above it, in the site's paper on the site's accent. It is one drawing, `res/drawable/ic_launcher_foreground.xml`, which a phone draws at any size and tints where it tints its icons.

## The rules in Kotlin

| In `android/rules/` | The site's | Table |
|---|---|---|
| `number()` in `Written.kt` | `number()` in `shopping-list.js`, and the build's (RF-21) | `tests/numbers.json` |
| `figure()` in `Written.kt` | `figure()` in `shopping-list.js`, and the build's ([how a figure is written](nutrients.md#how-a-figure-is-written)) | `tests/figures.json` |
| `isScaled()`, `scaled()` and `MAX_SERVINGS` in `Scaled.kt` | The same in `shopping-list.js` ([the servings](shopping-list.md#the-servings-on-a-recipe-page)) | `tests/scaled-amounts.json` |
| `scaledFigure()` in `Scaled.kt` | `scaledFigure()` in `shopping-list.js` | `tests/scaled-figures.json` |
| `fold()`, `words()`, `entry()`, `active()`, `matches()`, `toggle()` and `tagsOnly()` in `Search.kt` | The same in `search.js` ([what a search finds](search.md#what-a-search-finds)) | `tests/search.json` |

- **The search's choice in an address is not written again.** Only a page in a browser has an address. `tagsOnly()` is written again: the site asks it for the address of another language, and the application for what another language keeps.
- **`entry()` takes a recipe's `search` and `tags` as lists,** as the [application's data](../reference/application-data.md#a-recipe) holds them (AD-10).
- **A screen calls a rule and holds none.** The index asks `entry()`, `matches()`, `active()` and `toggle()`, `App.kt` asks `tagsOnly()`, and a recipe's screen `isScaled()`, `scaled()` and `scaledFigure()`.
- **A Kotlin test reads a table by `table("<name>.json")`,** with the name written out. `tests/test_tables.py` finds what the Kotlin tests read by that call. The tests of the screens read a table the same way, to hold a screen to it.
- **A row holds the keys its test reads, and no other,** as for the Node tests. A value is read with the type the table writes it with.

## Build and test it

A machine needs Java 21 and the Android SDK. [Set up the Android build](../guides/set-up-the-android-build.md) says how a session installs the SDK. The four checks of [AGENTS.md](../../AGENTS.md#checks) need neither, and do not run Gradle.

Write the application's data first, in the repository's root. The application's build packs what is in `_app/`, and stops when it is not there:

```bash
python3 tools/build_site.py --app
```

Build both parts and run every test, from `android/`:

```bash
./gradlew build
```

It leaves two built files: `app/build/outputs/apk/debug/app-debug.apk`, which installs on a phone, and the release's file, `app/build/outputs/apk/release/app-release-unsigned.apk`, which nothing has signed and no phone takes. The [release workflow](releases.md) builds such a file and signs it. No build on a session's machine or in this workflow is ever signed with the release's key.

Run the tests of the rules alone:

```bash
./gradlew :rules:test
```

Always run the wrapper, `./gradlew`. It fetches the Gradle that is pinned, and a machine's own may be another.

The workflow `.github/workflows/android.yml` runs on every pull request and on every push to `main`. Its first job:

1. It holds `gradle-wrapper.jar` to the checksum that Gradle published for the pinned version.
2. It writes the application's data with `python3 tools/build_site.py --app`, and throws the site of that run away.
3. It runs `./gradlew build`: both parts are built, every test on a JVM runs, and Android's lint reads `app`.
4. It keeps the build that is no release as the artifact `recipes-debug`, for 14 days, and the pictures that differ when a test of them failed.

Its second job, `emulator`, starts an emulator with Android 10 and runs `OnAPhoneTest` on it. One test starts the installed application, reads its packed data and scales a recipe. The other finds a recipe by its title, typed in capitals and without the marks of its letters, in a language that has such a title.

The site never waits for it. The site's checks and the Pages workflow name nothing of the application, which `tests/test_android.py` holds.

## The tests of the screens

They are in `android/app/src/test/`, and run on a plain JVM with `./gradlew :app:testDebugUnitTest`. Robolectric gives them Android, and Compose's own test library presses and reads a screen.

| Test | What it holds |
|---|---|
| `DataTest` | The reader of the data: every recipe with its estimate, every ingredient's figures and every food table in every language as the data has it, a key of another type refused, an estimate with no notice refused, and data of another version refused |
| `ChosenTest`, `LanguageTest` | Which language a reader gets, and that a choice is kept |
| `IndexTest` | Every recipe of the repository on the index, in each language, in the data's order |
| `IndexSearchTest` | The search on the index: the cards of `tests/search.json` narrowed by each of its rows that an index has the buttons for, the line that counts, the button that shows all, what the box holds of what was typed, and what is kept of a search after a recipe, in another language and over a turn of the phone |
| `RecipeTest` | Every recipe in each language as the data has it, line by line, and the servings: they change every amount and no step |
| `EstimateTest` | A recipe's estimate in each language as the data has it: the figures never without every paragraph of the notice, a recipe with no estimate shows nothing of one, the whole recipe's figures at other servings, each row of `tests/figures.json` on the screen, and no figure in a colour of its own |
| `IngredientFiguresTest` | The screen of the ingredients' figures in each language as the data has it: the food tables with their credits, each ingredient's entry, an ingredient with no figures, and the names that lead to the entries |
| `LicencesTest` | What the build packs: each library is of a maker that a decision names (ADR 0021, ADR 0024), and the screen names each. The screen names each food table of the data in each language, above the libraries, and opens its two addresses in the phone's browser. |
| `BuiltFileTest` | Both built files, read with the SDK's `aapt2`: the identifier, the permissions, the backup, Android 10, the icon and the name in each site language. The release's file is read before anything signs it. |
| `MainActivityTest` | The application as a phone starts it: its own window, in the phone's language |
| `PicturesTest` | The pictures of the screens |

- **A test reads the data by itself,** as a tree, and compares it with what the screen says. It never reads the data through the code it tests.
- **The tests read the repository's own recipes,** as the build packed them. A new recipe is tested with no change to a test. A case that the recipes may not have, such as a photo, is a recipe that the test makes from the packed data.
- **A screen is found by what a reader gets:** its texts, and what a screen reader calls a button. A few parts have a tag for the tests, such as `LINE_TAG` on an ingredient line.
- **Robolectric fetches nothing by itself.** Gradle fetches the Android that the tests run on, as one pinned file, and the tests are told where it is.

## The pictures of the screens

`android/app/src/test/pictures/` holds a picture of each screen, as `PicturesTest` drew it: the index on a light and on a dark phone, and narrowed by a search and a tag; a recipe with its estimate in each site language, and at twice its servings on a dark phone; a recipe with a choice; an estimate with its vitamins and minerals open, on a light and on a dark phone; the ingredients' figures and one entry of them; and the licences with the food tables. They are committed, so a pull request that changes a screen shows the old picture beside the new.

`./gradlew build` fails when a screen no longer looks like its picture, and leaves both with their difference in `app/build/outputs/roborazzi/`. Take the pictures anew, and look at each before you commit it:

```bash
./gradlew :app:testDebugUnitTest -Precipes.pictures=record
```

- **The pictures show recipes and ingredients that `PicturesTest` names,** with the tags that those recipes carry. So a new recipe changes none, and neither does a new ingredient or a new tag. A change to one of those recipes changes some. So does a change to the figures or a weight of one of their ingredients, which their estimates count, and to a site text, a tag's name or a food table.
- **A picture shows a screen, not a phone.** It has no status bar, and the fonts are Robolectric's own. What only a phone shows is looked at on a phone.

## Try a change on a phone

No session can run the application. The owner looks at a change on a phone, with the build that is no release:

1. Open the pull request on GitHub, signed in, and its checks. Open the workflow `android`, and download the artifact `recipes-debug`. It is a zip with `app-debug.apk` in it.
2. Open the file on the phone. The phone asks once to let the browser, or the file manager, install applications.
3. An earlier build of a pull request must be uninstalled first. Each is signed with a key that its machine made and threw away, and Android installs a file over an application only when both have one key.

It installs as another application than a released one, with ` (debug)` after its name. The released one comes from a release's page, and installs over the release before it ([Make a release](../guides/make-a-release.md#7-look-at-the-release)).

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
| `recipes.tables` | `android/rules/build.gradle.kts`, `android/app/build.gradle.kts` | Where the Kotlin tests find the tables of cases: `tests/` of the repository |

## Files

| Path | What |
|---|---|
| `android/settings.gradle.kts` | The two parts, and the repositories |
| `android/build.gradle.kts` | The plugins that the parts share |
| `android/gradle/libs.versions.toml` | The pinned versions |
| `android/gradlew`, `android/gradlew.bat`, `android/gradle/wrapper/` | Gradle's wrapper: two scripts, its settings and `gradle-wrapper.jar`, a small file of Gradle's own that the scripts run |
| `android/rules/src/main/` | The rules in Kotlin |
| `android/rules/src/test/` | Their tests, with `Tables.kt`, which reads a table of cases |
| `android/gradle.properties` | The memory of the build's JVM |
| `android/app/build.gradle.kts` | The application's identifier, the Android it is built for, and the tasks that pack the data, write the name and list the packed libraries |
| `android/app/src/main/AndroidManifest.xml` | The manifest: no permission, nothing in Android's backup, and the one window |
| `android/app/src/main/kotlin/…/Data.kt` | The reader of the application's data: `Library`, and what a screen shows as `Shown`, with each recipe's `Estimate`, the ingredients' figures and the food tables |
| `android/app/src/main/kotlin/…/Chosen.kt` | The choice of a language, and where it is kept |
| `android/app/src/main/kotlin/…/Licences.kt` | `makerOf()`: whose work a packed library is |
| `android/app/src/main/kotlin/…/MainActivity.kt` | The one window, which gives the screens the packed data and what they need of the phone |
| `android/app/src/main/kotlin/…/screens/` | The screens, `App.kt`, which holds the screens that are open and the search, and `Theme.kt` with the site's colours |
| `android/app/src/main/assets/licences/apache-2.0.txt` | The text of the licence of what is packed, which the screen of licences shows |
| `android/app/src/main/res/` | The icon, the window's colour before the first screen is drawn, and the rules for Android's backup |
| `android/app/src/test/` | The tests of the screens, and `pictures/` |
| `android/app/src/androidTest/` | `OnAPhoneTest`, which the workflow runs on an emulator |
| `.github/workflows/android.yml` | The application's workflow. The release workflow is another file, on the [releases](releases.md#files) page. |
| `tests/test_android.py` | What a machine without the SDK can hold: the pinned versions, the repositories, the wrapper, the rules without Android, the manifest, the version of the data, the site texts and the colours of the screens, the pictures' names, and the workflows |
| `tests/test_tables.py` | The test that both implementations read every table |

Gradle writes `android/.gradle/`, `android/.kotlin/` and a `build/` folder in each part. Git ignores them, and `android/local.properties` too.

## Pitfalls

- **A rule changes in its table first,** then in the site's script and in Kotlin, in one pull request (ADR 0021). The Stop hook runs the Node tests and not Gradle: a change to a table that the Kotlin breaks on shows in the application's workflow, or when you run Gradle yourself.
- **A table that only one side reads holds the other to nothing.** `tests/test_tables.py` fails on it. On the Kotlin side the reader must be a test of the rule itself, in `rules`: a test of a screen may read the table too, and alone it holds the rule to nothing. A table leaves `NOT_YET` in the change that writes its rule in Kotlin, and the test fails on a table that is still listed when a Kotlin test reads it.
- **The tables are an input of the tests' task,** in both parts. Each build file names them. Without that, Gradle takes the tests for up to date when only a table changed, and runs none.
- **A number is rounded as the double it is.** `BigDecimal(value)` holds what the double holds. `BigDecimal.valueOf(value)` and a decimal type hold what its shortest form says, and write `1.5` where the site writes `1.4`. The arithmetic of `scaled()` is in doubles too, the product first. `tests/numbers.json`, `tests/figures.json` and the two `scaled-` tables each hold rows that the other ways get wrong.
- **White space is the site's, not Kotlin's.** A browser parts the words of a search at a no-break space, and Kotlin's `\s` does not. `Search.kt` names the characters, and `tests/search.json` holds a search with them.
- **The tests run on a JVM, not on a phone.** Lower case and the marks of a letter come from the JVM's own tables of Unicode there, and from Android's on a phone. The letters of the site languages are the same in both. `OnAPhoneTest` holds one search to Android's own tables, on the workflow's emulator, and no test of a session's machine can.
- **Google's host is asked for Google's own groups alone.** `android/settings.gradle.kts` lists them, twice: for plugins and for libraries. A library of Google's from a group that is not listed is looked for on Maven Central, and not found. Add the group in both places.
- **The Android Gradle plugin and `compileSdk` decide which SDK packages a build needs:** the plugin the build tools, and `compileSdk` the platform, which the Compose libraries ask for. After a raise of either the build names a package that a machine lacks, and a session installs it by the [guide](../guides/set-up-the-android-build.md#3-install-the-platform-and-the-build-tools). GitHub's machine has an SDK of its own, and the workflow has passed with the packages of today.
- **A raise of Gradle runs the wrapper task twice.** The first run changes the version, and the second, run by the new Gradle, writes its own `gradle-wrapper.jar`. The workflow fails while the file is another version's. Give the task the checksum of the distribution too: `--gradle-distribution-sha256-sum`.
- **A library that the application packs is a decision.** It packs only libraries of Google's AndroidX and of Kotlin's makers (ADR 0021), and the two of ADR 0024. What only a test or the build uses is not packed: `testImplementation` and a plugin.
- **No session can run the application.** A session's machine has no emulator that stays up. What a screen does is shown by a test on a JVM, and what only a phone shows by the owner [on a phone](#try-a-change-on-a-phone).
- **Gradle packs the data that is in `_app/`, and does not write it.** After a change to a recipe, a site text or the build script, run `python3 tools/build_site.py --app` again, or the tests read the old data. The workflow always writes it first.
- **A new recipe must not fail the application's workflow.** A test that names a recipe, or counts them, fails the pull request of the next recipe, whose session has no SDK. The tests read whatever the data holds, and the pictures name their recipes.
- **A pressed button ripples, and no two ripples are alike.** The tests draw the screens without the ripple, or a picture taken after a press differs each time.
- **A part that is scrolled out of view has no bounds.** A test that compares where two parts are reads `positionInRoot`, not `boundsInRoot`.
- **The built file is far larger than what it packs of the repository.** The libraries are packed whole, in a release too: nothing shrinks the code ([releases](releases.md#how-it-works)). The four languages' data is under half a megabyte of it.
- **A release names its files anew.** `res/xml/data_extraction_rules.xml` is `res/4j.xml` or the like in the release's file. `BuiltFileTest` asks the file where a resource is.
- **`rules` has no `capital()` yet.** The shopping list's rule for a name at the head of a line comes with the list's rules. `headed()` in `RecipeScreen.kt` is the screens' own two lines for it until then.
- **A turn of the phone is a test's `StateRestorationTester`.** Android throws the window away and makes it anew, and the frame reads the open screens and the search back by savers of its own in `App.kt`. `show(restoring = …)` in the tests' `Support.kt` draws the application so that a test can do the same. A saver that no test restores from is tried first on a reader's phone.
- **A test draws the application once.** Compose's test rule takes one `setContent`. A test that needs each language chooses it by the language switcher, and a test that needs data of its own makes one collection for every language it visits.
- **A figure's colour is read from how its text was laid out.** `colour()` in the tests' `Support.kt` asks a text for the style it was drawn with. A figure that is given another colour than the screen's ink fails `EstimateTest` or `IngredientFiguresTest`. A background behind a figure is seen only in a picture.
- **A row of `tests/search.json` with a tag that no card carries is not held to the screen.** An index has no button for such a tag. The rule's own test in `rules` holds those rows.
- **A screen that is opened from another is kept in a `SaveableStateHolder`,** by `App.kt`. Closing a screen forgets what it held, so a recipe opens at its own servings each time. A new screen needs its name there, and a way back is then its own.
- **A photo is decoded whole.** A photo may be 400 kB (RF-16), and no recipe has one today. A collection with many photos may need them read smaller for the index.
