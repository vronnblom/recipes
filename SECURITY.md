# Security

The website is public. The repository may be private, and is treated as public all the same, so that it can be made public at any time ([ADR 0005](docs/adr/0005-publish-from-a-public-repository-to-a-public.md)). Treat whatever is committed as readable by anyone. It stays in the history after it is deleted.

## Reporting a problem

Reporting is for people who have access to the repository. If you have access and find a vulnerability, tell the owner privately. Never report one in a public issue.

## What must never be committed

- Secrets: tokens, passwords, private keys and signing keys.
- Real personal data. A person a recipe came from is named only with a name they agreed to. A store in `catalogue/stores.toml` stands under its real name, which says where the owner shops: that is the owner's own to publish, and a store's entry names no other person ([ADR 0019](docs/adr/0019-the-shopping-list-follows-a-chosen-store-s.md)).
- Source material: the photo, scan, screenshot, note or page a recipe was made from. It is not attached to an issue or a pull request either ([ADR 0010](docs/adr/0010-source-material-is-never-committed-web-recipes-are.md)).
- Text and photos copied from a book or a website.
- A food table's file, or anything of a food table but the figures the [recipe format](docs/reference/recipe-format.md#figures) names, a weight, the part of a piece that is eaten, the food's id and the words the table asks to be named by. A food table joins `catalogue/food-tables.toml` only once its licence was read on its own site ([ADR 0017](docs/adr/0017-nutrient-figures-come-from-open-food-tables-a.md)).
- A store's map, a photo of its signs, a screenshot of its site or of a chain's application, or the notes of a walk. None is attached to a pull request either. Of a store the repository holds its name, the shelves with their order, and the dates the [recipe format](docs/reference/recipe-format.md#stores) names. A shelf from a store's own site is committed only once the site's terms were read on it and allow it, and then nothing of the site but the shelves, its address and the words its terms ask for. Nothing is taken from a chain's application (ADR 0019).
- Build output and local working files. [.gitignore](.gitignore) is the first line of defence, and the pull-request review is the second.

## What the tools do

- The docs checker, the recipe checker and the hooks read files, and the docs checker and the hooks run `git`. The Stop hook also runs the checkers and the tests, with Node for those of the site's scripts. The build script reads the same files, and writes only its output folder and a temporary folder beside it. None of them makes a network call or sends anything anywhere.
- The published pages set no cookies and load nothing from another host ([ADR 0005](docs/adr/0005-publish-from-a-public-repository-to-a-public.md)). The build fails on a page whose `href` or `src` loads from another host. What a script or the stylesheet loads stays with review ([build-script](docs/components/build-script.md#pitfalls)). The language a reader chooses and their shopping list are kept in that reader's browser. A shared link carries the list in its fragment, which a browser does not send to the server ([ADR 0008](docs/adr/0008-the-shopping-list-lives-in-the-browser-with.md)). What a reader searches for is kept in the fragment too, and is compared with the index in the browser ([ADR 0012](docs/adr/0012-the-search-runs-in-the-browser-and-sends.md), [search](docs/components/search.md)). The service worker keeps a copy of the site's own files in the browser, and asks no other host for anything ([ADR 0014](docs/adr/0014-keep-one-language-at-a-time-offline-and.md), [offline use](docs/components/offline.md)).
- The `add-recipe` skill reads the photo, text or link you give it, and fetches the page a link names. For a new ingredient it also fetches a food table's data, to look up the ingredient's figures. It writes none of that into the repository but what the list above allows of a food table, and removes a photo's metadata before the photo is committed. A new ingredient's shelf in a store it asks you for, and fetches from nowhere ([Add a recipe](docs/guides/add-a-recipe.md)). It is a procedure an agent follows, not a program, so the review of the pull request is what holds it to this. A pull request does not show a photo's metadata: the guide has the command that does.
- The recipe checker fails on a file in a recipe's folder that is neither the recipe file nor one of its photos. It can't tell what a photo shows.
- The Claude Code guard hook refuses force pushes, pushes to `main`, `--no-verify` and `git add -f`. It is a guardrail, not a security boundary: a determined command can get round it.
