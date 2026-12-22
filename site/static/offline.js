// Registers the service worker, which keeps a copy of the site in the browser
// so that it works without a connection (ADR 0008, ADR 0014). The build writes the
// worker's address into this script's own tag, because the worker stands at
// the top of the site and a page can be two folders down. The tag names the
// page's language too, which is the one the worker is told to keep.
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
    if (reloading) {
      return;
    }
    if (hadCopy) {
      reloading = true;
      window.location.reload();
      return;
    }
    // The first visit. The worker keeps a photo when it is asked for one,
    // and this page's photos were asked for before there was a worker. Asking
    // again costs a question to the server, not the photo a second time. A
    // photo that is still loading is asked for once it has loaded: asking now
    // would fetch it a second time beside the first. One whose loading has
    // not started goes through the worker anyway, which then answers the
    // question from what it kept.
    Array.prototype.forEach.call(document.images, function (image) {
      function ask() {
        if (image.currentSrc) {
          window.fetch(image.currentSrc).catch(function () {});
        }
      }
      if (image.complete) {
        ask();
      } else {
        image.addEventListener("load", ask, { once: true });
      }
    });
  });

  navigator.serviceWorker.register(script.getAttribute("data-worker")).then(function () {
    // Waits, at the first visit, until the worker has taken over.
    return navigator.serviceWorker.ready;
  }).then(function (registration) {
    // Every page says so, not only the first of its language: the worker
    // fetches nothing it has, and what failed last time is tried again.
    registration.active.postMessage({ keep: script.getAttribute("data-language") });
  }).catch(function () {
    // Refused, as in a private window of some browsers. The site works as before.
  });
})();
