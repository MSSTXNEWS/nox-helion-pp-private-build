/* NOX · хранилище заметок (единое для раздела «Заметки», правой панели чата и действия «Сохранить в заметки»).
   Источник правды в браузере: localStorage `nox.notes` = [{id, t, ts, src?, cid?, mid?}] (формат совместим со старым: записи без id получают id при чтении).
   Сервер: razum web_server — GET /api/notes → {ok, notes:[{id,text,ts}]}, POST /api/notes {notes:[…]} (ПОЛНАЯ замена списка, text ≤ 4000).
   Синхронизация честная: объединение по id (новее ts выигрывает) минус «надгробия» локальных удалений; POST только после успешного GET (чтобы не затереть сервер
   неполным списком). Нет эндпоинта / сеть → статус HOLD/OFFLINE, заметки остаются локально, ничего не имитируется. */
import { call } from '../api.js';

const KEY = 'nox.notes', DEL = 'nox.notes.del', MAXT = 4000;
const J = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const W = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } };
export const uid = () => (crypto.randomUUID ? crypto.randomUUID().slice(0, 18) : 'n' + Date.now().toString(36) + Math.random().toString(36).slice(2, 8));
const ms = (t) => (t > 1e12 ? t : t * 1000);

/** состояние синхронизации: LOCAL (ещё не пробовали) | LIVE | HOLD (эндпоинта нет) | OFFLINE | FAIL */
export const syncState = { status: 'LOCAL', reason: 'сервер ещё не опрашивался', at: 0 };
const bus = new EventTarget();
export const onChange = (fn) => { const f = () => fn(); bus.addEventListener('c', f); const s = (e) => { if (e.key === KEY || e.key === null) fn(); }; addEventListener('storage', s); return () => { bus.removeEventListener('c', f); removeEventListener('storage', s); }; };
const emit = () => bus.dispatchEvent(new Event('c'));

export function list() {
  const a = J(KEY, []); let dirty = false;
  for (const n of a) { if (!n.id) { n.id = uid(); dirty = true; } if (typeof n.t !== 'string') { n.t = String(n.t ?? ''); dirty = true; } }
  if (dirty) W(KEY, a);
  return a;
}
const save = (a, push = true) => { W(KEY, a); emit(); if (push) schedule(); };

export function add({ t, src = 'panel', cid = '', mid = '' }) {
  t = String(t || '').trim().slice(0, MAXT); if (!t) return null;
  const a = list(); if (mid) { const d = a.find((x) => x.mid === mid); if (d) { d.ts = Date.now(); save(a); return d; } }
  const n = { id: uid(), t, ts: Date.now(), src, ...(cid ? { cid } : {}), ...(mid ? { mid } : {}) }; a.unshift(n); save(a); return n;
}
export function update(id, t) { const a = list(), n = a.find((x) => x.id === id); if (!n) return null; n.t = String(t).slice(0, MAXT); n.ts = Date.now(); save(a); return n; }
export function remove(id) {
  const a = list(), i = a.findIndex((x) => x.id === id); if (i < 0) return null;
  const [n] = a.splice(i, 1); const d = J(DEL, []); if (!d.includes(id)) d.push(id); W(DEL, d.slice(-500)); save(a); return { note: n, index: i };
}
export function restore({ note, index }) { const a = list(); if (a.some((x) => x.id === note.id)) return; a.splice(Math.min(index, a.length), 0, note); W(DEL, J(DEL, []).filter((x) => x !== note.id)); save(a); }

/* ---- синхронизация с /api/notes ---- */
let timer = 0, inflight = null;
const schedule = () => { clearTimeout(timer); timer = setTimeout(() => { sync(); }, 1800); };
export async function sync() {
  if (inflight) return inflight;
  return (inflight = (async () => {
    try {
      const r = await call('/api/notes', { timeout: 6000 });
      if (r.cls.status !== 'LIVE' || !Array.isArray(r.data?.notes)) { Object.assign(syncState, { status: r.cls.status === 'LIVE' ? 'FAIL' : r.cls.status, reason: r.cls.reason || 'ответ без списка notes', at: Date.now() }); return syncState; }
      const srv = r.data.notes.map((x) => ({ id: String(x.id), t: String(x.text ?? ''), ts: ms(Number(x.ts) || Date.now()) }));
      const tomb = new Set(J(DEL, [])), loc = list(), byId = new Map(loc.map((n) => [n.id, n]));
      for (const s of srv) { if (tomb.has(s.id)) continue; const l = byId.get(s.id); if (!l) byId.set(s.id, s); else if (s.ts > l.ts) { l.t = s.t; l.ts = s.ts; } }
      const merged = [...byId.values()].sort((a, b) => b.ts - a.ts);
      W(KEY, merged); emit();
      const body = merged.map((n) => ({ id: n.id, text: n.t.slice(0, MAXT), ts: n.ts }));
      const same = body.length === srv.length && body.every((b) => { const s = srv.find((x) => x.id === b.id); return s && s.t === b.text && s.ts === b.ts; });
      if (!same) {
        const p = await call('/api/notes', { method: 'POST', body: { notes: body }, timeout: 8000 });
        if (p.cls.status !== 'LIVE') { Object.assign(syncState, { status: p.cls.status, reason: 'запись на сервер: ' + (p.cls.reason || p.cls.status), at: Date.now() }); return syncState; }
      }
      W(DEL, []); Object.assign(syncState, { status: 'LIVE', reason: '', at: Date.now(), count: merged.length });
    } catch (e) { Object.assign(syncState, { status: 'FAIL', reason: String(e.message || e), at: Date.now() }); }
    finally { inflight = null; emit(); }
    return syncState;
  })());
}
addEventListener('online', () => { sync(); });
