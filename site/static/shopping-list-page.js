// The shopping list on a page: the buttons that pick a recipe, the count in
// the header, the servings, the amounts and the whole recipe's figures on a
// recipe page, and the list's own page. What a list is, how it adds up and
// how an amount or a figure is scaled is in shopping-list.js, which Node
// tests. Nothing tests this file but a reader's browser, so it holds as
// little as it can.
//
// The list is kept in this browser's local storage and goes nowhere else
// (ADR 0008). Every word on the page comes from the page itself, which the
// build wrote: this script copies the page's <template> elements and fills
// in names and amounts as text, never as markup. A store's name, a shelf and
// the words a store's terms ask for come from the data file, and are written
// as text too (ADR 0020).
(function () {
  "use strict";

  var list = window.ShoppingList;
  if (!list) {
    return;
  }

  function each(selector, action, root) {
    Array.prototype.forEach.call((root || document).querySelectorAll(selector), action);
  }

  function read() {
    return list.parse(window.localStorage.getItem(list.STORAGE_KEY));
  }

  var state;
  try {
    // Storage can be switched off. Then there is no list: the buttons stay
    // hidden, and the list's page keeps the text that says why.
    window.localStorage.setItem("recipes.probe", "1");
    window.localStorage.removeItem("recipes.probe");
    state = read();
  } catch (error) {
    return;
  }

  var page = document.querySelector("[data-list]");
  var data = null; // The data file, once the list's page has fetched it.
  var waiting = null; // A list from a link, until the data file says which of its recipes the site has.
  var linked = null; // A list from a link, while the reader decides about it.
  var focusNext = null; // The control to focus after the list is drawn again.

  function store(next) {
    state = next;
    try {
      window.localStorage.setItem(list.STORAGE_KEY, list.stringify(state));
    } catch (error) {
      // Storage is full. The list still works until the page is left.
    }
  }

  function change(next) {
    store(next);
    draw();
  }

  // Every page -----------------------------------------------------------------
  function drawCount() {
    each("[data-list-count]", function (count) {
      count.textContent = String(state.recipes.length);
      count.hidden = state.recipes.length === 0;
    });
  }

  // The amounts on a recipe page, the servings among its facts, and what its
  // estimate says the whole recipe holds, for the servings its stepper shows.
  // The build wrote what they are scaled from. The steps and the notes are
  // not scaled, and a notice says so meanwhile. Neither are the figures for
  // one serving: a serving holds the same.
  function drawServings(servings) {
    each("[data-own-servings]", function (recipe) {
      var own = Number(recipe.getAttribute("data-own-servings"));
      var mark = recipe.getAttribute("data-decimal-mark");
      part(recipe, "servings-fact").textContent = String(servings);
      part(recipe, "servings-notice").hidden = !list.isScaled(own, servings);
      each("[data-quantity]", function (amount) {
        amount.textContent = list.scaled(Number(amount.getAttribute("data-quantity")), own, servings, mark);
      }, recipe);
      each("[data-figure]", function (figure) {
        figure.textContent = list.scaledFigure(Number(figure.getAttribute("data-figure")), own, servings, mark,
          figure.hasAttribute("data-whole-number"));
      }, recipe);
      try {
        // Kept with this visit to the page, because offline.js can reload it
        // while the reader cooks (ADR 0014). A list keeps its own servings.
        window.history.replaceState({ servings: servings }, "");
      } catch (error) {
        // Some browsers refuse many changes in a row. Only a reload would miss it.
      }
    });
  }

  // The servings a recipe page had before it was reloaded, or null.
  function servingsBefore() {
    var held = window.history.state;
    return held && held.servings ? list.wholeServings(held.servings) : null;
  }

  function drawPicks() {
    each("[data-pick-box]", function (box) {
      var servings = list.servingsOf(state, box.getAttribute("data-recipe"));
      var picked = servings !== null;
      each("[data-when]", function (label) {
        label.hidden = (label.getAttribute("data-when") === "on") !== picked;
      }, box);
      box.classList.toggle("picked", picked);
      // Only a recipe's own page has a stepper in the box. A card on an index has not.
      var shown = part(box, "servings-shown");
      var wanted = picked ? servings : servingsBefore();
      if (shown && wanted !== null) {
        shown.textContent = String(wanted);
        drawServings(wanted);
      }
      box.hidden = false;
    });
  }

  // The list's page --------------------------------------------------------------
  function stamp(name) {
    return document.querySelector('template[data-list-template="' + name + '"]').content.firstElementChild.cloneNode(true);
  }

  function part(root, name) {
    return root.querySelector("[data-" + name + "]");
  }

  function notice(name, shown) {
    part(page, 'notice="' + name + '"').hidden = !shown;
  }

  function fillItem(row, item) {
    part(row, "name").textContent = item.name;
    part(row, "amount").textContent = item.amount;
  }

  // A line of the list: the item with a box that ticks it off and a cross
  // that removes it. A line of the walk is stamped from a template of its
  // own, which has a place for the shelf.
  function itemRow(template, item) {
    var row = stamp(template);
    row.setAttribute("data-id", item.id);
    row.classList.toggle("ticked", item.ticked);
    fillItem(row, item);
    var box = part(row, "tick");
    box.checked = item.ticked;
    box.setAttribute("data-key", "tick:" + item.id);
    var remove = part(row, 'action="remove"');
    remove.setAttribute("aria-label", remove.getAttribute("data-label") + ": " + item.name);
    remove.title = remove.getAttribute("data-label");
    remove.setAttribute("data-key", "remove:" + item.id);
    return row;
  }

  // The choice of a store (ADR 0020). The page has the choice with "no
  // store" alone, and the data file names the stores. A site with no store
  // leaves the choice hidden, and so does a data file from before the stores.
  function fillStores() {
    var choice = part(page, "store-choice");
    (Array.isArray(data.stores) ? data.stores : []).forEach(function (store) {
      var option = document.createElement("option");
      option.value = store.id;
      option.textContent = store.name;
      choice.appendChild(option);
    });
    part(page, "list-store").hidden = choice.options.length < 2;
  }

  // What the page says of the chosen store: the day its shelves were last
  // checked whole and where they come from. For shelves from the store's own
  // site that is a link to the site, and the words its terms ask for where
  // they ask for any (RF-36). The link loads nothing from the store's site.
  function drawStore(chosen) {
    var box = part(page, "list-store");
    part(box, "store-choice").value = chosen ? chosen.id : "";
    // Paper leaves the choice out when it says "no store".
    box.classList.toggle("chosen", Boolean(chosen));
    var about = part(box, "store-about");
    about.hidden = !chosen;
    if (!chosen) {
      return;
    }
    var checked = part(about, "store-checked");
    checked.setAttribute("datetime", chosen.checked);
    checked.textContent = list.dateText(chosen.checked, data.language);
    each("[data-store-from]", function (from) {
      from.hidden = from.getAttribute("data-store-from") !== chosen.from;
    }, about);
    var address = part(about, "store-address");
    // The recipe check holds the address to a web address (RF-36). Nothing
    // else becomes a link, so a data file can't make the page run a script.
    if (/^https?:\/\//.test(chosen.address || "")) {
      address.href = chosen.address;
    } else {
      address.removeAttribute("href");
    }
    var credit = part(about, "store-credit");
    credit.textContent = chosen.credit || "";
    credit.hidden = !chosen.credit;
  }

  function drawList() {
    // What the list no longer holds goes first, so a link carries none of it.
    var tidy = list.tidy(state, data);
    if (!list.same(tidy, state)) {
      store(tidy);
    }
    var result = list.addUp(data, state);
    var focused = focusNext || (document.activeElement && document.activeElement.getAttribute("data-key"));
    var hadFocus = page.contains(document.activeElement);
    focusNext = null;

    var recipes = part(page, "list-recipes");
    recipes.textContent = "";
    result.recipes.forEach(function (recipe) {
      var row = stamp("recipe");
      row.setAttribute("data-recipe", recipe.slug);
      var title = part(row, "title");
      title.textContent = recipe.title;
      // The recipe's page is a folder beside this page.
      title.href = recipe.slug + "/";
      part(row, "servings-shown").textContent = String(recipe.servings);
      each("[data-step]", function (button) {
        button.setAttribute("data-key", "step:" + button.getAttribute("data-step") + ":" + recipe.slug);
      }, row);
      part(row, 'action="drop"').setAttribute("data-key", "drop:" + recipe.slug);
      recipes.appendChild(row);
    });

    // With a store chosen, the items that have a shelf there come first, as
    // one run in the order of its walk. The rest follow under their store
    // sections, with a heading that says why they show no shelf (ADR 0020).
    drawStore(result.store);
    var walk = part(page, "list-walk");
    walk.textContent = "";
    result.walk.forEach(function (item) {
      var row = itemRow("walk", item);
      part(row, "shelf").textContent = item.shelf;
      walk.appendChild(row);
    });
    walk.hidden = result.walk.length === 0;
    var rest = result.store !== null && result.sections.length > 0;
    part(page, "list-rest").hidden = !rest;

    var sections = part(page, "list-sections");
    sections.textContent = "";
    result.sections.forEach(function (section) {
      var block = stamp("section");
      var name = part(block, "name");
      name.textContent = section.name;
      if (rest) {
        // The store sections then stand under that heading, one level down.
        name.setAttribute("aria-level", "4");
      }
      section.items.forEach(function (item) {
        part(block, "items").appendChild(itemRow("item", item));
      });
      sections.appendChild(block);
    });

    var off = part(page, "list-off-items");
    off.textContent = "";
    result.off.forEach(function (item) {
      var row = stamp("off");
      row.setAttribute("data-id", item.id);
      fillItem(row, item);
      part(row, 'action="put-on"').setAttribute("data-key", "put-on:" + item.id);
      off.appendChild(row);
    });

    part(page, "list-empty").hidden = result.recipes.length > 0;
    part(page, "list-items").hidden = result.sections.length === 0 && result.walk.length === 0;
    part(page, "list-off").hidden = result.off.length === 0;
    part(page, "list-actions").hidden = result.recipes.length === 0;

    // The list was drawn again from nothing, so the control the reader was
    // on is a new element. Without this a keyboard would start from the top.
    if (focused || hadFocus) {
      var again = null;
      each("[data-key]", function (control) {
        if (control.getAttribute("data-key") === focused) {
          again = control;
        }
      }, page);
      // A control in a part that is now hidden can't take the focus.
      (again && !again.closest("[hidden]") ? again : page).focus();
    }
  }

  function draw() {
    if (page && data) {
      drawList(); // First, because it drops a recipe the site no longer has.
    }
    drawCount();
    drawPicks();
  }

  // A link that carries a list (ADR 0008). It becomes the reader's list when
  // they have none, or the same one. When they have another, they choose:
  // opening a link must not lose a list. A link that names no recipe the
  // site has changes nothing.
  // The other languages' pages get the link too while it is undecided, so
  // that choosing a language first does not lose the list.
  function carry(fragment) {
    each("a[data-language]", function (link) {
      link.hash = fragment;
    });
  }

  function forgetLink() {
    linked = null;
    notice("link", false);
    carry("");
    window.history.replaceState(null, "", window.location.pathname + window.location.search);
  }

  function readLink() {
    var found = list.fromFragment(window.location.hash);
    if (!found) {
      return;
    }
    // A link read while another is undecided takes its place.
    linked = null;
    notice("link", false);
    notice("empty", false);
    notice("unreadable", Boolean(found.error));
    waiting = found.error ? null : found.state;
    carry(waiting ? window.location.hash : "");
    answerLink();
  }

  // Whether the link holds a recipe the site still has is known only from
  // the data file, so the link waits for it. list.linkAnswer() decides.
  function answerLink() {
    if (!waiting || !data) {
      return;
    }
    var found = waiting;
    var answer = list.linkAnswer(data, state, found);
    waiting = null;
    if (answer === "empty") {
      // Like a link that can't be read: the reader's list stays, and so does the address.
      notice("empty", true);
      carry("");
    } else if (answer === "take") {
      store(found);
      forgetLink();
    } else {
      linked = found;
      notice("link", true);
    }
  }

  function copy(text) {
    var status = part(page, "list-status");
    var manual = part(page, "list-manual");
    function byHand() {
      // The browser refused, as it does on a page that is not served over
      // https. The reader gets the text to copy themselves.
      status.textContent = status.getAttribute("data-manual");
      manual.value = text;
      manual.hidden = false;
      manual.focus();
      manual.select();
    }
    status.textContent = "";
    manual.hidden = true;
    if (!navigator.clipboard || !navigator.clipboard.writeText) {
      byHand();
      return;
    }
    navigator.clipboard.writeText(text).then(function () {
      status.textContent = status.getAttribute("data-copied");
    }, byHand);
  }

  function linkTo(shared) {
    var url = new URL(window.location.href);
    // In the fragment, which a browser never sends to the server.
    url.hash = list.toFragment(shared);
    return url.href;
  }

  var actions = {
    "drop": function (target) {
      change(list.drop(state, target.closest("[data-recipe]").getAttribute("data-recipe")));
    },
    "remove": function (target) {
      var id = target.closest("[data-id]").getAttribute("data-id");
      focusNext = "put-on:" + id;
      change(list.remove(state, id));
    },
    "put-on": function (target) {
      var id = target.closest("[data-id]").getAttribute("data-id");
      focusNext = "tick:" + id;
      change(list.putOn(state, id));
    },
    "use-link": function () {
      var next = linked;
      forgetLink();
      change(next);
    },
    "keep-own": function () {
      forgetLink();
    },
    "copy-link": function () {
      copy(linkTo(state));
    },
    "copy-text": function () {
      copy(list.asText(data, state, document.querySelector("h1").textContent));
    },
    "clear": function (target) {
      if (window.confirm(target.getAttribute("data-confirm"))) {
        // The question is about the recipes. The store stays chosen, as it
        // does when the recipes are removed one by one.
        change(list.chooseStore(list.empty(), state.store));
      }
    },
  };

  // Clicks -----------------------------------------------------------------------
  document.addEventListener("click", function (event) {
    var target = event.target.closest ? event.target.closest("[data-pick], [data-step], [data-action]") : null;
    if (!target) {
      return;
    }
    if (target.hasAttribute("data-action")) {
      if (data || target.closest("[data-notice]")) {
        actions[target.getAttribute("data-action")](target);
      }
      return;
    }
    var holder = target.closest("[data-recipe]");
    var slug = holder.getAttribute("data-recipe");
    var shown = part(holder, "servings-shown");
    if (target.hasAttribute("data-step")) {
      var wanted = list.wholeServings(Number(shown.textContent) + Number(target.getAttribute("data-step")));
      shown.textContent = String(wanted);
      if (list.servingsOf(state, slug) !== null) {
        change(list.pick(state, slug, wanted));
      } else {
        drawServings(wanted);
      }
      return;
    }
    if (list.servingsOf(state, slug) !== null) {
      change(list.drop(state, slug));
    } else {
      // A recipe page has a control for the servings. A card on an index has not.
      change(list.pick(state, slug, shown ? Number(shown.textContent) : Number(target.getAttribute("data-servings"))));
    }
  });

  document.addEventListener("change", function (event) {
    if (event.target.hasAttribute && event.target.hasAttribute("data-tick")) {
      change(list.tick(state, event.target.closest("[data-id]").getAttribute("data-id"), event.target.checked));
    }
    if (event.target.hasAttribute && event.target.hasAttribute("data-store-choice")) {
      // An empty value is "no store". The choice shows only once the data file has loaded.
      change(list.chooseStore(state, event.target.value));
    }
  });

  // Another tab changed the list, or the reader came back to this page with
  // the Back button, which shows the page as it was when they left it.
  function reread() {
    try {
      state = read();
    } catch (error) {
      return;
    }
    draw();
  }
  window.addEventListener("storage", function (event) {
    if (event.key === list.STORAGE_KEY || event.key === null) {
      reread();
    }
  });
  window.addEventListener("pageshow", function (event) {
    if (event.persisted) {
      reread();
    }
  });

  if (page) {
    part(document, "list-unavailable").hidden = true;
    page.hidden = false;
    // So that the page can take the focus when the control that had it is gone.
    page.tabIndex = -1;
    readLink();
    window.addEventListener("hashchange", function () {
      readLink();
      draw();
    });
    window.fetch(page.getAttribute("data-list")).then(function (response) {
      if (!response.ok) {
        throw new Error(String(response.status));
      }
      return response.json();
    }).then(function (loaded) {
      data = loaded;
      fillStores(); // Before the list is drawn, because drawing sets the choice to the list's store.
      answerLink(); // Before the list is drawn, because the link's list can become the reader's.
      draw();
    }, function () {
      // No connection, or no data file. A mistake in draw() is not caught here.
      notice("failed", true);
    });
  }
  draw();
})();
