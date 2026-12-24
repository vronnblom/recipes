// Tests of site/static/shopping-list.js, the module that adds up a shopping
// list, follows the walk of a chosen store (ADR 0020), and reads and writes
// the list's stored form and its link (ADR 0008).
// Run with Node's own test runner, which installs nothing:
//     node --test tests/js/*.test.js
//
// The cases are not here. Each rule has a table of cases in tests/, which
// the application's tests in Kotlin read too once it has the rule, so that the
// two implementations are held to the same cases (ADR 0021). This file reads each table and runs
// the script on it. It keeps only what tests JavaScript itself: a name that
// every object answers to, a value of a type that no table can hold, and
// the time zone of the machine. docs/components/shopping-list.md says what
// each table holds.
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");

const list = require("../../site/static/shopping-list.js");
// Numbers and how a page writes them. The build script's tests read the same table.
const numbers = require("../numbers.json");
// Figures of energy and of nutrients and how a page writes them. The build script's tests read this table too.
const figures = require("../figures.json");
const scaledAmounts = require("../scaled-amounts.json");
const scaledFigures = require("../scaled-figures.json");
const files = require("../list-data.json");
const changes = require("../list-changes.json");
const addedUp = require("../list-added-up.json");
const tidied = require("../list-tidied.json");
const stored = require("../list-stored.json");
const links = require("../list-links.json");
const linkAnswers = require("../list-link-answers.json");
const asText = require("../list-as-text.json");
const storeDates = require("../store-dates.json");

function fresh(value) {
  return JSON.parse(JSON.stringify(value));
}

// "but" laid over a data file: an object is merged key by key, and any
// other value takes the place of the old one.
function merged(base, but) {
  const plain = (value) => value !== null && typeof value === "object" && !Array.isArray(value);
  if (!plain(base) || !plain(but)) {
    return fresh(but);
  }
  const result = fresh(base);
  for (const [key, value] of Object.entries(but)) {
    result[key] = key in result ? merged(result[key], value) : fresh(value);
  }
  return result;
}

// A data file of tests/list-data.json, as tools/build_site.py writes one.
// A file with "like" is the file of that name with the changes of "but".
function data(name) {
  assert.ok(Object.hasOwn(files, name), "tests/list-data.json has no data file " + name);
  const file = files[name];
  if (!Object.hasOwn(file, "like")) {
    return fresh(file);
  }
  assert.deepEqual(Object.keys(file), ["like", "but"], name);
  return merged(data(file.like), file.but);
}

// A row must hold the keys its test reads and no other: a key that no test
// reads would be a case that nothing holds.
function holds(row, keys, where) {
  assert.deepEqual(Object.keys(row).sort(), keys.slice().sort(), where + ": " + JSON.stringify(row).slice(0, 120));
}

// The rows of a table, or of one part of it. An empty table holds nothing.
function rows(table, keys, where) {
  assert.ok(Array.isArray(table) && table.length > 0, where + " has no row");
  table.forEach((row) => holds(row, keys, where));
  return table;
}

// One test for each case of a table. A case's name says what it shows.
function cases(table, keys, where, run) {
  const names = new Set();
  for (const row of rows(table, ["name", ...keys], where)) {
    assert.equal(names.has(row.name), false, where + " has two cases called " + row.name);
    names.add(row.name);
    test(where + ": " + row.name, () => {
      const before = fresh(row);
      run(row);
      // A change returns a new list and leaves the one it was given alone.
      assert.deepEqual(row, before, "the case itself was changed");
    });
  }
}

// The parts of a table are the ones this file reads.
function parts(table, names, where) {
  assert.deepEqual(Object.keys(table).sort(), names.slice().sort(), where);
}

const LIST = ["v", "recipes", "added", "removed", "ticked", "store"];

// A list in a table is written whole, as the stored list holds it.
function whole(state, where) {
  assert.deepEqual(Object.keys(state), LIST, where);
  assert.equal(state.v, list.VERSION, where);
  return fresh(state);
}

// How a number and a figure are written ---------------------------------------------
test("tests/numbers.json: a number is written with at most two decimals and no trailing zero", () => {
  // RF-21. tests/test_build_site.py holds number() in tools/recipe_check.py, which the build writes by, to the same table.
  assert.ok(numbers.some(({ value }) => value === 0.625), "the table holds an exact tie");
  assert.ok(numbers.some(({ value, text }) => value > 0 && value < 0.005 && text === "0.01"), "the table holds an amount too small for two decimals");
  assert.ok(numbers.some(({ value, text }) => value === 0 && text === "0"), "the table holds zero");
  for (const { value, mark, text } of rows(numbers, ["value", "mark", "text"], "tests/numbers.json")) {
    assert.equal(list.number(value, mark), text, String(value));
  }
});

