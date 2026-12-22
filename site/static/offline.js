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
  var workers = navigator.serviceWorker;

  // Every page says which language it is in, not only the first of its
  // language: the worker fetches nothing it has, and what failed last time
  // is tried again.
  function tell(worker) {
    worker.postMessage({ keep: script.getAttribute("data-language") });
  }

  // Asks a worker for the version of its copy. The build can't write the
  // version into a page, because the version is a hash of the pages.
  function version(worker) {
    return new Promise(function (resolve) {
      var channel = new MessageChannel();
      channel.port1.onmessage = function (event) {
        resolve(event.data);
      };
      worker.postMessage({ version: true }, [channel.port2]);
    });
  }

  // The version this page goes by: that of the copy it was shown from. The
  // first page of a first visit came from the network, and goes by the first
  // worker that takes over. It stays unknown until the worker has answered.
  var shown;
  function learn(worker) {
    version(worker).then(function (answer) {
      shown = answer;
    });
  }

  // The first visit. The worker keeps a photo when it is asked for one,
  // and this page's photos were asked for before there was a worker. Asking
  // again costs a question to the server, not the photo a second time. A
  // photo that is still loading is asked for once it has loaded: asking now
  // would fetch it a second time beside the first. One whose loading has
  // not started goes through the worker anyway, which then answers the
  // question from what it kept.
  function keepPhotos() {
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
  }

  var first = workers.controller;
  if (first) {
    learn(first);
  }
  var reloading = false;
  workers.addEventListener("controllerchange", function () {
    var worker = workers.controller;
    if (!first) {
      // Not reloaded: the page came from the network a moment ago.
      first = worker;
      learn(worker);
      keepPhotos();
      return;
    }
    version(worker).then(function (taken) {
      if (taken === shown) {
        // The same site, and at most another photo, which the next page that
        // shows it fetches. The worker that this one replaced may have left
        // the page's language to it, so it is told again.
        tell(worker);
      } else if (!reloading) {
        // A page that was shown from an older copy shows the new one as soon
        // as it is ready. Otherwise a reader would see yesterday's site until
        // the next page. A version that is still unknown counts as another:
        // a reload too many costs less than a page that stays old.
        reloading = true;
        window.location.reload();
      }
    });
  });

  workers.register(script.getAttribute("data-worker")).then(function () {
    // Waits, at the first visit, until the worker has taken over.
    return workers.ready;
  }).then(function (registration) {
    tell(registration.active);
  }).catch(function () {
    // Refused, as in a private window of some browsers. The site works as before.
  });
})();
