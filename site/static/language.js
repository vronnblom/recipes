// Remembers the language a reader chooses, and sends the start page on to a
// language: the remembered one, else the first the browser asks for that the
// site has, else the first site language. Without scripts the start page
// still lists the languages as links.
(function () {
  "use strict";

  var KEY = "recipes.language";

  function remembered() {
    // Storage can be switched off, and then nothing is remembered.
    try {
      return window.localStorage.getItem(KEY);
    } catch (error) {
      return null;
    }
  }

  function remember(code) {
    try {
      window.localStorage.setItem(KEY, code);
    } catch (error) {
      // The link still works.
    }
  }

  // Only a click on a language's link is a choice. Reading a page someone
  // sent you in another language is not.
  document.addEventListener("click", function (event) {
    var link = event.target.closest ? event.target.closest("a[data-language]") : null;
    if (link) {
      remember(link.getAttribute("data-language"));
    }
  });

  var listed = document.documentElement.getAttribute("data-languages");
  if (!listed) {
    return; // Not the start page.
  }
  var languages = listed.split(" ");
  var wanted = [remembered()].concat(navigator.languages || [navigator.language]);
  var chosen = languages[0];
  for (var i = 0; i < wanted.length; i += 1) {
    // "sv-FI" asks for "sv".
    var code = String(wanted[i] || "").toLowerCase().split("-")[0];
    if (languages.indexOf(code) !== -1) {
      chosen = code;
      break;
    }
  }
  // replace(), so that Back leaves the site instead of bouncing here again.
  window.location.replace(chosen + "/");
})();
