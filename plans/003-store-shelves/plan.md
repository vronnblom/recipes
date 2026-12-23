# Task 003 plan: Choose a store and show each item's shelf on the shopping list

- **Status row:** [status.md](../../docs/roadmap/status.md)
- **Created:** 2026-12-23
- **Approved:** 2026-12-23, by the merge of [#34](https://github.com/vronnblom/recipes/pull/34)

Frozen once merged. After merge, only the Workstages rows and the Amendments section change.

## Goal

On the shopping list's page a reader chooses a store. The list then shows the shelf of each item in that store, and follows the walk through it. The stores and their shelves are in the catalogue, so one walk serves every reader and every device. The owner asked for it on 2026-12-22 (backlog item 017), and the decisions are in [ADR 0019](../../docs/adr/0019-the-shopping-list-follows-a-chosen-store-s.md).

## What was checked

Backlog item 017 was written before two things changed. Each of its claims was read against the code on 2026-12-23:

- **The catalogue has five files, not four.** `catalogue/food-tables.toml` is the fifth, and RF-17 says that the five must exist. The stores are a sixth file.
- **The stored list and the link are of version 2, not 1.** `parse()` and `fromFragment()` in `site/static/shopping-list.js` read versions 1 and 2. The new version is 3, and it reads both.
- **`s` is taken.** A link of version 1 holds the staples under `s`. The store's key in a link is another letter.
- **`fromFragment()` refuses a key its version does not have.** So a link of version 1 or 2 with the store's key is refused as a changed link, as `a` in a link of version 1 is now.
- **`same()` compares two lists by their links.** Once a link holds the store, a list that differs only by its store is another list.
- **`tidy()` already drops what the site no longer has:** a recipe, and a mark for an ingredient no picked recipe uses. A store that is gone is dropped in the same place.
- **The rest of the item holds:** `addUp()` groups by `data.sections`, an ingredient names its section and nothing closer, and each language has its own data file, which `Site.data` makes and `Site.write` writes.
- **The `add-recipe` skill is 79 lines of the 80 it may have.** What it gains about shelves is one line, and the rest goes in the guide.

## Done when

- [ ] **D-1.** ADR 0019 says where the shelves are kept, where a shelf comes from, what the list does with a store chosen and what is kept and shared, and it is Accepted. Shown by the [ADR index](../../docs/adr/README.md#index).
- [ ] **D-2.** The [recipe format](../../docs/reference/recipe-format.md) names the stores' file and every field of a store, with an id for each rule, and `tools/recipe_check.py` refuses a store that breaks one. Shown by `tests/test_recipe_check.py`: a store that passes, a store that names an ingredient the catalogue lacks, and one planted fault for each other rule, each with the rule's id in the message.
- [ ] **D-3.** On the list's page a reader chooses a store from those the catalogue has, or none. A site with no store shows no choice. Shown by `tests/test_build_site.py`: the data file of the small collection holds its stores, and the built page has the parts the script fills. Shown by hand in a browser too, which the log records, because no test runs `shopping-list-page.js`.
- [ ] **D-4.** With a store chosen, each item that has a shelf there shows it, and those items come in the order of the store's walk, items of one shelf by name. Shown by a Node test in `tests/js/shopping-list.test.js` that holds the order and the shelves of a list with a store chosen, against a store whose walk is neither the order of its labels nor that of `sections.toml`.
- [ ] **D-5.** An item with no shelf in the chosen store is shown after the walk, under its store section, in the order of `sections.toml`. Shown by the same Node test: its list has such an item in two sections.
- [ ] **D-6.** With no store chosen the list is as it is now. Shown by a Node test with none: one list, added up against a data file with stores and against the same file without them, gives the same sections, the same items left off and the same text. Every test of `addUp()` and `asText()` that exists today passes unchanged.
- [ ] **D-7.** The choice is kept on the device, and a shared link carries it. Shown by Node tests: a list with a store is written and read back as the same list, as a stored list and as a link, and both carry version 3.
- [ ] **D-8.** A list and a link of every earlier version still open. Shown by Node tests: a stored list and a link of version 1 and of version 2 each read as the same list with no store chosen, a version above 3 is refused, and a link of version 1 or 2 that holds the store's key is refused.
- [ ] **D-9.** A list or a link that names a store the site no longer has opens as a list with no store chosen, and loses nothing else. Shown by a Node test of `tidy()` and of `linkAnswer()`.
- [ ] **D-10.** Nothing else changes with the store: the amounts, what is ticked, what is removed, what the reader added and what is left off ([ADR 0016](../../docs/adr/0016-the-shopping-list-leaves-off-what-a-cook.md)) are the same with a store chosen and with none. Shown by a Node test that compares the two for one list with each kind of mark.
- [ ] **D-11.** The list as text is what the page shows: the store's name, the walk with the shelves, then the items with no shelf by store section, without what is ticked. Shown by a Node test that holds the whole text.
- [ ] **D-12.** The list shows the date the chosen store's shelves were last checked whole, and where they come from. Where a store's terms ask for it to be named, the list names it as they ask. Shown by `tests/test_build_site.py`, which finds the date, the source and those words in the data file, and by hand in a browser.
- [ ] **D-13.** The catalogue holds the owner's first store, with a shelf for each ingredient the owner found there. The pull request lists every shelf back to the owner, and the log names each ingredient that has none. If the store's website was the source, the pull request records its terms as read on its site. Shown by the recipe check on the repository, the pull request of WS 4 and its log entry.
- [ ] **D-14.** The `add-recipe` skill asks for a new ingredient's shelf in each store, and its guide says what the owner hands over for a store and what is never committed of one. Shown by the task review reading both against ADR 0019.
- [ ] **D-15.** The list's scripts ask no other host for anything ([ADR 0008](../../docs/adr/0008-the-shopping-list-lives-in-the-browser-with.md)). Shown by the task review reading the changes to both scripts. The build's link check holds the page's own links, and can't see what a script fetches.
- [ ] **D-16.** The docs describe what was built: the recipe format, the recipe checker's page, the shopping list's page, the build script's page with the data file and every new site text, the guides, troubleshooting, the glossary, architecture.md, the README, the Change together list of `AGENTS.md`, [SECURITY.md](../../SECURITY.md) and the CHANGELOG. Shown by the docs check and the task review.

## Decisions

The owner settled these on 2026-12-23, each from options with a recommendation. Those that bind later changes are in ADR 0019.

| Question | Decision | Where |
|---|---|---|
| Where the shelves are kept | In the catalogue. The site then publishes which stores they are of. | ADR 0019 |
| How a store is named | By its real name. The owner knows that this says where they shop, and that the history keeps it. | ADR 0019 |
| The form of the name | One name, not translated: a fact in the recipe format's sense, as a shelf is. | ADR 0019 |
| How the order of the walk is known | The store lists its shelves in the order a shopper passes them. | ADR 0019 |
| Where a shelf comes from | The owner's own walk, or the store's own website once its terms were read on its site and allow it. The owner chose the website as a second source, knowing that most terms can be expected to refuse. A chain's application stays ruled out. | ADR 0019 |
| A rearranged store, and the date | A store has the date its shelves were last checked whole, and the list shows it. One changed shelf leaves it alone. | ADR 0019 |
| The items that have a shelf | One run in the order of the walk, with no heading of a store section. | ADR 0019 |
| Where the shelf stands on a line | In front of the name. | ADR 0019 |
| The items with no shelf | After the walk, under their store sections. | ADR 0019 |
| Two shelves for one ingredient | No. One shelf in a store: the one it is taken from. | ADR 0019 |
| The list as text | What the page shows. | ADR 0019 |
| Whether a link carries the store | Yes. | ADR 0019 |
| A store the site no longer has | The list opens with no store chosen, and says nothing. | ADR 0019 |
| A new ingredient | The `add-recipe` skill asks the user for its shelf in each store, and writes the answer or none. | ADR 0019 |
| How ADR 0019 stands to ADR 0008 | Beside it. The walk is a second arrangement that a reader chooses, and ADR 0008's grouping holds with no store chosen. | ADR 0019 |

Settled here, because they bind nothing after this task:

- **What the owner hands over for a store.** Typed text in the session of WS 4: the store's name, the day of the walk, the shelves in the order of the walk, and one line for each ingredient with its name and its shelf. Or a link to the store's own website, which is used only as ADR 0019 allows.
- **What the session gives the owner first.** A list of the catalogue's ingredients by store section, in the language the owner asks for, to walk the store with. The catalogue has 49 today.
- **An ingredient the owner did not find** gets no shelf. The list shows it after the walk, under its store section, as it shows it today.

Left to a workstage, and listed under [Decisions pending](../../docs/roadmap/status.md#decisions-pending):

- **Which stores the catalogue starts with, and whether the first store's website may serve.** That a website may serve where its terms allow it is decided. WS 4 reads the terms on the store's own site, and they settle it for that store.

Proposed in this plan, and not asked one by one. Approving the plan settles them. None binds beyond this task until a workstage writes it into its page.

- **The names of the fields** are WS 1's to choose. The shape is: under a store's id, its name, the date its shelves were last checked whole, where they come from, its walk as a list of shelves, and a shelf for each ingredient by the ingredient's id. A store whose shelves are from its site also has the site's address, the day its terms were read and, where the terms ask for it, the words to name it by.
- **A shelf has a form the recipe check can hold:** a short text on one line, with a limit that WS 1 sets. The script writes it as text, never as markup.
- **The stores' file exists from WS 1, with no store in it.** RF-17 then says that the six catalogue files must exist. The site shows no choice until WS 4 enters a store.
- **The data file carries every store,** in the order of the catalogue: its id, its name, its date, where its shelves come from, its walk and its shelves. A store whose shelves are from its site also carries the site's address and the words its terms ask for.
- **The store's key in a link** is a letter that no earlier version has. WS 2 chooses it.
- **A link that differs from the reader's list only by its store is another list.** The page asks which to keep, as for any other difference.
- **A ticked item stays where it stands in the walk,** as it stays in its store section today.
- **An item under the list shows no shelf.** It is not to be bought yet. Once the reader adds it, it stands in the walk.
- **The choice is a `<select>`** above the items, with "no store" first and the stores in the order of the catalogue. Choosing redraws the list and stores the choice.
- **The date is written in numbers,** as the browser writes a date in the page's language. WS 3 settles the look with the owner in a browser, and whether the list on paper keeps the shelves.
- **The store's name is the same in every site language,** so the language switcher keeps the store as it keeps the rest of the list.

## Workstages

Each workstage is one pull request that leaves the site publishable. A reader sees nothing new before WS 3, and no store before WS 4. D-1 is met when the owner accepts ADR 0019.

| WS | Title | Status | PR |
|---|---|---|---|
| 1 | The stores in the catalogue, and the recipe check | Done | [#35](https://github.com/vronnblom/recipes/pull/35) |
| 2 | The data file and the list without the page | Done | [#36](https://github.com/vronnblom/recipes/pull/36) |
| 3 | The choice of a store on the list's page | Done | [#37](https://github.com/vronnblom/recipes/pull/37) |
| 4 | The shelves of the first store | In review | [#38](https://github.com/vronnblom/recipes/pull/38) |

### WS 1: The stores in the catalogue, and the recipe check

- **Goal:** a store can be written down in its final form, and a wrong one is refused. The site shows nothing new.
- **Scope:**
  - the sixth catalogue file, with its header and no store, and the header of `catalogue/sections.toml`, which says today that the list is grouped by the sections alone;
  - the tests' own collection, `FILES` in `tests/test_recipe_check.py`, which the build's tests use too: it gains the file with a store, and a case with none;
  - the fields of a store, each with its rule and the rule's id: the id's form (RF-2), the name, the date, where the shelves come from, the walk and the shelves;
  - `tools/recipe_check.py`: the file must exist, a store's ingredient must be in the catalogue, a shelf must be in the store's walk, a walk must not name a shelf twice, a shelf must have the form, a date must be a date, a store whose shelves are from its site must name the site and the day its terms were read, and no key stands where the format names none (RF-17);
  - the `add-recipe` skill and its guide: the skill asks for a new ingredient's shelf in each store, never guesses one and never moves a store's date; the guide says what the owner hands over for a store, how a store's terms are read, and what is never committed of a store;
  - SECURITY.md and the file's header: what of a store may be committed, and that a store's name is the owner's own to publish and names no other person.

  **Out of scope:** the build and the data file (WS 2), any page (WS 3), any store (WS 4).
- **Files:** `docs/reference/recipe-format.md`, `tools/recipe_check.py`, `tests/test_recipe_check.py`, `catalogue/`, `.claude/skills/add-recipe/SKILL.md`, `docs/guides/add-a-recipe.md`, `SECURITY.md`, `AGENTS.md`.
- **Tests first:** a catalogue with a store that passes, and one with no store that passes. Then one planted fault for each rule:
  - a store that names an ingredient the catalogue lacks;
  - a shelf that is not in the store's walk, and a walk that names a shelf twice;
  - a shelf that is not a text of the form, and an ingredient with a list of two shelves;
  - a store with no name, a name that is a table of languages, no date, and a date that is not one;
  - a source that the format does not name, and shelves from a site with no address or no day the terms were read;
  - a store's id that is not in the form of RF-2;
  - a key in a place the format does not name, and the file missing.

  The build's tests must pass as they are: the data file takes the fields it names, and no others.
- **Docs:**
  - the recipe format: the file among Files, the row in the catalogue's table, a section for stores with its rules, RF-17's count, a store among the examples that a test checks, and Versioning (a new store, and a store's shelves checked again, are no breaking change);
  - the recipe checker's page, and troubleshooting for the new messages;
  - the guide to adding a recipe, and the skill within its 80 lines;
  - the glossary: `catalogue` names six files, and store, shelf and walk get their rows. The pages say both "shop" and "store" today, and the rows settle which word stands for what;
  - SECURITY.md, architecture.md and the README, where they list the catalogue's files or what may be committed;
  - `AGENTS.md`: the Map row of `catalogue/`, and the Change together lines for a new store, a store's shelves with its walk and its date, and what may be committed of a store. The file must stay within its 120 lines.
- **Done when:** D-2 and D-14.

### WS 2: The data file and the list without the page

- **Goal:** `shopping-list.js` can add up a list for a chosen store, keep the choice and share it. No page offers the choice yet.
- **Scope:**
  - `Site.data` writes the stores into each language's data file;
  - `shopping-list.js`: a list holds its store or none; a change that chooses one; `addUp()` gives the walk with each item's shelf, then the rest by store section, and names the chosen store with its date and source; `tidy()` drops a store the data file lacks; `asText()` writes what `addUp()` gives;
  - `VERSION` is 3: `stringify()`, `parse()`, `toFragment()` and `fromFragment()` hold the store, and read versions 1 and 2 as lists with no store. The comment at the top of the script says what version 3 does with each earlier one;
  - the links with their version in `tests/test_build_site.py` and in the preview guide.

  **Out of scope:** `shopping-list-page.js`, the template and the site texts (WS 3). The page keeps drawing `sections` and what is left off. Until WS 4 the site has no store, so `tidy()` leaves no list with one, and the page draws every list as it does today.
- **Files:** `tools/build_site.py`, `site/static/shopping-list.js`, `tests/js/shopping-list.test.js`, `tests/test_build_site.py`, the small collection of the build's tests.
- **Tests first:** the Node tests of D-4 to D-11, against a data file with two stores whose walks differ, and:
  - a store chosen and then none gives the list as before;
  - `same()` tells two lists apart that differ only by their store, and `linkAnswer()` asks;
  - a link names a store's id that has the form of one and that every object answers to, such as `constructor`, and the list opens with no store chosen;
  - `tests/test_build_site.py`: the data file of the small collection holds its stores as the catalogue has them, the data file of a collection with no store holds an empty list of them, and the script adds up a built data file with a store chosen.
- **Docs:**
  - the shopping list's page: Adding up, The stored list, The link, The list as text, Changing a format, Settings, and the pitfalls that name version 2;
  - the build script's page: The data file;
  - the recipe format: the shelf as a fifth way the list differs from RF-18;
  - `AGENTS.md`: the Change together line for the data file, if what it names changes;
  - the CHANGELOG.
- **Done when:** D-4 to D-11, and D-15 for `shopping-list.js`.

### WS 3: The choice of a store on the list's page

- **Goal:** a reader can choose a store, and sees the walk with its shelves. The published site still has no store, so the choice stays hidden there.
- **Scope:**
  - `list.html`: the choice, the place for the store's date and source, the walk, and a `<template>` for a line with a shelf;
  - `shopping-list-page.js`: fills the choice from the data file, hides it when the data file has no store, stores a change, and draws the walk and the rest;
  - the site texts, in every site language, for the owner to read in the pull request: the label of the choice, "no store", the sentence with the date, the words for where the shelves come from, and the heading of the items with no shelf. The words a store's terms ask for come from the data file, with a link to the store's site that loads nothing from it;
  - the stylesheet: the shelves as a column at the head of the lines, on a narrow screen too, and on paper as the owner decides in the browser.

  **Out of scope:** any store in the catalogue (WS 4), and any change to what `shopping-list.js` adds up.
- **Files:** `site/templates/list.html`, `site/static/shopping-list-page.js`, `site/static/site.css`, `site/texts.toml`, `tools/build_site.py` (`TEXT_KEYS`), `tests/test_build_site.py`.
- **Tests first:** `tests/test_build_site.py`: the list's page has the choice and each part the script finds by its `data-` attribute, every new site text is on the page in each language, and the page of a collection with no store is built too.
- **Checked by hand:** in a browser, on a build of a copy of the repository outside it, with a made-up store added to the copy. The log records each step:
  - the choice shows the stores, and is hidden on a build with none;
  - choosing a store reorders the list, shows each shelf and the date, and survives a reload and a change of language;
  - choosing none gives the list as before;
  - ticking, removing and adding an item work in the walk and in the rest;
  - a link with a store opens with it, and asks when the reader has another list;
  - the text that is copied matches the page;
  - the page without a connection, on a narrow screen and in the print preview.
- **Docs:**
  - the shopping list's page: How it works, Files and Pitfalls;
  - the build script's page: every new site text in its table;
  - the guide for readers of the shopping list, the preview guide's steps for the list, and the guide to the site where it says how the list prints;
  - troubleshooting, under the shopping list: a shelf that is wrong and what the date says, a chosen store that is gone, and an item that is not in the walk;
  - `AGENTS.md`: the Change together line for a new site text holds as it is; add nothing unless a new place must change together;
  - the CHANGELOG.
- **Done when:** D-3 and D-12, but for the hand check with a real store, which WS 4 records, and D-15 for `shopping-list-page.js`.

### WS 4: The shelves of the first store

- **Goal:** the site has the owner's first store, and a reader can choose it.
- **Who enters them:** the session. The owner hands the shelves over as the Decisions say, and the session writes the store's entry.
- **How it goes:**
  1. The session asks which store, and whether the owner walks it or names its website.
  2. **For a website,** the session reads the terms on the store's own site and tells the owner what they say. Only terms that allow copying the shelves into a public repository make the site a source (ADR 0019). The pull request records the terms' address, the day and the sentence that allows it, and the [LICENSE](../../LICENSE) and the README say whose the shelves are. Otherwise the owner walks the store.
  3. **For a walk,** the session prints the catalogue's ingredients by store section, in the language the owner asks for. The owner walks the store and types the shelves back.
  4. The session writes the entry, and lists every shelf in the pull request for the owner to read against their notes.
- **Never committed:** a store's map, a photo of its signs, a screenshot of its site or its application, and anything of the site but the shelves (ADR 0019, [ADR 0010](../../docs/adr/0010-source-material-is-never-committed-web-recipes-are.md)).
- **Scope:** one store's entry, or more if the owner hands over more. **Out of scope:** any change to the format, the scripts or the page. A fault that the real store shows in them is a backlog item, or a fix workstage if it breaks a criterion.
- **What the list shows for an ingredient that has no shelf:** its line after the walk, under its store section, as today. So an ingredient the owner did not find holds nothing up.
- **Files:** the stores' file in `catalogue/`, and the LICENSE and the README if a store's site is the source.
- **Tests first:** none of its own. The recipe check of WS 1 holds the entry, and the tests build the site from the catalogue.
- **Checked by hand:** the list in a browser with the real store chosen, for two recipes, on a narrow screen. The log records it, and names each ingredient with no shelf.
- **Docs:** the README and architecture.md no longer say that the stores are not built, and the CHANGELOG says that the site has its first store. Then the docs check and a last reading of every page D-16 names.
- **Done when:** D-13, the rest of D-3 and D-12, and D-16.

## Amendments

Changes to the plan after it was approved, dated, each with its reason.

- **2026-12-23, WS 4: the first store's shelves are from its site under ADR 0020.** The plan has WS 4 take a store's site only where its terms allow copying the shelves, as [ADR 0019](../../docs/adr/0019-the-shopping-list-follows-a-chosen-store-s.md) decided. The terms of the first store's site say nothing of it. The owner read them, found nothing against it and chose the site. So [ADR 0020](../../docs/adr/0020-the-list-follows-a-chosen-store-s-shelves.md) supersedes ADR 0019: a site serves once its terms were read and the owner found nothing in them against it. Where a criterion or a workstage names ADR 0019, read ADR 0020.
- **2026-12-23, WS 4: its scope grows by that decision.** The plan keeps any change to the format out of WS 4. The workstage changes the sentence of RF-36 on where a shelf may come from, and no field and no check. It also changes the pages that state the rule: SECURITY.md, the header of the stores' file, the guide, `AGENTS.md`, the README and the LICENSE. And it moves the ADR's number wherever a durable file cites it, in code and tests too.
- **2026-12-23, WS 4: the order of the walk came as a picture.** The plan has the owner hand over typed text. A site gives a place and no order, and the owner showed the order as a line drawn on a map of the store. ADR 0020 says that only the order is taken from such a picture, and that it is never committed.
