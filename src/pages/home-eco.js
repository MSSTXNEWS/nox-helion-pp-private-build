/* Главная как экосистема (аналог VK): NOX ID · поиск по сервисам · группы сервисов-органов · лента событий.
   Данные только реальные: реестр ROUTES (noxCatalog/ECOSYSTEM), localStorage (персона, закрепления), /v7/state/notify и журнал действий.
   Нет данных → «н/д» / «Событий пока нет». Поиск — готовый Fuse.js (vendor/fuse.mjs). */
import Fuse from '../../vendor/fuse.mjs';
import { noxCatalog } from '../market/nox-catalog.js';
import { getWorld, WORLDS } from '../worlds.js';
import { call } from '../api.js';
import { icon } from '../icons.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const J = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const S = (k, d = '') => { try { return localStorage.getItem(k) ?? d; } catch { return d; } };
const tile = (a) => `<a class="eco-t" href="${esc(a.href)}" data-cv-hu="${a.hue ?? 220}"><span class="eco-i" aria-hidden="true">${a.icon ? icon(a.icon, 22) : ''}</span><span class="eco-n">${esc(a.name)}</span></a>`;

export function mountEco(host) {
  const cat = noxCatalog(), all = cat.shelves.flatMap((s) => s.items), w = WORLDS.find((x) => x.id === getWorld());
  const persona = S('nox.persona.active'), fav = J('nox.fav', []).map((id) => all.find((a) => a.id === id)).filter(Boolean).slice(0, 8);
  const fuse = new Fuse(all, { keys: ['name', 'genre', 'desc'], threshold: 0.35, ignoreLocation: true });
  host.innerHTML = `<section class="eco" aria-label="Экосистема NOX">
    <div class="eco-id hm-card"><b>NOX ID</b><span>Создатель</span><span class="dim">Мир: ${esc(w?.name ?? 'н/д')} · Персона: ${esc(persona || 'не выбрана')}</span><span class="dim">Сервисов в экосистеме: ${all.length}</span></div>
    <form class="eco-q" role="search"><label class="sr-label" for="ecoQ">Поиск по сервисам</label><input id="ecoQ" type="search" placeholder="Поиск по сервисам NOX" autocomplete="off"></form>
    <div id="ecoRes" class="eco-grid" hidden></div>
    <div id="ecoGroups">${fav.length ? `<h2 class="eco-h">Закреплённые</h2><div class="eco-grid">${fav.map(tile).join('')}</div>` : ''}
      ${cat.shelves.map((s) => `<h2 class="eco-h" id="eg-${esc(s.id)}">${esc(s.title)}</h2><div class="eco-grid" role="group" aria-labelledby="eg-${esc(s.id)}">${s.items.map(tile).join('')}</div>`).join('')}</div>
    <h2 class="eco-h">Лента событий</h2><ul id="ecoFeed" class="eco-feed" aria-live="polite"><li class="dim">загрузка…</li></ul></section>`;
  const q = host.querySelector('#ecoQ'), res = host.querySelector('#ecoRes'), groups = host.querySelector('#ecoGroups');
  host.querySelector('.eco-q').addEventListener('submit', (e) => e.preventDefault());
  q.addEventListener('input', () => {
    const v = q.value.trim();
    if (!v) { res.hidden = true; groups.hidden = false; return; }
    const r = fuse.search(v).slice(0, 12).map((x) => x.item); groups.hidden = true; res.hidden = false;
    res.innerHTML = r.length ? r.map(tile).join('') : '<p class="dim">Сервисов не найдено</p>';
  });
  const feed = host.querySelector('#ecoFeed'); let alive = true;
  (async () => {
    const r = await call('/v7/state/notify'), d = r.cls.status === 'LIVE' ? r.data : null, arr = d ? (Array.isArray(d) ? d : d.items || d.events || d.data?.items || d.data || []) : [];
    const srv = (Array.isArray(arr) ? arr : []).map((x) => ({ src: 'сервер', ts: x.ts ?? x.time ?? null, t: x.title ?? x.text ?? x.message ?? '' })).filter((x) => x.t);
    const loc = J('nox.journal', []).slice(-20).map((x) => ({ src: 'журнал', ts: x.ts ?? null, t: x.title || x.action || x.category || '' })).filter((x) => x.t);
    const items = [...srv, ...loc].sort((a, b) => (b.ts || 0) - (a.ts || 0)).slice(0, 8);
    if (!alive) return;
    feed.innerHTML = items.length ? items.map((x) => `<li><span class="dim">${esc(x.src)}${x.ts ? ' · ' + new Date(x.ts).toLocaleString('ru-RU', { dateStyle: 'short', timeStyle: 'short' }) : ''}</span> ${esc(x.t)}</li>`).join('')
      : `<li class="dim">Событий пока нет${r.cls.status === 'LIVE' ? '' : ' (сервер: ' + esc(r.cls.status) + ')'}</li>`;
  })();
  return () => { alive = false; };
}