test("tests/numbers.json: scaled to the recipe's own servings, an amount is what the build wrote", () => {
  for (const { value, mark, text } of numbers) {
    for (let servings = 1; servings <= list.MAX_SERVINGS; servings += 1) {
      assert.equal(list.scaled(value, servings, servings, mark), text, value + " for " + servings);
    }
  }
});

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
  assert.ok(figures.length > 0, "tests/figures.json has no row");
  for (const row of figures) {
    // "whole" is there for an energy only.
    holds(row, Object.hasOwn(row, "whole") ? ["value", "mark", "whole", "text"] : ["value", "mark", "text"], "tests/figures.json");
    assert.equal(list.figure(row.value, row.mark, Boolean(row.whole)), row.text, JSON.stringify(row));
  }
});

test("tests/figures.json: scaled to the recipe's own servings, a figure is what the build wrote", () => {
  // The page keeps the build's figures until a reader sets other servings, and gets them back at the recipe's own.
  for (const { value, mark, whole, text } of figures) {
    for (let servings = 1; servings <= list.MAX_SERVINGS; servings += 1) {
      assert.equal(list.scaledFigure(value, servings, servings, mark, Boolean(whole)), text, value + " for " + servings);
    }
  }
});

// A recipe page at other servings ---------------------------------------------------
test("tests/scaled-amounts.json: a scaled amount is written as the build writes an unscaled one", () => {
  // RF-21: the language's decimal mark, at most two decimals, no trailing zero, and never 0. A count is
  // not rounded up as on the list: half an egg matters to a cook.
  const table = rows(scaledAmounts, ["quantity", "own", "servings", "mark", "text", "scaled"], "tests/scaled-amounts.json");
  assert.ok(table.some((row) => !row.scaled && list.number(row.quantity * row.servings / row.own, row.mark) !== row.text),
            "the table holds an amount that the arithmetic would change at the recipe's own servings");
  assert.ok(table.some((row) => row.scaled && row.text.replace(",", ".") === "0.01"), "the table holds an amount scaled far down");
  for (const row of table) {
    assert.equal(list.scaled(row.quantity, row.own, row.servings, row.mark), row.text, JSON.stringify(row));
    // The page shows its notice by this answer, and the amounts go by it too.
    assert.equal(list.isScaled(row.own, row.servings), row.scaled, JSON.stringify(row));
  }
});

test("tests/scaled-figures.json: a scaled figure is written as the build writes an unscaled one", () => {
  // Energy is a whole number. Any other figure is one from 10 up, and has one decimal below 10. A trace is 0.
  const table = rows(scaledFigures, ["value", "own", "servings", "mark", "whole", "text"], "tests/scaled-figures.json");
  assert.ok(table.some((row) => row.own === row.servings && list.figure(row.value * row.servings / row.own, row.mark, row.whole) !== row.text),
            "the table holds a figure that the arithmetic would change at the recipe's own servings");
  for (const row of table) {
    assert.equal(list.scaledFigure(row.value, row.own, row.servings, row.mark, row.whole), row.text, JSON.stringify(row));
  }
});

// Changing the list -------------------------------------------------------------------
// "do" holds the changes in order, each as a function's name and what it is given after the list.
const CHANGES = ["pick", "drop", "tick", "remove", "putOn", "chooseStore"];
cases(changes, ["list", "do", "gives", "empty"], "tests/list-changes.json", (row) => {
  let state = whole(row.list, "list");
  assert.ok(row.do.length > 0, "the case changes nothing");
  for (const [what, ...given] of row.do) {
    assert.ok(CHANGES.includes(what), what + " is no change");
    const before = fresh(state);
    const next = list[what](state, ...given);
    assert.deepEqual(state, before, what + " changed the list it was given");
    state = next;
  }
  assert.deepEqual(state, whole(row.gives, "gives"));
  assert.equal(list.isEmpty(state), row.empty);
  for (const recipe of row.gives.recipes) {
    assert.equal(list.servingsOf(state, recipe.slug), recipe.servings);
  }
  assert.equal(list.servingsOf(state, "no-such-recipe"), null);
});

