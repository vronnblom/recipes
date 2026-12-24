---
paths:
  - "android/**"
---

# The application

The facts are on the [application](../../docs/components/application.md)'s page, and the decisions in [ADR 0021](../../docs/adr/0021-a-native-android-application-packs-the-recipes-and.md). This file only reminds you of them.

- **Set the SDK up first,** by the [guide](../../docs/guides/set-up-the-android-build.md). Run `python3 tools/build_site.py --app` and then `./gradlew build` in `android/` before you push. The Stop hook does not run Gradle.
- **A rule that exists twice changes in its table of cases first,** then in the site's script and in `rules`, in one pull request. Where the two differ, the Kotlin is wrong, unless a table says otherwise.
- **`rules` has nothing of Android in it,** and no rule is written into a screen. `tests/test_android.py` holds the first.
- **A Kotlin test reads a table by `table("<name>.json")`,** with the name written out. A table of a rule that the site gains first is named in `NOT_YET` of `tests/test_tables.py` until its rule is written in Kotlin.
- **The rules' tests need Node and `_app/`.** One of them adds up the repository's own recipes with the site's script and with the Kotlin, and compares the two.
- **A rule asks neither the JVM nor Android what a language's order of names or its day is.** `Names.kt` and `StoreDay.kt` write both out, and a table holds each to what a browser gives.
- **A screen shows what the application's data holds,** by `Data.kt`, and every text is a site text, named by its key written out. A test reads the data by itself and compares it with the screen.
- **Write the data again after a new site text,** before Gradle. A test of a screen that asks for a text that `_app/` lacks runs without end.
- **No test names a recipe or counts them,** but `PicturesTest`. A new recipe must not fail the application's workflow, but where the comparison finds that the application would add it up in another way than the site.
- **A changed screen changes its picture.** Take the pictures anew with `-Precipes.pictures=record`, look at each, and say in the pull request what the owner looks at on a phone.
- **The widget is drawn anew by whoever changes what it shows.** Write the kept list and the language through `KeptOnPhone`. A test draws the widget inside an `AppWidgetHostView`, and presses a line by `press()` of `ListWidgetTest.kt`. A layout of the widget holds only the parts that a home screen draws.
- **Every version of a library or a plugin is pinned in `gradle/libs.versions.toml`,** and Gradle's own in the wrapper's settings. No build file writes one, and a raise is a pull request.
- **The application asks for no permission** but what ADR 0021 names for the timers: the notification, and the exact minute under its two names. Never the network, and none to start with the phone or to run a service. `BuiltFileTest` reads the built file's, which has the one that AndroidX adds ([ADR 0025](../../docs/adr/0025-the-built-file-keeps-the-permission-that-androidx.md)).
- **The phone rings by what `KeptOnPhone` last told it.** Write the kept timers through it. A test of the timers sets the clock by `TestClock` of `TimerBellTest.kt`, and lets time pass by `pass()`.
- **It packs libraries of Google's AndroidX and of Kotlin's makers,** and the two of [ADR 0024](../../docs/adr/0024-the-application-also-packs-the-two-small-libraries.md). `LicencesTest` fails on any other.
- **It works out no sum of energy or nutrients.** It reads the build's ([ADR 0023](../../docs/adr/0023-the-estimate-counts-what-every-cook-needs-on.md)).
- **A machine's own settings are never committed:** `local.properties`, and Gradle's pointer to a copy of Maven Central.
- **A release's version rises in a pull request,** with its section of the CHANGELOG ([releases](../../docs/components/releases.md)). A session may write that pull request.
- **No session makes a release,** starts the release workflow or is given the signing key ([ADR 0022](../../docs/adr/0022-releases-of-this-repository-carry-the-application-signed.md)).
