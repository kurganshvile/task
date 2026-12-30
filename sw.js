'use strict';
var VERSION = 'wt-adecce732084';
var SHELL_CACHE = VERSION + '-shell';
var RUNTIME_CACHE = VERSION + '-runtime';
var API_CACHE = VERSION + '-api';
var SHELL_URLS = ['/', '/index.html', '/manifest.webmanifest', '/pwa.js', '/pwa.css',
  '/offline.html', '/favicon.svg', '/icons/icon-192.png', '/icons/icon-512.png',
  '/icons/icon-maskable-512.png', '/icons/apple-touch-icon.png',
  '/vendor/chart.umd.min.js', '/vendor/xlsx.full.min.js', '/vendor/html2pdf.bundle.min.js'];
var API_GET = ['/api/tasks', '/api/categories', '/api/journal', '/api/project', '/api/photos/index', '/api/session', '/api/duties'];
var RUNTIME_PREFIXES = ['/pictures/', '/icons/', '/vendor/'];
var RUNTIME_FILES = ['/pwa.js', '/pwa.css', '/favicon.svg', '/manifest.webmanifest', '/offline.html'];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(SHELL_CACHE).then(function (c) { return c.addAll(SHELL_URLS); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.map(function (k) {
      if (k.indexOf(VERSION) !== 0) { return caches.delete(k); }
    }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener('message', function (e) {
  if (e.data && e.data.type === 'SKIP_WAITING') { self.skipWaiting(); }
});

function trim(cacheName, max) {
  caches.open(cacheName).then(function (c) {
    c.keys().then(function (keys) {
      for (var i = 0; i < keys.length - max; i++) { c.delete(keys[i]); }
    });
  });
}

function networkFirst(request, cacheName, fallback) {
  return fetch(request).then(function (resp) {
    if (resp && resp.ok) {
      var copy = resp.clone();
      caches.open(cacheName).then(function (c) { c.put(request, copy); });
    }
    return resp;
  }).catch(function () {
    return caches.match(request, { cacheName: cacheName }).then(function (hit) {
      if (hit) { return hit; }
      if (fallback) { return fallback(); }
      return new Response('{"offline":true}', { status: 503, headers: { 'Content-Type': 'application/json' } });
    });
  });
}

self.addEventListener('fetch', function (e) {
  var request = e.request;
  if (request.method !== 'GET') { return; }
  var url = new URL(request.url);
  if (url.origin !== self.location.origin) { return; }
  var path = url.pathname;

  if (request.mode === 'navigate') {
    e.respondWith(networkFirst(request, SHELL_CACHE, function () {
      return caches.match('/index.html').then(function (hit) {
        return hit || caches.match('/offline.html');
      });
    }));
    return;
  }

  if (path.indexOf('/api/') === 0) {
    if (API_GET.indexOf(path) !== -1) { e.respondWith(networkFirst(request, API_CACHE)); }
    return; // вход/выход и любые записи — только сеть
  }

  var isRuntime = RUNTIME_FILES.indexOf(path) !== -1;
  for (var i = 0; i < RUNTIME_PREFIXES.length; i++) {
    if (path.indexOf(RUNTIME_PREFIXES[i]) === 0) { isRuntime = true; break; }
  }
  if (isRuntime) {
    e.respondWith(caches.match(request, { cacheName: RUNTIME_CACHE }).then(function (hit) {
      var net = fetch(request).then(function (resp) {
        if (resp && resp.ok) {
          var copy = resp.clone();
          caches.open(RUNTIME_CACHE).then(function (c) { c.put(request, copy); trim(RUNTIME_CACHE, 250); });
        }
        return resp;
      }).catch(function () {
        return hit || new Response('', { status: 504, statusText: 'offline' });
      });
      return hit || net;
    }));
    return;
  }

  e.respondWith(fetch(request).catch(function () {
    return caches.match(request).then(function (hit) {
      return hit || new Response('', { status: 504, statusText: 'offline' });
    });
  }));
});
