# 0021. A native Android application packs the recipes and asks no host for anything

- **Status:** Accepted
- **Date:** 2026-12-23
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

The recipes are read in a browser and nowhere else. The owner asked for an Android application on 2026-12-22 (backlog item 015). The item names three ways: a site that installs, the site wrapped for Google Play, and an application with code of its own. It says that what the application should do that the site can't decides between them. The owner chose the third way on 2026-12-23, and then said what the application does that the site can't:

- **Everything is on the phone from the moment it is installed:** every recipe, in every site language, with every photo, and no connection is ever needed. The site keeps one language after a first visit, and a photo once a page has shown it ([ADR 0014](0014-keep-one-language-at-a-time-offline-and.md)).
- **The shopping list is on the phone's home screen,** as a widget, to read and to tick off without opening anything. No site can put one there.
- **A timer started from a recipe's step rings** with the screen off or another application open. A site can't ring reliably in the background.

A site that installs does none of the three, and neither does the site wrapped for Google Play. So neither is the way.

**How much is written a second time.** The alternatives were:
- **An application with code of its own that shows the built site's pages inside it,** and adds the widget, the timers and the packing. The list, the search, the scaling and the estimate keep one implementation. A later change to the site costs a new release and a look at the page inside the application. The session recommended this way.
- **The shopping list alone written again,** with the site's pages for the rest. The adding-up, the stored list and the link then exist twice, and they are the part of the site with the most rules.
- **Native throughout.** Every screen and every rule that depends on what a reader does is written again. The owner chose this on 2026-12-23, knowing the cost: several times the work now, and each later change to those rules is made twice.

**Where the recipes come from.** Fetching newer pages from the published site brings a new recipe to a phone with no release. It needs the permission to use the network, a file of the build that says what changed, and code that only a phone can test. With no such permission, Android itself holds the application to sending nothing.

**Where the code lives.** A repository of its own leaves this one as it is. The other one must then build this one's site, a change to the site and the application's change can never be reviewed together, and the two drift apart.

**What it is written with.** Android's own views pack nothing but Kotlin's standard library. Jetpack Compose packs Google's libraries, which is a dependency tree to raise now and then, and [ADR 0006](0006-build-the-site-with-a-standard-library-python.md) chose the site's build to have none. Compose needs the least code for each screen, and its tests press a button and save a picture of a screen on a plain JVM.

**What a session can do.** The session of 2026-12-23 installed the Android SDK, and built and tested a throwaway application. It could not run one: the machine of a session has no hardware virtualisation, and Android's emulator did not stay up without it. So nobody sees the application working but a test that runs with no phone, CI, and the owner on a phone. That is why the rules that exist twice are held by tables of cases and not by a look.

## Decision

**What the application is**

- **The recipes are also an Android application.** It is written natively, in Kotlin with Jetpack Compose. It shows no page of the site and runs none of the site's scripts.
- **Its code is in `android/` in this repository.** One pull request can change the site and the application together.
- **Its identifier is `io.github.vronnblom.recipes`.** It is public, and it never changes: a phone takes an application with another identifier for another application.
- **Its name under the icon is the site's own title** in the phone's language, the site text `site_title`.
- **Its icon is drawn for it, in the site's own colours,** and the owner sees it before it is committed. Nothing in it is copied ([ADR 0010](0010-source-material-is-never-committed-web-recipes-are.md)).
- **The oldest Android it runs on is Android 10.**

**What it has**

- **Everything a reader does on the site:**
  - the recipes in every site language, with their photos;
  - an index with the search and the tags, which find a recipe as [ADR 0012](0012-the-search-runs-in-the-browser-and-sends.md) has it;
  - the servings of a recipe, which scale its amounts;
  - the shopping list as [ADR 0008](0008-the-shopping-list-lives-in-the-browser-with.md) has it, with what it leaves off ([ADR 0016](0016-the-shopping-list-leaves-off-what-a-cook.md)) and a chosen store's walk ([ADR 0020](0020-the-list-follows-a-chosen-store-s-shelves.md));
  - a recipe's estimate with its notice, and the ingredients' figures with the food tables' credits ([ADR 0023](0023-the-estimate-counts-what-every-cook-needs-on.md), [ADR 0017](0017-nutrient-figures-come-from-open-food-tables-a.md)).
