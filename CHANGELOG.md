# Changelog

What each release changed, written for the people who use it. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

Rules (from [ADR 0002](docs/adr/0002-documentation-system.md)):
- An entry is at most three lines. It links the ADR, issue or pull request for detail, and leaves out implementation notes.
- Sections are Added, Changed, Deprecated, Removed, Fixed and Security.
- Move Unreleased into a dated version when you release. An Unreleased section that only grows is a design log, and design logs belong in `log.md` and the ADRs.
- A version is a release of the Android application, and its section is the text of that release. A version that was passed over says at its top that no release was made of it. The application's version rises in the same pull request, and `tools/release_check.py` holds the two together ([Make a release](docs/guides/make-a-release.md#5-raise-the-version)).

A recipe added to the collection gets no entry. The site's index is the list of the recipes. A release that brings new recipes to the application says so in one entry of its version.

## [Unreleased]

### Added

- The `find-shelves` skill looks up an ingredient's shelf on the site of a store that the catalogue has, and places a new shelf in the store's walk as you say ([guide](docs/guides/add-a-recipe.md#look-a-shelf-up-on-the-stores-site)).

### Removed

- Three recipes: pea soup, thin pancakes and salmon soup. Their addresses lead nowhere now, and a shopping list that held one opens without it.

## [1.0.1] - 2026-12-25

Installs over 1.0.0, and keeps your list, your language and your timers.

### Fixed

- The application reads a shopping list's link from any text that is shared with it. A text that came with its styles, such as one selected on a page or in a message, opened the first screen and did nothing ([guide](docs/guides/use-the-application.md#4-move-a-list-between-a-browser-and-the-application)).

## [1.0.0] - 2026-12-24

The first release of the Android application. It holds every recipe of the site, in Swedish, Finnish, English and Russian, from the moment it is installed, and needs no connection and no account. It lists the recipes, finds one by a search and by tag, shows it with its estimate and scales it, shows the ingredients' figures, has the shopping list, puts what is still to buy on the phone's home screen, as a widget, and rings a timer that is started from a recipe's step. It runs on Android 10 and later, and sends nothing anywhere. [Install the application](docs/guides/install-the-application.md) says how to get it onto a phone, and [Use the application](docs/guides/use-the-application.md) what it does there.

### Added

- A guide to installing the application: where its file is, what the phone asks, and how a newer release is installed over the one on the phone. The application never updates itself ([guide](docs/guides/install-the-application.md), [ADR 0022](docs/adr/0022-releases-of-this-repository-carry-the-application-signed.md)).
- The first page of the site, in each language, has a link under its recipes to where the application is: the newest release of this repository ([build-script](docs/components/build-script.md#how-it-works), [ADR 0022](docs/adr/0022-releases-of-this-repository-carry-the-application-signed.md)).

## [0.6.0] - 2026-12-24

A version of the Android application of which no release was made: it lists the recipes, finds one by a search and by tag, shows it with its estimate and scales it, shows the ingredients' figures, has the shopping list, puts what is still to buy on the phone's home screen, as a widget, and rings a timer that is started from a recipe's step.

### Added

- A step of a recipe has a button for each time that it names. It starts a timer, which is named after its recipe and rings with the phone's alarm sound, also with the screen off and with another application open. Several run at once ([guide](docs/guides/use-the-application.md#6-let-a-steps-time-ring), [ADR 0021](docs/adr/0021-a-native-android-application-packs-the-recipes-and.md)).
- The application now asks the phone for two things, which the timers need: to show notifications, and to ring at the exact minute. It still can't use the network. After a restart of the phone, the timers are set again when the application is opened ([SECURITY.md](SECURITY.md)).

## [0.5.0] - 2026-12-24

A version of the Android application of which no release was made: it lists the recipes, finds one by a search and by tag, shows it with its estimate and scales it, shows the ingredients' figures, has the shopping list, and puts what is still to buy on the phone's home screen, as a widget. It has no timer yet.

### Added

- The application has a widget for the phone's home screen: what is still to buy of the shopping list, in the list's order, with each shelf of a chosen store. Tap an item to tick it off, and the title to open the list ([guide](docs/guides/use-the-application.md#5-put-the-list-on-the-home-screen), [ADR 0021](docs/adr/0021-a-native-android-application-packs-the-recipes-and.md)).

## [0.4.0] - 2026-12-24

A version of the Android application of which no release was made: it lists the recipes, finds one by a search and by tag, shows it with its estimate and scales it, shows the ingredients' figures, and has the shopping list. It has no widget and no timer yet.

### Added

- The application has the shopping list: pick a recipe on the first screen or on its own, and the basket at the top opens one list of what to buy, to tick off, add to and remove from, by store section or by the shelves of a chosen store ([guide](docs/guides/use-the-application.md)).
- The list is kept on the phone, and out of the phone's backup. It moves to a browser as a link to the site, and from a browser by a link that is shared with the application or copied and read there. The application asks before a link's list replaces your own ([ADR 0021](docs/adr/0021-a-native-android-application-packs-the-recipes-and.md)).

## [0.3.0] - 2026-12-24

A version of the Android application of which no release was made: it lists the recipes, finds one by a search and by tag, shows it with its estimate and scales it, and shows the ingredients' figures. The shopping list's rules are in it, and no screen shows a list yet. It has no widget and no timer yet.

### Added

- The application holds the shopping list's rules: how a list is added up and follows a chosen store, how it is kept, put in a link and written as text. They are the site's, held to it by the same tables of cases ([application](docs/components/application.md#the-rules-in-kotlin), [ADR 0021](docs/adr/0021-a-native-android-application-packs-the-recipes-and.md)).
- A test adds up the repository's own recipes with the site's script and with the application's rules, and fails when the two give different lists ([comparison](docs/components/application.md#the-comparison-on-the-repositorys-own-recipes)).

## [0.2.0] - 2026-12-24

A version of the Android application of which no release was made: it gains the search, the estimate and the ingredients' figures. It has no shopping list, no widget and no timer yet.

### Added

- The application's first screen has the site's search: find a recipe by a word of its title or of an ingredient, with or without the marks of its letters, and by tag. A tag on a recipe leads to the recipes that carry it ([application](docs/components/application.md#the-screens)).
- A recipe in the application shows the estimate of its energy and nutrients, for one serving and for the whole recipe at the servings you set, always with the notice that says what the figures are ([ADR 0023](docs/adr/0023-the-estimate-counts-what-every-cook-needs-on.md)).
- The application has a screen of what 100 g of each ingredient holds, with how a recipe's figures are estimated and the food tables that the figures come from ([ADR 0017](docs/adr/0017-nutrient-figures-come-from-open-food-tables-a.md)).

## [0.1.0] - 2026-12-24

The first version of the Android application. No release was made of it. The application lists the recipes, shows one and scales it, and has no search, no estimate, no shopping list, no widget and no timer yet. This section also holds everything the site gained before it.

### Added

- The repository, started from the documentation template: the docs tree, ADRs 0001–0004, the agent files, the docs checker with its tests, and the Claude Code tooling ([ADR 0002](docs/adr/0002-documentation-system.md)).
- The decisions for the recipe site, as ADRs 0005–0010. They are listed in the [ADR index](docs/adr/README.md#index).
- The [recipe format](docs/reference/recipe-format.md), the catalogue of ingredients, store sections, units and tags, and `tools/recipe_check.py`, which refuses a recipe that breaks the format.
- The first three recipes, in Swedish, Finnish, English and Russian: pea soup, thin pancakes and salmon soup.
- The website: an index and a page per recipe in each language, with a language switcher that stays on the same recipe. `tools/build_site.py` builds it, and a push to `main` publishes it ([build-script](docs/components/build-script.md)).
- A guide to [previewing the site](docs/guides/preview-the-site.md) on your own machine.
- The shopping list: pick recipes, set their servings, and get one list grouped by store section, to tick off, share by link or copy as text. It is kept in your browser ([guide](docs/guides/use-the-shopping-list.md), [ADR 0008](docs/adr/0008-the-shopping-list-lives-in-the-browser-with.md)).
- The `add-recipe` skill: send a photo, typed text or a link in a Claude Code session, and get the recipe in every language as a pull request to review ([guide](docs/guides/add-a-recipe.md), [ADR 0009](docs/adr/0009-recipes-are-added-by-the-add-recipe-skill.md)).
- A search and a filter by tag on each language's first page: find a recipe by a word of its title or of an ingredient ([guide](docs/guides/use-the-site.md#2-find-a-recipe)).
- The site works without a connection after the first visit, with the shopping list, and a recipe prints without the site around it ([guide](docs/guides/use-the-site.md#5-cook-without-a-connection)).
- Each page names its other languages to a search engine, and a recipe page describes its recipe to one. A link to a recipe shows its title and photo where it is sent ([build-script](docs/components/build-script.md#what-a-search-engine-reads)).
- Three decisions the site was built on, written down as they stand: what is kept for use without a connection, how the search works, and which amounts a recipe converts. They are ADRs 0011–0013 in the [ADR index](docs/adr/README.md#index).
- A recipe with parts, such as a crust and a filling, lists its ingredients under a heading for each part ([recipe format](docs/reference/recipe-format.md#the-recipe-file), backlog item 002).
- A mistyped or outdated address on the site gets a page in every site language that leads back to the recipes ([build-script](docs/components/build-script.md#the-page-for-an-address-that-does-not-exist), backlog item 004).
- Changing the servings on a recipe page changes the ingredients' amounts on that page, on paper too ([guide](docs/guides/use-the-site.md#6-cook-for-more-or-fewer), backlog item 005).
- A recipe page shown for other servings than the recipe's own says that the method and the notes still give the amounts of the recipe's own servings, and names them. It is printed with the recipe ([guide](docs/guides/use-the-site.md#6-cook-for-more-or-fewer), backlog item 018).
- A recipe says which ingredients you may leave out, and which parts you choose one of, such as the three toppings of the focaccia. The shopping list leaves these off until you add them ([guide](docs/guides/use-the-shopping-list.md#4-add-what-you-lack-and-remove-what-you-have), [ADR 0016](docs/adr/0016-the-shopping-list-leaves-off-what-a-cook.md), backlog item 013).
- The decisions for showing the energy and the nutrients of a recipe: where the figures come from, and what a recipe's sum counts and says. They are ADRs 0017 and 0018 in the [ADR index](docs/adr/README.md#index).
- The catalogue can hold the energy and the nutrients of an ingredient, from a named food table, and what a decilitre and a piece of it weigh. The recipe check refuses figures that can't be true together, and the `add-recipe` skill looks them up for a new ingredient ([recipe format](docs/reference/recipe-format.md#figures), [guide](docs/guides/add-a-recipe.md#look-up-an-ingredients-figures)).
- A page in each language shows what 100 g of every ingredient holds: its energy, the figures of a food label and eight vitamins and minerals, with the food table each comes from. A link under the recipes leads to it ([guide](docs/guides/use-the-site.md#8-look-up-what-an-ingredient-holds), [ADR 0017](docs/adr/0017-nutrient-figures-come-from-open-food-tables-a.md)).
- A recipe page shows an estimate of the energy and the nutrients of one serving and of the whole recipe, with eight vitamins and minerals to open. The whole recipe follows the servings you set. It says what it does not count, and is no dietary advice ([guide](docs/guides/use-the-site.md#9-see-what-a-serving-holds), [ADR 0018](docs/adr/0018-a-recipe-s-nutrient-sum-counts-what-every.md)).
- The decision for choosing a store on the shopping list: its shelves are kept in the catalogue, and the list follows the walk through the chosen store. A store's own site may give its shelves, once its terms were read and the owner found nothing in them against it. It is ADR 0020 in the [ADR index](docs/adr/README.md#index), which replaced ADR 0019.
- The catalogue can hold a store: its shelves in the order of the walk through it, and the shelf of each ingredient there. The recipe check refuses a store that breaks the format, and the `add-recipe` skill asks for a new ingredient's shelf ([recipe format](docs/reference/recipe-format.md#stores), [guide](docs/guides/add-a-recipe.md#write-down-a-stores-shelves)).
- The shopping list's page has a choice of store. With one chosen, the items that have a shelf there come in the order of the walk, each with its shelf, with the day the store's shelves were last checked, on paper too. The list in your browser and a shared link keep the choice ([guide](docs/guides/use-the-shopping-list.md#5-follow-a-stores-shelves), [ADR 0020](docs/adr/0020-the-list-follows-a-chosen-store-s-shelves.md)).
- The site has its first store, Prisma Sello, with a shelf for 47 of the catalogue's 49 ingredients. The shelves are as the store's own site shows them, and the order is the owner's walk.
- The decisions for an Android application: it is written natively, holds every recipe, language and photo, has the shopping list as a widget and timers from a recipe's steps, and asks no host for anything. It comes as a file from this repository's releases. They are ADRs 0021 to 0023 in the [ADR index](docs/adr/README.md#index), and ADR 0023 replaces ADR 0018.
- A recipe file can state the times of a step, for the timers of the Android application, and the seven recipes state theirs. The `add-recipe` skill writes them, and no page of the site changes ([recipe format](docs/reference/recipe-format.md#the-recipe-file), [ADR 0021](docs/adr/0021-a-native-android-application-packs-the-recipes-and.md)).
- `python3 tools/build_site.py --app` also writes the data that the Android application packs: every recipe, language and photo, with all that a page of the site shows. The site is the same with it and without it ([application data](docs/reference/application-data.md)).
- The Android application has its build, in `android/`, and the first of its rules: how a number and a figure are written and scaled, and what a search finds, each held to the same cases as the site's. A workflow of its own builds and tests it ([application](docs/components/application.md)).
- The Android application has its first screens: it lists the recipes, shows one in each site language with its ingredients, its steps, its notes and its source, and scales it to the servings you set. It follows the phone's language and its light or dark setting, and has an icon. A pull request's checks keep a build to try on a phone ([application](docs/components/application.md#try-a-change-on-a-phone)).
- Two decisions for what the application's built file holds of others' work: two small libraries that Google's own need, and one permission that they add, which reaches nothing outside the application. They are ADRs 0024 and 0025 in the [ADR index](docs/adr/README.md#index).
- The Android application comes as a file attached to a release of this repository. The owner makes a release by starting a workflow, which signs the file, and a version below 1 is a pre-release ([guide](docs/guides/make-a-release.md), [releases](docs/components/releases.md), [ADR 0022](docs/adr/0022-releases-of-this-repository-carry-the-application-signed.md)).
- The application's screen of licences names the food tables that the ingredients' figures come from, each with its credit, its edition and its licence ([application](docs/components/application.md#the-screens), [ADR 0017](docs/adr/0017-nutrient-figures-come-from-open-food-tables-a.md)).

### Changed

- Your browser keeps the site for use without a connection in the languages you open, no longer in every language. A page it does not keep shows a notice that says so ([guide](docs/guides/use-the-site.md#5-cook-without-a-connection), [ADR 0014](docs/adr/0014-keep-one-language-at-a-time-offline-and.md)).
- A recipe gives food from a tin, a tub, a carton or a packet by its weight or volume, with the tin in a note, as chili con carne now does. The `add-recipe` skill asks what a tin holds when the original does not say ([guide](docs/guides/add-a-recipe.md#3-wait-for-the-pull-request), [ADR 0015](docs/adr/0015-a-tin-or-a-packet-is-written-by.md)).
- A shared link of the shopping list is of version 3, which can name a store. The links in old messages and the list in your browser still open ([shopping-list](docs/components/shopping-list.md#changing-a-format)).

### Fixed

- A replaced photo no longer makes your browser fetch every page it keeps again and reload the page you are reading ([offline](docs/components/offline.md#how-it-works), backlog item 008).
- A photo on the first page you open is kept for use without a connection when it loads slowly too ([offline](docs/components/offline.md#how-it-works), backlog item 011).
- The search box shows its whole label on a phone: the label stands above the box, no longer inside it, where it was cut short ([search](docs/components/search.md#pitfalls), backlog item 012).
- A shared link whose list is empty, or whose recipes are all gone from the site, no longer asks you to give up your own list for it. The page says that the link carries no list ([shopping-list](docs/components/shopping-list.md#the-link), backlog item 010).
- An ingredient a recipe needs is never shown as `0`, however far down you scale the recipe: the page and the shopping list show `0.01` at the least. The recipe check refuses a quantity too small to show (RF-15 and RF-21 in the [recipe format](docs/reference/recipe-format.md), backlog item 009).
- A shared link that names `constructor` as a recipe no longer stops the shopping list from opening, then and at every later visit ([shopping-list](docs/components/shopping-list.md#pitfalls)).
