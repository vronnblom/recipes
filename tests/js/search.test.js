// Tests of site/static/search.js, the module that decides which recipes an
// index shows for a search and a choice of tags, and that reads and writes
// the choice in the address (ADR 0012). Run with Node's own test runner:
//     node --test tests/js/*.test.js
//
// What a search finds is not here. Its cases are a table, tests/search.json,
// which the application's tests in Kotlin read too (ADR 0021): this file reads
// the table and runs the script on it. It keeps the cases of the choice in
// an address, which only a page in a browser has. docs/components/search.md
// says what the table holds.
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");

const search = require("../../site/static/search.js");
const table = require("../search.json");

// A row must hold the keys its test reads and no other: a key that no test
// reads would be a case that nothing holds.
function rows(part, keys, where) {
  assert.ok(Array.isArray(part) && part.length > 0, where + " has no row");
  for (const row of part) {
    assert.deepEqual(Object.keys(row).sort(), keys.slice().sort(), where + ": " + JSON.stringify(row));
  }
  return part;
}

assert.deepEqual(Object.keys(table).sort(), ["active", "cards", "folded", "found", "tags_only", "toggled"], "tests/search.json");

// The cards of an index, as tools/build_site.py writes their data: one line
// for the title and one for each ingredient, and the tags by id with a
// space between them. The table has each as a list.
const CARDS = {};
for (const [slug, card] of Object.entries(table.cards)) {
  assert.deepEqual(Object.keys(card), ["lines", "tags"], slug);
  CARDS[slug] = search.entry(card.lines.join("\n"), card.tags.join(" "));
}

// What a search finds ---------------------------------------------------------
for (const found of rows(table.found, ["name", "rows"], "tests/search.json, found")) {
  test("tests/search.json, found: " + found.name, () => {
    for (const row of rows(found.rows, ["query", "tags", "shown"], found.name)) {
      const state = { query: row.query, tags: row.tags };
      assert.deepEqual(Object.keys(CARDS).filter((slug) => search.matches(CARDS[slug], state)), row.shown, JSON.stringify(state));
    }
  });
}

test("tests/search.json, folded: text is compared in lower case and without its marks", () => {
  const part = rows(table.folded, ["text", "folded"], "tests/search.json, folded");
  for (const row of part) {
    assert.equal(search.fold(row.text), row.folded, row.text);
  }
  // A keyboard that lacks the letter still finds the recipe: å, ä, ö, ё and й are each in the table.
  for (const letter of ["å", "ä", "ö", "ё", "й"]) {
    assert.ok(part.some((row) => row.text.toLowerCase().includes(letter)), "no text with " + letter);
    assert.ok(Object.values(table.cards).some((card) => card.lines.join("\n").toLowerCase().includes(letter)), "no card with " + letter);
  }
});

test("tests/search.json, active: a search with no word and no tag shows every recipe, and is none", () => {
  for (const row of rows(table.active, ["query", "tags", "active"], "tests/search.json, active")) {
    assert.equal(search.active({ query: row.query, tags: row.tags }), row.active, JSON.stringify(row));
  }
  assert.equal(search.active(search.empty()), false);
});

test("tests/search.json, tags_only: another language keeps the chosen tags and not the words", () => {
  for (const row of rows(table.tags_only, ["query", "tags", "keeps"], "tests/search.json, tags_only")) {
    const state = { query: row.query, tags: row.tags.slice() };
    assert.deepEqual(search.tagsOnly(state), { query: "", tags: row.keeps }, JSON.stringify(row));
    // The state it was given is left alone.
    assert.deepEqual(state, { query: row.query, tags: row.tags });
  }
});

test("tests/search.json, toggled: choosing a tag adds it, and choosing it again takes it away", () => {
  for (const row of rows(table.toggled, ["tags", "tag", "gives"], "tests/search.json, toggled")) {
    const state = { query: "lax", tags: row.tags.slice() };
    assert.deepEqual(search.toggle(state, row.tag), { query: "lax", tags: row.gives }, JSON.stringify(row));
    // The state it was given is left alone.
    assert.deepEqual(state, { query: "lax", tags: row.tags });
  }
});

// The choice in an address ---------------------------------------------------
// Only a page in a browser has an address, so these cases are in no table.
test("the address carries the search and the tags", () => {
  assert.equal(search.toFragment(search.empty()), "");
  assert.equal(search.toFragment({ query: "", tags: ["soup", "fish"] }), "#tags=soup,fish");
  assert.equal(search.toFragment({ query: "lök & dill", tags: [] }), "#q=l%C3%B6k%20%26%20dill");
  assert.equal(search.toFragment({ query: "борщ", tags: ["soup"] }), "#tags=soup&q=%D0%B1%D0%BE%D1%80%D1%89");
  for (const state of [search.empty(), { query: "lök & dill=1 #2", tags: ["soup", "gluten-free"] },
                       { query: "борщ", tags: [] }, { query: "", tags: ["fish"] }]) {
    assert.deepEqual(search.fromFragment(search.toFragment(state)), state);
  }
  // The other languages get the tags, which are the same in each, and not the words.
  assert.equal(search.toFragment(search.tagsOnly({ query: "lök", tags: ["soup"] })), "#tags=soup");
  assert.equal(search.toFragment(search.tagsOnly({ query: "lök", tags: [] })), "");
});

test("an address that carries no search reads as none", () => {
  for (const fragment of ["", "#", "#content", "#list=1&r=artsoppa.6", "#tags=", "#q="]) {
    assert.deepEqual(search.fromFragment(fragment), search.empty(), fragment);
  }
});

test("a place on the page is not a search", () => {
  // The skip link leads to #content. Following it must not end a search.
  for (const fragment of ["#content", "#", "", "#list=1&r=artsoppa.6", "#other=1"]) {
    assert.equal(search.carries(fragment), false, fragment);
  }
  for (const fragment of ["#tags=soup", "#q=lax", "#tags=", "#q=", "#other=1&q=lax", "#tags=soup&q=lax"]) {
    assert.equal(search.carries(fragment), true, fragment);
  }
});

test("what is not a tag or a search is dropped from an address", () => {
  // A tag has the form of a catalogue id (RF-2). Nothing else is read as one.
  assert.deepEqual(search.fromFragment("#tags=soup,<b>,Fish,soup,a--b,main").tags, ["soup", "main"]);
  assert.deepEqual(search.fromFragment("#tags=soup&tags=fish").tags, ["soup"]);
  assert.deepEqual(search.fromFragment("#q=%E0%A4%A&tags=soup"), { query: "", tags: ["soup"] });
  assert.deepEqual(search.fromFragment("#other=1&q=lax"), { query: "lax", tags: [] });
  // A search is words, and never longer than a reader would type.
  assert.equal(search.fromFragment("#q=" + "a".repeat(500)).query.length, search.MAX_QUERY);
  assert.equal(search.fromFragment("#q=l%C3%B6k%0A%09dill").query, "lök dill");
});
