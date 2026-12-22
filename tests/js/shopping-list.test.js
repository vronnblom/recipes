// Tests of site/static/shopping-list.js, the module that adds up a shopping
// list and reads and writes its stored form and its link (ADR 0008).
// Run with Node's own test runner, which installs nothing:
//     node --test tests/js/*.test.js
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");

const list = require("../../site/static/shopping-list.js");
// Numbers and how a page writes them. The build script's tests read the same table.
const numbers = require("../numbers.json");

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
    },
  }, changes);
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
  // One recipe scaled and the other not, as D-5 asks.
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
  const read = list.fromFragment("#list=1&r=constructor.4,pancakes.4&t=constructor");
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
  state = list.putOn(state, "jam"); // not a staple, so there is nothing to remember
  const tidy = list.tidy(list.drop(state, "soup"), data());
  assert.deepEqual(tidy.recipes, [{ slug: "pancakes", servings: 4 }]);
  // The onion was only in the soup. The salt and the eggs are in the pancakes too.
  assert.deepEqual([tidy.staples, tidy.removed, tidy.ticked], [["salt"], [], ["egg"]]);
  assert.equal(list.same(list.tidy(tidy, data()), tidy), true);
});

// The stored list --------------------------------------------------------------------
test("the stored list carries its version and reads back the same", () => {
  let state = picked(["pancakes", 6], ["soup", 2]);
  state = list.tick(list.remove(list.putOn(state, "salt"), "milk"), "egg", true);
  const text = list.stringify(state);
  assert.equal(JSON.parse(text).v, list.VERSION);
  assert.deepEqual(list.parse(text), state);
  assert.deepEqual(JSON.parse(text), {
    v: 1, recipes: [{ slug: "pancakes", servings: 6 }, { slug: "soup", servings: 2 }],
    staples: ["salt"], removed: ["milk"], ticked: ["egg"],
  });
});

test("a stored list that can't be read is an empty list", () => {
  const cases = [null, "", "{", "[]", "7", '{"v":2,"recipes":[{"slug":"soup","servings":2}]}',
                 '{"recipes":[{"slug":"soup","servings":2}]}', '{"v":1,"recipes":"soup"}'];
  for (const text of cases) {
    assert.deepEqual(list.parse(text), list.empty(), String(text));
  }
  // One bad entry does not lose the rest.
  const text = '{"v":1,"recipes":[{"slug":"soup","servings":2},{"slug":"Not A Slug","servings":2},' +
               '{"slug":"pancakes","servings":"many"},{"slug":"soup","servings":5}],"ticked":["egg",7,"egg","<b>"]}';
  assert.deepEqual(list.parse(text), { v: 1, recipes: [{ slug: "soup", servings: 2 }], staples: [], removed: [],
                                       ticked: ["egg"] });
});

// The link ---------------------------------------------------------------------------
test("a link carries the whole list, with its version", () => {
  let state = picked(["pancakes", 6], ["soup", 2]);
  state = list.tick(list.remove(list.putOn(state, "salt"), "milk"), "egg", true);
  const fragment = list.toFragment(state);
  assert.equal(fragment, "list=1&r=pancakes.6,soup.2&s=salt&x=milk&t=egg");
  assert.deepEqual(list.fromFragment("#" + fragment), { state });
  assert.deepEqual(list.fromFragment(fragment), { state });
  // What is empty is left out.
  assert.equal(list.toFragment(picked(["soup", 2])), "list=1&r=soup.2");
  assert.deepEqual(list.fromFragment("#list=1&r=soup.2"), { state: picked(["soup", 2]) });
});

test("a link survives what a messaging app does to it", () => {
  // Commas and dots written as escapes.
  assert.deepEqual(list.fromFragment("#list=1&r=pancakes%2E6%2Csoup.2&t=egg"),
                   { state: list.tick(picked(["pancakes", 6], ["soup", 2]), "egg", true) });
});

test("a fragment that is not a list is left alone", () => {
  for (const fragment of ["", "#", "#content", "#ingredients-heading", "#r=soup.2"]) {
    assert.equal(list.fromFragment(fragment), null, fragment);
  }
});

test("a link made by another version is refused, not misread", () => {
  assert.deepEqual(list.fromFragment("#list=2&r=soup.2"), { error: "version" });
  assert.deepEqual(list.fromFragment("#list=0&r=soup.2"), { error: "version" });
  assert.deepEqual(list.fromFragment("#list=&r=soup.2"), { error: "version" });
});

test("a link that is cut short or changed is refused", () => {
  const cases = ["#list=1&r=soup", "#list=1&r=soup.", "#list=1&r=soup.0", "#list=1&r=soup.2.5", "#list=1&r=Soup.2",
                 "#list=1&r=soup.2,", "#list=1&r=soup.2&t=egg,,milk", "#list=1&r=soup.2&q=1", "#list=1&r=soup.2&r=soup.3",
                 "#list=1&r=soup.2,soup.3", "#list=1&r=soup.2&t=<b>", "#list=1&r=soup.100", "#list=1&list=1&r=soup.2",
                 "#list=1&r=soup.2&t=%"];
  for (const fragment of cases) {
    assert.deepEqual(list.fromFragment(fragment), { error: "format" }, fragment);
  }
  // A link cut between two entries is a shorter list. Nothing in it shows that an entry is gone.
  assert.deepEqual(list.fromFragment("#list=1&r=soup.2,pancakes.4&t=egg".slice(0, 16)), { state: picked(["soup", 2]) });
  // So is a link cut inside an entry, when what is left has the form of one.
  assert.deepEqual(list.fromFragment("#list=1&r=soup.12".slice(0, 16)), { state: picked(["soup", 1]) });
  assert.deepEqual(list.fromFragment("#list=1&r=soup.2&t=egg".slice(0, 21)), { state: list.tick(picked(["soup", 2]), "eg", true) });
  assert.deepEqual(list.tidy(list.tick(picked(["soup", 2]), "eg", true), data()).ticked, []);
  // A link to an empty list is a list all the same.
  assert.deepEqual(list.fromFragment("#list=1"), { state: list.empty() });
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
    assert.equal(answer("#list=1", state), "empty");
    // Ids alone are no list: nothing is bought without a recipe.
    assert.equal(answer("#list=1&s=salt&t=egg", state), "empty");
  }
  // Nothing was decided on the reader's list itself.
  assert.deepEqual(mine, list.tick(picked(["pancakes", 4]), "egg", true));
});

test("a link whose only recipe the site no longer has holds no list", () => {
  for (const state of [picked(["pancakes", 4]), list.empty()]) {
    assert.equal(answer("#list=1&r=borscht.4", state), "empty");
    assert.equal(answer("#list=1&r=borscht.4,constructor.2&t=egg", state), "empty");
  }
});

test("a link with one recipe the site still has is a list", () => {
  // A reader with a list of their own chooses, and one without gets the link's.
  assert.equal(answer("#list=1&r=borscht.4,soup.2", picked(["pancakes", 4])), "ask");
  assert.equal(answer("#list=1&r=borscht.4,soup.2", list.empty()), "take");
  // A reader whose own recipes are all gone has no list to lose.
  assert.equal(answer("#list=1&r=soup.2", picked(["borscht", 4])), "take");
  // The same list is no choice. What neither list holds any longer does not tell them apart.
  assert.equal(answer("#list=1&r=soup.2", picked(["soup", 2])), "take");
  assert.equal(answer("#list=1&r=borscht.4,soup.2&t=eg", picked(["soup", 2])), "take");
  assert.equal(answer("#list=1&r=soup.3", picked(["soup", 2])), "ask");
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
