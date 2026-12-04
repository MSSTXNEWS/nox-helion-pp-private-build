/* NOX mobile: клиент razum. Контракт не меняется: /api/turn (NDJSON), /api/turn/stop, /api/conv/<id>, /api/notes, /v7/health.
   Статусы честные: LIVE / HOLD (нет эндпоинта или status:HOLD) / OFFLINE (нет связи) / FAIL / NA. Ничего не имитируется. */
export const base = () => (localStorage.getItem('nox.api') ?? (window.NOX_API && window.NOX_API.base) ?? '').replace(/\/$/, '');
export const url = (p) => base() + p;

export function classify(r) {
  const d = r.data, bs = d && typeof d === 'object' ? String(d.status || '').toUpperCase() : '';
  const why = d && typeof d === 'object' ? (d.reason || d.hold_reason || d.message || d.error || '') : '';
  if (r.net) return { status: 'OFFLINE', reason: r.error || 'нет связи' };
  if (bs === 'HOLD') return { status: 'HOLD', reason: String(why) || 'HOLD: причина не передана' };
  if ([404, 405, 501].includes(r.http)) return { status: 'HOLD', reason: 'эндпоинт не реализован на сервере (' + r.http + ')' };
  if (r.http === 503) return { status: 'HOLD', reason: String(why) || 'источник отключён (503)' };
  if ([0, 502, 504].includes(r.http)) return { status: 'OFFLINE', reason: 'шлюз не отвечает' };
  if (!r.ok) return { status: 'FAIL', reason: String(why) || 'HTTP ' + r.http };
  if (d && (d.ok === false || bs === 'FAIL' || bs === 'ERROR')) return { status: 'FAIL', reason: String(why) || 'ошибка сервера' };
  if (d == null || (typeof d === 'object' && !Object.keys(d).length)) return { status: 'NA', reason: 'ответ без данных' };
  return { status: 'LIVE', reason: '' };
}

/** запрос без исключений: { data, text, http, ok, cls:{status,reason} } */
export async function call(path, { method = 'GET', body, timeout = 7000, signal } = {}) {
  const r = { http: 0, ok: false, data: null, text: '', net: false, error: '' };
  const ctl = new AbortController(), to = setTimeout(() => ctl.abort(), timeout);
  signal?.addEventListener('abort', () => ctl.abort());
  try {
    const res = await fetch(url(path), { method, cache: 'no-store', signal: ctl.signal, headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined, body: body !== undefined ? JSON.stringify(body) : undefined });
    r.http = res.status; r.ok = res.ok; r.text = await res.text();
    if (/^\s*[{[]/.test(r.text)) { try { r.data = JSON.parse(r.text); } catch { /* не JSON */ } }
    else if (res.ok && r.text) { r.net = true; r.error = 'ответ не JSON (не NOX)'; }
  } catch (e) { r.net = true; r.error = e && e.name === 'AbortError' ? 'нет ответа за ' + Math.round(timeout / 1000) + ' с' : 'сеть недоступна'; }
  finally { clearTimeout(to); }
  r.cls = classify(r); return r;
}

/** POST /api/turn → NDJSON кадры meta|delta|level|error|done */
export async function streamTurn({ cid, message, mode = 'auto', length = 'normal', signal, onMeta, onDelta, onLevel }) {
  const res = await fetch(url('/api/turn'), { method: 'POST', headers: { 'Content-Type': 'application/json' }, signal, body: JSON.stringify({ conversation_id: cid, message, mode, length, source: 'full' }) });
  if (!res.ok) { let m = 'HTTP ' + res.status; try { const j = await res.json(); m = j.reason || j.error || m; } catch { /* не JSON */ } const e = new Error(m); e.http = res.status; throw e; }
  const rd = res.body.getReader(), dec = new TextDecoder(); let buf = '', done = null, err = null;
  for (;;) {
    const { value, done: d } = await rd.read(); if (d) break; buf += dec.decode(value, { stream: true });
    let k; while ((k = buf.indexOf('\n')) >= 0) {
      const line = buf.slice(0, k).trim(); buf = buf.slice(k + 1); if (!line) continue; let f; try { f = JSON.parse(line); } catch { continue; }
      if (f.t === 'meta') onMeta?.(f); else if (f.t === 'delta') onDelta?.(f.text, f); else if (f.t === 'level') onLevel?.(f.level, f);
      else if (f.t === 'error') err = f; else if (f.t === 'done') done = f;
    }
  }
  if (err && (!done || done.status === 'error')) { const e = new Error(err.error || 'ошибка хода'); e.partial = err.partial; throw e; }
  if (!done) throw new Error('поток оборвался до завершения');
  return done;
}
export const stopTurn = (cid, turnId) => call('/api/turn/stop', { method: 'POST', body: { conversation_id: cid, turn_id: turnId || undefined }, timeout: 8000 });

/** разовый ответ модели через /api/turn (для студий: Писатель, Перевод, Юр) */
export async function ask(message, { mode = 'auto', cid = 'mob-' + Math.random().toString(36).slice(2, 10), onDelta, signal } = {}) {
  let text = ''; await streamTurn({ cid, message, mode, signal, onDelta: (t) => { text += t; onDelta?.(text); } }); return text;
}

/** НОВЫЕ эндпоинты /v7/*: если сервер их не знает, возвращается { hold:true, reason } вместо падения */
export async function v7(path, body) {
  const r = await call(path, { method: body === undefined ? 'GET' : 'POST', body, timeout: 20000 });
  if (r.cls.status === 'LIVE') return { ok: true, data: r.data };
  return { ok: false, hold: r.cls.status === 'HOLD' || r.cls.status === 'OFFLINE', status: r.cls.status, reason: r.cls.reason };
}
