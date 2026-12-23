// Tests of site/static/shopping-list.js, the module that adds up a shopping
// list, follows the walk of a chosen store (ADR 0020), and reads and writes
// the list's stored form and its link (ADR 0008).
// Run with Node's own test runner, which installs nothing:
//     node --test tests/js/*.test.js
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");

const list = require("../../site/static/shopping-list.js");
// Numbers and how a page writes them. The build script's tests read the same table.
const numbers = require("../numbers.json");
// Figures of energy and of nutrients and how a page writes them. The build script's tests read this table too.
const figures = require("../figures.json");

// A data file as tools/build_site.py writes it, cut down. English shows dl
// as ml here, as Russian does on the site.
function data(changes) {
  return Object.assign({
    language: "en",
    decimal_mark: ".",
    sections: [{ id: "produce", name: "Fruit and vegetables" }, { id: "dairy", name: "Dairy" },
               { id: "pantry", name: "Dry goods" }],
    units: {
      ml: { dimension: "volume", factor: 1, label: "ml" },
      tsp: { dimension: "volume", factor: 5, label: "tsp" },
      tbsp: { dimension: "volume", factor: 15, label: "tbsp" },
      dl: { dimension: "volume", factor: 100, label: "dl" },
      g: { dimension: "mass", factor: 1, label: "g" },
      kg: { dimension: "mass", factor: 1000, label: "kg" },
      pcs: { dimension: "count", factor: 1, label: "pcs" },
    },
    ingredients: {
      milk: { name: "milk", section: "dairy", staple: false },
      egg: { name: "eggs", section: "dairy", staple: false },
      butter: { name: "butter", section: "dairy", staple: false },
      flour: { name: "wheat flour", section: "pantry", staple: false },
      onion: { name: "onion", section: "produce", staple: false },
      jam: { name: "jam", section: "pantry", staple: false },
      salt: { name: "salt", section: "pantry", staple: true },
      oil: { name: "olive oil", section: "pantry", staple: false },
      seeds: { name: "sesame seeds", section: "pantry", staple: false },
      garlic: { name: "garlic cloves", section: "produce", staple: false },
      tomato: { name: "cherry tomatoes", section: "produce", staple: false },
    },
    recipes: {
      pancakes: { title: "Pancakes", servings: 4, ingredients: [
        { id: "flour", quantity: 2.5, unit: "dl" },
        { id: "milk", quantity: 6, unit: "dl" },
        { id: "egg", quantity: 3, unit: "pcs" },
        { id: "butter", quantity: 2, unit: "tbsp" },
        { id: "salt", quantity: 0.5, unit: "tsp" },
        { id: "jam" },
      ] },
      soup: { title: "Onion soup", servings: 2, ingredients: [
        { id: "onion", quantity: 4, unit: "pcs" },
        { id: "milk", quantity: 2, unit: "dl" },
        { id: "butter", quantity: 50, unit: "g" },
        { id: "flour", quantity: 1, unit: "tbsp" },
        { id: "salt", quantity: 1, unit: "tsp" },
      ] },
      // A line with `off` is one the cook may leave out, or one of a group that
      // is one of several to choose from (RF-25, RF-26): the seeds are optional,
      // and the garlic with its oil and the tomatoes are two toppings.
      bread: { title: "Flatbread", servings: 4, ingredients: [
        { id: "flour", quantity: 5, unit: "dl" },
        { id: "oil", quantity: 2, unit: "tbsp" },
        { id: "salt", quantity: 1, unit: "tsp" },
        { id: "seeds", quantity: 1, unit: "tbsp", off: true },
        { id: "garlic", quantity: 2, unit: "pcs", off: true },
        { id: "oil", quantity: 1, unit: "dl", off: true },
        { id: "tomato", quantity: 8, unit: "pcs", off: true },
        { id: "salt", quantity: 0.5, unit: "tsp", off: true },
        { id: "jam", off: true },
      ] },
    },
  }, changes);
}

// Two stores as the data file holds them (ADR 0020). The first one's walk is neither the order of its labels
// nor that of the store sections: it passes the dry goods, then the vegetables, then the dairy. The eggs, the
// jam and the garlic have no shelf there. The second has its shelves from its own site, and another walk: its
// shelf 3 holds other things than the first one's.
const STORES = [
  { id: "corner-shop", name: "Corner Shop", checked: "2026-12-20", from: "walk", walk: ["B4", "12", "3"],
    shelves: { flour: "B4", salt: "B4", onion: "12", milk: "3", butter: "3" } },
  { id: "big-market", name: "Big Market", checked: "2026-11-02", from: "site", address: "https://example.test/big-market/",
    credit: "Shelves: Big Market.", walk: ["1", "2", "3"],
    shelves: { milk: "1", egg: "1", onion: "2", jam: "3", salt: "3" } },
];

// The data file with its stores. data() alone is a data file with none, as a site without a store has it.
function stocked(changes) {
  return data(Object.assign({ stores: JSON.parse(JSON.stringify(STORES)) }, changes));
}

function picked(...recipes) {
  return recipes.reduce((state, [slug, servings]) => list.pick(state, slug, servings), list.empty());
}

// The items on the list as "name amount", by section.
function shown(result) {
  return result.sections.map((section) =>
    [section.name, section.items.map((item) => (item.name + " " + item.amount).trim())]);
}

function item(result, id) {
  for (const section of result.sections) {
    for (const found of section.items) {
      if (found.id === id) {
        return found;
      }
    }
  }
  return null;
}

// The walk of an added-up list as "shelf name amount".
function walked(result) {
  return result.walk.map((found) => (found.shelf + " " + found.name + " " + found.amount).trim());
}

// Every item on an added-up list, in the walk and under the store sections, by its id.
function items(result) {
  const found = {};
  for (const entry of [...result.walk, ...result.sections.flatMap((section) => section.items)]) {
    assert.equal(found[entry.id], undefined, entry.id + " is on the list twice");
    found[entry.id] = { name: entry.name, amount: entry.amount, ticked: entry.ticked };
  }
  return found;
}

// Adding up ---------------------------------------------------------------------
test("the same ingredient from two recipes appears once, with the amounts added", () => {
  const result = list.addUp(data(), picked(["pancakes", 4], ["soup", 2]));
  assert.equal(item(result, "milk").amount, "8 dl");
  const milk = result.sections.flatMap((section) => section.items).filter((found) => found.id === "milk");
  assert.equal(milk.length, 1);
  assert.deepEqual(result.recipes, [{ slug: "pancakes", title: "Pancakes", servings: 4 },
                                    { slug: "soup", title: "Onion soup", servings: 2 }]);
});

test("dl and tbsp add up, in the larger of the two units", () => {
  // 2.5 dl and 1 tbsp are 265 ml.
  const result = list.addUp(data(), picked(["pancakes", 4], ["soup", 2]));
  assert.equal(item(result, "flour").amount, "2.65 dl");
});

test("tbsp and g stay apart: a quantity is never converted between two dimensions", () => {
  // RF-20. The butter is 2 tbsp in one recipe and 50 g in the other.
  const result = list.addUp(data(), picked(["pancakes", 4], ["soup", 2]));
  assert.equal(item(result, "butter").amount, "2 tbsp + 50 g");
});

test("servings scale the amounts", () => {
  const result = list.addUp(data(), picked(["pancakes", 6]));
  assert.equal(item(result, "milk").amount, "9 dl");
  assert.equal(item(result, "flour").amount, "3.75 dl");
  assert.equal(item(result, "butter").amount, "3 tbsp");
  // One recipe scaled and the other not.
  const two = list.addUp(data(), picked(["pancakes", 8], ["soup", 2]));
  assert.equal(item(two, "milk").amount, "14 dl");
});

test("the items come out grouped by store section, in the order of the shop", () => {
  const result = list.addUp(data(), picked(["pancakes", 4], ["soup", 2]));
  assert.deepEqual(shown(result), [
    ["Fruit and vegetables", ["onion 4 pcs"]],
    ["Dairy", ["butter 2 tbsp + 50 g", "eggs 3 pcs", "milk 8 dl"]],
    ["Dry goods", ["jam", "wheat flour 2.65 dl"]],
  ]);
  // A section with nothing to buy is left out.
  assert.deepEqual(shown(list.addUp(data(), picked(["soup", 2]))).map(([name]) => name),
                   ["Fruit and vegetables", "Dairy", "Dry goods"]);
  assert.deepEqual(shown(list.addUp(data(), list.empty())), []);
});

