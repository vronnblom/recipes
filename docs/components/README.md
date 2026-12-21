# Components

One page per component. A component's page owns its settings, its files and its pitfalls. Copy [_template.md](_template.md) for a new one, and add it to this list and to [architecture.md](../architecture.md#components).

| Page | Component |
|---|---|
| [docs-checker.md](docs-checker.md) | `tools/docs_check.py` and `tools/scaffold.py` |
| [recipe-checker.md](recipe-checker.md) | `tools/recipe_check.py` |
| [build-script.md](build-script.md) | `tools/build_site.py`, the page templates, the site's own texts and the Pages workflow |

A "Pitfalls" section is where a hard-won gotcha belongs. It does not belong in an agent file or a changelog. Where a test can catch the mistake instead, write the test and link it from the pitfall.
