<!-- last_reviewed: 2026-12-22; review_every: 180 -->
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

- **`search.js` is the search without the page.** It holds how text is compared, which recipes a search shows, and how a choice is written in an address. It never touches the document, so Node tests all of it.
- **`search-page.js` is the part a reader sees.** It shows the search, listens to the box and the buttons, hides the cards that do not match, and keeps the address in step. No test runs it.

Without scripts there is no search. It stays hidden, and the index lists every recipe.

## What a search finds

- **A recipe is found by its title and by its ingredients' names,** in the language of the page. The names are the catalogue's, so an ingredient is found whatever a recipe's note says about it. Every ingredient counts, an optional one and each alternative's too. A description, a step, a note and a group's heading are not searched.
- **Every word must be found.** A word is found when it is part of the title or of one ingredient's name: `lök dill` finds the recipes that have both.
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
| `tests/js/search.test.js` | The Node tests of `search.js` |
| `tests/test_build_site.py` | The search and the cards as the build writes them, for the small collection and for the repository's own recipes |

Run the Node tests from the repository root. They use Node's own test runner and install nothing:

```bash
node --test tests/js/*.test.js
```

## Pitfalls

- **The build and the script agree on the card's two attributes.** `data-search` holds one name on each line, and `data-tags` holds ids with spaces between them. `test_the_search_data_holds_every_title_and_ingredient_name` holds what the build writes, and the Node tests read the same form. Change the two together.
- **A word is never found across two names,** because a word holds no white space and each name is on its own line. Joining the names with nothing between them would let `laxpotatis` find a recipe with salmon and potatoes. A Node test holds that.
- **The marks are taken from every letter, in every language.** So å, ä and ö read as a and o, and й reads as и. A search finds a little more than was typed, and never less.
- **No test runs `search-page.js`.** Check the search in a browser when you change it, a template or the stylesheet: [Preview the site](../guides/preview-the-site.md#6-check-the-search).
- **The script and the templates name the same attributes,** such as `data-search-form`, `data-card` and `data-tag`. Rename one in both places. A part the script can't find stops the script.
- **A new word in the search is a site text.** It needs the [three places](build-script.md#pitfalls) every site text needs, its `$name` in `search.html`, and its key in `SEARCH_TEXTS` in the build script. Never write a word in a script.
- **The box's label is a `<label>` above the box, never a `placeholder`.** A label wraps on a narrow screen, and a text inside the box is cut short there, in the longest language first. The label names the box for a screen reader too, so the box has no `aria-label`. `test_the_search_box_has_a_label_a_reader_sees_whole` holds that.
- **The number of recipes follows its label,** as in "Recipes shown: 2". Russian and Finnish change a noun's form after a number, so the texts have no sentence with the number inside it.
- **The fragment of an index is the search's, and the fragment of the shopping list's page is the list's.** The two pages never read each other's. A fragment on an index that is not a search must not end one: a Node test holds `carries()` to that, for the skip link's `#content`.
