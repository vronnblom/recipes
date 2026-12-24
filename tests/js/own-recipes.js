// What the site's script makes of lists of the repository's own recipes.
//
// The application's rules are the site's, written again in Kotlin, and one test adds up the
// repository's own recipes with both and compares what they give (ADR 0021). This file is the
// site's side of it. It makes lists from a data file, and writes what site/static/shopping-list.js
// gives for each. OwnRecipesTest in android/rules/ runs it with Node, on the application's data
// that tools/build_site.py wrote, and holds the Kotlin to every answer:
//     node tests/js/own-recipes.js _app
// It is no test itself. own-recipes.test.js holds the lists it makes, in the site's own checks.
"use strict";

const fs = require("node:fs");
const path = require("node:path");

const list = require("../../site/static/shopping-list.js");

// The heading of a list as text. Any text serves: both sides are given the same.
const TITLE = "Shopping list";

// The lists that are added up from one data file. Each recipe is picked alone: for its own
// servings, for one, for one more than its own and for the most a reader can set, so that every
// amount is scaled both ways. Then every recipe is picked together, twice: for its own servings,
// and for servings that differ from recipe to recipe. Each of those two is added up as it is, with
// every ingredient added, and with a third of the ingredients removed, a third ticked and a third
// added, and all three once with no store chosen and once with each store of the data file.
function lists(data) {
  const slugs = Object.keys(data.recipes);
  const ids = Object.keys(data.ingredients);
  const found = [];
  for (const slug of slugs) {
    const own = data.recipes[slug].servings;
    for (const servings of new Set([own, 1, own + 1, list.MAX_SERVINGS])) {
      found.push(list.pick(list.empty(), slug, servings));
    }
  }
  const together = [
    slugs.reduce((state, slug) => list.pick(state, slug, data.recipes[slug].servings), list.empty()),
    slugs.reduce((state, slug, at) => list.pick(state, slug, 1 + (at * 7) % 12), list.empty()),
  ];
  const stores = [null, ...(Array.isArray(data.stores) ? data.stores : []).map((store) => store.id)];
  for (const picked of together) {
    for (const store of stores) {
      const chosen = list.chooseStore(picked, store);
      found.push(chosen);
      found.push(ids.reduce((state, id) => list.putOn(state, id), chosen));
      found.push(ids.reduce((state, id, at) => (at % 3 === 0 ? list.remove(state, id) : at % 3 === 1 ? list.tick(state, id, true) : list.putOn(state, id)), chosen));
    }
  }
  return found;
}

// What the site's script gives for each list: all that it adds up to, the list tidied, the list as
// text and the list's link.
function answers(data) {
  return lists(data).map((state) => ({
    list: state,
    added_up: list.addUp(data, state),
    tidied: list.tidy(state, data),
    text: list.asText(data, state, TITLE),
    fragment: list.toFragment(state),
  }));
}

// The answers for each language of the application's data in a folder, by the language's code.
function ofFolder(folder) {
  const read = (name) => JSON.parse(fs.readFileSync(path.join(folder, name), "utf8"));
  const found = {};
  for (const language of read("data.json").languages) {
    found[language.code] = answers(read(language.code + ".json").list);
  }
  return found;
}

if (require.main === module) {
  if (process.argv.length !== 3) {
    process.stderr.write("usage: node tests/js/own-recipes.js <the folder of the application's data>\n");
    process.exit(2);
  }
  process.stdout.write(JSON.stringify(ofFolder(process.argv[2])) + "\n");
}

module.exports = { TITLE, lists, answers };