test("a staple is left off until the reader adds it", () => {
  const state = picked(["pancakes", 4], ["soup", 2]);
  const before = list.addUp(data(), state);
  assert.equal(item(before, "salt"), null);
  assert.deepEqual(before.off, [{ id: "salt", name: "salt", amount: "1.5 tsp", staple: true }]);
  const after = list.addUp(data(), list.putOn(state, "salt"));
  assert.equal(item(after, "salt").amount, "1.5 tsp");
  assert.deepEqual(after.off, []);
  // Removed again, it is back among what is left off.
  const again = list.addUp(data(), list.remove(list.putOn(state, "salt"), "salt"));
  assert.equal(item(again, "salt"), null);
  assert.equal(again.off.length, 1);
});

test("an item the reader removes is left off, and can be put back", () => {
  const state = list.remove(picked(["pancakes", 4]), "milk");
  const result = list.addUp(data(), state);
  assert.equal(item(result, "milk"), null);
  assert.deepEqual(result.off.map((found) => [found.id, found.staple]), [["milk", false], ["salt", true]]);
  assert.equal(item(list.addUp(data(), list.putOn(state, "milk")), "milk").amount, "6 dl");
});

// What is under the list, as [id, amount].
function under(result) {
  return result.off.map((found) => [found.id, found.amount]);
}

test("a line that is optional, or one of several to choose from, is left off until the reader adds its ingredient", () => {
  const state = picked(["bread", 4]);
  const before = list.addUp(data(), state);
  // On the list: what every cook needs.
  assert.deepEqual(shown(before), [["Dry goods", ["olive oil 2 tbsp", "wheat flour 5 dl"]]]);
  // Under it, with its amount: each line the cook may do without. An ingredient with no quantity shows its name alone.
  assert.deepEqual(under(before), [["tomato", "8 pcs"], ["garlic", "2 pcs"], ["jam", ""], ["oil", "1 dl"], ["salt", "1.5 tsp"],
                                   ["seeds", "1 tbsp"]]);
  assert.deepEqual(before.off.find((found) => found.id === "garlic"), { id: "garlic", name: "garlic cloves", amount: "2 pcs", staple: false });
  // Adding one puts it on the list, and takes it from under it.
  const after = list.addUp(data(), list.putOn(list.putOn(state, "garlic"), "jam"));
  assert.equal(item(after, "garlic").amount, "2 pcs");
  assert.equal(item(after, "jam").amount, "");
  assert.deepEqual(under(after), [["tomato", "8 pcs"], ["oil", "1 dl"], ["salt", "1.5 tsp"], ["seeds", "1 tbsp"]]);
  // The cross beside it takes back what the reader added.
  assert.deepEqual(list.addUp(data(), list.remove(list.remove(list.putOn(list.putOn(state, "garlic"), "jam"), "jam"), "garlic")), before);
  // Servings scale what is under the list too.
  assert.deepEqual(under(list.addUp(data(), picked(["bread", 8]))).slice(0, 2), [["tomato", "16 pcs"], ["garlic", "4 pcs"]]);
});

test("an ingredient with lines of both kinds is on the list with what is needed, and under it with the rest", () => {
  // The oil: 2 tbsp in the dough, and 1 dl in one of the toppings.
  const state = picked(["bread", 4]);
  const before = list.addUp(data(), state);
  assert.equal(item(before, "oil").amount, "2 tbsp");
  assert.deepEqual(under(before).filter(([id]) => id === "oil"), [["oil", "1 dl"]]);
  // Once added, it is one line with the whole amount: 30 ml and 100 ml.
  const added = list.putOn(state, "oil");
  const after = list.addUp(data(), added);
  assert.equal(item(after, "oil").amount, "1.3 dl");
  assert.deepEqual(under(after).filter(([id]) => id === "oil"), []);
  assert.equal(after.sections.flatMap((section) => section.items).filter((found) => found.id === "oil").length, 1);
  // The cross takes back what was added, and what is needed stays.
  const back = list.remove(added, "oil");
  assert.deepEqual(list.addUp(data(), back), before);
  // The cross once more removes the ingredient: all of it is under the list, as one line.
  const gone = list.addUp(data(), list.remove(back, "oil"));
  assert.equal(item(gone, "oil"), null);
  assert.deepEqual(under(gone).filter(([id]) => id === "oil"), [["oil", "1.3 dl"]]);
  // Put back, it is on the list whole.
  assert.equal(item(list.addUp(data(), list.putOn(list.remove(back, "oil"), "oil")), "oil").amount, "1.3 dl");
  // A tick is for the ingredient, whichever of its lines are on the list.
  assert.equal(item(list.addUp(data(), list.tick(state, "oil", true)), "oil").ticked, true);
  assert.equal(item(list.addUp(data(), list.tick(added, "oil", true)), "oil").ticked, true);
});

test("adding is by ingredient, across every picked recipe", () => {
  // The pancakes need 2 tbsp of butter. Here the soup's butter is optional, and so are seeds in the pancakes.
  const more = data();
  more.recipes.soup.ingredients = [{ id: "onion", quantity: 4, unit: "pcs" }, { id: "butter", quantity: 50, unit: "g", off: true },
                                   { id: "seeds", quantity: 1, unit: "tsp", off: true }];
  more.recipes.pancakes.ingredients.push({ id: "seeds", quantity: 1, unit: "tbsp", off: true });
  const state = picked(["pancakes", 4], ["soup", 2], ["bread", 4]);
  const before = list.addUp(more, state);
  // What one recipe needs is on the list, and what another leaves off is under it.
  assert.equal(item(before, "butter").amount, "2 tbsp");
  assert.deepEqual(under(before).filter(([id]) => id === "butter" || id === "seeds"), [["butter", "50 g"], ["seeds", "2.33 tbsp"]]);
  // One button adds every recipe's lines of the ingredient.
  const after = list.addUp(more, list.putOn(list.putOn(state, "seeds"), "butter"));
  assert.equal(item(after, "seeds").amount, "2.33 tbsp");
  assert.equal(item(after, "butter").amount, "2 tbsp + 50 g");
  assert.deepEqual(under(after).filter(([id]) => id === "butter" || id === "seeds"), []);
});

test("a staple with a line that is left off is under the list whole, and on it once added", () => {
  // The bread's salt: 1 tsp in the dough, and 0.5 tsp in a topping.
  const state = picked(["bread", 4]);
  assert.deepEqual(list.addUp(data(), state).off.filter((found) => found.id === "salt"),
                   [{ id: "salt", name: "salt", amount: "1.5 tsp", staple: true }]);
  const after = list.addUp(data(), list.putOn(state, "salt"));
  assert.equal(item(after, "salt").amount, "1.5 tsp");
  assert.deepEqual(under(after).filter(([id]) => id === "salt"), []);
});

test("an item can be ticked off, and stays on the list", () => {
  const state = list.tick(picked(["pancakes", 4]), "egg", true);
  const result = list.addUp(data(), state);
  assert.equal(item(result, "egg").ticked, true);
  assert.equal(item(result, "milk").ticked, false);
  assert.equal(item(list.addUp(data(), list.tick(state, "egg", false)), "egg").ticked, false);
});

test("an ingredient with no quantity shows its name alone", () => {
  // RF-15: the jam is served with the dish.
  const result = list.addUp(data(), picked(["pancakes", 4]));
  assert.equal(item(result, "jam").amount, "");
});

test("an amount is shown in the unit of the language, with its decimal mark", () => {
  // RF-20 and RF-21: dl shown as ml, and a comma for the mark.
  const shownAs = data({ decimal_mark: "," });
  shownAs.units.dl.show_as = "ml";
  const result = list.addUp(shownAs, picked(["pancakes", 4], ["soup", 2]));
  assert.equal(item(result, "milk").amount, "800 ml");
  assert.equal(item(result, "flour").amount, "265 ml");
  assert.equal(item(list.addUp(data({ decimal_mark: "," }), picked(["pancakes", 6])), "flour").amount, "3,75 dl");
});

test("a count is rounded up to whole pieces", () => {
  // Three eggs for four servings are 4.5 for six, and a shop sells whole eggs.
  assert.equal(item(list.addUp(data(), picked(["pancakes", 6])), "egg").amount, "5 pcs");
  assert.equal(item(list.addUp(data(), picked(["pancakes", 1])), "egg").amount, "1 pcs");
  // A sum that is whole stays as it is, whatever the arithmetic leaves behind it.
  const thirds = data();
  thirds.recipes.soup.servings = 3;
  thirds.recipes.soup.ingredients = [{ id: "onion", quantity: 1, unit: "pcs" }];
  for (let servings = 1; servings <= 99; servings += 1) {
    const whole = Math.ceil(servings / 3);
    assert.equal(item(list.addUp(thirds, picked(["soup", servings])), "onion").amount, whole + " pcs", String(servings));
  }
});

