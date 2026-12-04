/* NOX mobile SW: оболочка офлайн (cache-first), API никогда не кэшируется. Версию менять при релизе. */
const V = 'nox-mobile-v1', SHELL = ['./', 'index.html', 'css/base.css', 'css/app.css', 'js/main.js', 'js/core.js', 'js/api.js', 'js/lib.js', 'js/views.js', 'js/chat.js', 'js/studios1.js', 'js/studios2.js', 'config.runtime.js', 'manifest.webmanifest', 'icon.svg', 'fonts/inter-cyrillic-wght-normal.woff2', 'fonts/inter-latin-wght-normal.woff2'];
self.addEventListener('install', (e) => { e.waitUntil(caches.open(V).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting())); });
self.addEventListener('activate', (e) => { e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== V).map((k) => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', (e) => { const u = new URL(e.request.url); if (e.request.method !== 'GET' || u.origin !== location.origin || /^\/(api|v7)\//.test(u.pathname)) return;
  e.respondWith(fetch(e.request).then((r) => { const cp = r.clone(); caches.open(V).then((c) => c.put(e.request, cp)); return r; }).catch(() => caches.match(e.request).then((m) => m || caches.match('index.html')))); });
