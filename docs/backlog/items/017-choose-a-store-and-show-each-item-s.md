# 017. Choose a store and show each item's shelf on the shopping list

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-22

The [shopping list](../../components/shopping-list.md#adding-up) knows one shop, and it is no shop in particular. It groups the items by store section, in the one order of `catalogue/sections.toml`, and an ingredient of the catalogue names its section and nothing closer ([recipe format](../../reference/recipe-format.md#the-catalogue)). A reader can't say which store they are in, and the list can't say which shelf an item stands on. The owner asked for both on 2026-12-22: choose the store, and see the exact shelf number of each item.

Three things need settling before the list can show a shelf:

- **Where the shelf numbers come from.** Each store has its own, and they change when the store is rearranged. Someone has to walk the store and write down a shelf for each of the catalogue's ingredients. A chain that shows shelves in its own application owns those figures, so they are not copied ([ADR 0010](../../adr/0010-source-material-is-never-committed-web-recipes-are.md)), and the list asks no other host for them ([ADR 0008](../../adr/0008-the-shopping-list-lives-in-the-browser-with.md)).
- **Where they are kept.** One way is a fifth file in the catalogue: each store with its name, and a shelf for each ingredient. Every reader then gets the same stores, and each language's [data file](../../components/build-script.md#the-data-file) carries them all. It also puts the stores the owner shops in on a public site, which says roughly where the owner lives ([SECURITY.md](../../../SECURITY.md#what-must-never-be-committed)). The other way is that a reader writes the shelves down on their own device, beside the list in local storage. Nothing is published, but clearing the browser's data loses them, and each reader starts from nothing.
- **What the list does with them.** A shelf is a short text, such as `12` or `B4`, and is not translated. With a store chosen, the list should follow the walk through that store, which is the order of its shelves and not the order of `sections.toml`. An ingredient with no shelf in that store still needs a place: under its store section, as now.

The chosen store is part of what the list keeps, so the stored list gains a key and its version is raised. Whether a shared link carries the store has to be said too ([Changing a format](../../components/shopping-list.md#changing-a-format)). Stores in the catalogue are a change to the recipe format, which names every file and key (RF-17), and ADR 0008 lists what the list does. So this may need an ADR, and it becomes a task when it is planned.

**What would close it:** on the list's page a reader chooses a store from those the list knows. Each item then shows its shelf in that store, and the items come in the order of the walk through it. An item with no shelf there is shown under its store section. The choice is kept on the device, and with no store chosen the list is as it is now. A list stored before the change still opens. A Node test in `tests/js/` holds the order and the shelves of a list with a store chosen, and one with none. If the stores are in the catalogue, `tests/test_recipe_check.py` has a store that passes and one that names an ingredient the catalogue lacks.
