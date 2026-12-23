<!-- last_reviewed: 2026-12-23; review_every: 180 -->
# Application

The Android [application](../glossary.md) and its build, in `android/`. It is written natively, in Kotlin, and packs the recipes when it is built ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)). What exists is the build with its two parts, the first rules in Kotlin, and a workflow that builds and tests both. There is no screen, and nothing to install. The application must never ask for the permission to use the network, never hold a rule in a screen, and never work out a sum of energy or nutrients ([ADR 0023](../adr/0023-the-estimate-counts-what-every-cook-needs-on.md)).

## How it works

`android/` is one Gradle project with two parts:

| Part | What it holds | Tested by |
|---|---|---|
| `rules` | The rules that follow from what a reader does. It is plain Kotlin, with nothing of Android in it. | Tests on a plain JVM, which read the site's [tables of cases](shopping-list.md#the-tables-of-cases) |
| `app` | The application itself: its manifest, and what is to be its screens, its widget and its timers. It reads the rules. | Nothing yet |

A rule that the application has is written twice: in a script of the site, and in `rules`. The site is the first of the two. Both are held to the same cases:

```text
tests/<table>.json ──► tests/js/*.test.js ─────────► site/static/*.js       node --test, in the four checks
        │
        └────────────► android/rules/src/test/ ────► android/rules/src/main/   Gradle, in the application's workflow
```

`tests/test_tables.py` fails when one side reads a table that the other does not. Its `NOT_YET` names the tables whose rules the application does not have yet.

## The rules in Kotlin