test("the sum for a recipe scaled far down is never 0", () => {
  // 0.1 tsp for 24 servings is 0.004 tsp for one, which two decimals would write as 0.
  // The list then shows the smallest amount a page can write (RF-21).
  const feast = data();
  feast.units.dl.show_as = "ml";
  feast.recipes.soup = { title: "Soup for a feast", servings: 24, ingredients: [
    { id: "butter", quantity: 0.1, unit: "tsp" },
    { id: "flour", quantity: 0.1, unit: "g" },
    { id: "milk", quantity: 0.1, unit: "dl" },
  ] };
  const one = list.addUp(feast, picked(["soup", 1]));
  assert.equal(item(one, "butter").amount, "0.01 tsp");
  assert.equal(item(one, "flour").amount, "0.01 g");
  // In the unit the language shows, the same amount is large enough: 0.42 ml.
  assert.equal(item(one, "milk").amount, "0.42 ml");
  assert.equal(item(list.addUp(data({ decimal_mark: ",", recipes: feast.recipes }), picked(["soup", 1])), "butter").amount, "0,01 tsp");
  for (let servings = 1; servings <= list.MAX_SERVINGS; servings += 1) {
    for (const found of list.addUp(feast, picked(["soup", servings])).sections.flatMap((section) => section.items)) {
      assert.doesNotMatch(found.amount, /^0 /, found.name + " for " + servings);
    }
  }
});

test("a number is written with at most two decimals and no trailing zero", () => {
  // RF-21. tests/test_build_site.py holds number() in tools/recipe_check.py, which the build writes by, to the same table.
  assert.ok(numbers.some(({ value }) => value === 0.625), "the table holds an exact tie");
  assert.ok(numbers.some(({ value, text }) => value > 0 && value < 0.005 && text === "0.01"), "the table holds an amount too small for two decimals");
  assert.ok(numbers.some(({ value, text }) => value === 0 && text === "0"), "the table holds zero");
  for (const { value, mark, text } of numbers) {
    assert.equal(list.number(value, mark), text, String(value));
  }
});

// A recipe page ------------------------------------------------------------------
test("a scaled amount is written as the build writes an unscaled one", () => {
  // RF-21: the language's decimal mark, at most two decimals, no trailing zero.
  assert.equal(list.scaled(2.5, 4, 8, ","), "5");
  assert.equal(list.scaled(2.5, 4, 6, ","), "3,75");
  assert.equal(list.scaled(2.5, 4, 6, "."), "3.75");
  assert.equal(list.scaled(250, 4, 5, ","), "312,5");
  assert.equal(list.scaled(1, 6, 2, ","), "0,33");
  assert.equal(list.scaled(1, 3, 99, ","), "33");
  // An exact tie goes up, also where a step of the sum has no exact form: 49 / 6 has none.
  assert.equal(list.scaled(1.25, 6, 3, "."), "0.63");
  assert.equal(list.scaled(0.75, 6, 49, "."), "6.13");
});

test("an amount scaled far down is never 0 on a recipe page", () => {
  // 0.1 tsp for 24 servings, for one: the smallest amount a page can write, not 0 (RF-21).
  assert.equal(list.scaled(0.1, 24, 1, "."), "0.01");
  assert.equal(list.scaled(0.1, 24, 1, ","), "0,01");
  assert.equal(list.scaled(0.1, 24, 2, "."), "0.01");
  for (let servings = 1; servings <= list.MAX_SERVINGS; servings += 1) {
    assert.notEqual(list.scaled(0.1, 99, servings, "."), "0", String(servings));
  }
});

test("a recipe page is scaled only at other servings than the recipe's own", () => {
  // The page shows its notice by this answer: a step and a note are written
  // for the recipe's own servings, and say other amounts than a scaled list.
  assert.equal(list.isScaled(4, 4), false);
  assert.equal(list.isScaled(4, 5), true);
  assert.equal(list.isScaled(4, 3), true);
  assert.equal(list.isScaled(1, list.MAX_SERVINGS), true);
  for (let own = 1; own <= list.MAX_SERVINGS; own += 1) {
    for (let servings = 1; servings <= list.MAX_SERVINGS; servings += 1) {
      assert.equal(list.isScaled(own, servings), own !== servings, own + " for " + servings);
    }
  }
  // The amounts go by the same answer, so the notice is there whenever one of them has changed.
  assert.equal(list.scaled(2.5, 4, 4, "."), "2.5");
  assert.notEqual(list.scaled(2.5, 4, 5, "."), "2.5");
});

test("a count is not rounded up on a recipe page", () => {
  // Three eggs for four are one and a half for two. Only a shop needs whole ones.
  assert.equal(list.scaled(3, 4, 2, ","), "1,5");
  assert.equal(list.scaled(3, 4, 6, "."), "4.5");
});

test("scaled to the recipe's own servings, an amount is what the build wrote", () => {
  for (const { value, mark, text } of numbers) {
    for (let servings = 1; servings <= list.MAX_SERVINGS; servings += 1) {
      assert.equal(list.scaled(value, servings, servings, mark), text, value + " for " + servings);
    }
  }
});

test("a small amount can vanish into a large one", () => {
  // 1 l and 1 tsp are 1.005 l, which two decimals write as 1. Close enough to shop by.
  const soup = data();
  soup.units.l = { dimension: "volume", factor: 1000, label: "l" };
  soup.recipes.soup.ingredients = [{ id: "milk", quantity: 1, unit: "l" }, { id: "milk", quantity: 1, unit: "tsp" }];
  assert.equal(item(list.addUp(soup, picked(["soup", 2])), "milk").amount, "1 l");
  assert.equal(item(list.addUp(soup, picked(["soup", 4])), "milk").amount, "2.01 l");
});

test("a recipe or an ingredient the site no longer has is skipped", () => {
  const state = list.pick(picked(["pancakes", 4]), "gone", 2);
  const less = data();
  less.recipes.pancakes.ingredients.push({ id: "unknown", quantity: 1, unit: "dl" });
  const result = list.addUp(less, state);
  assert.deepEqual(result.recipes.map((recipe) => recipe.slug), ["pancakes"]);
  assert.equal(item(result, "unknown"), null);
});

test("a name every object answers to is not a recipe, and can be an id", () => {
  // A link may name any slug of the right form, and "constructor" is one.
  // The data file is an object, which answers to that name with a function:
  // read as a recipe, it stopped the list's page for good.
  const read = list.fromFragment("#list=2&r=constructor.4,pancakes.4&t=constructor");
  const tidy = list.tidy(read.state, data());
  assert.deepEqual(tidy.recipes, [{ slug: "pancakes", servings: 4 }]);
  assert.deepEqual(tidy.ticked, []);
  assert.deepEqual(list.addUp(data(), read.state).recipes.map((recipe) => recipe.slug), ["pancakes"]);
  assert.match(list.asText(data(), read.state, "Shopping list"), /^Shopping list\nPancakes \(4\)\n/);
  // The same name is a catalogue id of the right form too (RF-2).
  const odd = data();
  odd.sections.push({ id: "constructor", name: "Building" });
  odd.ingredients.constructor = { name: "bricks", section: "constructor", staple: false };
  odd.recipes.pancakes.ingredients.push({ id: "constructor", quantity: 2, unit: "pcs" }, { id: "valueOf", quantity: 1, unit: "dl" });
  const result = list.addUp(odd, picked(["pancakes", 8]));
  assert.equal(item(result, "constructor").amount, "4 pcs");
  assert.equal(item(result, "valueOf"), null);
  assert.deepEqual(list.tidy(list.tick(picked(["pancakes", 4]), "constructor", true), odd).ticked, ["constructor"]);
});

// A chosen store ------------------------------------------------------------------
// A list with a mark of each kind: a staple and a left-off line added, an item removed, and two ticked.
function marked() {
  let state = picked(["pancakes", 4], ["soup", 2], ["bread", 4]);
  state = list.remove(list.putOn(list.putOn(state, "salt"), "oil"), "onion");
  return list.tick(list.tick(state, "milk", true), "egg", true);
}

test("with a store chosen, the items that have a shelf there come in the order of its walk", () => {
  // ADR 0020. The walk is B4, 12, 3: not the order of the labels, and not that of the store sections,
  // which would put the onion first and the flour last.
  const state = list.chooseStore(picked(["pancakes", 4], ["soup", 2]), "corner-shop");
  const result = list.addUp(stocked(), state);
  assert.deepEqual(walked(result), ["B4 wheat flour 2.65 dl", "12 onion 4 pcs", "3 butter 2 tbsp + 50 g", "3 milk 8 dl"]);
  assert.deepEqual(result.walk[0], { id: "flour", name: "wheat flour", amount: "2.65 dl", ticked: false, shelf: "B4" });
  // The items of one shelf come by name.
  assert.deepEqual(walked(list.addUp(stocked(), list.putOn(state, "salt"))),
                   ["B4 salt 1.5 tsp", "B4 wheat flour 2.65 dl", "12 onion 4 pcs", "3 butter 2 tbsp + 50 g", "3 milk 8 dl"]);
  // The list names the store, with the date its shelves were checked and where they come from.
  assert.deepEqual(result.store, { id: "corner-shop", name: "Corner Shop", checked: "2026-12-20", from: "walk" });
  assert.deepEqual(result.recipes, [{ slug: "pancakes", title: "Pancakes", servings: 4 },
                                    { slug: "soup", title: "Onion soup", servings: 2 }]);
});

