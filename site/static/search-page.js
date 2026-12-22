// The search on an index: the box, the tag buttons and which cards show.
// What a search finds is in search.js, which Node tests. Nothing tests this
// file but a reader's browser, so it holds as little as it can.
//
// The build wrote the search hidden, because without scripts nothing can
// filter. Every word on the page comes from the page itself. A reader's
// search is only ever compared with the cards and written into the box as
// text, never as markup, and it is kept in the address's fragment, which a
// browser never sends to the server (ADR 0012).
(function () {
  "use strict";

  var search = window.RecipeSearch;
  var form = document.querySelector("[data-search-form]");
  if (!search || !form) {
    return;
  }

  function all(selector) {
    return Array.prototype.slice.call(document.querySelectorAll(selector));
  }

  var input = form.querySelector("[data-search-input]");
  var status = form.querySelector("[data-search-status]");
  var reset = form.querySelector("[data-search-reset]");
  var none = document.querySelector("[data-search-none]");
  var buttons = all("[data-tag]");
  var offered = buttons.map(function (button) {
    return button.getAttribute("data-tag");
  });
  var cards = all("[data-card]").map(function (card) {
    return { element: card, entry: search.entry(card.getAttribute("data-search"), card.getAttribute("data-tags")) };
  });
  var state = search.empty();

  // A tag this index has no button for could not be taken away again.
  function read() {
    var found = search.fromFragment(window.location.hash);
    found.tags = found.tags.filter(function (tag) {
      return offered.indexOf(tag) !== -1;
    });
    return found;
  }

  function draw() {
    var shown = 0;
    cards.forEach(function (card) {
      var match = search.matches(card.entry, state);
      card.element.hidden = !match;
      shown += match ? 1 : 0;
    });
    buttons.forEach(function (button) {
      button.setAttribute("aria-pressed", String(state.tags.indexOf(button.getAttribute("data-tag")) !== -1));
    });
    var active = search.active(state);
    // The label, then the number, so that no word changes its form with it.
    status.textContent = active ? status.getAttribute("data-label") + " " + shown : "";
    reset.hidden = !active;
    none.hidden = shown > 0;
  }

  // The address keeps the choice, so that Back from a recipe shows the index
  // as the reader left it, and a link to "every soup" can be sent.
  function write() {
    var fragment = search.toFragment(state);
    if (fragment !== window.location.hash) {
      // replaceState, so that each letter typed is not a step for Back.
      window.history.replaceState(null, "", window.location.pathname + window.location.search + fragment);
    }
    var tags = search.toFragment(search.tagsOnly(state));
    all("a[data-language]").forEach(function (link) {
      link.hash = tags;
    });
  }

  function change(next) {
    state = next;
    draw();
    write();
  }

  input.addEventListener("input", function () {
    change({ query: input.value, tags: state.tags });
  });

  // Enter has nothing to send: the cards already show what was typed.
  form.addEventListener("submit", function (event) {
    event.preventDefault();
  });

  form.addEventListener("click", function (event) {
    var target = event.target.closest ? event.target.closest("[data-tag], [data-search-reset]") : null;
    if (!target) {
      return;
    }
    if (target.hasAttribute("data-tag")) {
      change(search.toggle(state, target.getAttribute("data-tag")));
      return;
    }
    input.value = "";
    change(search.empty());
    input.focus();
  });

  function follow() {
    state = read();
    // Not while the reader types: the address was written from the box.
    if (document.activeElement !== input) {
      input.value = state.query;
    }
    draw();
    write();
  }

  // A link to the same index with another choice, or an address edited by
  // hand. A fragment that is no search is a place on this page, such as the
  // one the skip link leads to: the index stays as it is, and the address
  // gets its search back, so that Back and a copied link still hold it.
  window.addEventListener("hashchange", function () {
    if (search.carries(window.location.hash)) {
      follow();
    } else {
      write();
    }
  });

  form.hidden = false;
  follow();
})();
