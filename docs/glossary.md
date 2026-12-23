# Glossary

The words this repository uses, and the words it avoids. Use a term exactly as it appears here. `tools/docs_check.py` fails on a word in the Never say column when it appears in prose outside code.

| Term | Meaning | Never say |
|---|---|---|
| ADR | An architecture decision record: one decision, its context and its consequences, in `docs/adr/`. It is never rewritten, only superseded. | decision doc, design doc |
| agent file | `AGENTS.md`, `CLAUDE.md`, or a nested `CLAUDE.md` in a subfolder. It holds the rules and pointers an agent needs every session. | prompt file |
| application | The Android application that packs the recipes and asks no host for anything ([ADR 0021](adr/0021-a-native-android-application-packs-the-recipes-and.md)). It is decided and not built yet. A chain's application is another thing: a store chain's own, which is no source of a shelf ([ADR 0020](adr/0020-the-list-follows-a-chosen-store-s-shelves.md)). | — |
| backlog item | One piece of open work, in its own file in `docs/backlog/items/`, with a number that never changes. | ticket |
| build script | `tools/build_site.py`, which turns the recipe files into the pages of the site ([build-script](components/build-script.md)). | — |
| catalogue | The six files in `catalogue/`: the ingredient catalogue, the store sections, the tags, the units, the food tables and the stores. Its fields are in the [recipe format](reference/recipe-format.md#the-catalogue). | — |
| choice | A set of a recipe's groups that the cook chooses one of, such as three toppings. Each of them is an alternative. The groups share a `one_of` name ([recipe format](reference/recipe-format.md#the-recipe-file)). The shopping list [leaves them off](components/shopping-list.md#adding-up) at first. | — |
| contract page | A page in `docs/reference/` that other code or people rely on. It has a Status line, and RFC 2119 keywords mark what is required. | — |
| Definition of Done | The checklist a change must meet, items `DOD-1`… in [CONTRIBUTING.md](../CONTRIBUTING.md#definition-of-done). | — |
| estimate | On the site: what a recipe page shows of the energy and the nutrients of one serving and of the whole recipe, with a notice that names what is left out ([nutrients](components/nutrients.md#the-estimate-on-a-recipe-page), [ADR 0023](adr/0023-the-estimate-counts-what-every-cook-needs-on.md)). The `add-recipe` skill may still estimate a recipe's servings: the verb keeps its plain sense. | — |
| figure | The energy, or the amount of one nutrient, in 100 g of an ingredient's food. The list of figures is closed ([recipe format](reference/recipe-format.md#figures)). An estimate shows the same figures for one serving of a recipe and for the whole recipe. | — |
| food table | A published food composition table: a list of foods with the energy and the nutrients of each, such as Matvaretabellen. An ingredient's figures come from one whose licence allows it ([ADR 0017](adr/0017-nutrient-figures-come-from-open-food-tables-a.md)). The catalogue [lists them](reference/recipe-format.md#food-tables). On the recipe format's page it is never called a table alone: a table there is a TOML table. | — |
| group | A part of a recipe's ingredients that has a heading of its own, such as a crust or a filling ([recipe format](reference/recipe-format.md#the-recipe-file)). | — |
| home | The one page that owns a fact. Every other page links to it. | — |
| index | On the site, the first page of a language: its recipes, with the search and the tag filter. In `docs/`, the page that lists a folder's pages. | — |
| ingredient catalogue | The list of every ingredient a recipe may name: its id, its name in each site language, its store section and whether it is a staple ([ADR 0007](adr/0007-one-recipe-file-holds-every-language-ingredients-have.md)). An ingredient may also have the figures of its food and its weights ([ADR 0017](adr/0017-nutrient-figures-come-from-open-food-tables-a.md)). | — |
| optional ingredient | An ingredient of a recipe that the cook may leave out. Its line in the recipe file says `optional = true` ([recipe format](reference/recipe-format.md#the-recipe-file)). The shopping list [leaves it off](components/shopping-list.md#adding-up) at first. | — |
| principle | A numbered rule (`P-1`…) in [principles.md](reference/principles.md). Code and docs cite it by its id. | — |
| process record | A plan, log, review or audit. It records how work went, not what is true now. | — |
| recipe file | The one TOML file that holds a recipe in every site language ([ADR 0007](adr/0007-one-recipe-file-holds-every-language-ingredients-have.md)). Its fields are in the [recipe format](reference/recipe-format.md). | — |
| service worker | The script a browser keeps for the site. It holds a copy of the site in the languages the reader has opened, so that these work without a connection ([ADR 0014](adr/0014-keep-one-language-at-a-time-offline-and.md), [offline](components/offline.md)). | — |
| shelf | In the catalogue: the label of the place an ingredient is taken from in a store, as the store's signs or its own site write it, such as `12` or `B4`. It is written once and not translated, and an ingredient has at most one in a store ([recipe format](reference/recipe-format.md#stores)). | — |
| shopping list | The items to buy for the recipes a reader picked, added up in the browser ([ADR 0008](adr/0008-the-shopping-list-lives-in-the-browser-with.md), [shopping-list](components/shopping-list.md)). | grocery list |
| site language | A language the whole site is published in. Every text in a recipe file, in the catalogue and in `site/texts.toml` has an entry for each one. | — |
| slug | The name of a recipe's folder, in lower-case ASCII. It is the recipe's address in every language. | — |
| site text | A text of the site itself, such as a heading or a label, in `site/texts.toml`. It comes from neither a recipe file nor the catalogue. | — |
| source material | The photo, scan, screenshot, note or page a recipe was made from. It is never committed ([ADR 0010](adr/0010-source-material-is-never-committed-web-recipes-are.md)). | — |
| start page | The page at the site's own address. It belongs to no language, and sends the reader on to one. | — |
| staple | An ingredient most kitchens already have, such as salt or water. It is left off the shopping list until the reader adds it. | — |
| status table | The task table in [status.md](roadmap/status.md). It is the only place a task's status is written. | — |
| store | One shop in particular, which the catalogue names, with its walk and its shelves ([recipe format](reference/recipe-format.md#stores), [ADR 0020](adr/0020-the-list-follows-a-chosen-store-s-shelves.md)). "Shop" stays the plain word for any place that sells food, and for being in one. | — |
| store section | The part of a shop an ingredient is found in, in any shop: no store in particular. The shopping list is grouped by it: every item with no store chosen, and with one chosen the items that have no shelf there. | aisle |
| table of cases | A JSON file in `tests/` that holds the cases of one rule of the site's scripts: what goes in and what comes out. The Node tests read it, and the application's tests are to read the same file ([shopping-list](components/shopping-list.md#the-tables-of-cases), [ADR 0021](adr/0021-a-native-android-application-packs-the-recipes-and.md)). On the recipe format's page a table is a TOML table. | — |
| tag | A label from a closed list in the catalogue, with a name in each site language. A tag filters the same recipes in every language. | — |
| tier | How much process a piece of work gets: core, planned or staged ([ADR 0004](adr/0004-work-tiers.md)). | — |
| unit | A measure from the closed list in the catalogue: its dimension (volume, mass or count), its size and its label in each site language. | — |
| walk | A store's shelves in the order a shopper passes them, as the store's entry lists them. It is never worked out from the shelves' labels ([recipe format](reference/recipe-format.md#stores)). Also the owner's own round of a store to write its shelves down: `from = "walk"` says that a store's shelves come from one. On the shopping list: the items that have a shelf in the chosen store, in that order ([shopping list](components/shopping-list.md#a-chosen-store)). | — |
| weight | In the catalogue: what a decilitre or a piece of an ingredient weighs, from its food table or from the owner's scale. It serves the estimate of a recipe's nutrients, and never converts an amount ([recipe format](reference/recipe-format.md#weights)). The site shows it beside the ingredient's figures. | — |
| workstage | One reviewable part of a planned task. It has one session and one pull request. | — |
