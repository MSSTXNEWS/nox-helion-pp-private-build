/* NOX · клиент API с ЧЕСТНОЙ классификацией статуса. Статус берётся из тела ответа и транспорта, не придумывается:
   LIVE   — HTTP 2xx, тело непустое, status не HOLD/FAIL.
   HOLD   — тело {status:"HOLD"} (HTTP 200 по MAP), 503 с телом (источник отключён) или 404/405 (эндпоинта нет — бэкенд не подключён); причина = reason из тела.
   OFFLINE— нет связи/таймаут/ответ не от NOX (сеть, 502/504, HTML вместо JSON).
   FAIL   — HTTP 4xx/5xx без HOLD, либо тело {ok:false}/{status:"FAIL"|"ERROR"}.
   NA     — ответ получен, но данных нет (null/пусто): «н/д», ничего не рисуем. */
import { url as cfgUrl } from './config.js';
export const STATUS = { LIVE: 'LIVE', HOLD: 'HOLD', OFFLINE: 'OFFLINE', FAIL: 'FAIL', NA: 'NA' };
const norm = (s) => String(s ?? '').trim().toUpperCase();

export function classify(r) {
  const out = { status: STATUS.NA, reason: '', source: r.url || '', ms: r.ms ?? null, ts: Date.now(), http: r.http ?? 0 };
  if (r.net) { out.status = STATUS.OFFLINE; out.reason = r.error || 'нет связи'; return out; }
  const d = r.data, bs = d && typeof d === 'object' ? norm(d.status) : '';
  const why = d && typeof d === 'object' ? (d.reason || d.hold_reason || d.message || d.error || '') : '';
  if (bs === 'HOLD') { out.status = STATUS.HOLD; out.reason = String(why) || 'HOLD: причина не передана'; return out; }
  if (r.http === 503 && d && typeof d === 'object') { out.status = STATUS.HOLD; out.reason = String(why) || 'источник отключён (503)'; return out; }
  if (r.http === 404 || r.http === 405 || r.http === 501) { out.status = STATUS.HOLD; out.reason = 'эндпоинт не найден или не реализован (' + r.http + '): бэкенд не подключён'; return out; }
  if (r.http === 502 || r.http === 504 || r.http === 0) { out.status = STATUS.OFFLINE; out.reason = 'шлюз не отвечает (' + r.http + ')'; return out; }
  if (!r.ok) { out.status = STATUS.FAIL; out.reason = String(why) || 'HTTP ' + r.http; return out; }
  if (d && typeof d === 'object' && (d.ok === false || bs === 'FAIL' || bs === 'ERROR')) { out.status = STATUS.FAIL; out.reason = String(why) || 'сервер сообщил об ошибке'; return out; }
  if (d == null || (typeof d === 'object' && !Object.keys(d).length) || (d && d.data === null)) { out.status = STATUS.NA; out.reason = 'ответ без данных'; return out; }
  out.status = STATUS.LIVE; return out;
}

