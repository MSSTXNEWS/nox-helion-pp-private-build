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
      /* Контракт K1 (read-only): GET /v7/health/routes → {routes:{id:{state:'works'|'hold'|'no-data',reason,ts}}, events:{id:int}}; резерв — GET /v7/organs_status → [{id,status,events}].
         Эндпоинта нет/ошибка → плитки без статуса («Нет данных»); «Работает» только если источник так сказал. */
      let live = null;
      const get = async (u) => { try { const r = await fetch(u, { signal, credentials: 'same-origin', headers: { accept: 'application/json' } }); return r.ok ? await r.json() : null; } catch (e) { if (e?.name === 'AbortError') throw e; return null; } };
      const j = await get('/v7/health/routes');
      if (j && typeof j.routes === 'object' && j.routes) live = new Map(Object.entries(j.routes).map(([id, o]) => [id, { status: o?.state, events: j.events?.[id] }]));
      else { const k = await get('/v7/organs_status'); const a = Array.isArray(k) ? k : k?.organs; if (Array.isArray(a)) live = new Map(a.filter((o) => o && typeof o.id === 'string').map((o) => [o.id, o])); }
      if (live) {
        const norm = (s) => (s === 'works' || s === 'live' || s === 'real' || s === 'ok' ? 'live' : s === 'hold' ? 'hold' : 'no-data');
        for (const sh of base.shelves || []) for (const it of sh.items || []) { const o = live.get(it.id); if (o) { it.state = norm(o.status); it.events = o.events; } }
      }
      return { ...toTilesCatalog(base), source: live ? 'health_routes' : 'routes' };
    }
  };
}
