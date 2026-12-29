# -*- coding: utf-8 -*-
"""WinterTask → PWA. Запуск: python pwa_setup.py [--ip 192.168.x.x] [--force-vendor] [--force-icons]"""
import argparse, hashlib, math, os, re, socket, struct, sys, urllib.request, zlib

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
if not (os.path.exists("server.py") and os.path.exists("index.html")):
    raise SystemExit("Положи скрипт рядом с server.py и index.html")

# ---------------------------------------------------------------- палитра/константы
THEME = "#0b1626"
CDN_MAP = [
    ("https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js", "/vendor/xlsx.full.min.js"),
    ("https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js", "/vendor/chart.umd.min.js"),
    ("https://cdnjs.cloudflare.com/ajax/libs/html2pdf.js/0.10.1/html2pdf.bundle.min.js", "/vendor/html2pdf.bundle.min.js"),
]
VENDOR = {
    "chart.umd.min.js": [
        "https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js",
        "https://unpkg.com/chart.js@4.4.1/dist/chart.umd.min.js",
        "https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js",
    ],
    "xlsx.full.min.js": [
        "https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js",
        "https://unpkg.com/xlsx@0.18.5/dist/xlsx.full.min.js",
        "https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js",
    ],
    "html2pdf.bundle.min.js": [
        "https://cdn.jsdelivr.net/npm/html2pdf.js@0.10.1/dist/html2pdf.bundle.min.js",
        "https://unpkg.com/html2pdf.js@0.10.1/dist/html2pdf.bundle.min.js",
        "https://cdnjs.cloudflare.com/ajax/libs/html2pdf.js/0.10.1/html2pdf.bundle.min.js",
    ],
}

MANIFEST = """{
  "id": "/",
  "name": "WinterTask — трекер проекта",
  "short_name": "WinterTask",
  "description": "Зимний трекер проекта: задачи, журнал, фотографии.",
  "lang": "ru",
  "dir": "ltr",
  "start_url": "/",
  "scope": "/",
  "display": "standalone",
  "display_override": ["standalone", "minimal-ui"],
  "orientation": "any",
  "background_color": "#0b1626",
  "theme_color": "#0b1626",
  "categories": ["productivity", "business"],
  "icons": [
    { "src": "/icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any" },
    { "src": "/icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any" },
    { "src": "/icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable" }
  ]
}
"""

FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#123252"/><stop offset="1" stop-color="#0b1626"/>
</linearGradient></defs>
<rect width="64" height="64" rx="14" fill="url(#g)"/>
<g stroke="#eaf6ff" stroke-width="3" stroke-linecap="round" fill="none">
<path d="M32 9v46M12.1 20.5l39.8 23M51.9 20.5l-39.8 23"/>
<path d="M32 9l-5 5M32 9l5 5M32 55l-5-5M32 55l5-5" stroke-width="2.4"/>
<path d="M12.1 20.5l6.8 1.8M12.1 20.5l1.8 6.8M51.9 43.5l-6.8-1.8M51.9 43.5l-1.8-6.8" stroke-width="2.4"/>
<path d="M51.9 20.5l-6.8 1.8M51.9 20.5l-1.8 6.8M12.1 43.5l6.8-1.8M12.1 43.5l1.8-6.8" stroke-width="2.4"/>
</g>
<circle cx="32" cy="32" r="3.6" fill="#7fd8ff"/>
</svg>
"""

SW_JS = r"""'use strict';
var VERSION = '__VERSION__';
var SHELL_CACHE = VERSION + '-shell';
var RUNTIME_CACHE = VERSION + '-runtime';
var API_CACHE = VERSION + '-api';
var SHELL_URLS = ['/', '/index.html', '/manifest.webmanifest', '/pwa.js', '/pwa.css',
  '/offline.html', '/favicon.svg', '/icons/icon-192.png', '/icons/icon-512.png',
  '/icons/icon-maskable-512.png', '/icons/apple-touch-icon.png',
  '/vendor/chart.umd.min.js', '/vendor/xlsx.full.min.js', '/vendor/html2pdf.bundle.min.js'];