/** запрос, который не бросает исключений; возвращает сырой результат + классификацию */
export async function call(url, { method = 'GET', body, timeout = 7000, signal } = {}) {
  const t0 = performance.now(), ctl = new AbortController(), to = setTimeout(() => ctl.abort(), timeout);
  signal?.addEventListener('abort', () => ctl.abort());
  const base = { url, ms: 0, http: 0, ok: false, data: null, text: '', net: false, error: '' };
  try {
    const res = await fetch(cfgUrl(url), { method, cache: 'no-store', signal: ctl.signal, headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined, body: body !== undefined ? JSON.stringify(body) : undefined });
    base.ms = Math.round(performance.now() - t0); base.http = res.status; base.ok = res.ok;
    base.text = await res.text();
    const ct = res.headers.get('content-type') || '';
    if (/json/.test(ct) || /^\s*[{[]/.test(base.text)) { try { base.data = JSON.parse(base.text); } catch { /* не JSON */ } }
    else if (res.ok && base.text) { base.net = true; base.error = 'ответ не JSON (не NOX?)'; }   // HTML-заглушка хостинга ≠ данные NOX
  } catch (e) {
    base.ms = Math.round(performance.now() - t0); base.net = true;
    base.error = e && e.name === 'AbortError' ? 'нет ответа за ' + Math.round(timeout / 1000) + ' с' : 'сеть недоступна';
  } finally { clearTimeout(to); }
  base.cls = classify(base); return base;
}

/** опрос; fn(result) на каждый ответ; возвращает stop() */
export function poll(url, fn, every = 15000) {
  let alive = true, t;
  const tick = async () => { if (!alive) return; if (!document.hidden) fn(await call(url)); t = setTimeout(tick, every); };
  tick(); return () => { alive = false; clearTimeout(t); };
}

/* ---- чат: протокол из сборки web_unify (POST /api/turn → NDJSON кадры meta/delta/level/error/done; STOP: POST /api/turn/stop) ---- */
/* реестр идущих ходов: общий STOP прерывает любой ход с любой страницы; html[data-nox-busy] — «есть что останавливать» */
const turns = new Set();
/* приложения apps/* идут во фрейме: занятость и общий STOP оболочки должны доходить до них */
const shell = (() => { try { return typeof window !== 'undefined' && window.parent !== window ? window.parent.document : null; } catch { return null; } })();
const markBusy = () => { if (typeof document === 'undefined') return; for (const [doc, key] of [[document, 'noxBusy'], [shell, 'noxBusyApp']]) { if (!doc) continue; if (turns.size) doc.documentElement.dataset[key] = '1'; else delete doc.documentElement.dataset[key]; } };
if (shell) { const relay = () => document.dispatchEvent(new CustomEvent('nox:stop')); shell.addEventListener('nox:stop', relay); window.addEventListener('pagehide', () => { shell.removeEventListener('nox:stop', relay); turns.forEach((t) => t.ctl.abort()); delete shell.documentElement.dataset.noxBusyApp; }); }
if (typeof document !== 'undefined') document.addEventListener('nox:stop', () => {
  const list = [...turns]; let answered = false; const mark = () => { answered = true; }; document.addEventListener('nox:stop-done', mark, { once: true });
  const acks = list.map((t) => { t.ctl.abort(); return stopTurn(t.cid, t.turnId); });
  /* чат присылает свою квитанцию сам; если никто не ответил — сообщаем по факту прерванных ходов */
  Promise.allSettled(acks).then(() => setTimeout(() => { document.removeEventListener('nox:stop-done', mark); if (!answered) document.dispatchEvent(new CustomEvent('nox:stop-done', { detail: { ok: list.length > 0 } })); }, 150));
});
export async function streamTurn(o) {
  const t = { cid: o.cid, turnId: '', ctl: new AbortController() }; o.signal?.addEventListener('abort', () => t.ctl.abort()); if (o.signal?.aborted) t.ctl.abort();
  turns.add(t); markBusy();
  try { return await runTurn({ ...o, signal: t.ctl.signal, onMeta: (f) => { t.turnId = f.turn_id || t.turnId; o.onMeta?.(f); } }); }
  finally { turns.delete(t); markBusy(); }
}
async function runTurn({ cid, message, mode = 'auto', length = 'normal', options, signal, onMeta, onDelta, onLevel, onCard }) {
  const res = await fetch(cfgUrl('/api/turn'), { method: 'POST', headers: { 'Content-Type': 'application/json' }, signal, body: JSON.stringify({ conversation_id: cid, message, mode, length, ...(options ? { options } : {}), source: 'full' }) });
  if (!res.ok) { let m = 'HTTP ' + res.status; try { const j = await res.json(); m = j.reason || j.error || m; } catch { /* не JSON */ } const e = new Error(m); e.http = res.status; throw e; }
  const rd = res.body.getReader(), dec = new TextDecoder(); let buf = '', done = null, err = null;
  for (;;) {
    const { value, done: d } = await rd.read(); if (d) break; buf += dec.decode(value, { stream: true });
    let k; while ((k = buf.indexOf('\n')) >= 0) {
      const line = buf.slice(0, k).trim(); buf = buf.slice(k + 1); if (!line) continue; let f; try { f = JSON.parse(line); } catch { continue; }
      if (f.t === 'meta') onMeta?.(f); else if (f.t === 'delta') onDelta?.(f.text, f); else if (f.t === 'level') onLevel?.(f.level, f);
      else if (/^card_/.test(f.t)) onCard?.(f); else if (f.t === 'error') err = f; else if (f.t === 'done') done = f;
    }
  }
  if (err && (!done || done.status === 'error')) { const e = new Error(err.error || 'ошибка хода'); e.partial = err.partial; throw e; }
  if (!done) throw new Error('поток оборвался до завершения');
  return done;
}
export const stopTurn = (cid, turnId) => call('/api/turn/stop', { method: 'POST', body: { conversation_id: cid, turn_id: turnId || undefined }, timeout: 10000 });

/* ---- Дизайнер-2 (2026-12-10): liveStore — адаптер канала /live/* (OPUS-01). Эндпоинт НЕ подтверждён (HOLD): 404/405/501 → HOLD, сеть → OFFLINE, поле отсутствует → undefined («н/д»).
   Ничего не имитируется. Опрос 30 с и только пока есть подписчики и вкладка видна. ---- */
export const liveStore = (() => {
  let st = { status: 'NA', reason: 'ещё не проверялось', data: null, ts: 0, source: '/live/signals' }; const subs = new Set(); let timer = null, alive = false;
  const emit = () => subs.forEach((f) => { try { f(st); } catch { /* подписчик не должен ломать канал */ } });
  const probe = async () => { const r = await call('/live/signals'); st = { ...r.cls, source: '/live/signals', data: r.cls.status === 'LIVE' ? (r.data?.data && typeof r.data.data === 'object' ? r.data.data : r.data) : null }; emit(); };
  const loop = async () => { if (!alive) return; if (!document.hidden) await probe(); timer = setTimeout(loop, 30000); };
  return {
    get state() { return st; },
    /** значение поля сигнала (presence|cascade|cores|context|advisors|idle|load|ledger_tail) либо undefined */
    field(name) { return st.status === 'LIVE' && st.data && typeof st.data === 'object' ? st.data[name] : undefined; },
    subscribe(fn) { subs.add(fn); fn(st); if (!alive) { alive = true; loop(); } return () => { subs.delete(fn); if (!subs.size) { alive = false; clearTimeout(timer); } }; }
  };
})();
