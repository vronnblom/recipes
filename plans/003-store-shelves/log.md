# Task 003 log: Choose a store and show each item's shelf on the shopping list

Append-only: add one entry per workstage at the end, and never edit an earlier one. A correction is a new entry that refers back.

## WS 1: The stores in the catalogue, and the recipe check (2026-12-23)

- **PR:** [#35](https://github.com/vronnblom/recipes/pull/35)
- **Landed:**
  - **The format,** rules RF-34 to RF-38 in `docs/reference/recipe-format.md`, under a new section, Stores:
    - a sixth catalogue file, `catalogue/stores.toml`, with its header and no store. RF-17 says that the six files must exist;
    - under a store's id: `name` (RF-34), `checked` (RF-35), `from` (RF-36), `walk` (RF-37) and `shelves` (RF-38);
    - `from` is `walk` or `site`. A store from its site also has `address` and `terms_read`, and may have `credit`. A walked store has none of the three;
    - a shelf is a string of 1 to 12 characters on one line, written in quotes.
  - **The check:** `tools/recipe_check.py` holds each rule, and `load()` returns `stores` beside the rest. The tests were written first and seen to fail: 41 planted faults, the small collection with two stores, a catalogue with no store, six stores at the edge of the rules, and the format page's example. D-2 holds: `python3 -m unittest discover -s tests` runs 149 tests, all green.
  - **The small collection,** `FILES` in `tests/test_recipe_check.py`, has two stores: `corner-shop` from a walk and `big-market` from its site. The build's tests pass as they were.
  - **The skill and the guide** (D-14): the skill asks for a new ingredient's shelf in each store, in one line, and is 80 lines long. "Write down a store's shelves" in `docs/guides/add-a-recipe.md` says what the owner hands over, how a site's terms are read, what stays out of the repository, and what moves a store's date.
  - **The other docs:** the recipe checker's page, four entries in troubleshooting, the glossary (`shelf`, `store`, `walk`, and six files), `SECURITY.md`, architecture.md, the README, the CHANGELOG, the header of `catalogue/sections.toml`, and `AGENTS.md`, which is 97 lines long.
  - **The site is unchanged.** The session built it from the commit before and from this one: 56 files, the same file for file.
- **Deviations:**
  - **The plan was approved by the merge of #34, and nothing recorded it.** This workstage sets the plan's Approved line, and moves the status from Not started straight to In progress, as WS 1 of task 002 did.
  - **The names of the fields,** which the plan left to this workstage: `name`, `checked`, `from`, `address`, `terms_read`, `credit`, `walk` and `shelves`. `from` is the word a weight already says where it came from by (RF-32).
  - **The limit of a shelf is 12 characters.** The list is to show the shelf as a column in front of each line. `12`, `B4` and `Hylla 12` fit, and a whole sign such as "Frukt och grönt" does not. WS 4 meets the first real signs: a higher limit is no breaking change, and the Versioning section says so of a longer one only.
  - **A shelf may hold only characters a page shows.** A tab, a new line, a no-break space and a zero-width space are refused, in a store's name too: two labels that differ by one would look the same.
  - **Rules beyond the plan's list,** each with a planted fault:
    - two stores must not have the same name, because a reader chooses a store by it;
    - a walked store must not have `address`, `terms_read` or `credit`: words to name a store by that no terms asked for;
    - a `walk` lists at least one shelf, and `shelves` must be there, though it may be empty;
    - a shelf without quotes, which TOML reads as a number, has a message of its own.
  - **The file holds no address of a site's terms.** The plan has the pull request of WS 4 record it, with the sentence that allows the copying. The entry holds the site's `address` and the day in `terms_read`.
  - **A problem in a store points at its own line.** `TomlFile.within()` is new: two stores each have a `walk`, and a shelf for the same ingredient, so the file's first match may be another store's.
  - **A test holds a store from a site to the LICENSE,** which WS 4 would otherwise have to remember: its name and its address must stand there. It passes with no such store. The session planted one and saw it fail.
  - **The format's page says that nothing reads the stores yet,** with a link to Not built yet in architecture.md. The README says that the site offers no store.
  - **Files beyond the plan's list:** `CHANGELOG.md`, `docs/guides/README.md`, `docs/operations/troubleshooting.md`, `docs/components/recipe-checker.md`, `docs/glossary.md`, `docs/architecture.md` and `README.md`, which the Docs bullet names without listing them under Files.
  - **The `docs-consistency-reviewer` read the change.** Its findings that held were fixed in the same pull request:
    - RF-36 and the file's header ruled out a shelf from memory. ADR 0019 rules out a guess, and a memory of a store's terms: the owner may answer for a shelf when they are not in the store;
    - RF-34 did not say that a name holds only characters a page shows, and the message did not name the cause. Troubleshooting did not name it for a shelf;
    - RF-34 now says that the checker can't see an id used again;
    - the headers of `sections.toml` and `stores.toml` said in the present what the list does with a store. They say now that ADR 0019 has it so;
    - the limit of 12 stood in the guide and in troubleshooting too. Its home is RF-37.
- **Notes for the next workstage:**
  - **`load()` gives `collection.stores`,** in the order of the file: under each id a dict with `name`, `checked` (a `datetime.date`), `from`, `walk` (a list) and `shelves` (a dict from an ingredient's id to its shelf). A store from its site has `address` and `terms_read` (a date) too, and may have `credit`. A date is no JSON: write it as `isoformat()` gives it.
  - **The small collection's first store is made for D-4 and D-5.** Its walk is `B4`, `12`, `3`: neither the order of its labels nor that of the sections. The flour (`pantry`) stands on `B4` and the milk (`dairy`) on `3`, so the walk passes the pantry first. The salt has no shelf there, and is a staple. `12` holds no ingredient. The second store has the milk on `1` and the salt on `2`, and no shelf for the flour.
  - **The LICENSE names no store.** A test fails once a store has `from = "site"` and the LICENSE lacks its name and its address. The README's words on the licence then name the stores' file too.
  - **Remove the sentence "Nothing reads the stores yet but the recipe checker"** from the Stores section of the format's page once the build writes them, and bring Not built yet in architecture.md and the README's row up to date.
  - **RF-2 says that saved shopping lists name an id.** For a store's id that becomes true with version 3.
  - **A shelf is text.** The check allows `<`, `&` and a quote in it, and in a store's name and `credit`. Whatever writes them into a page writes them as text.
  - **The glossary settles the words:** a store is one shop in particular, which the catalogue names. "Shop" stays the plain word for any shop. Never write the word the glossary bans for a store section: the docs check fails on it.
  - **The skill is at its 80 lines.** A later workstage that must add to it takes a line out first, or puts the words in the guide.
  - **The site texts and the page are WS 3's.** The recipe format's "differs in four ways" list under How an ingredient is shown gets its fifth in WS 2.
- **Follow-ups:** none.
