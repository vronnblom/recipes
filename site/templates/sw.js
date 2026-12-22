// The service worker of the recipe site. It keeps a copy of the site in the
// browser, so that the recipes and the shopping list work without a
// connection after the first visit, in each language the reader has opened a
// page of (ADR 0008, ADR 0014). tools/build_site.py writes this file at the
// top of the site and fills in the four values below: a $$name is a place the
// build fills, as in a page template.
//
// It answers only for addresses inside the site, from the copy it keeps, and
// it never asks another host for anything (ADR 0005). Nothing tests this
// file but a browser: docs/guides/preview-the-site.md says how to check it.
"use strict";

// A hash of everything in SHARED and LANGUAGES, and of this file. A changed
// site is a worker with another version, which a browser installs as a new
// one, with a new copy. A changed photo changes PHOTOS and not the version:
// that worker is new to the browser too, and keeps the copy it finds.
var VERSION = $version;
// The static files and the pages that belong to no language, relative to this
// file. A page is named as a link names it: by its folder.
var SHARED = $shared;
// Each language's pages and data file, by the language's code. A language is
// kept from the first time a page of it is opened.
var LANGUAGES = $languages;
// Each photo, with a hash of what it holds. A photo is kept when a page
// first shows it, so that the first visit does not fetch every photo.
var PHOTOS = $photos;

// Every site on a host shares the host's caches, so the names start with
// this site's own address.
var PREFIX = "recipes:" + self.registration.scope + ":";
var SITES = PREFIX + "site:";
var SITE = SITES + VERSION;
var SEEN = PREFIX + "photos";
// What a reader gets without a connection for a page that is not kept.
var NOT_KEPT = "not-kept.html";

function has(object, key) {
  return Object.prototype.hasOwnProperty.call(object, key);
}

function photoKey(path) {
  return self.registration.scope + path + "?v=" + PHOTOS[path];
}

// Fetches those of the files that the copy lacks. The copy is named for its
// version, so a file it holds is the file the site has. A worker that differs
// from the last one only in PHOTOS finds every file here and fetches nothing,
// and an install that failed half way goes on from what it got.
function add(cache, files) {
  return cache.keys().then(function (requests) {
    var held = {};
    requests.forEach(function (request) {
      held[request.url] = true;
    });
    return cache.addAll(files.filter(function (file) {
      return !has(held, new URL(file, self.registration.scope).href);
    }).map(function (file) {
      // Past the browser's own cache, which may still hold the site as it was.
      return new Request(file, { cache: "reload" });
    }));
  });
}

// A language's index is kept last, once every other file of the language is.
// So a copy that has the index has the whole language, and one that was half
// fetched counts as not kept.
function indexPage(code) {
  return code + "/";
}

function addLanguage(cache, code) {
  return add(cache, LANGUAGES[code].filter(function (file) {
    return file !== indexPage(code);
  })).then(function () {
    return add(cache, [indexPage(code)]);
  });
}

// The languages that a copy of any version holds, of those the site has now.
function keptLanguages() {
  return caches.keys().then(function (names) {
    return Promise.all(names.filter(function (name) {
      return name.indexOf(SITES) === 0;
    }).map(function (name) {
      return caches.open(name);
    }));
  }).then(function (copies) {
    return Promise.all(Object.keys(LANGUAGES).map(function (code) {
      return Promise.all(copies.map(function (cache) {
        return cache.match(indexPage(code));
      })).then(function (found) {
        return found.some(Boolean) ? code : null;
      });
    }));
  }).then(function (codes) {
    return codes.filter(Boolean);
  });
}

self.addEventListener("install", function (event) {
  // The first visit has no copy, so it fetches no language here: the page
  // says which one it is in once this worker has taken over. A copy of this
  // version that is whole already is left as it is.
  event.waitUntil(keptLanguages().then(function (codes) {
    return caches.open(SITE).then(function (cache) {
      return Promise.all([add(cache, SHARED)].concat(codes.map(function (code) {
        return addLanguage(cache, code);
      })));
    });
  }).then(function () {
    // The copy is whole, so it takes over from the old one at once.
    return self.skipWaiting();
  }));
});