- **Three things the site lacks:** all of it on the phone from the install, the widget, and the timers.
- **It leaves out printing.** A reader who wants a recipe on paper prints it from the site.
- **A new site language, a new figure and a new kind of line reach the application too.** What the site gains, the application gains in the same pull request, or the pull request says why not.

**Where the recipes come from**

- **The recipes are packed into the application when it is built.** A new or corrected recipe reaches a phone only with a new release ([ADR 0022](0022-releases-of-this-repository-carry-the-application-signed.md)).
- **The build script writes the application's data,** from the same recipe files as the site, with Python's standard library alone (ADR 0006). It is a new output of the build and a contract: its form has a page in `docs/reference/`, with an id for each rule, and a version.
- **The application's data is not part of the published site.** The build writes it outside the folder that GitHub Pages serves, and the service worker's lists do not name it.
- **What the build works out, the application does not work out again.** Which lines the list leaves off, a recipe's sum of energy and nutrients, what its notice names, and how a line reads at the recipe's own servings are the build's. The application reads them from its data.
- **The application works out only what follows from what a reader does:** the servings they set, the recipes they pick, what they tick, add and remove, the store they choose, what they search for, and a link they open.

**What it sends**

- **Nothing.** The application has no account, no analytics and no report of a crash, and asks no host for anything, the site's own among them.
- **It does not ask Android for the permission to use the network.** Android then refuses it every connection, whatever its code or a library in it tries.
- **It asks for the permissions the timers need and for no other:** to show a notification, and to ring at the right minute. Another permission is a new decision.
- **A link to a source, to a store's site or to a food table opens in the phone's browser.** The application loads nothing from it ([ADR 0005](0005-publish-from-a-public-repository-to-a-public.md)).
- **The reader's list, their language and their timers stay on the phone.** The application keeps them out of Android's backup to a Google account. They may move to a new phone when the reader moves the phone's contents over directly.
- **It packs only libraries of Google's AndroidX and of Kotlin's makers.** A library from anyone else, or one that would use the network, is a new decision. A library that only the build or a test uses is not packed.

**The reader's shopping list**

- **The list is kept on the phone, in the form of the site's stored list:** the same keys and the same version. The [shopping list](../components/shopping-list.md#the-stored-list) page is the home of the format.
- **The application reads and writes the site's link,** with the site's version, and reads every version that the site reads.
- **A link that the application writes is a link to the published site,** at the address in `site.toml`. So it opens in any browser, and in the application.
- **The application reads a link that is given to it through Android's share menu, or pasted into it.** It answers a link as the site does: it asks before a link's list replaces the reader's own.
- **A link that is tapped in a message opens in the browser.** Android gives such a link to an application only for a file at the top of the host, which is outside this repository.
- **The list in a browser and the list in the application are two lists.** A link gives a copy, as between two browsers (ADR 0008).

**The widget**

- **The widget shows what is still to buy,** in the list's order: a chosen store's walk first, each item with its shelf, then the store sections.
- **An item is ticked on the widget,** without opening the application, and then leaves the widget. The list in the application shows it ticked.
- **The widget shows no figure of energy or of a nutrient** (ADR 0023).

**The timers**

- **A step of a recipe file may state its times,** as facts that are written once for every site language. The [recipe format](../reference/recipe-format.md) is the home of the field.
- **A time is a whole number of minutes, and a step may have several.** A range in the step's words, such as 25 to 30 minutes, is written as its shorter end: that is when a cook looks.
- **The site's pages do not show a step's time.** The step's words already say it, and a page can't ring.
- **The application shows a button for each time on its step.** A timer is named after its recipe. It rings with the screen off and with another application open.
- **The servings do not change a time.**

**How the two implementations are kept true to each other**

- **These rules exist twice,** in the site's scripts and in Kotlin:
  - how a number and a figure are written, and how an amount and a figure are scaled;
  - what a search finds;
  - how a list is added up, what it leaves off, how it follows a chosen store, and how it is tidied;
  - the stored list, the link, and the list as text.
- **The site is the first of the two.** Where they differ, the application is wrong, unless a table says otherwise.
- **Tables of cases in `tests/` hold both.** The site's Node tests and the application's tests read the same files, as the build and the script both read `tests/numbers.json`. A rule changes in a table first.
- **One test adds up the repository's own recipes with both,** and compares what they give.
- **No such rule is written into a screen.** The Kotlin that holds them touches nothing of Android, so a test runs it with no phone, as Node runs the site's modules (ADR 0008, ADR 0012).

