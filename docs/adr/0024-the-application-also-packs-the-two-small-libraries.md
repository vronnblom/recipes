# 0024. The application also packs the two small libraries that AndroidX itself needs

- **Status:** Accepted
- **Date:** 2026-12-24
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

[ADR 0021](0021-a-native-android-application-packs-the-recipes-and.md) says that the application packs only libraries of Google's AndroidX and of Kotlin's makers, and that a library from anyone else is a new decision. It also chose Jetpack Compose, which is part of AndroidX.

The first application that has a screen packs 101 libraries. The build lists them, and 99 are of the two makers. Two are not, and no build file of this repository names either:

- **`com.google.guava:listenablefuture` 1.0.** It holds one interface, `ListenableFuture`, and no other code. It is Google's, from the authors of Guava, and is no part of AndroidX. AndroidX's base library, `androidx.core`, asks for it through `androidx.concurrent`, and every library of AndroidX asks for `androidx.core`.
- **`org.jspecify:jspecify` 1.0.0.** It holds four annotations that say whether a value may be null, and no other code. It is the JSpecify authors', a group that Google and JetBrains are both part of. AndroidX's libraries mark their own code with it.

Both are under the Apache License, Version 2.0, as AndroidX and Kotlin's libraries are. Neither can open a connection: one is an interface and the other is annotations. The application has no permission to use the network whatever a library holds (ADR 0021).

The alternatives were:

- **Leave both out of what is packed.** The build can drop a library that another one asks for. Annotations that are missing do no harm on a phone. A missing interface stops the application at the first code of AndroidX that names it, and which code that is changes with every version of AndroidX. No session can run the application to find out (ADR 0021), so a reader's phone would.
- **Write the screens without AndroidX.** Android's own views need no library. ADR 0021 chose Compose over them, for the least code and for tests that draw a screen on a plain JVM. Going back on it would be a new decision about the whole application.
- **Pack both, named one by one.** The rule of ADR 0021 stays as it is for every other library.

## Decision

- **The application packs `com.google.guava:listenablefuture` and `org.jspecify:jspecify`,** because the libraries of AndroidX need them. No code of this repository uses either.
- **They are named by their group and their name, not by their maker.** No other library of Guava, of Google outside AndroidX, or of JSpecify's authors is packed by this decision.
- **Every other packed library is still of Google's AndroidX or of Kotlin's makers** (ADR 0021). A library of anyone else, or one that would use the network, is a new ADR.
- **A test holds the list.** It reads what the build packs, and fails on a library whose group is of neither maker and is not one of these two. It runs in the application's workflow, before a reader gets a file.
- **The application shows what it packs.** Its screen of licences names every packed library with its version, its maker and its licence, and shows the licence's text. The [LICENSE](../../LICENSE) names the makers.
- **A library that the build stops asking for leaves by itself.** If a later AndroidX no longer needs one of the two, the build no longer packs it, and this ADR then permits what nothing uses.

This ADR adds to ADR 0021, and changes nothing that it decides. So it supersedes none.

## Consequences

- **Easier:**
  - The application is built from AndroidX as AndroidX is published, with nothing taken out of it.
  - Which other makers' work a reader carries is written down, shown in the application and held by a test.
- **Harder:**
  - A raise of AndroidX may bring a third library of another maker. The test then fails, and someone decides: an ADR, or another version.
  - The list of what is packed is long, and nobody reads 101 lines in a review. The test reads them.
- **Must change together from now on:**
  - a library that the application packs: its version in `android/gradle/libs.versions.toml`, `makerOf` in `android/app/src/main/kotlin/io/github/vronnblom/recipes/Licences.kt`, the test of what is packed, and the LICENSE;
  - a packed library of a maker that no ADR names: a new ADR first.
- **What a later change could accidentally break:**
  - Reading this ADR as "Google's libraries are fine". Google's libraries for advertising, analytics and crash reports have other groups, use the network, and are none of what is decided here.
  - Permitting a whole group in the test, such as everything under `com.google`. The test names these two by group and name.
  - Leaving a library out of what is packed to make the test pass. The application then stops on a phone where the code that needs the library runs.
  - Packing a library whose licence is not the one the screen shows. The screen shows one text, and says that each library is under the licence named beside it.
