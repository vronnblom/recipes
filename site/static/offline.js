// Registers the service worker, which keeps a copy of the site in the browser
// so that it works without a connection (ADR 0008). The build writes the
// worker's address into this script's own tag, because the worker stands at
// the top of the site and a page can be two folders down.
//
// Nothing tests this file but a reader's browser. A browser without service
// workers, or a page that is not served over https, leaves the site as it
// is: every page then needs a connection.
(function () {
  "use strict";

  var script = document.currentScript;
  if (!script || !("serviceWorker" in navigator)) {
    return;
  }

  // A page that was shown from an older copy shows the new one as soon as it
  // is ready. Otherwise a reader would see yesterday's site until the next
  // page. The first visit is not reloaded: its page came from the network.
  var hadCopy = Boolean(navigator.serviceWorker.controller);
  var reloading = false;
  navigator.serviceWorker.addEventListener("controllerchange", function () {
    if (hadCopy && !reloading) {
      reloading = true;
      window.location.reload();
    }
  });

  navigator.serviceWorker.register(script.getAttribute("data-worker")).catch(function () {
    // Refused, as in a private window of some browsers. The site works as before.
  });
})();
