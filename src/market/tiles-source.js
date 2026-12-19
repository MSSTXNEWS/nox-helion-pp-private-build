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
      return { ...toTilesCatalog(await getFallbackCatalog()), source: 'routes' };
    }
  };
}
