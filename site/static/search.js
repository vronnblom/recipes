// Finding a recipe on an index, without the page: which recipes a search and
// a choice of tags show, and how the choice is written in the address.
// Nothing here touches the document, so Node can test all of it: tests/js/
// (ADR 0012).
// search-page.js is the part that shows the search and listens to it.
//
// The build writes what a recipe is found by into its card on the index: one
// line for the title and one for each ingredient's name, in the language of
// the page, and the recipe's tags by id.
(function (root, factory) {
  "use strict";
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.RecipeSearch = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // The longest search that is read from an address.
  var MAX_QUERY = 100;
  // The form of a tag's id (RF-2). Nothing else is read from an address as a
  // tag, so an address can't carry markup.
  var ID = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
  // The marks Unicode writes apart from their letter: the ring and the dots
  // of å, ä and ö, the dots of ё, the breve of й.
  var MARKS = /[\u0300-\u036f]/g;

  function empty() {
    return { query: "", tags: [] };
  }

  // Text as the search compares it: in lower case and without marks. So
  // "artsoppa" finds "Ärtsoppa" on a keyboard without ä, "свекла" finds
  // "свёкла", and the case of a letter never matters, in Cyrillic either.
  function fold(text) {
    return String(text).toLowerCase().normalize("NFD").replace(MARKS, "");
  }

  // The words of a search. Each must be found.
  function words(query) {
    return fold(query).split(/\s+/).filter(Boolean);
  }

  // A recipe as the search sees it, from the two attributes of its card.
  function entry(text, tags) {
    return { text: fold(text), tags: String(tags || "").split(/\s+/).filter(Boolean) };
  }

  function active(state) {
    return state.tags.length > 0 || words(state.query).length > 0;
  }

  // Whether an index shows the recipe: it carries every chosen tag, and every
  // word of the search is part of its title or of one ingredient's name. A
  // word holds no white space and the names are on lines of their own, so a
  // word is never found across two of them.
  function matches(recipe, state) {
    return state.tags.every(function (tag) {
      return recipe.tags.indexOf(tag) !== -1;
    }) && words(state.query).every(function (word) {
      return recipe.text.indexOf(word) !== -1;
    });
  }

  // Chooses a tag, or drops it when it is chosen. Returns a new state.
  function toggle(state, tag) {
    var chosen = state.tags.indexOf(tag) !== -1;
    return {
      query: state.query,
      tags: chosen ? state.tags.filter(function (other) {
        return other !== tag;
      }) : state.tags.concat([tag]),
    };
  }

  // What the same index in another language is asked to show: a tag is the
  // same in every language, and a word is not.
  function tagsOnly(state) {
    return { query: "", tags: state.tags.slice() };
  }

  // The choice in an address ---------------------------------------------------
  // It is written in the fragment: #tags=soup,fish&q=lax. A browser never
  // sends the fragment to the server, so what a reader searches for stays in
  // the browser.
  function toFragment(state) {
    var parts = [];
    var query = state.query.trim();
    if (state.tags.length) {
      parts.push("tags=" + state.tags.join(","));
    }
    if (query) {
      parts.push("q=" + encodeURIComponent(query));
    }
    return parts.length ? "#" + parts.join("&") : "";
  }

  // Whether a fragment is a search's at all. One that is not, such as the
  // #content the skip link leads to, is a place on the page: it says
  // nothing about what the index shows.
  function carries(fragment) {
    return String(fragment || "").replace(/^#/, "").split("&").some(function (part) {
      var key = part.split("=")[0];
      return part.indexOf("=") !== -1 && (key === "tags" || key === "q");
    });
  }

  // Reads a fragment, and never fails: an address is typed, cut and passed
  // on. What is not a tag's id or a search is dropped. A key is read where it
  // first appears, and a key the format does not have is passed over, so the
  // fragment of another page reads as no search.
  function fromFragment(fragment) {
    var state = empty();
    var seen = {};
    String(fragment || "").replace(/^#/, "").split("&").forEach(function (part) {
      var at = part.indexOf("=");
      var key = at === -1 ? part : part.slice(0, at);
      var value = at === -1 ? "" : part.slice(at + 1);
      if (seen[key]) {
        return;
      }
      seen[key] = true;
      if (key === "tags") {
        value.split(",").forEach(function (tag) {
          if (ID.test(tag) && state.tags.indexOf(tag) === -1) {
            state.tags.push(tag);
          }
        });
      } else if (key === "q") {
        try {
          state.query = decodeURIComponent(value).replace(/\s+/g, " ").trim().slice(0, MAX_QUERY);
        } catch (error) {
          // Not text a browser wrote. It reads as no search.
        }
      }
    });
    return state;
  }

  return {
    MAX_QUERY: MAX_QUERY,
    empty: empty,
    fold: fold,
    words: words,
    entry: entry,
    active: active,
    matches: matches,
    toggle: toggle,
    tagsOnly: tagsOnly,
    toFragment: toFragment,
    carries: carries,
    fromFragment: fromFragment,
  };
});
