# 0025. The built file keeps the permission that AndroidX adds for its own receivers

- **Status:** Accepted
- **Date:** 2026-12-24
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

[ADR 0021](0021-a-native-android-application-packs-the-recipes-and.md) says that the application asks for the permissions the timers need and for no other, and that another permission is a new decision. It also chose Jetpack Compose, which is part of AndroidX.

The application's manifest in `android/` asks for no permission. The file that the build makes names one all the same. AndroidX's base library, `androidx.core`, adds two lines to the manifest of every application that packs it:

- it **declares** a permission of the application's own, `io.github.vronnblom.recipes.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`, at the level `signature`: Android gives it only to an application that is signed with the same key;
- it **asks** for that permission, for the application itself.

It is no permission of Android's, and no phone shows it to a reader or asks about it. AndroidX uses it on an Android older than 13: there it is how an application says that a receiver it sets up while it runs takes messages from the application alone. From Android 13 on, Android has its own word for that. It lets the application reach nothing: not the network, no file, no other application. It closes a way in.

The alternatives were:

- **Take the two lines out when the manifest is put together.** The build can. AndroidX then stops the application, on Android 10 to 12, the first time any packed code sets up such a receiver through AndroidX. Which code does changes with each version of AndroidX, and the timers may be such code. No session can run the application to find out (ADR 0021), so a reader's phone would.
- **Keep them, and say nothing.** The built file then has a permission that no decision names, and ADR 0021 says that there is none but the timers'.
- **Keep them, named.** The rule of ADR 0021 stays for every permission that reaches something.

## Decision

- **The built file keeps the permission `DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION` under the application's own identifier,** declared and asked for, as `androidx.core` adds it. The manifest in `android/` does not name it.
- **It is named whole.** No other permission is kept by this decision, whoever adds it.
- **The application still asks Android for no permission but those that ADR 0021 names for the timers,** and never for the network. A permission of Android's, or one of another application, is a new ADR.
- **A test holds the list.** It reads the permissions from the built file, and fails on any outside a written list. The list has this one, and is to gain the timers' when the timers are written.
- **The pages that say what the application may do name it:** the [application](../components/application.md#what-a-phone-lets-it-do)'s page and [SECURITY.md](../../SECURITY.md).

This ADR adds to ADR 0021, and changes nothing that it decides of what the application may reach. So it supersedes none.

## Consequences

- **Easier:**
  - The application is built from AndroidX as AndroidX is published.
  - What the built file names is written down, and a reader who looks into the file finds what the docs say.
- **Harder:**
  - "It asks for no permission" is true of what a phone lets the application reach, and not of the file read line by line. The pages say both.
  - A raise of AndroidX may add another line to the manifest. The test then fails, and someone decides.
- **Must change together from now on:**
  - a permission in the built file: the written list in `BuiltFileTest`, the application's page, SECURITY.md, and ADR 0021 or a new ADR.
- **What a later change could accidentally break:**
  - Reading this ADR as "a permission that a library adds is fine". A library for advertising or analytics adds the network in the same way.
  - Adding a permission to the written list to make the test pass.
  - Taking these two lines out of the manifest to have a file with none. The application then stops on Android 10 to 12 where AndroidX needs them.
  - Declaring the permission at another level than `signature`. Another application could then hold it, and send to the application's receivers.