var API_GET = ['/api/tasks', '/api/categories', '/api/journal', '/api/project', '/api/photos/index', '/api/session'];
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
"""

PWA_CSS = """#pwa-layer{position:fixed;inset:0;pointer-events:none;z-index:2147483000;
font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
--pb:#0b1626;--ps:#12233c;--pi:#7fd8ff;--pt:#eef6ff;--pm:#9db4cc}
#pwa-layer *{box-sizing:border-box}
#pwa-layer button{font:inherit;cursor:pointer;pointer-events:auto}
.pwa-bar{position:absolute;top:0;left:0;right:0;display:flex;gap:8px;align-items:center;justify-content:center;
padding:calc(6px + env(safe-area-inset-top)) 14px 6px;background:linear-gradient(90deg,#f59e0b,#fbbf24);
color:#231a02;font-size:13px;font-weight:600;transform:translateY(-110%);transition:transform .25s ease;pointer-events:auto}
.pwa-bar.on{transform:translateY(0)}
.pwa-pill{position:absolute;right:14px;bottom:calc(14px + env(safe-area-inset-bottom));display:flex;align-items:center;
background:linear-gradient(135deg,#4cc9f0,#4361ee);border-radius:999px;
box-shadow:0 10px 32px rgba(67,97,238,.45),0 2px 8px rgba(0,0,0,.35);
opacity:0;transform:translateY(16px);transition:opacity .25s ease,transform .25s ease;pointer-events:auto;overflow:hidden}
.pwa-pill.on{opacity:1;transform:none}
.pwa-pill.pwa-warn{background:linear-gradient(135deg,#f59e0b,#f97316)}
.pwa-pill-main{display:flex;align-items:center;gap:8px;border:0;background:none;color:#fff;font-weight:700;font-size:14px;padding:12px 6px 12px 16px}
.pwa-pill-main:active{transform:scale(.97)}
.pwa-x{border:0;background:none;color:rgba(255,255,255,.85);font-size:18px;line-height:1;padding:12px 12px 12px 6px}
.pwa-toast{position:absolute;left:50%;bottom:calc(80px + env(safe-area-inset-bottom));transform:translate(-50%,16px);
display:flex;align-items:center;gap:10px;max-width:min(92vw,480px);
background:linear-gradient(180deg,#152b47,#0e1c30);border:1px solid rgba(127,216,255,.35);color:var(--pt);
border-radius:14px;padding:10px 10px 10px 14px;font-size:14px;box-shadow:0 12px 40px rgba(2,8,20,.6);
opacity:0;transition:opacity .25s ease,transform .25s ease;pointer-events:auto}
.pwa-toast.on{opacity:1;transform:translate(-50%,0)}
.pwa-toast .pwa-x{color:var(--pm);padding:6px 8px}
.pwa-btn{border:0;border-radius:10px;background:var(--pi);color:#06121f;font-weight:700;font-size:13px;padding:8px 14px;white-space:nowrap}
.pwa-btn:hover{background:#a8e6ff}
.pwa-btn:active{transform:scale(.97)}
.pwa-wide{width:100%;margin-top:14px;padding:12px}
.pwa-scrim{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;
background:rgba(4,10,20,.62);backdrop-filter:blur(6px);opacity:0;transition:opacity .25s ease;pointer-events:auto;padding:18px}
.pwa-scrim.on{opacity:1}
.pwa-sheet{width:min(94vw,420px);max-height:min(80vh,560px);display:flex;flex-direction:column;
background:linear-gradient(180deg,#13273f,#0c1a2e);border:1px solid rgba(127,216,255,.3);border-radius:18px;
padding:20px;color:var(--pt);box-shadow:0 24px 80px rgba(0,0,0,.6);transform:translateY(14px);transition:transform .25s ease}
.pwa-scrim.on .pwa-sheet{transform:none}
.pwa-sheet-title{font-size:17px;font-weight:800;margin-bottom:10px}
.pwa-sheet-body{overflow:auto;font-size:14px;line-height:1.55;color:#c9dbee;scrollbar-width:thin;scrollbar-color:#38bdf8 #0b1626}
.pwa-sheet-body::-webkit-scrollbar{width:8px}
.pwa-sheet-body::-webkit-scrollbar-track{background:#0b1626;border-radius:8px}
.pwa-sheet-body::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#4cc9f0,#4361ee);border-radius:8px}
.pwa-sheet-body ol{margin:0;padding-left:20px}
.pwa-sheet-body li{margin:6px 0}
.pwa-sheet-body code{background:#0b1626;border:1px solid rgba(127,216,255,.25);border-radius:6px;padding:1px 6px;font-size:12.5px;color:var(--pi)}
#pwa-layer :focus-visible{outline:2px solid var(--pi);outline-offset:2px}
@media (prefers-reduced-motion:reduce){#pwa-layer *{transition:none!important}}
"""

PWA_JS = r"""(function () {
'use strict';
var d = document;
function el(tag, cls, html) {
  var n = d.createElement(tag);
  if (cls) { n.className = cls; }
  if (html != null) { n.innerHTML = html; }
  return n;
}
var layer = el('div'); layer.id = 'pwa-layer'; d.body.appendChild(layer);
var FLAKE = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M12 2v20M3.3 7l17.4 10M20.7 7L3.3 17"/><path d="M12 2l-2.2 2.2M12 2l2.2 2.2M12 22l-2.2-2.2M12 22l2.2-2.2"/></svg>';

function toast(text, actionText, onAction, sticky) {
  var t = el('div', 'pwa-toast');
  t.appendChild(el('span', 'pwa-toast-text', text));
  var timer = null;
  function hide() {
    if (timer) { clearTimeout(timer); }
    t.classList.remove('on');
    setTimeout(function () { if (t.parentNode) { t.parentNode.removeChild(t); } }, 250);
  }
  if (actionText) {
    var b = el('button', 'pwa-btn', actionText); b.type = 'button';
    b.addEventListener('click', function () { hide(); if (onAction) { onAction(); } });
    t.appendChild(b);
  }
  var x = el('button', 'pwa-x', '&times;'); x.type = 'button'; x.setAttribute('aria-label', 'Закрыть');
  x.addEventListener('click', hide); t.appendChild(x);
  layer.appendChild(t);
  requestAnimationFrame(function () { t.classList.add('on'); });
  if (!sticky) { timer = setTimeout(hide, 8000); }
}

var bar = el('div', 'pwa-bar',
  '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M1 1l22 22M8.5 8.5a10 10 0 0 1 12 3M5 12a10 10 0 0 1 3.5-2.5M12 20h.01"/></svg><span>Офлайн — показаны сохранённые данные</span>');
layer.appendChild(bar);
var wasOff = !navigator.onLine;
function net() {
  var off = !navigator.onLine;
  bar.classList.toggle('on', off);
  if (wasOff && !off) { toast('Снова в сети'); }
  wasOff = off;
}
window.addEventListener('online', net);
window.addEventListener('offline', net);
net();

function sheet(title, bodyHtml) {
  var scrim = el('div', 'pwa-scrim');
  var box = el('div', 'pwa-sheet');
  box.appendChild(el('div', 'pwa-sheet-title', title));
  box.appendChild(el('div', 'pwa-sheet-body', bodyHtml));
  var close = el('button', 'pwa-btn pwa-wide', 'Понятно'); close.type = 'button';
  box.appendChild(close);
  scrim.appendChild(box); layer.appendChild(scrim);
  requestAnimationFrame(function () { scrim.classList.add('on'); });
  function shut() {
    scrim.classList.remove('on');
    setTimeout(function () { if (scrim.parentNode) { scrim.parentNode.removeChild(scrim); } }, 250);
    d.removeEventListener('keydown', esc);
  }
  function esc(e) { if (e.key === 'Escape') { shut(); } }
  scrim.addEventListener('click', function (e) { if (e.target === scrim) { shut(); } });
  close.addEventListener('click', shut);
  d.addEventListener('keydown', esc);
  close.focus();
}

var IOS_STEPS = '<ol><li>Открой этот сайт в <b>Safari</b>.</li><li>Нажми кнопку <b>«Поделиться»</b> (квадрат со стрелкой).</li><li>Выбери <b>«На экран “Домой”»</b>.</li><li>Подтверди — иконка WinterTask появится среди приложений.</li></ol>';
var HTTPS_STEPS = '<ol><li>На сервере выполни <code>docker compose up -d --build</code> — поднимется Caddy с HTTPS.</li><li>Выгрузи корневой сертификат: <code>docker cp wintertask-caddy:/data/caddy/pki/authorities/local/root.crt ./wintertask-root.crt</code></li><li>Установи этот файл на телефоне как <b>сертификат ЦС</b> (Android: Настройки → Безопасность → Шифрование и учётные данные → Установить сертификат).</li><li>Открой <code>https://IP-сервера</code> — установка станет доступна.</li></ol>';

var standalone = window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
var deferred = null;
var pill = null;
function killPill() {
  if (!pill) { return; }
  var p = pill; pill = null;
  p.classList.remove('on');
  setTimeout(function () { if (p.parentNode) { p.parentNode.removeChild(p); } }, 250);
}
function showPill(label, warn, onClick) {
  if (standalone || pill) { return; }
  try { if (localStorage.getItem('pwa-dismiss') === '1') { return; } } catch (e) {}
  pill = el('div', 'pwa-pill' + (warn ? ' pwa-warn' : ''));
  var b = el('button', 'pwa-pill-main', FLAKE + '<span>' + label + '</span>'); b.type = 'button';
  b.addEventListener('click', onClick);
  var x = el('button', 'pwa-x', '&times;'); x.type = 'button'; x.setAttribute('aria-label', 'Скрыть');
  x.addEventListener('click', function () {
    try { localStorage.setItem('pwa-dismiss', '1'); } catch (e) {}
    killPill();
  });
  pill.appendChild(b); pill.appendChild(x); layer.appendChild(pill);
  requestAnimationFrame(function () { pill.classList.add('on'); });
}
window.addEventListener('beforeinstallprompt', function (e) {
  e.preventDefault();
  deferred = e;
  showPill('Установить приложение', false, function () {
    if (!deferred) { return; }
    var p = deferred; deferred = null;
    p.prompt();
    (p.userChoice || Promise.resolve({})).then(function (c) {
      killPill();
      if (c && c.outcome === 'accepted') { toast('Устанавливаю…'); }
    });
  });
});
window.addEventListener('appinstalled', function () { killPill(); toast('Приложение установлено'); });

var ios = /iphone|ipad|ipod/i.test(navigator.userAgent) ||
  (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
setTimeout(function () {
  if (standalone || deferred || pill) { return; }
  if (ios) { showPill('Установить приложение', false, function () { sheet('Установка на iPhone/iPad', IOS_STEPS); }); }
}, 3000);

var secure = location.protocol === 'https:' ||
  ['localhost', '127.0.0.1', '[::1]'].indexOf(location.hostname) !== -1;

if (!secure) {
  showPill('Для установки нужен HTTPS', true, function () { sheet('Как включить HTTPS', HTTPS_STEPS); });
} else if ('serviceWorker' in navigator) {
  var refreshing = false;
  navigator.serviceWorker.addEventListener('controllerchange', function () {
    if (!refreshing) { refreshing = true; location.reload(); }
  });
  function offerUpdate(worker) {
    toast('Доступна новая версия', 'Обновить', function () {
      worker.postMessage({ type: 'SKIP_WAITING' });
    }, true);
  }
  window.addEventListener('load', function () {
    navigator.serviceWorker.register('/sw.js', { scope: '/' }).then(function (reg) {
      if (reg.waiting && navigator.serviceWorker.controller) { offerUpdate(reg.waiting); }
      reg.addEventListener('updatefound', function () {
        var w = reg.installing;
        if (!w) { return; }
        w.addEventListener('statechange', function () {
          if (w.state === 'installed' && navigator.serviceWorker.controller) {
            offerUpdate(reg.waiting || w);
          }
        });
      });
      d.addEventListener('visibilitychange', function () { if (!d.hidden) { reg.update(); } });
    }).catch(function (err) { console.warn('SW:', err); });
  });
}
})();
"""

OFFLINE_HTML = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0b1626">
<title>WinterTask — нет сети</title>
<style>
:root{color-scheme:dark}
*{box-sizing:border-box;margin:0}
body{min-height:100vh;display:flex;align-items:center;justify-content:center;overflow:hidden;
background:linear-gradient(180deg,#123252 0%,#0b1626 70%);color:#eef6ff;
font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;padding:24px}
.card{position:relative;z-index:1;text-align:center;max-width:340px;background:linear-gradient(180deg,#13273f,#0c1a2e);
border:1px solid rgba(127,216,255,.3);border-radius:20px;padding:32px 26px;box-shadow:0 24px 80px rgba(0,0,0,.55)}
.card svg{width:72px;height:72px;margin-bottom:14px}
h1{font-size:20px;font-weight:800;margin-bottom:8px}
p{font-size:14px;line-height:1.55;color:#c9dbee;margin-bottom:20px}
a,button{display:block;width:100%;border:0;border-radius:12px;padding:12px;font:inherit;font-weight:700;
font-size:14px;text-decoration:none;cursor:pointer}
.retry{background:linear-gradient(135deg,#4cc9f0,#4361ee);color:#fff;margin-bottom:10px}
.retry:active{transform:scale(.98)}
.open{background:none;border:1px solid rgba(127,216,255,.35);color:#7fd8ff}
.snow{position:fixed;inset:0;pointer-events:none}
.snow i{position:absolute;top:-12px;border-radius:50%;background:#eaf6ff;opacity:.65;animation:fall linear infinite}
.snow i:nth-child(1){left:6%;width:5px;height:5px;animation-duration:9s}
.snow i:nth-child(2){left:16%;width:3px;height:3px;animation-duration:12s;animation-delay:2s}
.snow i:nth-child(3){left:27%;width:6px;height:6px;animation-duration:10s;animation-delay:1s}
.snow i:nth-child(4){left:38%;width:4px;height:4px;animation-duration:13s;animation-delay:4s}
.snow i:nth-child(5){left:49%;width:5px;height:5px;animation-duration:8.5s;animation-delay:.5s}
.snow i:nth-child(6){left:60%;width:3px;height:3px;animation-duration:11s;animation-delay:3s}
.snow i:nth-child(7){left:71%;width:6px;height:6px;animation-duration:9.5s;animation-delay:1.5s}
.snow i:nth-child(8){left:82%;width:4px;height:4px;animation-duration:12.5s;animation-delay:5s}
.snow i:nth-child(9){left:91%;width:5px;height:5px;animation-duration:10.5s;animation-delay:2.5s}
.snow i:nth-child(10){left:55%;width:3px;height:3px;animation-duration:14s;animation-delay:6s}
@keyframes fall{to{transform:translateY(110vh)}}
@media (prefers-reduced-motion:reduce){.snow{display:none}}
</style>
</head>
<body>
<div class="snow"><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div>
<main class="card">
<svg viewBox="0 0 64 64" fill="none" stroke="#7fd8ff" stroke-width="2.6" stroke-linecap="round" aria-hidden="true">
<path d="M32 8v48M11.2 20l41.6 24M52.8 20L11.2 44"/>
<path d="M32 8l-5 5M32 8l5 5M32 56l-5-5M32 56l5-5"/>
<circle cx="32" cy="32" r="3.4" fill="#eaf6ff" stroke="none"/>
</svg>
<h1>Нет соединения</h1>
<p>Проверь сеть. Сохранённые задачи и журнал доступны офлайн — просто открой приложение ещё раз.</p>
<button class="retry" onclick="location.reload()">Повторить</button>
<a class="open" href="/">Открыть трекер</a>
</main>
<script>window.addEventListener('online',function(){location.replace('/');});</script>
</body>
</html>
"""

SERVER_BLOCK = '''# --- pwa:begin (авто-блок, правки внутри будут перезаписаны) ---
_PWA_FILES = {'manifest.webmanifest', 'sw.js', 'pwa.js', 'pwa.css', 'offline.html', 'favicon.svg'}
_PWA_MIME = {'.js': 'text/javascript', '.css': 'text/css', '.webmanifest': 'application/manifest+json',
             '.png': 'image/png', '.svg': 'image/svg+xml', '.html': 'text/html'}

@app.route('/<path:filename>')
def pwa_assets(filename):
    if filename in _PWA_FILES or filename.startswith('icons/') or filename.startswith('vendor/'):
        resp = send_from_directory(BASE, filename, conditional=True)
        ext = os.path.splitext(filename)[1].lower()
        if ext in _PWA_MIME:
            resp.mimetype = _PWA_MIME[ext]
        if filename.startswith(('vendor/', 'icons/')):
            resp.headers['Cache-Control'] = 'public, max-age=86400'
        else:
            resp.headers['Cache-Control'] = 'no-cache'
        if filename == 'sw.js':
            resp.headers['Service-Worker-Allowed'] = '/'
        return resp
    return ('Not found', 404)
# --- pwa:end ---
'''

WSGI = """import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import server
from werkzeug.middleware.proxy_fix import ProxyFix

if hasattr(server, "bootstrap"):
    server.bootstrap()

app = server.app
# реальные IP клиентов из-за Caddy (для аудита и сессий)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
"""

ENTRYPOINT = """#!/bin/sh
set -e

mkdir -p /data

cp -f /opt/app/server.py /opt/app/index.html /opt/app/wsgi.py /data/
cp -f /opt/app/manifest.webmanifest /opt/app/sw.js /opt/app/pwa.js /opt/app/pwa.css /opt/app/offline.html /opt/app/favicon.svg /data/
rm -rf /data/icons /data/vendor
cp -r /opt/app/icons /opt/app/vendor /data/

for f in task.json categories.json journal.json project.json passwords logs; do
  if [ ! -e "/data/$f" ] && [ -e "/opt/app/$f" ]; then
    cp "/opt/app/$f" "/data/$f"
  fi
done

mkdir -p /data/pictures
cd /data

exec gunicorn --bind 0.0.0.0:5000 --workers 1 --threads 8 --timeout 120 wsgi:app
"""

DOCKERFILE = """FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \\
    PYTHONUNBUFFERED=1 \\
    TZ=Europe/Moscow

RUN apt-get update \\
    && apt-get install -y --no-install-recommends tzdata \\
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY . /opt/app
RUN chmod +x /opt/app/entrypoint.sh

VOLUME /data
EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s \\
    CMD python -c "import socket; socket.create_connection(('127.0.0.1', 5000), timeout=4)"

ENTRYPOINT ["/opt/app/entrypoint.sh"]
"""

REQUIREMENTS = "Flask>=3.0,<4\ngunicorn>=21.2,<24\n"

COMPOSE = """services:
  wintertask:
    build: .
    container_name: wintertask
    ports:
      - "5000:5000"   # запасной HTTP-вход; PWA-установка работает только через HTTPS ниже
    environment:
      - TZ=Europe/Moscow
    volumes:
      - wintertask-data:/data
    restart: unless-stopped

  caddy:
    image: caddy:2-alpine
    container_name: wintertask-caddy
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile:ro
      - caddy-data:/data
      - caddy-config:/config
    depends_on:
      - wintertask
    restart: unless-stopped

volumes:
  wintertask-data:
  caddy-data:
  caddy-config:
"""

DOCKERIGNORE = """.git
*.url
*.bak
README.md
Прочти меня.txt
pwa_setup.py
Dockerfile
docker-compose.yml
.dockerignore
"""


def write(name, content, backup=True):
    path = os.path.join(ROOT, name)
    if backup and os.path.exists(path):
        old = open(path, encoding="utf-8", errors="replace").read()
        if old != content and not os.path.exists(path + ".bak"):
            open(path + ".bak", "w", encoding="utf-8", newline="\n").write(old)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


# ---------------------------------------------------------------- иконки (чистый stdlib)
def png_write(path, size, rows):
    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    blob = (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(blob)


def render_icon(size, art):
    c = size / 2.0
    L = size * art
    segs = []  # (ax, ay, dx, dy, l2, halfwidth)
    for k in range(6):
        a = math.radians(60 * k - 90)
        ux, uy = math.cos(a), math.sin(a)
        segs.append((c, c, ux * L, uy * L, L * L, size * 0.017))
        for t, bl in ((0.45, 0.26), (0.70, 0.18)):
            bx, by = c + ux * L * t, c + uy * L * t
            for s in (-1, 1):
                aa = a + math.radians(s * 60)
                vx, vy = math.cos(aa) * bl * L, math.sin(aa) * bl * L
                segs.append((bx, by, vx, vy, vx * vx + vy * vy, size * 0.012))
    dot_r = size * 0.030
    reach = L * 1.32 + size * 0.06
    reach2 = reach * reach
    glow_r = size * 0.34
    rows = []
    for y in range(size):
        fy = y + 0.5
        t = y / float(size - 1)
        br = int(18 + (11 - 18) * t)
        bg = int(50 + (22 - 50) * t)
        bb = int(82 + (38 - 82) * t)
        row = bytearray(size * 3)
        for x in range(size):
            fx = x + 0.5
            ox, oy = fx - c, fy - c
            r2 = ox * ox + oy * oy
            g = math.exp(-r2 / (glow_r * glow_r)) * 20.0
            rr, gg, bb2 = br + g * 0.3, bg + g * 0.8, bb + g
            if r2 <= reach2:
                cov = 0.0
                dmin = 1e9
                for ax, ay, dx, dy, l2, hw in segs:
                    px, py = fx - ax, fy - ay
                    tt = (px * dx + py * dy) / l2
                    if tt < 0.0:
                        tt = 0.0
                    elif tt > 1.0:
                        tt = 1.0
                    qx, qy = px - tt * dx, py - tt * dy
                    dist = math.sqrt(qx * qx + qy * qy)
                    if dist < dmin:
                        dmin = dist
                    cc = (hw + 1.0 - dist) * 0.5
                    if cc > cov:
                        cov = 1.0 if cc > 1.0 else cc
                dc = math.sqrt(r2)
                cc = (dot_r + 1.0 - dc) * 0.5
                if cc > cov:
                    cov = 1.0 if cc > 1.0 else cc
                if dmin < dot_r:
                    dmin = dot_r
                halo = math.exp(-dmin / (size * 0.045)) * 0.30
                rr += halo * 70
                gg += halo * 160
                bb2 += halo * 220
                if cov > 0.0:
                    rr += (238 - rr) * cov
                    gg += (246 - gg) * cov
                    bb2 += (255 - bb2) * cov
            i = x * 3
            row[i] = 255 if rr > 255 else int(rr)
            row[i + 1] = 255 if gg > 255 else int(gg)
            row[i + 2] = 255 if bb2 > 255 else int(bb2)
        rows.append(row)
    return rows


def make_icons(force):
    os.makedirs("icons", exist_ok=True)
    targets = [("icon-512.png", 512, 0.40), ("icon-maskable-512.png", 512, 0.30),
               ("icon-192.png", 192, 0.40), ("apple-touch-icon.png", 180, 0.40)]
    for name, size, art in targets:
        path = os.path.join("icons", name)
        if os.path.exists(path) and os.path.getsize(path) > 100 and not force:
            continue
        print("  рисую", name, "…")
        png_write(path, size, render_icon(size, art))


# ---------------------------------------------------------------- vendor
def fetch_vendor(force):
    os.makedirs("vendor", exist_ok=True)
    for name, mirrors in VENDOR.items():
        path = os.path.join("vendor", name)
        if os.path.exists(path) and os.path.getsize(path) > 20000 and not force:
            print("  vendor/" + name + " уже на месте")
            continue
        data = None
        for url in mirrors:
            for attempt in (1, 2):
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=30) as r:
                        blob = r.read()
                    if len(blob) > 20000 and b"<html" not in blob[:200].lower():
                        data = blob
                        break
                except Exception:
                    pass
            if data:
                print("  скачан", name, "←", url.split("/")[2])
                break
        if not data:
            raise SystemExit("Не удалось скачать " + name + ". Скачай вручную любой из URL:\n  "
                             + "\n  ".join(mirrors) + "\nв папку vendor/ и запусти скрипт снова.")
        with open(path, "wb") as f:
            f.write(data)


# ---------------------------------------------------------------- патчи
def patch_index():
    html = open("index.html", encoding="utf-8").read()
    if not os.path.exists("index.html.bak"):
        write("index.html.bak", html, backup=False)
    html = re.sub(r"<!-- pwa:begin -->.*?<!-- pwa:end -->\s*", "", html, flags=re.S)
    for url, local in CDN_MAP:
        html = html.replace(url, local)
    has_viewport = re.search(r"<meta[^>]+name=[\"']viewport[\"']", html, re.I)
    head = "<!-- pwa:begin -->\n"
    if not has_viewport:
        head += '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
    head += ('<link rel="manifest" href="/manifest.webmanifest">\n'
             '<meta name="theme-color" content="' + THEME + '">\n'
             '<meta name="mobile-web-app-capable" content="yes">\n'
             '<meta name="apple-mobile-web-app-capable" content="yes">\n'
             '<meta name="apple-mobile-web-app-status-bar-style" content="black">\n'
             '<meta name="apple-mobile-web-app-title" content="WinterTask">\n'
             '<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">\n'
             '<link rel="icon" type="image/svg+xml" href="/favicon.svg">\n'
             '<link rel="stylesheet" href="/pwa.css">\n'
             "<!-- pwa:end -->\n")
    body = '<!-- pwa:begin -->\n<script src="/pwa.js" defer></script>\n<!-- pwa:end -->\n'
    low = html.lower()
    i = low.find("</head>")
    if i == -1:
        raise SystemExit("index.html: не найден </head>")
    html = html[:i] + head + html[i:]
    j = html.lower().rfind("</body>")
    html = (html + body) if j == -1 else html[:j] + body + html[j:]
    write("index.html", html, backup=False)


def patch_server():
    src = open("server.py", encoding="utf-8").read()
    if not os.path.exists("server.py.bak"):
        write("server.py.bak", src, backup=False)
    src = re.sub(r"# --- pwa:begin.*?# --- pwa:end ---\n?", "", src, flags=re.S)
    m = re.search(r"(?m)^if\s+__name__\s*==\s*['\"]__main__['\"]\s*:", src)
    if not m:
        raise SystemExit("server.py: не найден блок if __name__ == '__main__': — пришли файл, поправлю вручную")
    src = src[:m.start()] + SERVER_BLOCK + "\n\n" + src[m.start():]
    write("server.py", src, backup=False)


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "192.168.1.50"
    finally:
        s.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ip", help="LAN-IP сервера для HTTPS-сертификата")
    ap.add_argument("--force-vendor", action="store_true")
    ap.add_argument("--force-icons", action="store_true")
    args = ap.parse_args()
    ip = args.ip or lan_ip()

    print("[1/6] Библиотеки локально (для офлайна)…")
    fetch_vendor(args.force_vendor)
    print("[2/6] Иконки…")
    make_icons(args.force_icons)
    print("[3/6] PWA-файлы…")
    write("manifest.webmanifest", MANIFEST, backup=False)
    write("pwa.css", PWA_CSS, backup=False)
    write("pwa.js", PWA_JS, backup=False)
    write("offline.html", OFFLINE_HTML, backup=False)
    write("favicon.svg", FAVICON, backup=False)
    h = hashlib.sha256()
    for p in ["manifest.webmanifest", "pwa.css", "pwa.js", "offline.html", "favicon.svg",
              "icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png",
              "icons/apple-touch-icon.png", "vendor/chart.umd.min.js",
              "vendor/xlsx.full.min.js", "vendor/html2pdf.bundle.min.js"]:
        h.update(open(p, "rb").read())
    write("sw.js", SW_JS.replace("__VERSION__", "wt-" + h.hexdigest()[:12]), backup=False)
    print("[4/6] Патч index.html и server.py…")
    patch_index()
    patch_server()
    print("[5/6] Docker + HTTPS (Caddy)…")
    write("requirements.txt", REQUIREMENTS)
    write("wsgi.py", WSGI)
    write("entrypoint.sh", ENTRYPOINT)
    write("Dockerfile", DOCKERFILE)
    write("docker-compose.yml", COMPOSE)
    write(".dockerignore", DOCKERIGNORE)
    write("Caddyfile", "{\n\tlocal_certs\n}\n\nhttps://" + ip + ", https://localhost {\n\ttls internal\n\tencode gzip\n\treverse_proxy wintertask:5000\n}\n")
    print("[6/6] Готово.\n")
    print("Дальше:")
    print("  docker compose up -d --build")
    print("  docker cp wintertask-caddy:/data/caddy/pki/authorities/local/root.crt ./wintertask-root.crt")
    print("  Телефон: установи wintertask-root.crt как сертификат ЦС, открой https://" + ip)
    print("  В приложении появится кнопка «Установить приложение» (iOS: Поделиться → На экран «Домой»).")
    print("Если IP сервера сменится: python pwa_setup.py --ip НОВЫЙ_IP && docker compose up -d --build")


if __name__ == "__main__":
    main()