test("an item with no shelf in the chosen store comes after the walk, under its store section", () => {
  // The eggs and the jam have no shelf in the first store. They are in two sections, in the order of the shop.
  const state = list.chooseStore(picked(["pancakes", 4], ["soup", 2]), "corner-shop");
  const result = list.addUp(stocked(), state);
  assert.deepEqual(shown(result), [["Dairy", ["eggs 3 pcs"]], ["Dry goods", ["jam"]]]);
  assert.equal(item(result, "egg").shelf, undefined);
  // No item is in both places, and none is lost.
  assert.deepEqual(Object.keys(items(result)).sort(), ["butter", "egg", "flour", "jam", "milk", "onion"]);
  // A store section with every item in the walk is left out, as one with nothing to buy is.
  assert.deepEqual(shown(list.addUp(stocked(), list.chooseStore(picked(["soup", 2]), "corner-shop"))), []);
  // A shelf that no item stands on leaves no gap: the walk is the items, not the shelves.
  assert.deepEqual(walked(list.addUp(stocked(), list.chooseStore(picked(["bread", 4]), "corner-shop"))), ["B4 wheat flour 5 dl"]);
});

test("another store has another walk, and other items with no shelf", () => {
  const state = list.chooseStore(picked(["pancakes", 4], ["soup", 2]), "big-market");
  const result = list.addUp(stocked(), state);
  assert.deepEqual(walked(result), ["1 eggs 3 pcs", "1 milk 8 dl", "2 onion 4 pcs", "3 jam"]);
  assert.deepEqual(shown(result), [["Dairy", ["butter 2 tbsp + 50 g"]], ["Dry goods", ["wheat flour 2.65 dl"]]]);
  // A store whose shelves are from its own site has the site's address, and the words its terms ask for.
  assert.deepEqual(result.store, { id: "big-market", name: "Big Market", checked: "2026-11-02", from: "site",
                                   address: "https://example.test/big-market/", credit: "Shelves: Big Market." });
  // The words are asked for by some terms only.
  const plain = stocked();
  delete plain.stores[1].credit;
  assert.deepEqual(list.addUp(plain, state).store, { id: "big-market", name: "Big Market", checked: "2026-11-02", from: "site",
                                                     address: "https://example.test/big-market/" });
});

test("with no store chosen the list is the same, whether or not the data file has stores", () => {
  // ADR 0020: a reader who chooses no store notices nothing.
  for (const state of [picked(["pancakes", 4], ["soup", 2]), marked(), picked(["bread", 8]), list.empty()]) {
    const without = list.addUp(data(), state);
    const result = list.addUp(stocked(), state);
    assert.equal(state.store, null);
    assert.deepEqual(result.sections, without.sections);
    assert.deepEqual(result.off, without.off);
    assert.deepEqual(result.recipes, without.recipes);
    assert.equal(list.asText(stocked(), state, "Shopping list"), list.asText(data(), state, "Shopping list"));
    // No store, and no walk: every item is under its store section.
    for (const found of [result, without]) {
      assert.equal(found.store, null);
      assert.deepEqual(found.walk, []);
    }
    assert.deepEqual(list.addUp(stocked({ stores: [] }), state), without);
  }
  assert.deepEqual(shown(list.addUp(stocked(), picked(["pancakes", 4], ["soup", 2]))), [
    ["Fruit and vegetables", ["onion 4 pcs"]],
    ["Dairy", ["butter 2 tbsp + 50 g", "eggs 3 pcs", "milk 8 dl"]],
    ["Dry goods", ["jam", "wheat flour 2.65 dl"]],
  ]);
});

test("a store chosen and then none gives the list as before", () => {
  const before = marked();
  const chosen = list.chooseStore(before, "corner-shop");
  assert.equal(chosen.store, "corner-shop");
  assert.equal(before.store, null, "a change leaves the list it was given alone");
  assert.deepEqual(list.chooseStore(chosen, null), before);
  assert.deepEqual(list.chooseStore(chosen, ""), before);
  assert.deepEqual(list.addUp(stocked(), list.chooseStore(chosen, null)), list.addUp(stocked(), before));
  // Another store takes the first one's place.
  assert.equal(list.chooseStore(chosen, "big-market").store, "big-market");
  // Only an id is a store: nothing else is ever stored or put in a link.
  for (const odd of ["Corner Shop", "<b>", 7, undefined, {}, ["corner-shop"]]) {
    assert.equal(list.chooseStore(chosen, odd).store, null, String(odd));
  }
  // Every other change keeps the store.
  let state = list.pick(chosen, "pancakes", 8);
  state = list.tick(list.remove(list.putOn(list.drop(state, "soup"), "jam"), "butter"), "flour", true);
  assert.equal(state.store, "corner-shop");
  // An emptied list is a new one, with no store.
  assert.equal(list.empty().store, null);
});

test("nothing but the order and the shelves changes with the store", () => {
  // ADR 0020: the amounts, what is ticked, what is removed, what the reader added and what is left off
  // are by ingredient, and the same with any store and with none.
  const none = list.addUp(stocked(), marked());
  assert.deepEqual(items(none), {
    flour: { name: "wheat flour", amount: "7.65 dl", ticked: false },
    milk: { name: "milk", amount: "8 dl", ticked: true },
    egg: { name: "eggs", amount: "3 pcs", ticked: true },
    butter: { name: "butter", amount: "2 tbsp + 50 g", ticked: false },
    salt: { name: "salt", amount: "3 tsp", ticked: false },
    jam: { name: "jam", amount: "", ticked: false },
    oil: { name: "olive oil", amount: "1.3 dl", ticked: false },
  });
  assert.deepEqual(under(none), [["tomato", "8 pcs"], ["garlic", "2 pcs"], ["jam", ""], ["onion", "4 pcs"], ["seeds", "1 tbsp"]]);
  for (const store of ["corner-shop", "big-market"]) {
    const state = list.chooseStore(marked(), store);
    const result = list.addUp(stocked(), state);
    assert.notEqual(result.walk.length, 0, store);
    assert.deepEqual(items(result), items(none), store);
    // What is left off stays under the list, and shows no shelf: it is not to be bought yet.
    assert.deepEqual(result.off, none.off, store);
    assert.deepEqual(result.recipes, none.recipes, store);
    // The marks are the list's own, and tidying keeps each of them.
    const tidy = list.tidy(state, stocked());
    assert.deepEqual([tidy.added, tidy.removed, tidy.ticked], [["salt", "oil"], ["onion"], ["milk", "egg"]], store);
    assert.equal(tidy.store, store);
  }
  // A ticked item stays where it stands in the walk, and one the reader adds takes its place there.
  const walk = list.addUp(stocked(), list.chooseStore(marked(), "corner-shop")).walk;
  assert.deepEqual(walk.map((found) => [found.shelf, found.id, found.ticked]),
                   [["B4", "salt", false], ["B4", "flour", false], ["3", "butter", false], ["3", "milk", true]]);
  // A removed item leaves the walk, and comes back to its shelf when it is put on again.
  assert.deepEqual(walked(list.addUp(stocked(), list.putOn(list.chooseStore(marked(), "corner-shop"), "onion"))).slice(2, 3), ["12 onion 4 pcs"]);
});

test("a store the site no longer has is dropped, and nothing else is lost", () => {
  // ADR 0020: the list opens with no store chosen.
  const state = list.chooseStore(marked(), "old-shop");
  const tidy = list.tidy(state, stocked());
  assert.equal(tidy.store, null);
  assert.deepEqual(tidy, list.tidy(marked(), stocked()));
  assert.deepEqual([tidy.recipes.length, tidy.added, tidy.removed, tidy.ticked], [3, ["salt", "oil"], ["onion"], ["milk", "egg"]]);
  // A store the site has stays.
  assert.equal(list.tidy(list.chooseStore(marked(), "big-market"), stocked()).store, "big-market");
  // A site with no store, and a data file from before there were any, have none to keep.
  assert.equal(list.tidy(list.chooseStore(marked(), "corner-shop"), stocked({ stores: [] })).store, null);
  assert.equal(list.tidy(list.chooseStore(marked(), "corner-shop"), data()).store, null);
  // A list with no recipe keeps a store the site has, and loses one it lacks.
  assert.equal(list.tidy(list.chooseStore(list.empty(), "corner-shop"), stocked()).store, "corner-shop");
  assert.equal(list.tidy(list.chooseStore(list.empty(), "old-shop"), stocked()).store, null);
  // Not yet tidied, such a list adds up as one with no store chosen.
  const result = list.addUp(stocked(), state);
  assert.equal(result.store, null);
  assert.deepEqual(result, list.addUp(stocked(), marked()));
  assert.equal(list.asText(stocked(), state, "Shopping list"), list.asText(stocked(), marked(), "Shopping list"));
});

