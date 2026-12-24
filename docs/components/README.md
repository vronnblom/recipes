# Components

One page per component. A component's page owns its settings, its files and its pitfalls. Copy [_template.md](_template.md) for a new one, and add it to this list and to [architecture.md](../architecture.md#components).

| Page | Component |
|---|---|
| [docs-checker.md](docs-checker.md) | `tools/docs_check.py` and `tools/scaffold.py` |
| [recipe-checker.md](recipe-checker.md) | `tools/recipe_check.py` |
| [build-script.md](build-script.md) | `tools/build_site.py`, the page templates, the site's own texts, the Pages workflow, and how the application's data is written |
| [shopping-list.md](shopping-list.md) | The shopping list's scripts, a chosen store, the stored list and the link, and the servings on a recipe page |
| [search.md](search.md) | The search and the tag filter on an index, and the search in an address |
| [nutrients.md](nutrients.md) | The estimate on a recipe page and what it counts, the page of the ingredients' figures, the credits of the food tables, and how a figure is written |
| [application.md](application.md) | The Android application in `android/`: its screens, its widget, its timers, the rules it has in Kotlin, its build, its tests with the pictures of the screens and of the widget, and its workflow |
| [releases.md](releases.md) | How the application is released: the version, the release workflow with the job that signs, `tools/release_check.py`, and the names of the secrets |
| [offline.md](offline.md) | The service worker, and the copy of the site it keeps in a reader's browser |

A "Pitfalls" section is where a hard-won gotcha belongs. It does not belong in an agent file or a changelog. Where a test can catch the mistake instead, write the test and link it from the pitfall.
