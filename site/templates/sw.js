// The service worker of the recipe site. It keeps a copy of the site in the
// browser, so that the recipes and the shopping list work without a
// connection after the first visit (ADR 0008, ADR 0011). tools/build_site.py writes
// this file at the top of the site and fills in the three values below: a
// $$name is a place the build fills, as in a page template.
//
// It answers only for addresses inside the site, from the copy it keeps, and
// it never asks another host for anything (ADR 0005). Nothing tests this
// file but a browser: docs/guides/preview-the-site.md says how to check it.
"use strict";

// A hash of everything in FILES and of this file. A changed site is a changed
// worker, which a browser installs as a new one, with a new copy.
var VERSION = $version;
// Every page, data file and static file of the site, relative to this file.
// A page is named as a link names it: by its folder.
var FILES = $files;
// Each photo, with a hash of what it holds. A photo is kept when a page
// first shows it, so that the first visit does not fetch every photo.
var PHOTOS = $photos;

// Every site on a host shares the host's caches, so the names start with
// this site's own address.
var PREFIX = "recipes:" + self.registration.scope + ":";
var SITE = PREFIX + "site:" + VERSION;
var SEEN = PREFIX + "photos";

function photoKey(path) {
  return self.registration.scope + path + "?v=" + PHOTOS[path];
}

self.addEventListener("install", function (event) {
  event.waitUntil(caches.open(SITE).then(function (cache) {
    // Past the browser's own cache, which may still hold the site as it was.
    return cache.addAll(FILES.map(function (file) {
      return new Request(file, { cache: "reload" });
    }));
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

function photo(request, path) {
  var key = photoKey(path);
  return caches.open(SEEN).then(function (cache) {
    return cache.match(key).then(function (kept) {
      // no-cache asks the server whether the browser's own copy is still the photo.
      return kept || fetch(request.url, { cache: "no-cache" }).then(function (response) {
        if (response.ok) {
          cache.put(key, response.clone());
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
  if (Object.prototype.hasOwnProperty.call(PHOTOS, path)) {
    event.respondWith(photo(request, path));
    return;
  }
  event.respondWith(caches.open(SITE).then(function (cache) {
    // ignoreSearch, because a link that was passed on often has ?something added to it.
    return cache.match(request, { ignoreSearch: true });
  }).then(function (kept) {
    return kept || fetch(request);
  }));
});
