<!-- last_reviewed: 2026-12-24; review_every: 180 -->
# Install the application

Get the Android [application](../components/application.md) onto a phone, and later a newer [release](../components/releases.md) of it. This guide is for a reader with an Android phone. The application comes as a file from this repository's releases on GitHub, and from nowhere else: it is in no collection of applications ([ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md)). You need no account. [Use the application](use-the-application.md) says what to do once it is installed.

No Claude Code session can try these steps on a phone. The owner tried them on a Samsung phone with Android 16. Each maker's phone words its questions in its own way, so the steps say what the phone asks, and not its exact words.

## 1. Check the phone

The application runs on Android 10 and later. The phone's settings name its Android where they describe the phone.

The file is about 26 MB ([releases](../components/releases.md#how-it-works)). Download it over any connection: it is the last connection that the application needs.

## 2. Find the newest release

Open <https://github.com/vronnblom/recipes/releases/latest> in the phone's browser. The first page of the site leads there too, in each language, by the link under the recipes that names the Android application.

The page shows the newest release: its version, what it changed, and under **Assets** its files. A release can be downloaded only while the repository is public.

## 3. Download the file

Under **Assets**, tap `recipes-<version>.apk`, such as `recipes-1.0.0.apk`. The two files named Source code are the repository, and install nothing.

The browser may warn that a file of this kind can harm the phone. It says so of every application that comes from no collection of applications. Keep the file.

## 4. Open the file, and let the phone install it

Tap the downloaded file: in the browser's notice of the download, or in the phone's list of downloads.

- **The phone asks whether the browser may install applications.** It asks once for each application that opens such a file. Open the setting that it shows, allow it, and go back. You may turn the setting off again after the install.
- **A Samsung phone may refuse the file, and name Auto Blocker.** That setting of Samsung's refuses an application that comes from no collection of applications. Turn it off in the phone's settings, among those for security, open the file again, and turn it on again after the install.
- **The phone then asks whether to install the application.** Its name is the site's title in the phone's language, such as Recipes.
- **Play Protect may ask to scan the file.** That scan is the phone's own, and sends details of the file to Google. The application itself sends nothing. Answer as you would for any application.

## 5. Open it

The application is now among the phone's applications, under an icon of a pot. Open it. It asks for nothing at its start.

Everything is on the phone from now on: every recipe, in every language, with its photos, and the shopping list. Turn the connection off and it works as before. The application has no permission to use the network, so it sends nothing anywhere ([SECURITY.md](../../SECURITY.md#what-the-tools-do)).

The first time you start a timer, the phone may ask whether the application may show notifications. A timer rings by one ([Use the application](use-the-application.md#6-let-a-steps-time-ring)).

## 6. Install a newer release

The application never updates itself, and it can't ask whether there is a newer release: it asks no host for anything ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)). A new or corrected recipe reaches the phone only with a newer release.

1. Look at <https://github.com/vronnblom/recipes/releases/latest> now and then, or ask the owner. The phone's settings show the installed version, under its applications.
2. Download the newer release's file and open it, as in steps 3 and 4. The phone asks whether to update the application.

The newer release installs over the one on the phone. Your shopping list, your language and your timers stay as they are.

Read what the release says first. A release that does not install over the last one says so at its top: see the next section.

## When a release does not install over the last one

Android installs a file over an application only when both are signed with one key. When the owner had to replace the key, the next release says so at the top of its text, and the phone refuses to update. Move your list by hand:

1. Open the shopping list in the application and choose **Copy link**. Paste the link somewhere that outlasts the application, such as a message to yourself.
2. Uninstall the application. That removes its list, its timers and your choice of a language.
3. Install the new release by steps 3 and 4.
4. Copy the link again where you kept it. Open the shopping list in the new application and choose **Read a copied link** at its end ([Use the application](use-the-application.md#4-move-a-list-between-a-browser-and-the-application)).

## Remove the application

Uninstall it as any application. Its list, its timers and your choice of a language go with it: they were kept on the phone alone, and in no backup. Copy the list's link first when you want the list again.

When something goes wrong, see [troubleshooting](../operations/troubleshooting.md#installing-the-application).
