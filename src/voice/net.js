/* NOX · голосовой слой · сеть: STT / TTS / barge-in.
   Статусы — те же, что в src/api.js (LIVE/HOLD/OFFLINE/FAIL/NA), классификация — через classify() из api.js.
   Нет эндпоинта (404/405/501) или данных (503 без тела) → HOLD, без имитации ответа. */
import { url } from '../config.js';
import { classify, STATUS, stopTurn } from '../api.js';
import { VOICE_CFG } from './config.js';

export { stopTurn };

async function postRaw(path, { body, contentType, timeout, signal }) {
  const t0 = performance.now();
  const ctl = new AbortController();
  const to = setTimeout(() => ctl.abort(), timeout);
  const onAbort = () => ctl.abort();
  signal?.addEventListener('abort', onAbort);
  const out = { url: path, ms: 0, http: 0, ok: false, data: null, text: '', net: false, error: '', ctype: '', blob: null };
  try {
    const res = await fetch(url(path), {
      method: 'POST', cache: 'no-store', signal: ctl.signal,
      headers: { 'Content-Type': contentType }, body,
    });
    out.http = res.status;
    out.ok = res.ok;
    out.ctype = res.headers.get('content-type') || '';
    if (res.ok && /^audio\//.test(out.ctype)) {
      out.blob = await res.blob();
    } else {
      out.text = await res.text();
      if (/json/.test(out.ctype) || /^\s*[{[]/.test(out.text)) {
        try { out.data = JSON.parse(out.text); } catch { /* не JSON */ }
      } else if (res.ok && out.text) {
        out.net = true; out.error = 'ответ не JSON (не NOX?)';   // HTML-заглушка хостинга ≠ данные NOX
      }
    }
  } catch (e) {
    out.net = true;
    out.error = signal?.aborted ? 'отменено пользователем'
      : (e && e.name === 'AbortError' ? 'нет ответа за ' + Math.round(timeout / 1000) + ' с' : 'сеть недоступна');
  } finally {
    clearTimeout(to);
    signal?.removeEventListener('abort', onAbort);
    out.ms = Math.round(performance.now() - t0);
  }
  return out;
}

/* STT: WAV (audio/wav) → { status, text?, reason }. Текст принимается только из JSON-поля text. */
export async function transcribe(wavBuffer, { signal } = {}) {
  const r = await postRaw(VOICE_CFG.STT_PATH, {
    body: wavBuffer, contentType: 'audio/wav', timeout: VOICE_CFG.TIMEOUT_MS.stt, signal,
  });
  const cls = classify(r);
  if (cls.status !== STATUS.LIVE) return { status: cls.status, reason: cls.reason, http: r.http, ms: r.ms };
  if (typeof r.data.text !== 'string') return { status: STATUS.FAIL, reason: 'ответ без поля text', http: r.http, ms: r.ms };
  const text = r.data.text.trim();
  if (!text) return { status: STATUS.NA, reason: 'речь не распознана', http: r.http, ms: r.ms };
  return { status: STATUS.LIVE, text, http: r.http, ms: r.ms };
}

/* TTS: текст → { status, blob? (audio/*), reason }.
   Потоковый ответ (text/event-stream, SSE/PCM из инвентаря 3.5.1) клиентом не разбирается: контракт не подтверждён → HOLD. */
export async function synthesize(text, { signal, voice = VOICE_CFG.TTS_VOICE } = {}) {
  const body = JSON.stringify(voice ? { text, voice } : { text });
  const r = await postRaw(VOICE_CFG.TTS_PATH, {
    body, contentType: 'application/json', timeout: VOICE_CFG.TIMEOUT_MS.tts, signal,
  });
  if (r.ok && r.blob && r.blob.size > 0) return { status: STATUS.LIVE, blob: r.blob, http: r.http, ms: r.ms };
  if (/event-stream/.test(r.ctype)) {
    return { status: STATUS.HOLD, reason: 'потоковый TTS (SSE/PCM) не подтверждён контрактом; ожидается готовое аудио audio/*', http: r.http, ms: r.ms };
  }
  const cls = classify(r);
  if (cls.status === STATUS.LIVE) return { status: STATUS.FAIL, reason: 'ответ без аудио', http: r.http, ms: r.ms };
  return { status: cls.status, reason: cls.reason, http: r.http, ms: r.ms };
}

/* Barge-in: сервер прекращает генерацию озвучки (POST /voice/barge, [П] в инвентаре). */
export async function bargeIn({ conversation_id, turn_id }) {
  const r = await postRaw(VOICE_CFG.BARGE_PATH, {
    body: JSON.stringify({ conversation_id, turn_id: turn_id || undefined }),
    contentType: 'application/json', timeout: VOICE_CFG.TIMEOUT_MS.barge,
  });
  const cls = classify(r);
  return { status: cls.status, reason: cls.reason, http: r.http, ms: r.ms };
}
