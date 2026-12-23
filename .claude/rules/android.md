---
paths:
  - "android/**"
---

# The application

The facts are on the [application](../../docs/components/application.md)'s page, and the decisions in [ADR 0021](../../docs/adr/0021-a-native-android-application-packs-the-recipes-and.md). This file only reminds you of them.

- **Set the SDK up first,** by the [guide](../../docs/guides/set-up-the-android-build.md). Run `./gradlew build` in `android/` before you push. The Stop hook does not run Gradle.
- **A rule that exists twice changes in its table of cases first,** then in the site's script and in `rules`, in one pull request. Where the two differ, the Kotlin is wrong, unless a table says otherwise.
- **`rules` has nothing of Android in it,** and no rule is written into a screen. `tests/test_android.py` holds the first.
- **A Kotlin test reads a table by `table("<name>.json")`,** with the name written out. A table leaves `NOT_YET` in `tests/test_tables.py` when its rule is written.
- **Every version is pinned in `gradle/libs.versions.toml`,** and Gradle's own in the wrapper's settings. No build file writes one, and a raise is a pull request.
- **The application asks for no permission** but what ADR 0021 names for the timers. Never the network.
- **It works out no sum of energy or nutrients.** It reads the build's ([ADR 0023](../../docs/adr/0023-the-estimate-counts-what-every-cook-needs-on.md)).
- **A machine's own settings are never committed:** `local.properties`, and Gradle's pointer to a copy of Maven Central.
- **No session makes a release** or is given the signing key ([ADR 0022](../../docs/adr/0022-releases-of-this-repository-carry-the-application-signed.md)).