test("a name every object answers to is not a store, and has no shelf", () => {
  // A link may name any id of the right form as its store, and "constructor" is one.
  const read = list.fromFragment("#list=3&r=pancakes.4&w=constructor");
  assert.equal(read.state.store, "constructor");
  assert.equal(list.tidy(read.state, stocked()).store, null);
  assert.equal(list.tidy(read.state, data()).store, null);
  assert.equal(list.addUp(stocked(), read.state).store, null);
  assert.deepEqual(list.addUp(stocked(), read.state), list.addUp(stocked(), picked(["pancakes", 4])));
  assert.match(list.asText(stocked(), read.state, "Shopping list"), /^Shopping list\nPancakes \(4\)\n\nDairy\n/);
  assert.equal(list.linkAnswer(stocked(), picked(["pancakes", 4]), read.state), "take");
  // The same name is a catalogue id of the right form (RF-2). A store's shelves answer to it with a
  // function, which is no shelf.
  const odd = stocked();
  odd.ingredients.constructor = { name: "bricks", section: "pantry", staple: false };
  odd.recipes.pancakes.ingredients.push({ id: "constructor", quantity: 2, unit: "pcs" });
  const result = list.addUp(odd, list.chooseStore(picked(["pancakes", 4]), "corner-shop"));
  assert.deepEqual(walked(result), ["B4 wheat flour 2.5 dl", "3 butter 2 tbsp", "3 milk 6 dl"]);
  assert.deepEqual(shown(result), [["Dairy", ["eggs 3 pcs"]], ["Dry goods", ["bricks 2 pcs", "jam"]]]);
});

test("an item whose shelf the walk does not list is shown under its store section", () => {
  // The recipe check refuses such a store (RF-38). The list still loses no item to it.
  const odd = stocked();
  odd.stores[0].shelves.milk = "99";
  odd.stores[0].shelves.butter = 3;
  const result = list.addUp(odd, list.chooseStore(picked(["pancakes", 4], ["soup", 2]), "corner-shop"));
  assert.deepEqual(walked(result), ["B4 wheat flour 2.65 dl", "12 onion 4 pcs"]);
  assert.deepEqual(shown(result), [["Dairy", ["butter 2 tbsp + 50 g", "eggs 3 pcs", "milk 8 dl"]], ["Dry goods", ["jam"]]]);
});

// Changing the list ----------------------------------------------------------------
test("picking, changing the servings and dropping a recipe", () => {
  let state = list.pick(list.empty(), "pancakes", 4);
  assert.equal(list.servingsOf(state, "pancakes"), 4);
  assert.equal(list.servingsOf(state, "soup"), null);
  state = list.pick(state, "soup", 2);
  // Picking a recipe again changes its servings and keeps its place.
  state = list.pick(state, "pancakes", 8);
  assert.deepEqual(state.recipes, [{ slug: "pancakes", servings: 8 }, { slug: "soup", servings: 2 }]);
  state = list.drop(state, "pancakes");
  assert.deepEqual(state.recipes, [{ slug: "soup", servings: 2 }]);
  assert.equal(list.isEmpty(state), false);
  assert.equal(list.isEmpty(list.drop(state, "soup")), true);
});

test("servings stay a whole number from 1 to the largest allowed", () => {
  assert.equal(list.servingsOf(list.pick(list.empty(), "soup", 0), "soup"), 1);
  assert.equal(list.servingsOf(list.pick(list.empty(), "soup", 2.4), "soup"), 2);
  assert.equal(list.servingsOf(list.pick(list.empty(), "soup", 1000), "soup"), list.MAX_SERVINGS);
  assert.deepEqual([0, 1, 2.4, 99, 100, NaN].map(list.wholeServings), [1, 1, 2, 99, 99, 1]);
});

test("a change returns a new list and leaves the old one as it was", () => {
  const before = picked(["pancakes", 4]);
  const copy = JSON.parse(JSON.stringify(before));
  list.remove(list.tick(list.putOn(list.pick(before, "soup", 2), "salt"), "egg", true), "milk");
  assert.deepEqual(before, copy);
});

test("tidying drops what the list no longer holds", () => {
  let state = picked(["pancakes", 4], ["soup", 2], ["gone", 3]);
  state = list.tick(list.remove(list.putOn(state, "salt"), "onion"), "egg", true);
  state = list.putOn(state, "jam"); // neither a staple nor left off, so there is nothing to remember
  const tidy = list.tidy(list.drop(state, "soup"), data());
  assert.deepEqual(tidy.recipes, [{ slug: "pancakes", servings: 4 }]);
  // The onion was only in the soup. The salt and the eggs are in the pancakes too.
  assert.deepEqual([tidy.added, tidy.removed, tidy.ticked], [["salt"], [], ["egg"]]);
  assert.equal(list.same(list.tidy(tidy, data()), tidy), true);
});

test("tidying keeps what the reader added while a picked recipe leaves a line of it off", () => {
  let state = picked(["pancakes", 4], ["bread", 4]);
  for (const id of ["garlic", "oil", "jam", "flour", "salt"]) {
    state = list.putOn(state, id);
  }
  // The flour is needed in both recipes, so adding it changed nothing. The jam is left off in the bread.
  assert.deepEqual(list.tidy(state, data()).added, ["garlic", "oil", "jam", "salt"]);
  // Without the bread no line of the garlic, the oil or the jam is left off. The salt is a staple.
  assert.deepEqual(list.tidy(list.drop(state, "bread"), data()).added, ["salt"]);
  // So the cross beside the jam of the pancakes removes it, and does not take back an addition that added nothing.
  const tidy = list.tidy(list.drop(state, "bread"), data());
  assert.equal(item(list.addUp(data(), list.remove(tidy, "jam")), "jam"), null);
});

// The stored list --------------------------------------------------------------------
test("the stored list carries its version and reads back the same", () => {
  let state = picked(["pancakes", 6], ["soup", 2]);
  state = list.tick(list.remove(list.putOn(state, "salt"), "milk"), "egg", true);
  const text = list.stringify(state);
  assert.equal(JSON.parse(text).v, list.VERSION);
  assert.deepEqual(list.parse(text), state);
  assert.deepEqual(JSON.parse(text), {
    v: 3, recipes: [{ slug: "pancakes", servings: 6 }, { slug: "soup", servings: 2 }],
    added: ["salt"], removed: ["milk"], ticked: ["egg"], store: null,
  });
});

test("the stored list holds the chosen store, and reads back the same", () => {
  let state = picked(["pancakes", 6], ["soup", 2]);
  state = list.chooseStore(list.tick(list.remove(list.putOn(state, "salt"), "milk"), "egg", true), "corner-shop");
  const text = list.stringify(state);
  assert.equal(list.VERSION, 3);
  assert.deepEqual(JSON.parse(text), {
    v: 3, recipes: [{ slug: "pancakes", servings: 6 }, { slug: "soup", servings: 2 }],
    added: ["salt"], removed: ["milk"], ticked: ["egg"], store: "corner-shop",
  });
  assert.deepEqual(list.parse(text), state);
  assert.equal(list.parse(text).store, "corner-shop");
  // A list with no recipe keeps its store too: the reader chose it for the next list.
  assert.deepEqual(list.parse(list.stringify(list.chooseStore(list.empty(), "big-market"))), list.chooseStore(list.empty(), "big-market"));
  // A store in any other form than an id's is dropped, and the rest of the list is read.
  for (const store of ['"Corner Shop"', '"<b>"', '""', "7", "true", '["corner-shop"]', '{"id":"corner-shop"}']) {
    const odd = '{"v":3,"recipes":[{"slug":"soup","servings":2}],"ticked":["onion"],"store":' + store + "}";
    assert.deepEqual(list.parse(odd), list.tick(picked(["soup", 2]), "onion", true), store);
  }
  // A list with no store key is one with no store chosen.
  assert.equal(list.parse('{"v":3,"recipes":[{"slug":"soup","servings":2}]}').store, null);
});

test("a list stored by version 2 is still there, with no store chosen", () => {
  const stored = '{"v":2,"recipes":[{"slug":"pancakes","servings":6},{"slug":"bread","servings":4}],' +
                 '"added":["salt","oil"],"removed":["milk"],"ticked":["egg"]}';
  let state = picked(["pancakes", 6], ["bread", 4]);
  state = list.tick(list.remove(list.putOn(list.putOn(state, "salt"), "oil"), "milk"), "egg", true);
  assert.deepEqual(list.parse(stored), state);
  assert.equal(list.parse(stored).store, null);
  // It is written back as the current version.
  assert.equal(JSON.parse(list.stringify(list.parse(stored))).v, 3);
  assert.deepEqual(list.parse(list.stringify(list.parse(stored))), state);
  // Version 2 had no store. A key of that name in such a list is not read, as "added" is not in one of version 1.
  assert.equal(list.parse('{"v":2,"recipes":[{"slug":"soup","servings":2}],"store":"corner-shop"}').store, null);
  assert.equal(list.parse('{"v":1,"recipes":[{"slug":"soup","servings":2}],"store":"corner-shop"}').store, null);
});

