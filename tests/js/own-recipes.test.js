// Tests of tests/js/own-recipes.js, which makes the lists that the application's tests add up
// with the site's script and with the Kotlin, and compare (ADR 0021). The comparison itself runs
// with Gradle, in the application's workflow. Here the lists are held, on a data file of the
// tables, so that a comparison of too few lists is found by the site's own checks:
//     node --test tests/js/*.test.js
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");

const list = require("../../site/static/shopping-list.js");
const own = require("./own-recipes.js");
const files = require("../list-data.json");

// "stocked" is "en" with two stores: a data file with a staple, with lines that are left off, and with shelves.
const data = { ...files.en, ...files.stocked.but };

test("the lists of the comparison pick every recipe alone and all of them together, with each store and with none", () => {
  const lists = own.lists(data);
  const slugs = Object.keys(data.recipes);
  assert.ok(slugs.length > 1 && data.stores.length > 1);
  for (const slug of slugs) {
    const alone = lists.filter((state) => state.recipes.length === 1 && state.recipes[0].slug === slug).map((state) => state.recipes[0].servings);
    const servings = data.recipes[slug].servings;
    assert.deepEqual([...alone].sort((a, b) => a - b), [...new Set([1, servings, servings + 1, list.MAX_SERVINGS])].sort((a, b) => a - b), slug);
  }
  const together = lists.filter((state) => state.recipes.length === slugs.length);
  for (const store of [null, ...data.stores.map((entry) => entry.id)]) {
    const chosen = together.filter((state) => state.store === store);
    // Twice three lists: as it is, with everything added, and with a mark of each kind.
    assert.equal(chosen.length, 6, String(store));
    assert.ok(chosen.some((state) => state.added.length === 0 && state.removed.length === 0 && state.ticked.length === 0));
    assert.ok(chosen.some((state) => state.added.length === Object.keys(data.ingredients).length));
    assert.ok(chosen.some((state) => state.added.length > 0 && state.removed.length > 0 && state.ticked.length > 0));
    assert.ok(chosen.some((state) => state.recipes.some((recipe) => recipe.servings !== data.recipes[recipe.slug].servings)));
  }
  assert.equal(lists.length, lists.filter((state) => state.recipes.length === 1).length + together.length);
});

test("an answer of the comparison holds what the script gives for its list", () => {
  const answers = own.answers(data);
  assert.equal(answers.length, own.lists(data).length);
  for (const answer of answers) {
    assert.deepEqual(Object.keys(answer), ["list", "added_up", "tidied", "text", "fragment"]);
    assert.deepEqual(answer.added_up, list.addUp(data, answer.list));
    assert.deepEqual(answer.tidied, list.tidy(answer.list, data));
    assert.equal(answer.text, list.asText(data, answer.list, own.TITLE));
    assert.equal(answer.fragment, list.toFragment(answer.list));
  }
  // The lists are not all alike: some have something on a shelf, under a store section and under the list.
  assert.ok(answers.some((answer) => answer.added_up.walk.length > 0 && answer.added_up.sections.length > 0 && answer.added_up.off.length > 0));
});
