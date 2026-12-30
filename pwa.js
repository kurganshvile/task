(function () {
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