test("a list stored by version 1 is still there", () => {
  // Version 1 kept the staples the reader added under "staples". They are what the reader added.
  const stored = '{"v":1,"recipes":[{"slug":"pancakes","servings":6},{"slug":"bread","servings":4}],' +
                 '"staples":["salt"],"removed":["milk"],"ticked":["egg","tomato"]}';
  let state = picked(["pancakes", 6], ["bread", 4]);
  state = list.tick(list.tick(list.remove(list.putOn(state, "salt"), "milk"), "egg", true), "tomato", true);
  assert.deepEqual(list.parse(stored), state);
  assert.equal(list.parse(stored).store, null);
  // It is written back as the current version.
  assert.equal(JSON.parse(list.stringify(list.parse(stored))).v, list.VERSION);
  assert.deepEqual(list.parse(list.stringify(list.parse(stored))), state);
  // A line that is now left off was on the list then. Its tick is kept for when the reader adds it.
  const result = list.addUp(data(), list.tidy(list.parse(stored), data()));
  assert.equal(item(result, "tomato"), null);
  assert.equal(item(list.addUp(data(), list.putOn(list.parse(stored), "tomato")), "tomato").ticked, true);
  assert.equal(item(result, "salt").amount, "2.25 tsp");
  // Each version has its own name for what the reader added, and the other's is not read.
  assert.deepEqual(list.parse('{"v":1,"recipes":[{"slug":"soup","servings":2}],"added":["salt"]}').added, []);
  assert.deepEqual(list.parse('{"v":2,"recipes":[{"slug":"soup","servings":2}],"staples":["salt"]}').added, []);
});

test("a stored list that can't be read is an empty list", () => {
  const cases = [null, "", "{", "[]", "7", '{"v":4,"recipes":[{"slug":"soup","servings":2}]}',
                 '{"v":0,"recipes":[{"slug":"soup","servings":2}]}', '{"v":"2","recipes":[{"slug":"soup","servings":2}]}',
                 '{"v":"3","recipes":[{"slug":"soup","servings":2}]}', '{"v":3.5,"recipes":[{"slug":"soup","servings":2}]}',
                 '{"recipes":[{"slug":"soup","servings":2}]}', '{"v":1,"recipes":"soup"}', '{"v":2,"recipes":"soup"}',
                 '{"v":3,"recipes":"soup","store":"corner-shop"}'];
  for (const text of cases) {
    assert.deepEqual(list.parse(text), list.empty(), String(text));
  }
  // One bad entry does not lose the rest.
  const text = '{"v":3,"recipes":[{"slug":"soup","servings":2},{"slug":"Not A Slug","servings":2},' +
               '{"slug":"pancakes","servings":"many"},{"slug":"soup","servings":5}],"ticked":["egg",7,"egg","<b>"]}';
  assert.deepEqual(list.parse(text), { v: 3, recipes: [{ slug: "soup", servings: 2 }], added: [], removed: [],
                                       ticked: ["egg"], store: null });
});

// The link ---------------------------------------------------------------------------
test("a link carries the whole list, with its version", () => {
  let state = picked(["pancakes", 6], ["soup", 2]);
  state = list.tick(list.remove(list.putOn(state, "salt"), "milk"), "egg", true);
  const fragment = list.toFragment(state);
  assert.equal(fragment, "list=3&r=pancakes.6,soup.2&a=salt&x=milk&t=egg");
  assert.deepEqual(list.fromFragment("#" + fragment), { state });
  assert.deepEqual(list.fromFragment(fragment), { state });
  // What is empty is left out.
  assert.equal(list.toFragment(picked(["soup", 2])), "list=3&r=soup.2");
  assert.deepEqual(list.fromFragment("#list=3&r=soup.2"), { state: picked(["soup", 2]) });
  // What the reader added of the lines that are left off travels with the list.
  const bread = list.putOn(list.putOn(picked(["bread", 4]), "oil"), "garlic");
  assert.equal(list.toFragment(bread), "list=3&r=bread.4&a=garlic,oil");
  assert.equal(list.same(list.fromFragment(list.toFragment(bread)).state, bread), true);
});

test("a link carries the chosen store", () => {
  let state = picked(["pancakes", 6], ["soup", 2]);
  state = list.chooseStore(list.tick(list.remove(list.putOn(state, "salt"), "milk"), "egg", true), "corner-shop");
  const fragment = list.toFragment(state);
  // w is the store: s was the staples of version 1.
  assert.equal(fragment, "list=3&r=pancakes.6,soup.2&w=corner-shop&a=salt&x=milk&t=egg");
  assert.deepEqual(list.fromFragment("#" + fragment), { state });
  assert.equal(list.fromFragment(fragment).state.store, "corner-shop");
  assert.equal(list.toFragment(list.chooseStore(picked(["soup", 2]), "big-market")), "list=3&r=soup.2&w=big-market");
  // With none chosen the key is left out, as every key with nothing to hold is.
  assert.equal(list.toFragment(list.chooseStore(state, null)), "list=3&r=pancakes.6,soup.2&a=salt&x=milk&t=egg");
  assert.equal(list.fromFragment("#list=3&r=soup.2").state.store, null);
  // A link names one store, by an id.
  for (const store of ["", "Corner%20Shop", "corner-shop,big-market", "<b>", "corner-shop-", "%"]) {
    assert.deepEqual(list.fromFragment("#list=3&r=soup.2&w=" + store), { error: "format" }, store);
  }
  assert.deepEqual(list.fromFragment("#list=3&r=soup.2&w=corner-shop&w=big-market"), { error: "format" });
});

test("a link made by version 2 still opens its list, with no store chosen", () => {
  let state = picked(["pancakes", 6], ["soup", 2]);
  state = list.tick(list.remove(list.putOn(state, "salt"), "milk"), "egg", true);
  assert.deepEqual(list.fromFragment("#list=2&r=pancakes.6,soup.2&a=salt&x=milk&t=egg"), { state });
  assert.equal(list.fromFragment("#list=2&r=pancakes.6,soup.2&a=salt&x=milk&t=egg").state.store, null);
  assert.deepEqual(list.fromFragment("#list=2&r=soup.2"), { state: picked(["soup", 2]) });
  assert.deepEqual(list.fromFragment("#list=2"), { state: list.empty() });
  // The list it opens is written as the current version from then on.
  assert.equal(list.toFragment(list.fromFragment("#list=2&r=soup.2&a=salt").state), "list=3&r=soup.2&a=salt");
  // Neither earlier version has the store's key: a link of one that holds it was changed.
  assert.deepEqual(list.fromFragment("#list=2&r=soup.2&w=corner-shop"), { error: "format" });
  assert.deepEqual(list.fromFragment("#list=1&r=soup.2&w=corner-shop"), { error: "format" });
  // Each version keeps its own key for what the reader added.
  assert.deepEqual(list.fromFragment("#list=2&r=soup.2&s=salt"), { error: "format" });
  assert.deepEqual(list.fromFragment("#list=3&r=soup.2&s=salt"), { error: "format" });
});

test("a link made by version 1 still opens its list", () => {
  // Version 1 wrote the staples the reader added as s. They are what the reader added.
  let state = picked(["pancakes", 6], ["soup", 2]);
  state = list.tick(list.remove(list.putOn(state, "salt"), "milk"), "egg", true);
  assert.deepEqual(list.fromFragment("#list=1&r=pancakes.6,soup.2&s=salt&x=milk&t=egg"), { state });
  assert.deepEqual(list.fromFragment("#list=1&r=soup.2"), { state: picked(["soup", 2]) });
  assert.deepEqual(list.fromFragment("#list=1"), { state: list.empty() });
  assert.equal(list.fromFragment("#list=1&r=soup.2&s=salt").state.store, null);
  // The list it opens is written as the current version from then on.
  assert.equal(list.toFragment(list.fromFragment("#list=1&r=soup.2&s=salt").state), "list=3&r=soup.2&a=salt");
  // Each version has its own key for what the reader added. The other's is a link that was changed.
  assert.deepEqual(list.fromFragment("#list=1&r=soup.2&a=salt"), { error: "format" });
  assert.deepEqual(list.fromFragment("#list=2&r=soup.2&s=salt"), { error: "format" });
  // What a version-1 link can't hold is refused as before.
  assert.deepEqual(list.fromFragment("#list=1&r=soup"), { error: "format" });
});

