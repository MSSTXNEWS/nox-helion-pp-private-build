/* NOX mobile SW: оболочка офлайн (cache-first), API никогда не кэшируется. Версию менять при релизе. */
const V = 'nox-mobile-v2', SHELL = ['./', 'index.html', 'css/base.css', 'css/app.css', 'js/main.js', 'js/core.js', 'js/api.js', 'js/lib.js', 'js/views.js', 'js/chat.js', 'js/studios1.js', 'js/studios2.js', 'js/scenes.js', 'js/feed.js', 'js/push.js', 'css/wow.css', 'config.runtime.js', 'manifest.webmanifest', 'icon.svg', 'fonts/inter-cyrillic-wght-normal.woff2', 'fonts/inter-latin-wght-normal.woff2'];
self.addEventListener('install', (e) => { e.waitUntil(caches.open(V).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting())); });
self.addEventListener('activate', (e) => { e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== V).map((k) => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', (e) => { const u = new URL(e.request.url); if (e.request.method !== 'GET' || u.origin !== location.origin || /^\/(api|v7)\//.test(u.pathname)) return;
  e.respondWith(fetch(e.request).then((r) => { const cp = r.clone(); caches.open(V).then((c) => c.put(e.request, cp)); return r; }).catch(() => caches.match(e.request).then((m) => m || caches.match('index.html')))); });
/* Пуш: полезная нагрузка JSON {title, body, url}; без нагрузки показываем нейтральное «Есть обновление» (ничего не выдумываем). */
self.addEventListener('push', (e) => { let d = {}; try { d = e.data ? e.data.json() : {}; } catch { d = { body: e.data ? e.data.text() : '' }; }
  e.waitUntil(self.registration.showNotification(d.title || 'NOX', { body: d.body || 'Есть обновление', icon: 'icon.svg', badge: 'icon.svg', tag: d.tag || 'nox', data: { url: d.url || './#/world' } })); });
self.addEventListener('notificationclick', (e) => { e.notification.close(); const u = new URL((e.notification.data && e.notification.data.url) || './', self.registration.scope).href;
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((cs) => { for (const c of cs) { if ('focus' in c) { c.navigate(u); return c.focus(); } } return self.clients.openWindow(u); })); });
