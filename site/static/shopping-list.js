// The shopping list, without the page: what a list is, how its amounts are
// added up from the data file the build writes, and how it is stored, put in
// a link and written as text (ADR 0008), and how an amount on a recipe page
// is scaled. Nothing here touches the document
// or the browser's storage, so Node can test all of it: tests/js/.
// shopping-list-page.js is the part that shows the list and listens to clicks.
//
// The stored list and the link each carry VERSION. Raise it when either
// changes shape, and say here what the new version does with an old one.
(function (root, factory) {
  "use strict";
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.ShoppingList = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var VERSION = 1;
  var STORAGE_KEY = "recipes.list";
  var MAX_SERVINGS = 99;
  // The form of a slug and of a catalogue id (RF-2, RF-8). Nothing else is
  // read from a link or from storage, so neither can carry markup.
  var ID = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
  // The lists of ingredient ids in a list, each with its key in a link.
  var ID_LISTS = [["staples", "s"], ["removed", "x"], ["ticked", "t"]];

  function empty() {
    return { v: VERSION, recipes: [], staples: [], removed: [], ticked: [] };
  }

  function copy(state) {
    return {
      v: VERSION,
      recipes: state.recipes.map(function (recipe) {
        return { slug: recipe.slug, servings: recipe.servings };
      }),
      staples: state.staples.slice(),
      removed: state.removed.slice(),
      ticked: state.ticked.slice(),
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

  function remove(state, id) {
    var next = copy(state);
    next.removed = withId(next.removed, id);
    next.staples = without(next.staples, id);
    return next;
  }

  // Puts an item on the list: a staple, or one the reader removed. tidy()
  // forgets the id again when the ingredient turns out not to be a staple.
  function putOn(state, id) {
    var next = copy(state);
    next.removed = without(next.removed, id);
    next.staples = withId(next.staples, id);
    return next;
  }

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
  // amounts are scaled, and its steps and notes are not: they are texts, with
  // the amounts they were written with. The page says so by this answer.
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

  // What the picked recipes need of each ingredient: the quantity in each
  // dimension, in that dimension's base unit, and the units it was written in.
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
          byId[line.id] = [];
          order.push(line.id);
        }
        var unit = own(data.units, line.unit);
        if (line.quantity === undefined || !unit) {
          return; // To taste, or to serve: the name alone (RF-15).
        }
        var sums = byId[line.id];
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
      });
    });
    return order.map(function (id) {
      return { id: id, sums: byId[id] };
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

  // The list a reader sees: the picked recipes, the items to buy grouped by
  // store section in the order of the shop (RF-4), and what is left off.
  function addUp(data, state) {
    var recipes = [];
    state.recipes.forEach(function (entry) {
      var recipe = own(data.recipes, entry.slug);
      if (recipe) {
        recipes.push({ slug: entry.slug, title: recipe.title, servings: entry.servings });
      }
    });
    var bySection = Object.create(null);
    var off = [];
    totals(data, state).forEach(function (total) {
      var ingredient = data.ingredients[total.id];
      var item = { id: total.id, name: ingredient.name, amount: amountText(data, total.sums) };
      var added = state.staples.indexOf(total.id) !== -1;
      if (state.removed.indexOf(total.id) !== -1 || (ingredient.staple && !added)) {
        item.staple = Boolean(ingredient.staple);
        off.push(item);
        return;
      }
      item.ticked = state.ticked.indexOf(total.id) !== -1;
      (bySection[ingredient.section] = bySection[ingredient.section] || []).push(item);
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
    return { recipes: recipes, sections: sections, off: off.sort(byName) };
  }

  // The list without what it no longer holds: a recipe the site has dropped,
  // and a tick, a removal or an added staple for an ingredient that no picked
  // recipe uses. Without this, a tick would come back with the next recipe
  // that uses the ingredient.
  function tidy(state, data) {
    var next = copy(state);
    next.recipes = next.recipes.filter(function (entry) {
      return Boolean(own(data.recipes, entry.slug));
    });
    var used = Object.create(null);
    totals(data, next).forEach(function (total) {
      used[total.id] = true;
    });
    function inUse(id) {
      return used[id] === true;
    }
    next.removed = next.removed.filter(inUse);
    next.ticked = next.ticked.filter(inUse);
    next.staples = next.staples.filter(function (id) {
      return inUse(id) && data.ingredients[id].staple;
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

  // Reads what stringify() wrote. Anything else is an empty list: text that
  // is not a list, and a list of another version. There is one version so
  // far. The one that follows it reads version 1 here, or leaves it behind.
  function parse(text) {
    var stored;
    try {
      stored = JSON.parse(text);
    } catch (error) {
      return empty();
    }
    if (!stored || typeof stored !== "object" || stored.v !== VERSION || !Array.isArray(stored.recipes)) {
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
      state[pair[0]] = ids(stored[pair[0]]);
    });
    return state;
  }

  // The link ---------------------------------------------------------------------
  // The list as the fragment of a link, without the #:
  //     list=1&r=artsoppa.6,pannkakor.4&s=salt&x=milk&t=egg
  // list is the version, r the recipes with their servings, s the staples
  // the reader added, x what they removed and t what they ticked off. It goes
  // in the fragment because a browser never sends that to the server.
  function toFragment(state) {
    var parts = ["list=" + VERSION];
    if (state.recipes.length) {
      parts.push("r=" + state.recipes.map(function (recipe) {
        return recipe.slug + "." + recipe.servings;
      }).join(","));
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
  // "version" for a list of another version, "format" for one that is cut
  // short or changed. A list is never half read: one entry that can't be
  // read refuses the link. A cut that leaves entries of the right form
  // reads as the list those entries make.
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
    if (params.get("list") !== String(VERSION)) {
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
      known[pair[1]] = true;
      if (!params.has(pair[1])) {
        return;
      }
      var listed = params.get(pair[1]).split(",");
      state[pair[0]] = ids(listed);
      fine = fine && state[pair[0]].length === listed.length;
    });
    params.forEach(function (value, key) {
      fine = fine && known[key] === true;
    });
    return fine ? { state: state } : { error: "format" };
  }

  function same(a, b) {
    return toFragment(a) === toFragment(b);
  }

  // What a page does with the list of a link, once the data file says which
  // recipes the site has:
  //     "empty"  the link names no recipe the site has: its list is empty,
  //              as written or once tidied. It never replaces the reader's
  //              list, and asks nothing.
  //     "take"   the reader has no list, or the same one: the link's is theirs.
  //     "ask"    the reader has another list, and chooses between the two.
  // Both lists are tidied first, so a recipe that is gone decides nothing.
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
  // servings, then what is still to buy, by store section. Nothing reads it
  // back, so it carries no version.
  function asText(data, state, title) {
    var result = addUp(data, state);
    var lines = [title];
    result.recipes.forEach(function (recipe) {
      lines.push(recipe.title + " (" + recipe.servings + ")");
    });
    result.sections.forEach(function (section) {
      var items = section.items.filter(function (item) {
        return !item.ticked;
      });
      if (!items.length) {
        return;
      }
      lines.push("", section.name);
      items.forEach(function (item) {
        // The name first, then the amount (RF-18).
        lines.push("- " + capital(item.name, data.language) + (item.amount ? " " + item.amount : ""));
      });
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
    isEmpty: isEmpty,
    number: number,
    isScaled: isScaled,
    scaled: scaled,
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