test("a link survives what a messaging app does to it", () => {
  // Commas and dots written as escapes.
  assert.deepEqual(list.fromFragment("#list=3&r=pancakes%2E6%2Csoup.2&t=egg"),
                   { state: list.tick(picked(["pancakes", 6], ["soup", 2]), "egg", true) });
});

test("a fragment that is not a list is left alone", () => {
  for (const fragment of ["", "#", "#content", "#ingredients-heading", "#r=soup.2"]) {
    assert.equal(list.fromFragment(fragment), null, fragment);
  }
});

test("a link made by another version is refused, not misread", () => {
  assert.deepEqual(list.fromFragment("#list=4&r=soup.2"), { error: "version" });
  assert.deepEqual(list.fromFragment("#list=4&r=soup.2&w=corner-shop"), { error: "version" });
  assert.deepEqual(list.fromFragment("#list=30&r=soup.2"), { error: "version" });
  assert.deepEqual(list.fromFragment("#list=0&r=soup.2"), { error: "version" });
  assert.deepEqual(list.fromFragment("#list=02&r=soup.2"), { error: "version" });
  assert.deepEqual(list.fromFragment("#list=03&r=soup.2"), { error: "version" });
  assert.deepEqual(list.fromFragment("#list=&r=soup.2"), { error: "version" });
});

test("a link that is cut short or changed is refused", () => {
  const cases = ["#list=3&r=soup", "#list=3&r=soup.", "#list=3&r=soup.0", "#list=3&r=soup.2.5", "#list=3&r=Soup.2",
                 "#list=3&r=soup.2,", "#list=3&r=soup.2&t=egg,,milk", "#list=3&r=soup.2&q=1", "#list=3&r=soup.2&r=soup.3",
                 "#list=3&r=soup.2,soup.3", "#list=3&r=soup.2&t=<b>", "#list=3&r=soup.100", "#list=3&list=1&r=soup.2",
                 "#list=3&list=2&r=soup.2",
                 "#list=3&r=soup.2&t=%"];
  for (const fragment of cases) {
    assert.deepEqual(list.fromFragment(fragment), { error: "format" }, fragment);
  }
  // A link cut between two entries is a shorter list. Nothing in it shows that an entry is gone.
  assert.deepEqual(list.fromFragment("#list=3&r=soup.2,pancakes.4&t=egg".slice(0, 16)), { state: picked(["soup", 2]) });
  // So is a link cut inside an entry, when what is left has the form of one.
  assert.deepEqual(list.fromFragment("#list=3&r=soup.12".slice(0, 16)), { state: picked(["soup", 1]) });
  assert.deepEqual(list.fromFragment("#list=3&r=soup.2&t=egg".slice(0, 21)), { state: list.tick(picked(["soup", 2]), "eg", true) });
  assert.deepEqual(list.tidy(list.tick(picked(["soup", 2]), "eg", true), data()).ticked, []);
  // A link to an empty list is a list all the same.
  assert.deepEqual(list.fromFragment("#list=3"), { state: list.empty() });
});

test("two lists are the same whatever order their items were ticked in", () => {
  const a = list.tick(list.tick(picked(["pancakes", 4]), "egg", true), "milk", true);
  const b = list.tick(list.tick(picked(["pancakes", 4]), "milk", true), "egg", true);
  assert.equal(list.same(a, b), true);
  assert.equal(list.same(a, list.tick(a, "egg", false)), false);
  assert.equal(list.same(a, list.pick(a, "pancakes", 5)), false);
});

// What a page does with a link's list: "empty", "take" or "ask".
function answer(fragment, state) {
  return list.linkAnswer(data(), state, list.fromFragment(fragment).state);
}

test("a link that holds no list never replaces a reader's list, and asks nothing", () => {
  const mine = list.tick(picked(["pancakes", 4]), "egg", true);
  for (const state of [mine, list.empty()]) {
    assert.equal(answer("#list=3", state), "empty");
    // Ids alone are no list: nothing is bought without a recipe.
    assert.equal(answer("#list=3&a=salt&t=egg", state), "empty");
  }
  // Nothing was decided on the reader's list itself.
  assert.deepEqual(mine, list.tick(picked(["pancakes", 4]), "egg", true));
});

test("a link whose only recipe the site no longer has holds no list", () => {
  for (const state of [picked(["pancakes", 4]), list.empty()]) {
    assert.equal(answer("#list=3&r=borscht.4", state), "empty");
    assert.equal(answer("#list=3&r=borscht.4,constructor.2&t=egg", state), "empty");
  }
});

test("a link with one recipe the site still has is a list", () => {
  // A reader with a list of their own chooses, and one without gets the link's.
  assert.equal(answer("#list=3&r=borscht.4,soup.2", picked(["pancakes", 4])), "ask");
  assert.equal(answer("#list=3&r=borscht.4,soup.2", list.empty()), "take");
  // A reader whose own recipes are all gone has no list to lose.
  assert.equal(answer("#list=3&r=soup.2", picked(["borscht", 4])), "take");
  // The same list is no choice. What neither list holds any longer does not tell them apart.
  assert.equal(answer("#list=3&r=soup.2", picked(["soup", 2])), "take");
  assert.equal(answer("#list=3&r=borscht.4,soup.2&t=eg", picked(["soup", 2])), "take");
  assert.equal(answer("#list=3&r=soup.3", picked(["soup", 2])), "ask");
});

test("two lists that differ only by their store are two lists", () => {
  const mine = list.tick(picked(["pancakes", 4]), "egg", true);
  assert.equal(list.same(mine, list.chooseStore(mine, "corner-shop")), false);
  assert.equal(list.same(list.chooseStore(mine, "corner-shop"), list.chooseStore(mine, "big-market")), false);
  assert.equal(list.same(list.chooseStore(mine, "corner-shop"), list.chooseStore(list.tick(picked(["pancakes", 4]), "egg", true), "corner-shop")), true);
  assert.equal(list.same(list.chooseStore(list.chooseStore(mine, "corner-shop"), null), mine), true);
});

test("a link with another store than the reader's asks which list to keep", () => {
  const stores = stocked();
  const linked = (fragment) => list.fromFragment(fragment).state;
  const mine = picked(["soup", 2]);
  // The store is part of the list: a link gives a copy of all of it.
  assert.equal(list.linkAnswer(stores, mine, linked("#list=3&r=soup.2&w=corner-shop")), "ask");
  assert.equal(list.linkAnswer(stores, list.chooseStore(mine, "corner-shop"), linked("#list=3&r=soup.2")), "ask");
  assert.equal(list.linkAnswer(stores, list.chooseStore(mine, "corner-shop"), linked("#list=3&r=soup.2&w=big-market")), "ask");
  assert.equal(list.linkAnswer(stores, list.chooseStore(mine, "corner-shop"), linked("#list=3&r=soup.2&w=corner-shop")), "take");
  assert.equal(list.linkAnswer(stores, list.empty(), linked("#list=3&r=soup.2&w=corner-shop")), "take");
  // A link of an earlier version has no store, so it is the same list only for a reader with none.
  assert.equal(list.linkAnswer(stores, mine, linked("#list=2&r=soup.2")), "take");
  assert.equal(list.linkAnswer(stores, list.chooseStore(mine, "corner-shop"), linked("#list=2&r=soup.2")), "ask");
  // A store the site no longer has decides nothing, in the link or in the reader's list (ADR 0020).
  assert.equal(list.linkAnswer(stores, mine, linked("#list=3&r=soup.2&w=old-shop")), "take");
  assert.equal(list.linkAnswer(stores, list.chooseStore(mine, "old-shop"), linked("#list=3&r=soup.2")), "take");
  assert.equal(list.linkAnswer(stores, list.chooseStore(mine, "old-shop"), linked("#list=3&r=soup.2&w=other-old-shop")), "take");
  assert.equal(list.linkAnswer(data(), mine, linked("#list=3&r=soup.2&w=corner-shop")), "take");
  // A store alone is no list: nothing is bought without a recipe.
  assert.equal(list.linkAnswer(stores, mine, linked("#list=3&w=corner-shop")), "empty");
  assert.equal(list.linkAnswer(stores, list.empty(), linked("#list=3&r=borscht.4&w=corner-shop")), "empty");
  // A reader with a store and no recipe has no list to lose.
  assert.equal(list.linkAnswer(stores, list.chooseStore(list.empty(), "big-market"), linked("#list=3&r=soup.2")), "take");
});

