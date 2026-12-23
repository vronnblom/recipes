// The shopping list, without the page: what a list is, how its amounts are
// added up from the data file the build writes, how it follows the walk of
// a chosen store (ADR 0020), and how it is stored, put in a link and written
// as text (ADR 0008), how an amount on a recipe page and a figure of its
// estimate are scaled, and how the day a store's shelves were checked is
// written. Nothing here touches the document or the browser's storage, so
// Node can test all of it: tests/js/.
// shopping-list-page.js is the part that shows the list and listens to clicks.
//
// The stored list and the link each carry VERSION. Raise it when either
// changes shape, and say here what the new version does with an old one.
//
// Version 2 reads version 1. Version 1 kept the staples the reader added, as
// "staples" in the stored list and as s in a link. Version 2 keeps every
// ingredient the reader added, as "added" and as a: a staple, or one that a
// recipe says the cook may do without (ADR 0016). A staple the reader added
// is one of these, so a version-1 list reads as the same list.
//
// Version 3 reads versions 1 and 2. It adds the store the reader chose, as
// "store" in the stored list and as w in a link (ADR 0020). Neither earlier
// version has one, so a list of theirs reads as the same list with no store
// chosen. A link of version 1 or 2 that holds w is refused as a changed
// link, and "store" in a stored list of theirs is not read.
(function (root, factory) {
  "use strict";
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.ShoppingList = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var VERSION = 3;
  // The versions whose stored list and link this one reads.
  var READ = [1, 2, VERSION];
  var STORAGE_KEY = "recipes.list";
  var MAX_SERVINGS = 99;
  // The form of a slug and of a catalogue id (RF-2, RF-8). Nothing else is
  // read from a link or from storage, so neither can carry markup.
  var ID = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
  // The lists of ingredient ids in a list, each with its key in a link.
  var ID_LISTS = [["added", "a"], ["removed", "x"], ["ticked", "t"]];
  // What version 1 called the first of them. It has no other difference.
  var ADDED_V1 = ["staples", "s"];
  // The chosen store's key in a link, from version 3 on. s is version 1's.
  var STORE_KEY = "w";

  function empty() {
    return { v: VERSION, recipes: [], added: [], removed: [], ticked: [], store: null };
  }

  // A store is named by its catalogue id, and null is none. Anything else
  // is none too, so no other text reaches storage or a link.
  function storeId(value) {
    return typeof value === "string" && ID.test(value) ? value : null;
  }

  function copy(state) {
    return {
      v: VERSION,
      recipes: state.recipes.map(function (recipe) {
        return { slug: recipe.slug, servings: recipe.servings };
      }),
      added: state.added.slice(),
      removed: state.removed.slice(),
      ticked: state.ticked.slice(),
      store: storeId(state.store),
    };
  }

  // Servings are a whole number from 1 to MAX_SERVINGS, whatever is asked for.
  function wholeServings(value) {
    var servings = Math.round(Number(value));
    if (!(servings >= 1)) {
      return 1;
    }
    return Math.min(servings, MAX_SERVINGS);
  }

  // What a table holds under a key of its own. A slug or an id is read from
  // a link, and "constructor" has the form of one: every object answers to
  // that name, so a plain table[key] would take a function for a recipe.
  function own(table, key) {
    return Object.prototype.hasOwnProperty.call(table, key) ? table[key] : undefined;
  }

  function without(ids, id) {
    return ids.filter(function (other) {
      return other !== id;
    });
  }

  function withId(ids, id) {
    return ids.indexOf(id) === -1 ? ids.concat([id]) : ids;
  }

  // Changes. Each returns a new list and leaves the one it was given alone.
  function servingsOf(state, slug) {
    for (var i = 0; i < state.recipes.length; i += 1) {
      if (state.recipes[i].slug === slug) {
        return state.recipes[i].servings;
      }
    }
    return null;
  }

  function pick(state, slug, servings) {
    var next = copy(state);
    var entry = { slug: slug, servings: wholeServings(servings) };
    for (var i = 0; i < next.recipes.length; i += 1) {
      if (next.recipes[i].slug === slug) {
        next.recipes[i] = entry;
        return next;
      }
    }
    next.recipes.push(entry);
    return next;
  }

  function drop(state, slug) {
    var next = copy(state);
    next.recipes = next.recipes.filter(function (recipe) {
      return recipe.slug !== slug;
    });
    return next;
  }

  function tick(state, id, on) {
    var next = copy(state);
    next.ticked = on ? withId(next.ticked, id) : without(next.ticked, id);
    return next;
  }

  // The cross beside an item. It first takes back what the reader added: a
  // staple, or the lines a recipe leaves off, goes back under the list, and
  // what the recipes need of the ingredient stays. Only then does it remove
  // the ingredient, all of it. tidy() keeps "added" to the ids that add
  // something, so the cross never seems to do nothing.
  function remove(state, id) {
    var next = copy(state);
    if (next.added.indexOf(id) !== -1) {
      next.added = without(next.added, id);
    } else {
      next.removed = withId(next.removed, id);
    }
    return next;
  }

  // Puts an ingredient on the list, all of it: a staple, one with lines that
  // are left off, or one the reader removed. tidy() forgets the id again when
  // the ingredient turns out to be none of the first two.
  function putOn(state, id) {
    var next = copy(state);
    next.removed = without(next.removed, id);
    next.added = withId(next.added, id);
    return next;
  }

  // Chooses the store the list follows, by its id (ADR 0020). null, or
  // anything that is no id, chooses none.
  function chooseStore(state, id) {
    var next = copy(state);
    next.store = storeId(id);
    return next;
  }

  // A list with no recipe has nothing to buy, whatever store it names.
  function isEmpty(state) {
    return state.recipes.length === 0;
  }

  // Adding up ------------------------------------------------------------------
  // A quantity as a page shows it: at most two decimals, no trailing zeros
  // (RF-21). number() in tools/recipe_check.py writes the same for the build,
  // and a recipe page shows both. tests/numbers.json holds the two together.
  function number(value, mark) {
    var text = value.toFixed(2);
    if (value > 0 && Number(text) === 0) {
      // A recipe scaled far down still needs a little of this. A page never
      // says 0 of it: it writes the smallest amount two decimals hold.
      text = "0.01";
    }
    return text.replace(/\.?0+$/, "").replace(".", mark);
  }

  // Whether a recipe page shows other servings than the recipe's own. Then its
  // amounts and the whole recipe's figures are scaled, and its steps and notes
  // are not: they are texts, with the amounts they were written with. The
  // page says so by this answer.
  function isScaled(own, servings) {
    return servings !== own;
  }

  // A quantity on a recipe page, for other servings than the recipe's own.
  // A count is not rounded up as amountText() does: half an egg matters to a cook.
  function scaled(quantity, own, servings, mark) {
    // For its own servings the quantity is left alone, so the page keeps what
    // the build wrote. The product comes first, because 49 / 6 has no exact form.
    return number(isScaled(own, servings) ? quantity * servings / own : quantity, mark);
  }

  // A figure of energy or of a nutrient as a recipe page shows it: energy as
  // a whole number, any other figure as a whole number from 10 up, and with
  // one decimal below 10. figure() in tools/build_site.py writes the same for
  // the build, and a recipe page shows both. tests/figures.json holds the two
  // together. A trace is 0: a figure is not an amount a cook measures out.
  function figure(value, mark, whole) {
    // toFixed() rounds the number the float holds, and an exact tie goes up,
    // as the build's does. 9.96 is 10 with one decimal, and has none then.
    var text = value.toFixed(1);
    if (whole || Number(text) >= 10) {
      return value.toFixed(0);
    }
    return text.replace(/\.0$/, "").replace(".", mark);
  }

  // A figure of the whole recipe, for other servings than the recipe's own.
  // The figures for one serving are never scaled: a serving holds the same.
  function scaledFigure(value, own, servings, mark, whole) {
    // As scaled(): at its own servings the page keeps what the build wrote.
    return figure(isScaled(own, servings) ? value * servings / own : value, mark, whole);
  }

  // Adds a line's quantity to the sums of its ingredient: one sum for each
  // dimension, in that dimension's base unit, with the unit it is shown in.
  function addTo(sums, data, line, unit, scale) {
    var sum = null;
    for (var i = 0; i < sums.length; i += 1) {
      if (sums[i].dimension === unit.dimension) {
        sum = sums[i];
      }
    }
    if (!sum) {
      // Quantities add up within a dimension and are never converted
      // between two (RF-20): 2 tbsp and 50 g of butter stay two amounts.
      sum = { dimension: unit.dimension, base: 0, unit: line.unit };
      sums.push(sum);
    }
    sum.base += line.quantity * unit.factor * scale;
    // Written in two units, the sum is shown in the larger: 2.5 dl and
    // 1 tbsp are 2.65 dl, not 17.67 tbsp.
    if (unit.factor > data.units[sum.unit].factor) {
      sum.unit = line.unit;
    }
  }

  // What the picked recipes use of each ingredient, as three sets of sums:
  // "all" for every line, "needed" for the lines every cook needs, and
  // "extra" for the lines a recipe leaves off the list, which the data file
  // marks with off: an optional ingredient, and one in a group that is one
  // of several to choose from (ADR 0016). hasNeeded and hasExtra say whether
  // there is a line of the kind, because a line with no quantity has no sum.
  function totals(data, state) {
    var byId = Object.create(null);
    var order = [];
    state.recipes.forEach(function (entry) {
      var recipe = own(data.recipes, entry.slug);
      if (!recipe) {
        return; // The recipe is no longer on the site.
      }
      var scale = entry.servings / recipe.servings;
      recipe.ingredients.forEach(function (line) {
        if (!own(data.ingredients, line.id)) {
          return;
        }
        if (!byId[line.id]) {
          byId[line.id] = { id: line.id, all: [], needed: [], extra: [], hasNeeded: false, hasExtra: false };
          order.push(line.id);
        }
        var total = byId[line.id];
        var extra = line.off === true;
        total[extra ? "hasExtra" : "hasNeeded"] = true;
        var unit = own(data.units, line.unit);
        if (line.quantity === undefined || !unit) {
          return; // To taste, or to serve: the name alone (RF-15).
        }
        addTo(total.all, data, line, unit, scale);
        addTo(extra ? total.extra : total.needed, data, line, unit, scale);
      });
    });
    return order.map(function (id) {
      return byId[id];
    });
  }

  // The amounts of one ingredient as a reader sees them: "2 tbsp + 50 g".
  function amountText(data, sums) {
    return sums.map(function (sum) {
      var unit = data.units[sum.unit];
      // The unit the language shows this one as, by the two factors (RF-20).
      var shown = (unit.show_as && own(data.units, unit.show_as)) || unit;
      var quantity = sum.base / shown.factor;
      if (sum.dimension === "count") {
        // A shop sells whole pieces: 3.67 onions are 4. The small step back
        // keeps a sum that is 4 but for the arithmetic from becoming 5.
        quantity = Math.ceil(quantity - 1e-9);
      }
      return number(quantity, data.decimal_mark) + " " + shown.label;
    }).join(" + ");
  }

  // The store a list names, as the data file has it, or null: for no store,
  // and for one the site does not have. The stores are a list, so a name
  // that every object answers to finds nothing here.
  function storeOf(data, state) {
    var stores = Array.isArray(data.stores) ? data.stores : [];
    for (var i = 0; i < stores.length; i += 1) {
      if (state.store !== null && stores[i].id === state.store) {
        return stores[i];
      }
    }
    return null;
  }

  // What a page says of the chosen store: its name, the day its shelves
  // were last checked whole, and where they come from. A store whose shelves
  // are from its own site has the site's address, and the words its terms
  // ask it to be named by where they ask for any (RF-36).
  function named(store) {
    var shown = { id: store.id, name: store.name, checked: store.checked, from: store.from };
    ["address", "credit"].forEach(function (key) {
      if (typeof store[key] === "string") {
        shown[key] = store[key];
      }
    });
    return shown;
  }

  // The day a store's shelves were last checked whole, as a page shows it:
  // in the page's language, with the month in letters. In numbers alone,
  // English writes the month first, and 3/4/2026 is then another day to most
  // of the site's readers. The data file has the day as 2026-12-20, which a
  // browser reads as midnight in UTC: written in the reader's own zone it
  // would be the day before anywhere west of Greenwich. Text that is no such
  // day is written as it is, so a page never says "Invalid Date".
  function dateText(checked, language) {
    var text = typeof checked === "string" ? checked : "";
    var match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(text);
    if (!match) {
      return text;
    }
    var day = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3])));
    // Date.UTC() takes a thirteenth month for the next January: no such day.
    if (day.toISOString().slice(0, 10) !== text) {
      return text;
    }
    try {
      return day.toLocaleDateString(language, { timeZone: "UTC", year: "numeric", month: "short", day: "numeric" });
    } catch (error) {
      return text; // A language the browser does not know.
    }
  }

  // The list a reader sees: the picked recipes, the items to buy grouped by
  // store section in the order of the shop (RF-4), and what is left off.
  //
  // With a store chosen (ADR 0020), "store" names it, and "walk" holds the
  // items that have a shelf there, each with its shelf: one run in the order
  // of the store's walk, the items of one shelf by name. That order is the
  // store's own list, and never the labels': B4 and 12 sort no way a shopper
  // walks. "sections" then holds the items with no shelf there. With no
  // store chosen, "store" is null, "walk" is empty and every item is in
  // "sections". Nothing else differs: what is on the list and what is left
  // off are decided by ingredient, before any store is looked at.
  //
  // Under the list, each with a button that adds it (ADR 0008, ADR 0016):
  //     an ingredient the reader removed, whole;
  //     a staple the reader has not added, whole;
  //     the lines a recipe leaves off, of an ingredient the reader has not
  //     added. What the recipes need of that ingredient is on the list
  //     meanwhile, so it can be in both places. Once added it is on the
  //     list whole, as one line.
  function addUp(data, state) {
    var recipes = [];
    state.recipes.forEach(function (entry) {
      var recipe = own(data.recipes, entry.slug);
      if (recipe) {
        recipes.push({ slug: entry.slug, title: recipe.title, servings: entry.servings });
      }
    });
    var store = storeOf(data, state);
    var walk = [];
    var bySection = Object.create(null);
    var off = [];
    // Where an ingredient stands in the walk, or -1: it has no shelf in the
    // store, or one the walk does not list, which the recipe check refuses
    // (RF-38). own(), because an ingredient's id may be "constructor" too.
    function placeOf(id) {
      var shelf = store ? own(store.shelves, id) : undefined;
      return typeof shelf === "string" ? store.walk.indexOf(shelf) : -1;
    }
    totals(data, state).forEach(function (total) {
      var ingredient = data.ingredients[total.id];
      function leaveOff(sums) {
        off.push({ id: total.id, name: ingredient.name, amount: amountText(data, sums), staple: Boolean(ingredient.staple) });
      }
      function putOnList(sums) {
        var item = { id: total.id, name: ingredient.name, amount: amountText(data, sums),
                     ticked: state.ticked.indexOf(total.id) !== -1 };
        var place = placeOf(total.id);
        if (place === -1) {
          (bySection[ingredient.section] = bySection[ingredient.section] || []).push(item);
        } else {
          item.shelf = store.walk[place];
          walk.push({ place: place, item: item });
        }
      }
      var added = state.added.indexOf(total.id) !== -1;
      if (state.removed.indexOf(total.id) !== -1 || (ingredient.staple && !added)) {
        leaveOff(total.all);
      } else if (added || !total.hasExtra) {
        putOnList(total.all);
      } else {
        if (total.hasNeeded) {
          putOnList(total.needed);
        }
        leaveOff(total.extra);
      }
    });
    function byName(a, b) {
      return a.name.localeCompare(b.name, data.language) || (a.id < b.id ? -1 : 1);
    }
    var sections = [];
    data.sections.forEach(function (section) {
      if (bySection[section.id]) {
        sections.push({ id: section.id, name: section.name, items: bySection[section.id].sort(byName) });
      }
    });
    walk.sort(function (a, b) {
      return a.place - b.place || byName(a.item, b.item);
    });
    return {
      recipes: recipes,
      store: store ? named(store) : null,
      walk: walk.map(function (entry) {
        return entry.item;
      }),
      sections: sections,
      off: off.sort(byName),
    };
  }

  // The list without what it no longer holds: a recipe the site has dropped,
  // and a tick, a removal or an addition for an ingredient that no picked
  // recipe uses. Without this, a tick would come back with the next recipe
  // that uses the ingredient. An addition is also dropped when it adds
  // nothing: the ingredient is no staple, and no picked recipe leaves a line
  // of it off. remove() relies on that. A store the site no longer has is
  // dropped too, and the list then has no store chosen (ADR 0020).
  function tidy(state, data) {
    var next = copy(state);
    if (!storeOf(data, next)) {
      next.store = null;
    }
    next.recipes = next.recipes.filter(function (entry) {
      return Boolean(own(data.recipes, entry.slug));
    });
    var used = Object.create(null);
    totals(data, next).forEach(function (total) {
      used[total.id] = total;
    });
    function inUse(id) {
      return used[id] !== undefined;
    }
    next.removed = next.removed.filter(inUse);
    next.ticked = next.ticked.filter(inUse);
    next.added = next.added.filter(function (id) {
      return inUse(id) && (Boolean(data.ingredients[id].staple) || used[id].hasExtra);
    });
    return next;
  }

  // The stored list --------------------------------------------------------------
  function ids(value) {
    var found = [];
    (Array.isArray(value) ? value : []).forEach(function (id) {
      if (typeof id === "string" && ID.test(id) && found.indexOf(id) === -1) {
        found.push(id);
      }
    });
    return found;
  }

  function stringify(state) {
    return JSON.stringify(copy(state));
  }

  // Reads what stringify() wrote, in this version or in an earlier one.
  // Version 1's list differs from version 2's by the name of what the reader
  // added, and neither has a store. Anything else is an empty list: text
  // that is not a list, and a list of a version above this one.
  function parse(text) {
    var stored;
    try {
      stored = JSON.parse(text);
    } catch (error) {
      return empty();
    }
    if (!stored || typeof stored !== "object" || READ.indexOf(stored.v) === -1 || !Array.isArray(stored.recipes)) {
      return empty();
    }
    var state = empty();
    stored.recipes.forEach(function (entry) {
      var fine = entry && typeof entry.slug === "string" && ID.test(entry.slug) &&
          Number.isInteger(entry.servings) && entry.servings >= 1 && entry.servings <= MAX_SERVINGS;
      if (fine && servingsOf(state, entry.slug) === null) {
        state.recipes.push({ slug: entry.slug, servings: entry.servings });
      }
    });
    ID_LISTS.forEach(function (pair) {
      state[pair[0]] = ids(stored[stored.v === 1 && pair[0] === "added" ? ADDED_V1[0] : pair[0]]);
    });
    if (stored.v >= 3) {
      state.store = storeId(stored.store);
    }
    return state;
  }

  // The link ---------------------------------------------------------------------
  // The list as the fragment of a link, without the #:
  //     list=3&r=artsoppa.6,pannkakor.4&w=corner-shop&a=salt&x=milk&t=egg
  // list is the version, r the recipes with their servings, w the store the
  // reader chose, a the ingredients they added, x what they removed and t
  // what they ticked off. It goes in the fragment because a browser never
  // sends that to the server.
  function toFragment(state) {
    var parts = ["list=" + VERSION];
    if (state.recipes.length) {
      parts.push("r=" + state.recipes.map(function (recipe) {
        return recipe.slug + "." + recipe.servings;
      }).join(","));
    }
    if (storeId(state.store)) {
      parts.push(STORE_KEY + "=" + state.store);
    }
    ID_LISTS.forEach(function (pair) {
      if (state[pair[0]].length) {
        parts.push(pair[1] + "=" + state[pair[0]].slice().sort().join(","));
      }
    });
    return parts.join("&");
  }

  // Reads a link's fragment. Returns null when it holds no list, { state }
  // when it holds one, and { error } when it holds one that can't be read:
  // "version" for a list of a version this one does not read, "format" for
  // one that is cut short or changed. A link of version 1 or 2 is read.
  // Version 1 has s where the later ones have a, and only this version has
  // w: a key in a link whose version does not have it is a changed link. A
  // list is never half read: one entry that can't be read refuses the link. A cut that leaves entries of the right
  // form reads as the list those entries make.
  function fromFragment(fragment) {
    var text = String(fragment || "").replace(/^#/, "");
    if (!/(^|&)list=/.test(text)) {
      return null;
    }
    var params = new URLSearchParams(text);
    var seen = {};
    var doubled = false;
    params.forEach(function (value, key) {
      doubled = doubled || seen[key] === true;
      seen[key] = true;
    });
    if (doubled) {
      return { error: "format" };
    }
    var version = params.get("list");
    if (READ.map(String).indexOf(version) === -1) {
      return { error: "version" };
    }
    var state = empty();
    var known = { list: true, r: true };
    var fine = true;
    if (params.has("r")) {
      params.get("r").split(",").forEach(function (part) {
        var match = /^([a-z0-9-]+)\.([1-9][0-9]?)$/.exec(part);
        if (!match || !ID.test(match[1]) || servingsOf(state, match[1]) !== null) {
          fine = false;
          return;
        }
        state.recipes.push({ slug: match[1], servings: Number(match[2]) });
      });
    }
    ID_LISTS.forEach(function (pair) {
      var key = version === "1" && pair[0] === "added" ? ADDED_V1[1] : pair[1];
      known[key] = true;
      if (!params.has(key)) {
        return;
      }
      var listed = params.get(key).split(",");
      state[pair[0]] = ids(listed);
      fine = fine && state[pair[0]].length === listed.length;
    });
    if (Number(version) >= 3) {
      known[STORE_KEY] = true;
      if (params.has(STORE_KEY)) {
        state.store = storeId(params.get(STORE_KEY));
        fine = fine && state.store !== null;
      }
    }
    params.forEach(function (value, key) {
      fine = fine && known[key] === true;
    });
    return fine ? { state: state } : { error: "format" };
  }

  function same(a, b) {
    return toFragment(a) === toFragment(b);
  }

  // What a page does with the list of a link, once the data file says which
  // recipes and which stores the site has:
  //     "empty"  the link names no recipe the site has: its list is empty,
  //              as written or once tidied. It never replaces the reader's
  //              list, and asks nothing.
  //     "take"   the reader has no list, or the same one: the link's is theirs.
  //     "ask"    the reader has another list, and chooses between the two.
  // Both lists are tidied first, so a recipe or a store that is gone decides
  // nothing. A list that differs from the reader's by its store alone is
  // another list: same() compares the links, and a link holds the store.
  function linkAnswer(data, state, linked) {
    var theirs = tidy(linked, data);
    if (isEmpty(theirs)) {
      return "empty";
    }
    var mine = tidy(state, data);
    return isEmpty(mine) || same(mine, theirs) ? "take" : "ask";
  }

  // The list as text ---------------------------------------------------------------
  function capital(name, language) {
    // A catalogue name is written in lower case. At the head of a line it gets a capital.
    return name.charAt(0).toLocaleUpperCase(language) + name.slice(1);
  }

  // The list for pasting into a message or a note: the recipes with their
  // servings, then what is still to buy, by store section. With a store
  // chosen it is what the page shows (ADR 0020): the store's name over the
  // walk, each line with its shelf in front, then the items with no shelf
  // there, by store section. Nothing reads it back, so it carries no version.
  function asText(data, state, title) {
    var result = addUp(data, state);
    var lines = [title];
    result.recipes.forEach(function (recipe) {
      lines.push(recipe.title + " (" + recipe.servings + ")");
    });
    // A heading and what is still to buy under it. With nothing left to buy
    // the heading is left out too.
    function block(heading, all) {
      var items = all.filter(function (item) {
        return !item.ticked;
      });
      if (!items.length) {
        return;
      }
      lines.push("", heading);
      items.forEach(function (item) {
        // The name first, then the amount (RF-18). A shelf stands in front
        // of both, with a colon: "12 Eggs 3 pcs" would read as twelve eggs.
        lines.push("- " + (item.shelf ? item.shelf + ": " : "") + capital(item.name, data.language) +
                   (item.amount ? " " + item.amount : ""));
      });
    }
    if (result.store) {
      block(result.store.name, result.walk);
    }
    result.sections.forEach(function (section) {
      block(section.name, section.items);
    });
    return lines.join("\n") + "\n";
  }

  return {
    VERSION: VERSION,
    STORAGE_KEY: STORAGE_KEY,
    MAX_SERVINGS: MAX_SERVINGS,
    empty: empty,
    wholeServings: wholeServings,
    servingsOf: servingsOf,
    pick: pick,
    drop: drop,
    tick: tick,
    remove: remove,
    putOn: putOn,
    chooseStore: chooseStore,
    dateText: dateText,
    isEmpty: isEmpty,
    number: number,
    isScaled: isScaled,
    scaled: scaled,
    figure: figure,
    scaledFigure: scaledFigure,
    addUp: addUp,
    tidy: tidy,
    stringify: stringify,
    parse: parse,
    toFragment: toFragment,
    fromFragment: fromFragment,
    same: same,
    linkAnswer: linkAnswer,
    capital: capital,
    asText: asText,
  };
});