**The build and the checks**

- **ADR 0006 and ADR 0008 hold for the site as they stand.** The site's build needs Python alone. The docs check, the recipe check, the tools' tests and the Node tests install nothing.
- **The application has a build of its own,** with the Android SDK, Gradle and the libraries it packs, which are downloaded. Each is pinned to an exact version, and a raise is a pull request.
- **The application's tests run in a workflow of their own, and in a session that has installed the SDK.** The Stop hook does not run them.
- **The site never waits for the application.** The Pages workflow does not build the application, and a broken application stops no site from being published.

This ADR adds to ADR 0005, ADR 0006, [ADR 0007](0007-one-recipe-file-holds-every-language-ingredients-have.md), ADR 0008, [ADR 0009](0009-recipes-are-added-by-the-add-recipe-skill.md), ADR 0010, ADR 0012, ADR 0014, ADR 0016, ADR 0017 and ADR 0020, and changes nothing that they decide. So it supersedes none. The estimate is in [ADR 0023](0023-the-estimate-counts-what-every-cook-needs-on.md), which supersedes ADR 0018. How a reader gets the application, and its signing key, are in ADR 0022.

## Consequences

- **Easier:**
  - A reader has every recipe, language and photo on the phone with no first visit, and reads the list and ticks it off from the home screen.
  - A timer knows which recipe it is for, and rings when the phone is in a pocket.
  - Android itself shows that the application can send nothing: it has no permission to.
  - A change to the site and the application's share of it are reviewed in one pull request.
- **Harder:**
  - Every rule that follows from what a reader does exists twice. A change to the adding-up, the link, the search or how a number is written is made in two languages, or the two differ.
  - Every screen of the site exists twice. A new site text, a new figure or a new kind of line is a change to the application too.
  - A new recipe costs a release, and a reader gets it only by installing that release.
  - The repository has a second toolchain, with libraries to raise. A session that touches `android/` installs the SDK first.
  - No session sees the application run. Its screens are judged by pictures from tests, and by the owner on a phone.
  - The application's data is a contract. A change to its form is a change to the build, the application and the page of the contract, with a version.
  - A list in a browser and a list in the application do not stay in step.
  - A store's shelves and a food table's figures are packed into every installed copy. When a store asks for its shelves to be taken away (ADR 0020), a new release takes them out, and a phone that does not install it keeps them.
  - A corrected recipe stays wrong on a phone until its reader installs the next release.
- **Must change together from now on:**
  - the form of the application's data: the build script, its tests, the page of the contract and the code in `android/` that reads it;
  - a rule that exists twice: the site's script, the Kotlin, the table of cases and the page that is the rule's home;
  - the version of the stored list and of the link: `VERSION` in `site/static/shopping-list.js`, the application, and the tables of both;
  - a site text that the application shows, a site language, a figure, a unit and a store's fields: the application's data and the application;
  - a step's times: the recipe format, the recipe check, the build script where it reads a step, the `add-recipe` skill and its guide, the application's data and the application;
  - the site's address in `site.toml` and the links that the application writes;
  - the application's permissions and this ADR.
- **What a later change could accidentally break:**
  - Asking for the permission to use the network "for one small thing", such as a check for a new release. Everything this ADR says of what the application sends then rests on review alone.
  - A library that reports a crash or counts a start. It would need the network, and it is none of the two makers' this ADR names.
  - A rule changed in the site's script and in no table. The Node tests pass, the application's tests pass, and the two give different lists.
  - A rule written into a screen, where no test with no phone runs it.
  - A sum of energy or nutrients worked out in the application. It would count lines that the build leaves out (ADR 0023).
  - Raising `VERSION` on the site alone. The application then refuses every link from a browser. A list still goes from the application to a browser, and no longer back.
  - Changing the identifier. Every reader then has two applications, and the new one has no list.
  - Writing the application's data into the folder that Pages serves. It would be published, kept by every reader's service worker, and read as a promise to other programs.
  - Making the Pages workflow depend on the Android build. A library that fails to download would then stop a recipe from being published.
  - Leaving the reader's list in Android's backup. It would be sent to the reader's Google account, which is another host.
  - A step's time that is scaled with the servings, or guessed from the step's words by a pattern.
