<!-- last_reviewed: 2026-12-23; review_every: 180 -->
# Search

The search lets a reader find a recipe on an index: by a word of its title or of an ingredient, and by tag. It runs in the reader's browser, on what the [build script](build-script.md) wrote into the index. It must never send what a reader types anywhere: it calls no service, and it keeps the search in the address's fragment, which a browser does not send to the server ([ADR 0012](../adr/0012-the-search-runs-in-the-browser-and-sends.md)). [Use the site](../guides/use-the-site.md) is the guide for readers.

## How it works

```text
the build writes into each card of an index:
    data-search    the title, then each ingredient's name, one on each line
    data-tags      the recipe's tags, by id
and above the cards the search, hidden: a box under its label, and a button for each tag in use
        │
        ▼
search-page.js shows the search, and on each letter and each button:
    search.js decides which cards match ──► the others are hidden
    the choice is written into the address: …/sv/#tags=soup,fish&q=lax
```

Two scripts do the work, and only an index loads them:

- **`search.js` is the search without the page.** It holds how text is compared, which recipes a search shows, and how a choice is written in an address. It never touches the document, so Node tests all of it, what a search finds against a [table of cases](#the-table-of-cases).
- **`search-page.js` is the part a reader sees.** It shows the search, listens to the box and the buttons, hides the cards that do not match, and keeps the address in step. No test runs it.

Without scripts there is no search. It stays hidden, and the index lists every recipe.

## What a search finds

- **A recipe is found by its title and by its ingredients' names,** in the language of the page. The names are the catalogue's, so an ingredient is found whatever a recipe's note says about it. Every ingredient counts, an optional one and each alternative's too. A description, a step, a note and a group's heading are not searched.
- **Every word must be found.** A word is found when it is part of the title or of one ingredient's name: `lök dill` finds the recipes that have both. White space of any kind parts two words, a no-break space too.
- **Neither the case of a letter nor its mark matters.** `fold()` writes text in lower case and takes away the marks that Unicode writes apart from a letter. So `artsoppa` finds "Ärtsoppa" on a keyboard without ä, `свекла` finds "свёкла", and `БОРЩ` finds "борщ".
- **A tag shows the recipes that carry it,** and two tags show those that carry both. A tag is not found as a word.
- **A search and a tag narrow each other.**

An index has a button only for a tag that some recipe carries. A tag that none carries would show nothing.

## The search in an address

`search-page.js` writes the choice into the fragment of the index's address, and reads it from there when the page opens:

```text
…/sv/#tags=soup,fish&q=lax%20dill
```

| Key | Holds |
|---|---|
| `tags` | The chosen tags' ids, joined by commas |
| `q` | The words of the search, percent-encoded |

A key with nothing to hold is left out, and an index that shows every recipe has no fragment.

- **Back from a recipe shows the index as the reader left it.** The address is replaced on each change, so a search adds no step for Back: Back on the index leaves the index.
- **A link to an index can carry a search,** such as every soup. A tag on a recipe page is such a link.
- **The language switcher carries the tags and not the words.** A tag is the same recipe in every language, and a word is not.

A fragment that holds neither key is a place on the page, such as the `#content` the skip link leads to. `carries()` tells the two apart. The index then stays as it is, and the page writes the search back into the address.

`fromFragment()` never fails, because an address is typed, cut and passed on. It reads a key where it first appears and passes over a key it does not know. It drops a tag that has not the form of a catalogue id (RF-2), and cuts a search at `MAX_QUERY` characters. The page drops a tag that the index has no button for. The search is only ever compared with the cards and written into the box as text, so an address can't add markup to the page.

This format carries no version, and may change (ADR 0012). Nothing stores it: an address of another form reads as no search, and the index then shows every recipe.

## The table of cases

What a search finds is held by a table, `tests/search.json`. The [application](application.md#the-rules-in-kotlin) writes the rule again in Kotlin, and its tests read the same file ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)): the tests of the rule, and a test of its index, which has the same box and the same buttons ([the screens](application.md#the-screens)). `tests/js/search.test.js` reads the table and runs the script on it. The [shopping list](shopping-list.md#the-tables-of-cases)'s page says what holds for every such table.

| Part | Rule | One row or case |
|---|---|---|
| `cards` | No rule: the recipes that `found` searches | A slug, with the `lines` of its title and its ingredients' names, and its `tags` |
| `found` | `matches()` | A `name`, and `rows`: a `query`, the chosen `tags`, and the slugs that are `shown`, in the order of `cards` |
| `folded` | `fold()` | A `text`, and how it is `folded` |
| `active` | `active()`: whether a search narrows the index at all | A `query`, `tags`, and whether the search is `active` |
| `toggled` | `toggle()` | The chosen `tags`, the `tag` that is pressed, and the tags that this `gives` |
| `tags_only` | `tagsOnly()`: what another language keeps of a search | A `query`, the chosen `tags`, and the tags that the other language `keeps`. It keeps no word. |

- **A card's `lines` and `tags` are lists.** The build writes the first into `data-search` with a line feed between two names, and the second into `data-tags` with a space. The Node test joins them the same way before it hands them to `entry()`.
- **The cards hold å, ä, ö, ё and й,** and the cases search for each with and without its mark.
- **A case parts two words by a no-break space and by other spaces that are not the space bar's.** A browser takes each for white space. Another language's own idea of white space may leave them out.
- **The choice in an address is in no table.** Only a page in a browser has an address, so the cases of `toFragment()`, `fromFragment()` and `carries()` are in the test file.

## Settings

These are constants in `search.js`. No file sets them.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_QUERY` | `100` | The longest search that is read from an address, in characters |

## Files

| Path | What |
|---|---|
| `site/static/search.js` | The search without the page: comparing text, matching, and the choice in an address |
| `site/static/search-page.js` | The box, the tag buttons and which cards show |
| `site/templates/search.html` | The search on an index, with its texts |
| `site/templates/card.html` | One recipe on an index, with `data-search` and `data-tags` |
| `tests/js/search.test.js` | The Node tests of `search.js`: they run the script on the table of cases, and hold the cases of the choice in an address |
| `tests/search.json` | [The table of cases](#the-table-of-cases) of what a search finds |
| `tests/test_build_site.py` | The search and the cards as the build writes them, for the small collection and for the repository's own recipes |
| `tests/test_app_data.py` | What a search finds a recipe by in the application's data, held to the cards of the same build (AD-10) |

Run the Node tests from the repository root. They use Node's own test runner and install nothing:

```bash
node --test tests/js/*.test.js
```

## Pitfalls

- **The build and the script agree on the card's two attributes.** `data-search` holds one name on each line, and `data-tags` holds ids with spaces between them. `test_the_search_data_holds_every_title_and_ingredient_name` holds what the build writes, and the Node test makes the same form from the table's cards. Change the two together. `Site.found_by` gives the names, to a card and to the [application's data](../reference/application-data.md#a-recipe), which holds them as a list (AD-10).
- **A word is never found across two names,** because a word holds no white space and each name is on its own line. Joining the names with nothing between them would let `laxpotatis` find a recipe with salmon and potatoes. A case of `tests/search.json` holds that.
- **What a search finds changes in the table first** (ADR 0021). A case written into the test file holds the script alone. The Node test fails on a row with a key that it does not read, and on a part of the table that it does not know.
- **The marks are taken from every letter, in every language.** So å, ä and ö read as a and o, and й reads as и. A search finds a little more than was typed, and never less.
- **No test runs `search-page.js`.** Check the search in a browser when you change it, a template or the stylesheet: [Preview the site](../guides/preview-the-site.md#6-check-the-search).
- **The script and the templates name the same attributes,** such as `data-search-form`, `data-card` and `data-tag`. Rename one in both places. A part the script can't find stops the script.
- **A new word in the search is a site text.** It needs the [three places](build-script.md#pitfalls) every site text needs, its `$name` in `search.html`, and its key in `SEARCH_TEXTS` in the build script. Never write a word in a script.
- **The box's label is a `<label>` above the box, never a `placeholder`.** A label wraps on a narrow screen, and a text inside the box is cut short there, in the longest language first. The label names the box for a screen reader too, so the box has no `aria-label`. `test_the_search_box_has_a_label_a_reader_sees_whole` holds that.
- **The number of recipes follows its label,** as in "Recipes shown: 2". Russian and Finnish change a noun's form after a number, so the texts have no sentence with the number inside it.
- **The fragment of an index is the search's, and the fragment of the shopping list's page is the list's.** The two pages never read each other's. A fragment on an index that is not a search must not end one: a Node test holds `carries()` to that, for the skip link's `#content`.