// The list as text ---------------------------------------------------------------------
test("the list as text names the recipes and what is left to buy, by section", () => {
  let state = picked(["pancakes", 4], ["soup", 2]);
  state = list.tick(list.remove(state, "jam"), "egg", true);
  assert.equal(list.asText(data(), state, "Shopping list"), [
    "Shopping list",
    "Pancakes (4)",
    "Onion soup (2)",
    "",
    "Fruit and vegetables",
    "- Onion 4 pcs",
    "",
    "Dairy",
    "- Butter 2 tbsp + 50 g",
    "- Milk 8 dl",
    "",
    "Dry goods",
    "- Wheat flour 2.65 dl",
    "",
  ].join("\n"));
  assert.equal(list.asText(data(), list.empty(), "Shopping list"), "Shopping list\n");
});

test("the list as text holds what is on the list, and nothing that is left off", () => {
  const state = list.putOn(picked(["bread", 4]), "garlic");
  assert.equal(list.asText(data(), state, "Shopping list"), [
    "Shopping list",
    "Flatbread (4)",
    "",
    "Fruit and vegetables",
    "- Garlic cloves 2 pcs",
    "",
    "Dry goods",
    "- Olive oil 2 tbsp",
    "- Wheat flour 5 dl",
    "",
  ].join("\n"));
});

test("the list as text follows the chosen store: its name, the walk with the shelves, then the rest by section", () => {
  // ADR 0020: the text is what the page shows, without what is ticked.
  let state = list.putOn(picked(["pancakes", 4], ["soup", 2], ["bread", 4]), "garlic");
  state = list.chooseStore(list.tick(list.tick(state, "milk", true), "jam", true), "corner-shop");
  assert.equal(list.asText(stocked(), state, "Shopping list"), [
    "Shopping list",
    "Pancakes (4)",
    "Onion soup (2)",
    "Flatbread (4)",
    "",
    "Corner Shop",
    "- B4: Wheat flour 7.65 dl",
    "- 12: Onion 4 pcs",
    "- 3: Butter 2 tbsp + 50 g",
    "",
    "Fruit and vegetables",
    "- Garlic cloves 2 pcs",
    "",
    "Dairy",
    "- Eggs 3 pcs",
    "",
    "Dry goods",
    "- Olive oil 2 tbsp",
    "",
  ].join("\n"));
  // Another store, another text for the same list.
  assert.equal(list.asText(stocked(), list.chooseStore(state, "big-market"), "Shopping list"), [
    "Shopping list",
    "Pancakes (4)",
    "Onion soup (2)",
    "Flatbread (4)",
    "",
    "Big Market",
    "- 1: Eggs 3 pcs",
    "- 2: Onion 4 pcs",
    "",
    "Fruit and vegetables",
    "- Garlic cloves 2 pcs",
    "",
    "Dairy",
    "- Butter 2 tbsp + 50 g",
    "",
    "Dry goods",
    "- Olive oil 2 tbsp",
    "- Wheat flour 7.65 dl",
    "",
  ].join("\n"));
  // With nothing left to buy in the walk, the store's name heads nothing and is left out.
  const done = list.tick(list.chooseStore(picked(["bread", 4]), "corner-shop"), "flour", true);
  assert.equal(list.asText(stocked(), done, "Shopping list"), "Shopping list\nFlatbread (4)\n\nDry goods\n- Olive oil 2 tbsp\n");
  assert.equal(list.asText(stocked(), list.chooseStore(list.empty(), "corner-shop"), "Shopping list"), "Shopping list\n");
});

// The day a store's shelves were checked -------------------------------------------
test("the day a store was checked is written in the page's language, with the month in letters", () => {
  // In numbers alone, English writes the month first: 3/4/2026 is the fourth of March there, and the
  // third of April to most of the site's readers.
  assert.equal(list.dateText("2026-03-04", "en"), "Mar 4, 2026");
  for (const language of ["sv", "fi", "en", "ru"]) {
    const text = list.dateText("2026-12-20", language);
    assert.match(text, /20/, language);
    assert.match(text, /2026/, language);
    assert.notEqual(text, list.dateText("2026-12-20", language === "sv" ? "ru" : "sv"), language);
  }
});

test("the day a store was checked is the same day in every time zone", () => {
  // 2026-12-20 is read as midnight in UTC. Written in the reader's own zone, it would be the 19th
  // anywhere west of Greenwich.
  const zone = process.env.TZ;
  try {
    for (const place of ["Pacific/Honolulu", "America/Los_Angeles", "Europe/Helsinki", "Pacific/Kiritimati"]) {
      process.env.TZ = place;
      assert.equal(list.dateText("2026-12-20", "en"), "Dec 20, 2026", place);
      assert.equal(list.dateText("2026-01-01", "en"), "Jan 1, 2026", place);
    }
  } finally {
    if (zone === undefined) {
      delete process.env.TZ;
    } else {
      process.env.TZ = zone;
    }
  }
});

test("a day that can't be read is written as the data file has it", () => {
  // The recipe check holds a store's date (RF-35). A page still never shows "Invalid Date".
  for (const text of ["soon", "2026-13-40", "", "20/12/2026", "2026-12-20T10:00:00Z"]) {
    assert.equal(list.dateText(text, "en"), text);
  }
  assert.equal(list.dateText(undefined, "en"), "");
  // A language the browser does not know is no reason to stop the page.
  assert.equal(list.dateText("2026-12-20", "not a language"), "2026-12-20");
});

// The estimate on a recipe page ----------------------------------------------------
test("a figure is written as the build writes it", () => {
  // tests/test_build_site.py holds figure() in tools/build_site.py to the same table: a recipe page shows
  // the figures of both, the build's for one serving and the script's for the whole recipe.
  assert.ok(figures.some(({ whole }) => whole), "the table holds an energy");
  assert.ok(figures.some(({ value, whole }) => value === 0.25 && !whole), "the table holds an exact tie");
  assert.ok(figures.some(({ value }) => value === 12.5), "the table holds an exact tie from 10 up");
  assert.ok(figures.some(({ value, text }) => value === 9.96 && text === "10"), "the table holds a figure that is rounded up to 10");
  assert.ok(figures.some(({ value, text }) => value === 1.45 && text === "1.4"), "the table holds a float just under a tie");
  assert.ok(figures.some(({ value, text }) => value > 0 && text === "0"), "the table holds a trace");
  assert.deepEqual([...new Set(figures.map(({ mark }) => mark))].sort(), [",", "."]);
  for (const { value, mark, whole, text } of figures) {
    assert.equal(list.figure(value, mark, Boolean(whole)), text, JSON.stringify({ value, whole }));
  }
});

test("a scaled figure is written as the build writes an unscaled one", () => {
  // Energy is a whole number. Any other figure is one from 10 up, and has one decimal below 10.
  assert.equal(list.scaledFigure(2662.704, 4, 8, ",", true), "5325");
  assert.equal(list.scaledFigure(2662.704, 4, 1, ".", true), "666");
  assert.equal(list.scaledFigure(39.42624, 4, 6, ",", false), "59");
  assert.equal(list.scaledFigure(39.42624, 4, 1, ",", false), "9,9");
  assert.equal(list.scaledFigure(39.42624, 4, 1, ".", false), "9.9");
  assert.equal(list.scaledFigure(1.28328, 4, 6, ",", false), "1,9");
  assert.equal(list.scaledFigure(4.158, 4, 99, ".", false), "103");
  // A figure may cross 10 either way, and it loses or gains its decimal there.
  assert.equal(list.scaledFigure(8, 4, 5, ".", false), "10");
  assert.equal(list.scaledFigure(12, 4, 3, ",", false), "9");
  assert.equal(list.scaledFigure(13, 4, 3, ",", false), "9,8");
  // An exact tie goes up: 37.5, 12.5 and 0.25. The product comes first, because 3 / 6 times 25 would do
  // as well, and 49 / 6 has no exact form: 0.75 for 49 is 6.125.
  assert.equal(list.scaledFigure(25, 4, 6, ".", false), "38");
  assert.equal(list.scaledFigure(25, 6, 3, ",", true), "13");
  assert.equal(list.scaledFigure(0.5, 6, 3, ".", false), "0.3");
  assert.equal(list.scaledFigure(0.75, 6, 49, ".", false), "6.1");
  // A trace is 0: a figure is not an amount a cook measures out, which is never written as 0.
  assert.equal(list.scaledFigure(0.1, 24, 1, ".", false), "0");
  assert.equal(list.scaled(0.1, 24, 1, "."), "0.01");
});

test("scaled to the recipe's own servings, a figure is what the build wrote", () => {
  // The page keeps the build's figures until a reader sets other servings, and gets them back at the recipe's own.
  for (const { value, mark, whole, text } of figures) {
    for (let servings = 1; servings <= list.MAX_SERVINGS; servings += 1) {
      assert.equal(list.scaledFigure(value, servings, servings, mark, Boolean(whole)), text, value + " for " + servings);
    }
  }
  assert.notEqual(list.scaledFigure(2662.704, 4, 5, ".", true), list.scaledFigure(2662.704, 4, 4, ".", true));
});
