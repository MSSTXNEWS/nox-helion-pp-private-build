/* Адаптер плиток функций NOX к РЕАЛЬНОМУ источнику состояния. Плитки = функции/студии/органы системы (не товары): иконка, название, статус, переход в раздел.
   Источник состояния: window.NOX_TILES_SOURCE (config.runtime.js) или ?tilessrc=<same-origin путь>; ответ — каталог { hero, chips, shelves:[{id,title,items:[{id,name,genre,icon,href,hue,state:'live'|'hold'|'no-data'}]}] }.
   Нет источника/сети/пустой ответ → реестр разделов NOX без статуса (подпись «Раздел NOX»). Результат помечается data.source = 'external' | 'routes'. */
import { toTilesCatalog } from './tiles-data.js';

export function tilesSourceUrl() {
  const q = /[?&]tilessrc=([^&#]+)/.exec(location.search + location.hash.replace(/^[^?]*/, ''));
  const raw = q ? decodeURIComponent(q[1]) : globalThis.NOX_TILES_SOURCE;
  if (typeof raw !== 'string' || !raw) return null;
  try { const u = new URL(raw, location.href); return u.origin === location.origin ? u.pathname + u.search : null; } catch { return null; }
}

export function sourceProvider(getFallbackCatalog, url = tilesSourceUrl()) {
  return {
    async load(signal) {
      if (signal?.aborted) throw new DOMException('Aborted', 'AbortError');
      if (url) {
        try {
          const r = await fetch(url, { signal, credentials: 'same-origin', headers: { accept: 'application/json' } });
          if (r.ok) {
            const j = await r.json();
            if (Array.isArray(j?.shelves) && j.shelves.some((s) => Array.isArray(s?.items) && s.items.length)) return { ...toTilesCatalog(j), source: 'external' };
          }
        } catch (e) { if (e?.name === 'AbortError') throw e; }
      }
      const base = await getFallbackCatalog();
      /* Контракт K1: GET /v7/organs_status → [{id,page,status,events}] (или {organs:[…]}). Эндпоинта нет/ошибка → плитки без статуса («Нет данных»). */
      let live = null;
      try {
        const r = await fetch('/v7/organs_status', { signal, credentials: 'same-origin', headers: { accept: 'application/json' } });
        if (r.ok) { const j = await r.json(); const a = Array.isArray(j) ? j : j?.organs; if (Array.isArray(a)) live = new Map(a.filter((o) => o && typeof o.id === 'string').map((o) => [o.id, o])); }
      } catch (e) { if (e?.name === 'AbortError') throw e; }
      if (live) {
        const norm = (s) => (s === 'real' || s === 'works' || s === 'live' || s === 'ok' ? 'live' : s === 'hold' ? 'hold' : 'no-data');
        for (const sh of base.shelves || []) for (const it of sh.items || []) { const o = live.get(it.id); if (o) { it.state = norm(o.status); it.events = o.events; } }
      }
      return { ...toTilesCatalog(base), source: live ? 'organs_status' : 'routes' };
    }
  };
}