| In `android/rules/` | The site's | Table |
|---|---|---|
| `number()` in `Written.kt` | `number()` in `shopping-list.js`, and the build's (RF-21) | `tests/numbers.json` |
| `figure()` in `Written.kt` | `figure()` in `shopping-list.js`, and the build's ([how a figure is written](nutrients.md#how-a-figure-is-written)) | `tests/figures.json` |
| `isScaled()`, `scaled()` and `MAX_SERVINGS` in `Scaled.kt` | The same in `shopping-list.js` ([the servings](shopping-list.md#the-servings-on-a-recipe-page)) | `tests/scaled-amounts.json` |
| `scaledFigure()` in `Scaled.kt` | `scaledFigure()` in `shopping-list.js` | `tests/scaled-figures.json` |
| `fold()`, `words()`, `entry()`, `active()`, `matches()` and `toggle()` in `Search.kt` | The same in `search.js` ([what a search finds](search.md#what-a-search-finds)) | `tests/search.json` |

- **The search's choice in an address is not written again.** Only a page in a browser has an address.
- **`entry()` takes a recipe's `search` and `tags` as lists,** as the [application's data](../reference/application-data.md#a-recipe) holds them (AD-10).
- **A Kotlin test reads a table by `table("<name>.json")`,** with the name written out. `tests/test_tables.py` finds what the Kotlin tests read by that call.
- **A row holds the keys its test reads, and no other,** as for the Node tests. A value is read with the type the table writes it with.

## Build and test it

A machine needs Java 21 and the Android SDK. [Set up the Android build](../guides/set-up-the-android-build.md) says how a session installs the SDK. The four checks of [AGENTS.md](../../AGENTS.md#checks) need neither, and do not run Gradle.

Build both parts and run every test, from `android/`:

```bash
./gradlew build
```

Run the tests of the rules alone:

```bash
./gradlew :rules:test
```

Always run the wrapper, `./gradlew`. It fetches the Gradle that is pinned, and a machine's own may be another.

The workflow `.github/workflows/android.yml` runs on every pull request and on every push to `main`:

1. It holds `gradle-wrapper.jar` to the checksum that Gradle published for the pinned version.
2. It writes the [application's data](../reference/application-data.md) with `python3 tools/build_site.py --app`, and throws the site of that run away. Nothing packs the data yet.
3. It runs `./gradlew build`: both parts are built, the tests of the rules run, and Android's lint reads `app`.

The site never waits for it. The site's checks and the Pages workflow name nothing of the application, which `tests/test_android.py` holds.

## Settings

Every version is pinned exactly, and a raise is a pull request (ADR 0021).

| Setting | Where | Meaning |
|---|---|---|
| The versions of the plugins and the libraries | `android/gradle/libs.versions.toml` | The Android Gradle plugin, Kotlin, and what the tests use. No build file writes a version of its own. |
| Gradle's version, with its checksum | `android/gradle/wrapper/gradle-wrapper.properties` | The Gradle that `./gradlew` fetches |
| `compileSdk`, `targetSdk` | `android/app/build.gradle.kts` | The Android that the application is built against |
| `minSdk` | `android/app/build.gradle.kts` | `29`, which is Android 10: the oldest Android the application runs on (ADR 0021) |
| `applicationId` | `android/app/build.gradle.kts` | `io.github.vronnblom.recipes`. It never changes (ADR 0021). A build that is no release has `.debug` after it, so that it installs beside a released application and never replaces one ([ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md)). |
| The repositories | `android/settings.gradle.kts` | Where Gradle may download from: Google's host, `dl.google.com`, for Google's own groups, and Maven Central for everything else. Gradle itself comes from `services.gradle.org`, which the wrapper's settings name. |
| The Java that builds | `.github/workflows/android.yml` | `21`. Both parts are built for Java 17. |
| `recipes.tables` | `android/rules/build.gradle.kts` | Where the Kotlin tests find the tables of cases: `tests/` of the repository |

## Files

| Path | What |
|---|---|
| `android/settings.gradle.kts` | The two parts, and the repositories |
| `android/build.gradle.kts` | The plugins that the parts share |
| `android/gradle/libs.versions.toml` | The pinned versions |
| `android/gradlew`, `android/gradlew.bat`, `android/gradle/wrapper/` | Gradle's wrapper: two scripts, its settings and `gradle-wrapper.jar`, a small file of Gradle's own that the scripts run |
| `android/rules/src/main/` | The rules in Kotlin |
| `android/rules/src/test/` | Their tests, with `Tables.kt`, which reads a table of cases |
| `android/app/build.gradle.kts` | The application's identifier and the Android it is built for |
| `android/app/src/main/AndroidManifest.xml` | The manifest: no permission, and nothing in Android's backup |
| `.github/workflows/android.yml` | The application's workflow |
| `tests/test_android.py` | What a machine without the SDK can hold: the pinned versions, the repositories, the wrapper, the rules without Android, and the workflows |
| `tests/test_tables.py` | The test that both implementations read every table |

Gradle writes `android/.gradle/`, `android/.kotlin/` and a `build/` folder in each part. Git ignores them, and `android/local.properties` too.

## Pitfalls

- **A rule changes in its table first,** then in the site's script and in Kotlin, in one pull request (ADR 0021). The Stop hook runs the Node tests and not Gradle: a change to a table that the Kotlin breaks on shows in the application's workflow, or when you run Gradle yourself.
- **A table that only one side reads holds the other to nothing.** `tests/test_tables.py` fails on it. A table leaves `NOT_YET` in the change that writes its rule in Kotlin, and the test fails on a table that is still listed when a Kotlin test reads it.
- **The tables are an input of the tests' task.** `android/rules/build.gradle.kts` names them. Without that, Gradle takes the tests for up to date when only a table changed, and runs none.
- **A number is rounded as the double it is.** `BigDecimal(value)` holds what the double holds. `BigDecimal.valueOf(value)` and a decimal type hold what its shortest form says, and write `1.5` where the site writes `1.4`. The arithmetic of `scaled()` is in doubles too, the product first. `tests/numbers.json`, `tests/figures.json` and the two `scaled-` tables each hold rows that the other ways get wrong.
- **White space is the site's, not Kotlin's.** A browser parts the words of a search at a no-break space, and Kotlin's `\s` does not. `Search.kt` names the characters, and `tests/search.json` holds a search with them.
- **The tests run on a JVM, not on a phone.** Lower case and the marks of a letter come from the JVM's own tables of Unicode there, and from Android's on a phone. The letters of the site languages are the same in both. No test here can show a phone.
- **Google's host is asked for Google's own groups alone.** `android/settings.gradle.kts` lists them, twice: for plugins and for libraries. A library of Google's from a group that is not listed is looked for on Maven Central, and not found. Add the group in both places.
- **The Android Gradle plugin decides which SDK packages a build needs.** After a raise the build names a package that a machine lacks, and a session installs it by the [guide](../guides/set-up-the-android-build.md#3-install-the-platform-and-the-build-tools). GitHub's machine has an SDK of its own, and the workflow has passed only with packages that were already there. One that it lacks may need a step that installs it.
- **A raise of Gradle runs the wrapper task twice.** The first run changes the version, and the second, run by the new Gradle, writes its own `gradle-wrapper.jar`. The workflow fails while the file is another version's. Give the task the checksum of the distribution too: `--gradle-distribution-sha256-sum`.
- **A library that the application packs is a decision.** It packs only libraries of Google's AndroidX and of Kotlin's makers (ADR 0021). What only a test or the build uses is not packed: `testImplementation` and a plugin.
- **No session can run the application.** A session's machine has no emulator that stays up. What a screen does is to be shown by a test on a JVM, and what only a phone shows by the owner on a phone.
