# recipes

A collection of recipes, and the tools that turn it into a website and an Android application: readable in Swedish, Finnish, English and Russian, with a shopping list for the recipes you pick.

The site is at <https://vronnblom.github.io/recipes/>. Every push to `main` builds and publishes it. The recipes are in [recipes/](recipes), in the [recipe format](docs/reference/recipe-format.md).

Pick recipes on the site and it adds up one [shopping list](docs/guides/use-the-shopping-list.md) for them, kept in your own browser. Each language's first page has a search and a filter by tag, a recipe prints without the site around it, and after the first visit the site works without a connection in the languages you have opened. A recipe shows an estimate of the energy and the nutrients of one serving and of the whole recipe, and a page in each language shows those of every ingredient ([Use the site](docs/guides/use-the-site.md)).

The same recipes come as an Android application, which holds all of them on the phone and needs no connection. It is a file from this repository's [newest release](https://github.com/vronnblom/recipes/releases/latest): [Install the application](docs/guides/install-the-application.md) says how to get it, and [Use the application](docs/guides/use-the-application.md) what it does.

A recipe gets in through a Claude Code session: send a photo, typed text or a link to the `add-recipe` skill, and review the pull request it opens ([Add a recipe](docs/guides/add-a-recipe.md)). [status.md](docs/roadmap/status.md) shows how far the work has come, and the ADRs below say what was decided.

## What is decided

| Question | Decision |
|---|---|
| Where the site lives | A public GitHub Pages site, built from this repository, which may stay private ([ADR 0005](docs/adr/0005-publish-from-a-public-repository-to-a-public.md)) |
| What builds it | A Python script that needs only the standard library ([ADR 0006](docs/adr/0006-build-the-site-with-a-standard-library-python.md)) |
| How a recipe is stored | One file per recipe with every language in it, and ingredients named by catalogue id ([ADR 0007](docs/adr/0007-one-recipe-file-holds-every-language-ingredients-have.md)) |
| How the shopping list works | In the browser, with no server ([ADR 0008](docs/adr/0008-the-shopping-list-lives-in-the-browser-with.md)) |
| What the shopping list leaves off | Staples, and what a recipe says the cook may leave out or chooses between, until the reader adds them ([ADR 0016](docs/adr/0016-the-shopping-list-leaves-off-what-a-cook.md)) |
| Which store the shopping list follows | The one a reader chooses: its shelves are in the catalogue, from the owner's walk or from the store's own site once its terms were read and the owner found nothing in them against it, and the list comes in the order of the walk ([ADR 0020](docs/adr/0020-the-list-follows-a-chosen-store-s-shelves.md)). The shopping list's page offers the stores of the catalogue, which has its first one. |
| What works without a connection | Every page and the shopping list in each language you have opened a page of, and a photo once it has been shown ([ADR 0014](docs/adr/0014-keep-one-language-at-a-time-offline-and.md)) |
| How the search works | In the browser, with nothing a reader types sent anywhere ([ADR 0012](docs/adr/0012-the-search-runs-in-the-browser-and-sends.md)) |
| How a recipe gets in | Through the `add-recipe` skill and a pull request ([ADR 0009](docs/adr/0009-recipes-are-added-by-the-add-recipe-skill.md)) |
| How a source's amount is written down | As the source's own metric figure, or in a unit of the same dimension; only US butter goes from a volume to grams, and a tin or a packet is written by the weight or volume it holds ([ADR 0015](docs/adr/0015-a-tin-or-a-packet-is-written-by.md)) |
| Where the energy and the nutrients of an ingredient come from | Three food composition tables whose licences allow it, each named on the site; a weight of a decilitre or a piece serves the estimate only, and no amount is converted ([ADR 0017](docs/adr/0017-nutrient-figures-come-from-open-food-tables-a.md)). The site shows them for each ingredient ([nutrients](docs/components/nutrients.md)). |
| What a recipe's sum of nutrients counts | What every cook needs and the catalogue can weigh, as an estimate that names what it leaves out and gives no dietary advice ([ADR 0023](docs/adr/0023-the-estimate-counts-what-every-cook-needs-on.md)). A recipe page shows it for one serving and for the whole recipe, at the servings a reader sets. |
| Whether there is an Android application | There is one, written natively, in `android/`: it packs every recipe, language and photo, has the site's search, servings, shopping list, estimate and ingredients' figures, and asks no host for anything. It adds the shopping list as a widget on the phone's home screen, and timers that are started from a recipe's step ([application](docs/components/application.md), [ADR 0021](docs/adr/0021-a-native-android-application-packs-the-recipes-and.md)) |
| How a reader gets the application | As a file from this repository's releases, signed with a key that is never committed, and from no collection of applications. It never updates itself ([Install the application](docs/guides/install-the-application.md)). The owner makes each release by starting a workflow by hand ([guide](docs/guides/make-a-release.md), [releases](docs/components/releases.md), [ADR 0022](docs/adr/0022-releases-of-this-repository-carry-the-application-signed.md)) |
| What may be committed | Never the source material; a recipe from the web is rewritten and linked ([ADR 0010](docs/adr/0010-source-material-is-never-committed-web-recipes-are.md)) |

## Find your way

- [docs/README.md](docs/README.md) is the map of the documentation.
- [docs/architecture.md](docs/architecture.md) says how the parts fit together, and what is not built yet.
- [Add a recipe](docs/guides/add-a-recipe.md) says how a recipe gets in, and what to review.
- [Preview the site](docs/guides/preview-the-site.md) says how to build the site and look at it on your own machine.
- [Use the site](docs/guides/use-the-site.md) and [Use the shopping list](docs/guides/use-the-shopping-list.md) are the guides for a reader of the site. [Install the application](docs/guides/install-the-application.md) and [Use the application](docs/guides/use-the-application.md) are the guides for a reader with an Android phone.
- [CONTRIBUTING.md](CONTRIBUTING.md) holds the workflow and the Definition of Done.
- [AGENTS.md](AGENTS.md) holds the rules for coding agents.

## Checks

```bash
python3 tools/docs_check.py --strict
```

```bash
python3 tools/recipe_check.py
```

```bash
python3 -m unittest discover -s tests
```

```bash
node --test tests/js/*.test.js
```

The first three need only Python 3.11 or later and git. The last one tests the shopping list's and the search's scripts, and needs Node 22 or later. None of them installs a package.

## Licence

All rights reserved; see [LICENSE](LICENSE). The site is public so that it can be read, and the repository may be public too. Neither grants a right to reuse it.

The figures of energy and nutrients in the catalogue are not the owner's. They come from the food tables in `catalogue/food-tables.toml`, and each stays under its table's own licence, which the LICENSE names.

The shelves of a store whose entry in `catalogue/stores.toml` says `from = "site"` are not the owner's either. They are as the store's own site shows them, and the LICENSE names each such store.

Gradle's wrapper in `android/` is Gradle's, under the Apache License 2.0, which the LICENSE says too. So are the libraries that the Android application packs: each is its own authors', under the same licence, and the LICENSE names them.