test("every change is in tests/list-changes.json", () => {
  const done = new Set(changes.flatMap((row) => row.do.map(([what]) => what)));
  assert.deepEqual([...done].sort(), CHANGES.slice().sort());
});

// Adding up, and a chosen store ---------------------------------------------------------
cases(addedUp, ["data", "list", "gives"], "tests/list-added-up.json", (row) => {
  assert.deepEqual(list.addUp(data(row.data), whole(row.list, "list")), row.gives);
});

test("tests/list-added-up.json holds names in each site language, with the letters that have an order of their own", () => {
  // The order of the names is the browser's for the page's language, and a capital is too. Another
  // implementation has its own rules for both, so the cases hold what the two could differ on.
  const languages = new Set(addedUp.map((row) => data(row.data).language));
  assert.deepEqual([...languages].sort(), ["en", "fi", "ru", "sv"]);
  const first = new Set();
  for (const row of addedUp) {
    const result = row.gives;
    for (const item of [...result.walk, ...result.off, ...result.sections.flatMap((section) => section.items)]) {
      first.add(item.name.charAt(0));
    }
  }
  for (const letter of ["å", "ä", "ö", "ё", "й"]) {
    assert.ok(first.has(letter), "no name starts with " + letter);
    assert.ok(asText.capital.some((row) => row.as_written.charAt(0) === letter), "no capital of " + letter);
  }
});

// Tidying ---------------------------------------------------------------------------------
cases(tidied, ["data", "list", "gives"], "tests/list-tidied.json", (row) => {
  const tidy = list.tidy(whole(row.list, "list"), data(row.data));
  assert.deepEqual(tidy, whole(row.gives, "gives"));
  // A tidy list stays as it is.
  assert.deepEqual(list.tidy(tidy, data(row.data)), tidy);
});

// The stored list ---------------------------------------------------------------------------
parts(stored, ["new", "written", "read"], "tests/list-stored.json");

test("tests/list-stored.json, new: a new list has no recipe and no store", () => {
  assert.deepEqual(list.empty(), whole(stored.new, "new"));
  assert.equal(list.isEmpty(list.empty()), true);
});

cases(stored.written, ["list", "stored"], "tests/list-stored.json, written", (row) => {
  const text = list.stringify(whole(row.list, "list"));
  assert.deepEqual(JSON.parse(text), row.stored);
  assert.equal(row.stored.v, list.VERSION);
  // What is written reads back as the list that was stored: the same list, but for a store in no form of an id's.
  assert.deepEqual(list.parse(text), whole(row.stored, "stored"));
});

cases(stored.read, ["text", "gives"], "tests/list-stored.json, read", (row) => {
  // "text" is what the storage holds: null where nothing is stored.
  assert.ok(row.text === null || typeof row.text === "string");
  const state = list.parse(row.text);
  assert.deepEqual(state, whole(row.gives, "gives"));
  // It is written back as the current version, and reads back the same.
  assert.deepEqual(list.parse(list.stringify(state)), state);
});

test("tests/list-stored.json, read, holds a list of each version", () => {
  const versions = new Set(stored.read.map((row) => {
    try {
      return JSON.parse(row.text).v;
    } catch (error) {
      return undefined;
    }
  }));
  for (let version = 1; version <= list.VERSION + 1; version += 1) {
    assert.ok(versions.has(version), "no list of version " + version);
  }
});

// The link ----------------------------------------------------------------------------------
parts(links, ["written", "read", "refused", "no_list", "same"], "tests/list-links.json");

cases(links.written, ["list", "fragment"], "tests/list-links.json, written", (row) => {
  const state = whole(row.list, "list");
  assert.equal(list.toFragment(state), row.fragment);
  // The link reads back as the same list, with or without its #.
  for (const fragment of [row.fragment, "#" + row.fragment]) {
    assert.equal(list.same(list.fromFragment(fragment).state, state), true, fragment);
  }
});

cases(links.read, ["fragment", "list"], "tests/list-links.json, read", (row) => {
  assert.deepEqual(list.fromFragment(row.fragment), { state: whole(row.list, "list") });
});

