// Tests of site/static/search.js, the module that decides which recipes an
// index shows for a search and a choice of tags, and that reads and writes
// the choice in the address (ADR 0012). Run with Node's own test runner:
//     node --test tests/js/*.test.js
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");

const search = require("../../site/static/search.js");

// The cards of an index, as tools/build_site.py writes their data: one line
// for the title and one for each ingredient, and the tags by id.
const CARDS = {
  artsoppa: search.entry("Ärtsoppa\ngula ärtor\nlök\nrimmat fläsk\nsalt", "soup main meat"),
  lohikeitto: search.entry("Laxsoppa\nlax\npotatis\nlök\nvispgrädde\ndill", "soup main fish"),
  pannkakor: search.entry("Pannkakor\nvetemjöl\nmjölk\nägg\nsmör", "dessert"),
  borscht: search.entry("Борщ\nСвёкла\nкапуста\nЙогурт", "soup"),
  plain: search.entry("Kokt potatis\npotatis", ""),
};

function shown(query, tags) {
  const state = { query: query, tags: tags || [] };
  return Object.keys(CARDS).filter((slug) => search.matches(CARDS[slug], state));
}

test("no search and no tag shows every recipe", () => {
  assert.deepEqual(shown(""), Object.keys(CARDS));
  assert.deepEqual(shown("   "), Object.keys(CARDS));
  assert.equal(search.active(search.empty()), false);
  assert.equal(search.active({ query: "  ", tags: [] }), false);
  assert.equal(search.active({ query: "lax", tags: [] }), true);
  assert.equal(search.active({ query: "", tags: ["soup"] }), true);
});

test("a recipe is found by its title", () => {
  assert.deepEqual(shown("laxsoppa"), ["lohikeitto"]);
  assert.deepEqual(shown("soppa"), ["artsoppa", "lohikeitto"]);
});

test("a recipe is found by an ingredient", () => {
  assert.deepEqual(shown("lök"), ["artsoppa", "lohikeitto"]);
  assert.deepEqual(shown("mjölk"), ["pannkakor"]);
  assert.deepEqual(shown("potatis"), ["lohikeitto", "plain"]);
});

test("the case of a letter does not matter, in Cyrillic either", () => {
  assert.deepEqual(shown("LAX"), ["lohikeitto"]);
  assert.deepEqual(shown("борщ"), ["borscht"]);
  assert.deepEqual(shown("БОРЩ"), ["borscht"]);
  assert.deepEqual(shown("КАПУСТА"), ["borscht"]);
  assert.deepEqual(shown("свёкла"), ["borscht"]);
});

test("a letter is found without its mark", () => {
  // A keyboard that lacks the letter still finds the recipe.
  assert.deepEqual(shown("artsoppa"), ["artsoppa"]);
  assert.deepEqual(shown("ÄRT"), ["artsoppa"]);
  assert.deepEqual(shown("flask"), ["artsoppa"]);
  assert.deepEqual(shown("agg"), ["pannkakor"]);
  // Russian is often typed with е for ё, and the other way round.
  assert.deepEqual(shown("свекла"), ["borscht"]);
  assert.deepEqual(shown("иогурт"), ["borscht"]);
  assert.equal(search.fold("Свёкла Ärtor Öl Å"), "свекла artor ol a");
});

test("every word of a search must be found, each in the title or in an ingredient", () => {
  assert.deepEqual(shown("soppa lök"), ["artsoppa", "lohikeitto"]);
  assert.deepEqual(shown("lök  soppa   dill"), ["lohikeitto"]);
  assert.deepEqual(shown("soppa mjölk"), []);
  // A word is not found across two ingredients.
  assert.deepEqual(shown("laxpotatis"), []);
  assert.deepEqual(shown("ärtorlök"), []);
});

test("a tag shows the recipes that carry it", () => {
  assert.deepEqual(shown("", ["soup"]), ["artsoppa", "lohikeitto", "borscht"]);
  assert.deepEqual(shown("", ["dessert"]), ["pannkakor"]);
  assert.deepEqual(shown("", ["baking"]), []);
});

test("two tags show the recipes that carry both", () => {
  assert.deepEqual(shown("", ["soup", "fish"]), ["lohikeitto"]);
  assert.deepEqual(shown("", ["soup", "dessert"]), []);
});

test("a search and a tag narrow each other", () => {
  assert.deepEqual(shown("lök", ["fish"]), ["lohikeitto"]);
  assert.deepEqual(shown("potatis", ["soup"]), ["lohikeitto"]);
});

test("a tag is not found as a word, and a word is not read as a tag", () => {
  assert.deepEqual(shown("dessert"), []);
  assert.deepEqual(shown("", ["lax"]), []);
});

test("toggle adds a tag and takes it away again", () => {
  const one = search.toggle(search.empty(), "soup");
  assert.deepEqual(one, { query: "", tags: ["soup"] });
  const two = search.toggle(one, "fish");
  assert.deepEqual(two.tags, ["soup", "fish"]);
  assert.deepEqual(search.toggle(two, "soup").tags, ["fish"]);
  // The state it was given is left alone.
  assert.deepEqual(one.tags, ["soup"]);
});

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