self.addEventListener("activate", function (event) {
  event.waitUntil(caches.keys().then(function (names) {
    return Promise.all(names.filter(function (name) {
      return name.indexOf(PREFIX) === 0 && name !== SITE && name !== SEEN;
    }).map(function (name) {
      return caches.delete(name);
    }));
  }).then(function () {
    return caches.open(SEEN);
  }).then(function (cache) {
    // A photo that was replaced or removed is not kept.
    var wanted = Object.keys(PHOTOS).map(photoKey);
    return cache.keys().then(function (kept) {
      return Promise.all(kept.filter(function (request) {
        return wanted.indexOf(request.url) === -1;
      }).map(function (request) {
        return cache.delete(request);
      }));
    });
  }).then(function () {
    return self.clients.claim();
  }));
});

// The languages being fetched now, so that two pages do not fetch one twice.
var fetching = {};

function keep(code) {
  if (!fetching[code]) {
    fetching[code] = caches.open(SITE).then(function (cache) {
      return cache.match(indexPage(code)).then(function (kept) {
        // Asks for this file again first. When it has changed, the files on
        // the server may not be this version's. The new worker then takes
        // over, and the page tells that worker its language: after it has
        // reloaded, or at once when the version is the same.
        return kept || self.registration.update().then(function () {
          if (!self.registration.installing && !self.registration.waiting) {
            return addLanguage(cache, code);
          }
        });
      });
    }).catch(function () {
      // No connection, or it was lost on the way. The next page of the language tries again.
    }).then(function () {
      delete fetching[code];
    });
  }
  return fetching[code];
}

// offline.js sends { keep: <the page's language> } from every page. With
// { version: true } and a port it asks for this copy's version, to tell
// whether the worker that takes over from another has another site to show.
self.addEventListener("message", function (event) {
  var data = event.data || {};
  if (data.version && event.ports[0]) {
    event.ports[0].postMessage(VERSION);
  }
  if (has(LANGUAGES, data.keep)) {
    event.waitUntil(keep(data.keep));
  }
});

// The notice stands in for the page at the page's own address, so that a
// reload with a connection shows the page. Its links are relative to the top
// of the site, and the page can be at any depth, so it is told where that is.
function notice(cache) {
  return cache.match(NOT_KEPT).then(function (kept) {
    return kept.text();
  }).then(function (text) {
    return new Response(text.replace("<head>", function (head) {
      return head + '<base href="' + self.registration.scope + '">';
    }), { headers: { "Content-Type": "text/html; charset=utf-8" } });
  });
}

// The photos on their way into the kept ones. At a first visit offline.js
// asks for a photo again as soon as it has loaded, which can be before it is
// stored. That question waits here, and does not go to the server too.
var storing = {};

function photo(request, path) {
  var key = photoKey(path);
  return caches.open(SEEN).then(function (cache) {
    return Promise.resolve(storing[key]).then(function () {
      return cache.match(key);
    }).then(function (kept) {
      // no-cache asks the server whether the browser's own copy is still the photo.
      return kept || fetch(request.url, { cache: "no-cache" }).then(function (response) {
        if (response.ok) {
          storing[key] = cache.put(key, response.clone()).catch(function () {
            // No room, or the connection was lost. The next page that shows it tries again.
          }).then(function () {
            delete storing[key];
          });
        }
        return response;
      });
    });
  });
}

self.addEventListener("fetch", function (event) {
  var request = event.request;
  var scope = self.registration.scope;
  if (request.method !== "GET" || request.url.indexOf(scope) !== 0) {
    return;
  }
  var path = new URL(request.url).pathname.slice(new URL(scope).pathname.length);
  if (has(PHOTOS, path)) {
    event.respondWith(photo(request, path));
    return;
  }
  event.respondWith(caches.open(SITE).then(function (cache) {
    // ignoreSearch, because a link that was passed on often has ?something added to it.
    return cache.match(request, { ignoreSearch: true }).then(function (kept) {
      return kept || fetch(request).catch(function (error) {
        if (request.mode !== "navigate") {
          throw error;
        }
        return notice(cache);
      });
    });
  }));
});
