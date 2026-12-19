/* NOX · Видео-монтаж (CapCut/DaVinci-класс, локально): готовый <video> + Media Chrome (vendor), таймлайн с in/out, дорожки (видео-клип, субтитры, аудио-информация),
   редактирование реплик (.vtt/.srt), экспорт EDL/VTT (локально, реально). Серверный рендер — контракт docs/VIDEO_CONTRACT.md: нет ответа → HOLD.
   Источник — локальный файл (не покидает устройство до явной отправки). Ничего не выдумываем: длительность — из метаданных видео. */
import { esc, loadScript } from '../lib/db.js';
import { prepareWav, recognize } from '../stt-client.js';
import { k1Post, explain, mediaFromResponse, warningsOf, checkEdl, showResult } from '../k1-media.js';
import { loadCss } from '../lib/css.js';
import { applyCssVars } from '../lib/cssvars.js';
loadCss('./src/studio-layers.css');
const fmt = (s) => { const t = Math.max(0, s), h = Math.floor(t / 3600), m = Math.floor(t % 3600 / 60), x = (t % 60).toFixed(3).padStart(6, '0'); return (h ? String(h).padStart(2, '0') + ':' : '') + String(m).padStart(2, '0') + ':' + x; };
const ts = (v) => { const p = String(v).replace(',', '.').split(':').map(Number); if (p.some((n) => !Number.isFinite(n))) return null; return p.reduce((a, n) => a * 60 + n, 0); };
export function parseCues(text) {
  const out = []; const blocks = String(text).replace(/\r/g, '').replace(/^WEBVTT[^\n]*\n/, '').split(/\n{2,}/);
  for (const b of blocks) { const l = b.split('\n').filter(Boolean); const i = l.findIndex((x) => x.includes('-->')); if (i < 0) continue; const [a, c] = l[i].split('-->').map((x) => ts(x.trim().split(/\s/)[0])); if (a == null || c == null || c <= a) continue; out.push({ s: a, e: c, t: l.slice(i + 1).join('\n') }); }
  return out;
}
export const toVtt = (cues) => 'WEBVTT\n\n' + cues.map((c) => `${fmt(c.s).padStart(c.s >= 3600 ? 12 : 9, '0')} --> ${fmt(c.e).padStart(c.e >= 3600 ? 12 : 9, '0')}\n${c.t}\n`).join('\n');
/* Ключи (keyframes): [{t, scale, opacity}], линейная интерполяция; до первого и после последнего — значение крайнего ключа; нет ключей — 1/1 */
export function valueAt(keys, t) {
  if (!keys.length) return { scale: 1, opacity: 1 };
  const k = [...keys].sort((a, b) => a.t - b.t);
  if (t <= k[0].t) return { scale: k[0].scale, opacity: k[0].opacity };
  const L = k[k.length - 1]; if (t >= L.t) return { scale: L.scale, opacity: L.opacity };
  const i = k.findIndex((x) => x.t > t), a = k[i - 1], b = k[i], f = (t - a.t) / (b.t - a.t);
  return { scale: a.scale + (b.scale - a.scale) * f, opacity: a.opacity + (b.opacity - a.opacity) * f };
}
export const toEdl = (name, dur, i, o, cues, keys = []) => ({ source: name, duration: dur, clips: [{ track: 'V1', in: i, out: o, keyframes: keys.filter((x) => x.t >= i && x.t <= o).map((x) => ({ t: x.t - i, scale: x.scale, opacity: x.opacity })) }], subtitles: cues.filter((c) => c.e > i && c.s < o).map((c) => ({ s: Math.max(c.s, i) - i, e: Math.min(c.e, o) - i, t: c.t })) });
export async function mount(el) {
  el.innerHTML = `<div class="page ly"><div class="page-h"><h1>Видео-монтаж</h1><nox-state status="LIVE" reason="локальный монтаж в браузере; рендер на K1 — HOLD до эндпоинта" source="docs/VIDEO_CONTRACT.md" compact></nox-state></div>
  <div class="ly-bar"><label class="ly-f">Видео <input type="file" id="veF" accept="video/*"></label><label class="ly-f">Субтитры <input type="file" id="veS" accept=".vtt,.srt,text/vtt"></label>
   <button type="button" class="ly-t" id="veIn">Метка in</button><button type="button" class="ly-t" id="veOut">Метка out</button><button type="button" class="ly-t" id="veAdd">+ Реплика</button><label class="ly-f">Масштаб <input id="veKS" type="number" min="1" max="3" step=".1" value="1"></label><label class="ly-f">Прозрачн. <input id="veKO" type="number" min="0" max="1" step=".1" value="1"></label><button type="button" class="ly-t" id="veKey">+ Ключ</button>
   <button type="button" class="ly-t" id="veVtt">Скачать .vtt</button><button type="button" class="ly-t" id="veEdl">Скачать EDL</button><button type="button" class="ly-t" id="veRen">Рендер на K1</button><button type="button" class="ly-t" id="veSpeech">Субтитры из речи</button></div>
  <div id="veMsg" class="dim" role="status" aria-live="polite">Загрузите видео.</div>
  <video id="veV" class="ve-v" controls playsinline preload="metadata"></video>
  <div class="ve-tl" id="veTl" aria-label="Таймлайн"><div class="ve-tr"><b>V1</b><div class="ve-lane" id="veV1"><span class="ve-clip" id="veClip"></span></div></div><div class="ve-tr"><b>СУБ</b><div class="ve-lane" id="veSub"></div></div>
   <div class="ve-tr"><b>in/out</b><input id="veRIn" type="range" min="0" max="1" step=".01" value="0" aria-label="Начало (in)"><input id="veROut" type="range" min="0" max="1" step=".01" value="1" aria-label="Конец (out)"></div></div>
  <ol id="veCues" class="ve-cues" aria-label="Реплики"></ol></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal });
  let plyr = null;
  (async () => { try { loadCss('./vendor/plyr/plyr.css'); await loadScript('./vendor/plyr/plyr.min.js'); if (window.Plyr && !ac.signal.aborted) plyr = new window.Plyr($('#veV'), { iconUrl: './vendor/plyr/plyr.svg', blankVideo: '', controls: ['play', 'progress', 'current-time', 'duration', 'mute', 'volume', 'settings', 'fullscreen'], settings: ['speed'], keyboard: { focused: true, global: false } }); } catch { /* нативные controls остаются */ } })();
  const v = $('#veV'), msg = (t) => { $('#veMsg').textContent = t; };
  let name = '', dur = 0, i0 = 0, o0 = 0, cues = [], keys = [], url = '';
  const setRange = (a, b) => { i0 = Math.min(a, b); o0 = Math.max(a, b); $('#veRIn').value = dur ? i0 / dur : 0; $('#veROut').value = dur ? o0 / dur : 1; draw(); };
  function draw() {
    const cl = $('#veClip'); cl.setAttribute('data-cv-l', (dur ? i0 / dur * 100 : 0).toFixed(2) + '%'); cl.setAttribute('data-cv-w', (dur ? (o0 - i0) / dur * 100 : 0).toFixed(2) + '%'); applyCssVars(cl);
    $('#veSub').innerHTML = dur ? cues.map((c, k) => `<span class="ve-cue" data-cv-l="${(c.s / dur * 100).toFixed(2)}%" data-cv-w="${Math.max(0.3, (c.e - c.s) / dur * 100).toFixed(2)}%" data-k="${k}"></span>`).join('') : '';
    applyCssVars($('#veSub'));
    $('#veCues').innerHTML = cues.map((c, k) => `<li class="ve-c" data-k="${k}"><input aria-label="Начало" data-f="s" value="${fmt(c.s)}"><input aria-label="Конец" data-f="e" value="${fmt(c.e)}"><input aria-label="Текст" data-f="t" value="${esc(c.t.replace(/\n/g, ' '))}"><button type="button" data-a="del" aria-label="Удалить реплику">✕</button></li>`).join('') || '<li class="dim">Реплик нет</li>';
  }
  on($('#veF'), 'change', (e) => { const f = e.target.files[0]; if (!f) return; if (url) URL.revokeObjectURL(url); url = URL.createObjectURL(f); name = f.name; v.src = url; msg('Чтение метаданных…'); });
  on(v, 'loadedmetadata', () => { dur = v.duration; setRange(0, dur); msg(`«${name}»: длительность ${fmt(dur)}`); });
  on(v, 'error', () => msg('Видео не открывается этим браузером (формат/кодек).'));
  on($('#veS'), 'change', async (e) => { const f = e.target.files[0]; if (!f) return; cues = parseCues(await f.text()); draw(); msg(cues.length ? `Реплик: ${cues.length}` : 'В файле нет корректных реплик'); });
  on($('#veRIn'), 'input', (e) => setRange(+e.target.value * dur, o0)); on($('#veROut'), 'input', (e) => setRange(i0, +e.target.value * dur));
  on($('#veIn'), 'click', () => dur && setRange(v.currentTime, o0 > v.currentTime ? o0 : dur)); on($('#veOut'), 'click', () => dur && setRange(i0 < v.currentTime ? i0 : 0, v.currentTime));
  on($('#veAdd'), 'click', () => { if (!dur) return; cues.push({ s: v.currentTime, e: Math.min(dur, v.currentTime + 2), t: 'Текст' }); cues.sort((a, b) => a.s - b.s); draw(); });
  on($('#veCues'), 'change', (e) => { const li = e.target.closest('[data-k]'), f = e.target.dataset.f; if (!li || !f) return; const c = cues[+li.dataset.k]; if (f === 't') c.t = e.target.value; else { const n = ts(e.target.value); if (n == null || n < 0) { msg('Время: формат мм:сс.ммм'); draw(); return; } c[f] = n; } draw(); });
  on($('#veCues'), 'click', (e) => { const b = e.target.closest('[data-a="del"]'); if (b) { cues.splice(+b.closest('[data-k]').dataset.k, 1); draw(); } });
  const dl = (n, text, type) => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type })); a.download = n; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); };
  on($('#veVtt'), 'click', () => cues.length ? dl('nox-subtitles.vtt', toVtt(cues), 'text/vtt') : msg('Нет реплик для экспорта'));
  on($('#veEdl'), 'click', () => dur ? dl('nox-edl.json', JSON.stringify(toEdl(name, dur, i0, o0, cues, keys), null, 2), 'application/json') : msg('Сначала загрузите видео'));
  on($('#veRen'), 'click', async () => {
    const f = $('#veF').files[0]; if (!dur || !f) return msg('Сначала загрузите видео');
    const edl = toEdl(name, dur, i0, o0, cues, keys), chk = checkEdl(edl, f.size);
    if (!chk.ok) return msg('Рендер не отправлен: ' + chk.errors.join('; '));
    msg('Загрузка исходника на K1 (' + (f.size / 1048576).toFixed(1) + ' МБ)…');
    const up = await k1Post('/v7/video/upload', f, { timeout: 300000, signal: ac.signal });
    if (up.cls.status !== 'LIVE') return msg('Загрузка: ' + explain(up));
    const src = mediaFromResponse(up.data)[0]?.name || up.data?.name || up.data?.file || up.data?.id;
    if (!src) return msg('Загрузка прошла, но имя файла в ответе не найдено (поля ответа не сверены с K1)');
    msg('Рендер на K1 (ffmpeg)…'); const r = await k1Post('/v7/video/render', { edl: { ...edl, source: src } }, { timeout: 600000, signal: ac.signal });
    if (r.cls.status !== 'LIVE') return msg('Рендер: ' + explain(r));
    const L = mediaFromResponse(r.data), w = warningsOf(r.data).concat(chk.notes);
    showResult($('#veMsg'), (L.length ? 'Готово —' : 'Ответ получен, но файл не распознан (поля не сверены с K1)') + (w.length ? ' · предупреждения: ' + w.join('; ') : ''), L);
  });
  on($('#veSpeech'), 'click', async () => {
    const f = $('#veF').files[0]; if (!f) return msg('Сначала загрузите видео или аудио');
    msg('Подготовка звука (первые ≤40 с)…');
    let p; try { p = await prepareWav(f); } catch (e) { return msg('HOLD: ' + (e.message || 'не удалось прочитать звук')); }
    msg('Распознавание на K1 (GigaAM-v3)…'); const r = await recognize(p.blob, { signal: ac.signal });
    if (r.cls.status !== 'LIVE') return msg('HOLD: распознавание речи недоступно — ' + (r.cls.reason || r.cls.status));
    cues = cues.concat(r.cues.map((c) => ({ s: Math.min(c.s, dur || c.s), e: Math.min(c.e, dur || c.e), t: c.t }))).sort((a, b) => a.s - b.s); draw();
    msg('Добавлено реплик: ' + r.cues.length + (p.truncated ? ' (распознаны только первые 40 с: лимит K1)' : ''));
  });
  const applyKey = () => { const x = valueAt(keys, v.currentTime); v.setAttribute('data-cv-ks', x.scale.toFixed(3)); v.setAttribute('data-cv-ko', x.opacity.toFixed(3)); applyCssVars(v); };
  on(v, 'timeupdate', applyKey); on(v, 'seeked', applyKey);
  on($('#veKey'), 'click', () => { if (!dur) return; const sc = Math.min(3, Math.max(1, +$('#veKS').value || 1)), op = Math.min(1, Math.max(0, +$('#veKO').value)); keys = keys.filter((k) => Math.abs(k.t - v.currentTime) > 0.05).concat([{ t: v.currentTime, scale: sc, opacity: Number.isFinite(op) ? op : 1 }]); msg('Ключей: ' + keys.length + ' (на ' + fmt(v.currentTime) + ') — только превью в браузере: K1 при рендере ключевые кадры пока не применяет'); applyKey(); });
  draw();
  return () => { ac.abort(); try { plyr?.destroy(); } catch { /* ok */ } if (url) URL.revokeObjectURL(url); };
}
