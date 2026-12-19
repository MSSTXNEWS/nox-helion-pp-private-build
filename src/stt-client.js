/* NOX · клиент распознавания речи K1: POST /v7/subtitles (GigaAM-v3 на :8093, лимит 25 МБ / 40 с, ответ — одна реплика).
   Веб режет первые ≤40 с звука, приводит к WAV 16 кГц моно (≈1,3 МБ) и отправляет СЫРЫМ телом (не multipart): K1 проксирует тело на
   nox_stt_v1 :8093 /transcribe и пробрасывает Content-Type. 503 stt_backend_down → HOLD (классификатор api.js). Ответ разбирается терпимо (cues[] | segments[] | text). Не LIVE → HOLD с причиной, без подделки. */
import { url as cfgUrl } from './config.js';
import { classify } from './api.js';

export const STT_MAX_SEC = 40, STT_MAX_BYTES = 25 * 1024 * 1024, STT_RATE = 16000;

/** Float32 [-1..1] моно → WAV (PCM16) */
export function wavFromFloat32(samples, rate = STT_RATE) {
  const n = samples.length, buf = new ArrayBuffer(44 + n * 2), v = new DataView(buf);
  const w = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  w(0, 'RIFF'); v.setUint32(4, 36 + n * 2, true); w(8, 'WAVE'); w(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, rate, true); v.setUint32(28, rate * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); w(36, 'data'); v.setUint32(40, n * 2, true);
  for (let i = 0; i < n; i++) { const s = Math.max(-1, Math.min(1, samples[i])); v.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true); }
  return new Blob([buf], { type: 'audio/wav' });
}

/** ответ K1 → [{s,e,t}] (пустой массив, если реплик нет) */
export function cuesFromResponse(d, fallbackEnd = 0) {
  if (!d || typeof d !== 'object') return [];
  const num = (x) => (Number.isFinite(+x) ? +x : null);
  const list = Array.isArray(d.cues) ? d.cues : Array.isArray(d.segments) ? d.segments : null;
  if (list) return list.map((c) => ({ s: num(c.s ?? c.start) ?? 0, e: num(c.e ?? c.end) ?? fallbackEnd, t: String(c.t ?? c.text ?? '').trim() })).filter((c) => c.t && c.e >= c.s);
  const t = String(d.text ?? d.t ?? '').trim();
  return t ? [{ s: num(d.s ?? d.start) ?? 0, e: num(d.e ?? d.end) ?? fallbackEnd, t }] : [];
}

/** файл (аудио/видео) → WAV первых ≤40 с; бросает Error с понятной причиной */
export async function prepareWav(file, maxSec = STT_MAX_SEC) {
  if (file.size > STT_MAX_BYTES * 8) throw new Error('файл слишком велик для декодирования в браузере');
  const AC = globalThis.AudioContext || globalThis.webkitAudioContext;
  if (!AC) throw new Error('браузер не умеет декодировать звук');
  const ctx = new AC();
  try {
    const ab = await ctx.decodeAudioData(await file.arrayBuffer());
    const sec = Math.min(maxSec, ab.duration), len = Math.max(1, Math.floor(sec * STT_RATE));
    const off = new OfflineAudioContext(1, len, STT_RATE), src = off.createBufferSource();
    src.buffer = ab; src.connect(off.destination); src.start(0);
    const out = await off.startRendering();
    return { blob: wavFromFloat32(out.getChannelData(0)), seconds: sec, truncated: ab.duration > maxSec };
  } finally { ctx.close?.(); }
}

/** POST /v7/subtitles; результат { cls, cues } — cls.status LIVE только при реальных репликах */
export async function recognize(wav, { signal, timeout = 45000 } = {}) {
  if (wav.size > STT_MAX_BYTES) return { cls: { status: 'HOLD', reason: 'звук больше 25 МБ' }, cues: [] };
  const ctl = new AbortController(), to = setTimeout(() => ctl.abort(), timeout), t0 = performance.now();
  signal?.addEventListener('abort', () => ctl.abort());
  const r = { url: '/v7/subtitles', ms: 0, http: 0, ok: false, data: null, text: '', net: false, error: '' };
  try {
    const res = await fetch(cfgUrl('/v7/subtitles'), { method: 'POST', body: wav, headers: { 'Content-Type': wav.type || 'audio/wav' }, signal: ctl.signal, cache: 'no-store' });
    r.http = res.status; r.ok = res.ok; r.text = await res.text();
    try { r.data = JSON.parse(r.text); } catch { /* не JSON */ }
    if (!r.data && res.ok) { r.net = true; r.error = 'ответ не JSON (не NOX?)'; }
  } catch (e) { r.net = true; r.error = e && e.name === 'AbortError' ? 'нет ответа за ' + Math.round(timeout / 1000) + ' с' : 'сеть недоступна'; }
  finally { clearTimeout(to); r.ms = Math.round(performance.now() - t0); }
  const cls = classify(r), cues = cls.status === 'LIVE' ? cuesFromResponse(r.data) : [];
  if (cls.status === 'LIVE' && !cues.length) { cls.status = 'NA'; cls.reason = 'речь не распознана (пустой ответ)'; }
  return { cls, cues };
}