test("tests/list-links.json, refused: a link of another version, or one that is cut short or changed, is refused and not misread", () => {
  const errors = new Set();
  for (const row of rows(links.refused, ["fragment", "error"], "tests/list-links.json, refused")) {
    assert.deepEqual(list.fromFragment(row.fragment), { error: row.error }, row.fragment);
    errors.add(row.error);
  }
  assert.deepEqual([...errors].sort(), ["format", "version"]);
});

test("tests/list-links.json, no_list: a fragment that is not a list is left alone", () => {
  assert.ok(links.no_list.length > 0);
  for (const fragment of links.no_list) {
    assert.equal(typeof fragment, "string");
    assert.equal(list.fromFragment(fragment), null, fragment);
  }
});

test("tests/list-links.json holds a link of each version", () => {
  const read = (row) => /(?:^|[#&])list=([^&]*)/.exec(row.fragment)[1];
  for (let version = 1; version <= list.VERSION; version += 1) {
    assert.ok(links.read.some((row) => read(row) === String(version)), "no link of version " + version + " is read");
    assert.ok(links.refused.some((row) => read(row) === String(version)), "no link of version " + version + " is refused");
  }
  assert.ok(links.refused.some((row) => read(row) === String(list.VERSION + 1)), "no link of the next version is refused");
});

cases(links.same, ["lists", "same"], "tests/list-links.json, same", (row) => {
  assert.equal(row.lists.length, 2);
  const [a, b] = row.lists.map((state) => whole(state, "lists"));
  assert.equal(list.same(a, b), row.same);
  assert.equal(list.same(b, a), row.same);
});

// What a page does with a link's list: "empty", "take" or "ask" ---------------------------------
cases(linkAnswers, ["data", "mine", "linked", "answer"], "tests/list-link-answers.json", (row) => {
  assert.equal(list.linkAnswer(data(row.data), whole(row.mine, "mine"), whole(row.linked, "linked")), row.answer);
});

test("tests/list-link-answers.json holds each answer", () => {
  assert.deepEqual([...new Set(linkAnswers.map((row) => row.answer))].sort(), ["ask", "empty", "take"]);
});

// The list as text --------------------------------------------------------------------------------
parts(asText, ["capital", "text"], "tests/list-as-text.json");

test("tests/list-as-text.json, capital: a name at the head of a line gets a capital", () => {
  // A catalogue name is written in lower case: "as_written" is the name as the data file has it.
  for (const row of rows(asText.capital, ["as_written", "language", "text"], "tests/list-as-text.json, capital")) {
    assert.equal(list.capital(row.as_written, row.language), row.text, row.as_written);
  }
});

cases(asText.text, ["data", "list", "title", "lines"], "tests/list-as-text.json, text", (row) => {
  // The text is its lines with a line feed between them. The last line is empty: the text ends with a line feed.
  assert.equal(row.lines[row.lines.length - 1], "");
  assert.equal(list.asText(data(row.data), whole(row.list, "list"), row.title), row.lines.join("\n"));
});

// The day a store's shelves were checked -------------------------------------------------------
test("tests/store-dates.json: the day a store was checked is written in the page's language, and text that is no day as it is", () => {
  const table = rows(storeDates, ["checked", "language", "text"], "tests/store-dates.json");
  for (const row of table) {
    assert.equal(list.dateText(row.checked, row.language), row.text, row.checked + " in " + row.language);
  }
  // Every month in every site language, and a day that is none.
  for (const language of ["sv", "fi", "en", "ru"]) {
    const months = new Set(table.filter((row) => row.language === language && row.text !== row.checked).map((row) => row.checked.slice(5, 7)));
    assert.equal(months.size, 12, language);
  }
  assert.ok(table.some((row) => row.text === row.checked), "the table holds text that is no day");
});

// What tests JavaScript itself ------------------------------------------------------------------
test("a name every object answers to is not a recipe, and can be an id", () => {
  // A link may name any slug of the right form, and "constructor" is one.
  // The data file is an object, which answers to that name with a function:
  // read as a recipe, it stopped the list's page for good.
  const read = list.fromFragment("#list=2&r=constructor.4,pancakes.4&t=constructor");
  const tidy = list.tidy(read.state, data("en"));
  assert.deepEqual(tidy.recipes, [{ slug: "pancakes", servings: 4 }]);
  assert.deepEqual(tidy.ticked, []);
  assert.deepEqual(list.addUp(data("en"), read.state).recipes.map((recipe) => recipe.slug), ["pancakes"]);
  assert.match(list.asText(data("en"), read.state, "Shopping list"), /^Shopping list\nPancakes \(4\)\n/);
  assert.equal(list.linkAnswer(data("en"), list.empty(), list.fromFragment("#list=3&r=constructor.2").state), "empty");
  // The same name is a catalogue id of the right form too (RF-2).
  const odd = data("en");
  odd.sections.push({ id: "constructor", name: "Building" });
  odd.ingredients.constructor = { name: "bricks", section: "constructor", staple: false };
  odd.recipes.pancakes.ingredients.push({ id: "constructor", quantity: 2, unit: "pcs" }, { id: "valueOf", quantity: 1, unit: "dl" });
  const eight = list.pick(list.empty(), "pancakes", 8);
  const result = list.addUp(odd, eight);
  const bricks = result.sections.find((section) => section.id === "constructor").items;
  assert.deepEqual(bricks, [{ id: "constructor", name: "bricks", amount: "4 pcs", ticked: false }]);
  assert.equal(result.sections.flatMap((section) => section.items).some((item) => item.id === "valueOf"), false);
  assert.deepEqual(list.tidy(list.tick(eight, "constructor", true), odd).ticked, ["constructor"]);
});

test("a name every object answers to is not a store, and has no shelf", () => {
  // A link may name any id of the right form as its store, and "constructor" is one.
  const four = list.pick(list.empty(), "pancakes", 4);
  const read = list.fromFragment("#list=3&r=pancakes.4&w=constructor");
  assert.equal(read.state.store, "constructor");
  assert.equal(list.tidy(read.state, data("stocked")).store, null);
  assert.equal(list.tidy(read.state, data("en")).store, null);
  assert.equal(list.addUp(data("stocked"), read.state).store, null);
  assert.deepEqual(list.addUp(data("stocked"), read.state), list.addUp(data("stocked"), four));
  assert.match(list.asText(data("stocked"), read.state, "Shopping list"), /^Shopping list\nPancakes \(4\)\n\nDairy\n/);
  assert.equal(list.linkAnswer(data("stocked"), four, read.state), "take");
  // The same name is a catalogue id of the right form (RF-2). A store's shelves answer to it with a
  // function, which is no shelf.
  const odd = data("stocked");
  odd.ingredients.constructor = { name: "bricks", section: "pantry", staple: false };
  odd.recipes.pancakes.ingredients.push({ id: "constructor", quantity: 2, unit: "pcs" });
  const result = list.addUp(odd, list.chooseStore(four, "corner-shop"));
  assert.deepEqual(result.walk.map((item) => item.shelf + " " + item.name), ["B4 wheat flour", "3 butter", "3 milk"]);
  assert.deepEqual(result.sections.map((section) => [section.name, section.items.map((item) => item.name)]),
                   [["Dairy", ["eggs"]], ["Dry goods", ["bricks", "jam"]]]);
});

test("a store or servings of a type that no table can hold", () => {
  // A table holds what JSON writes. The page hands over what a control holds, and a link or the storage
  // may hold anything.
  const chosen = list.chooseStore(list.pick(list.empty(), "soup", 2), "corner-shop");
  for (const odd of [7, undefined, {}, ["corner-shop"], true, NaN]) {
    assert.equal(list.chooseStore(chosen, odd).store, null, String(odd));
  }
  assert.deepEqual([NaN, undefined, null, "", "many", "4", "2.4", Infinity, -Infinity].map(list.wholeServings),
                   [1, 1, 1, 1, 1, 4, 2, 99, 1]);
  assert.equal(list.dateText(undefined, "en"), "");
  assert.equal(list.dateText(20261220, "en"), "");
  // A language the browser does not know is no reason to stop the page.
  assert.equal(list.dateText("2026-12-20", "not a language"), "2026-12-20");
});

test("the day a store was checked is the same day in every time zone", () => {
  // 2026-12-20 is read as midnight in UTC. Written in the reader's own zone, it would be the 19th
  // anywhere west of Greenwich.
  const zone = process.env.TZ;
  try {
    for (const place of ["Pacific/Honolulu", "America/Los_Angeles", "Europe/Helsinki", "Pacific/Kiritimati"]) {
      process.env.TZ = place;
      for (const row of storeDates) {
        assert.equal(list.dateText(row.checked, row.language), row.text, row.checked + " in " + place);
      }
    }
  } finally {
    if (zone === undefined) {
      delete process.env.TZ;
    } else {
      process.env.TZ = zone;
    }
  }
});
