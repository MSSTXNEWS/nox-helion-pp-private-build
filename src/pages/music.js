/* NOX · Музыка (T5): WaveSurfer.js 8.1 (BSD-3-Clause, vendor/wavesurfer: ядро + Regions + Timeline + Spectrogram, бандл esbuild).
   V1: плейлист в IndexedDB (Dexie, файл хранится как Blob локально), волна, play/pause, ±10 с, громкость, следующий трек по окончании, удаление с UNDO.
   V2: петли по регионам (выделение мышью → цикл), спектрограмма, визуализатор AnalyserNode (только от реального звука: нет звука → пусто), горячие клавиши.
   Звук/файлы на сервер не уходят. HOLD: NOX_MUSIC :8102 (серверная библиотека) не подключён; привязка короны сцены к звуку — не сделана. */
import { k1Post, explain, mediaFromResponse, showResult } from '../k1-media.js';
import { db, esc, fmtBytes, toastUndo, REDUCE } from '../lib/db.js';
import { icon } from '../icons.js';
import { mountEndpointPanel } from '../endpoint-panel.js';
import { loadCss } from '../lib/css.js';
loadCss('./src/studio-layers.css');
import { cssRgb, onWorld } from '../worlds.js';
import { WaveSurfer, RegionsPlugin, TimelinePlugin, SpectrogramPlugin } from '../../vendor/wavesurfer/wavesurfer.bundle.js';
const fmt = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
const tok = (v, a = 1) => { const p = document.createElement('i'); document.body.append(p); p.style.setProperty('color', v); const [r, g, b] = cssRgb(getComputedStyle(p).color); p.remove(); return `rgba(${r * 255 | 0},${g * 255 | 0},${b * 255 | 0},${a})`; };
export async function mount(el) {
  el.innerHTML = `<div class="page ms"><div class="page-h"><h1>Музыка</h1><nox-state status="LIVE" reason="файлы хранятся только в этом браузере (IndexedDB), на сервер не уходят" source="Dexie · WaveSurfer" compact></nox-state><nox-state status="HOLD" reason="NOX_MUSIC :8102 не подключён к этой оболочке" source="NOX_MUSIC" label="сервер" compact></nox-state></div>
   <div class="wow-cols"><aside class="panel wow-list"><div class="wow-bar nx-il-margin-0"><b>Плейлист</b><span class="sp"></span><wa-button id="msAdd" size="s" variant="brand"><span slot="start">${icon('plus', 14)}</span>Файлы</wa-button><input id="msFile" type="file" accept="audio/*" multiple hidden></div><div id="msL" class="wow-list"></div></aside>
   <section class="panel"><h2 id="msT" class="nx-il-font-size-17px">Трек не выбран</h2><div id="msW" class="ms-wave" aria-label="Волна трека"></div><div id="msSp" class="ms-spec" hidden></div><canvas id="msV" class="ms-viz" aria-label="Визуализатор (только от реального звука)"></canvas>
    <div class="wow-bar nx-il-margin-top-12px"><wa-button id="msPlay" variant="brand" disabled>Играть</wa-button><wa-button id="msB" size="s" appearance="outlined" disabled>−10 с</wa-button><wa-button id="msF" size="s" appearance="outlined" disabled>+10 с</wa-button><span id="msTm" class="mono dim">0:00 / 0:00</span><span class="sp"></span>
     <label class="dim nx-il-display-flex nx-il-gap-6px nx-il-align-items-center">громкость <input id="msVol" type="range" min="0" max="1" step="0.01" value="0.8" aria-label="Громкость"></label></div>
    <div class="wow-bar"><wa-switch id="msLoop">Петля по региону</wa-switch><wa-switch id="msSpec">Спектрограмма</wa-switch><span class="dim nx-il-font-size-12px">Выделите участок на волне мышью — он станет петлёй. Пробел — пауза, ←/→ — ±5 с.</span></div><p id="msM" class="mono dim" role="status"></p></section></div></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f, o) => n.addEventListener(e, f, { signal: ac.signal, ...o });
  /* Мультитрек (wavesurfer-multitrack 0.4, BSD-3, vendor): несколько файлов-дорожек, перетаскивание по времени, общий play; файлы остаются в браузере */
  const mtHost = document.createElement('section'); mtHost.className = 'panel ms-mt'; mtHost.setAttribute('aria-label', 'Мультитрек');
  mtHost.innerHTML = '<h2 class="nx-il-font-size-16px">Мультитрек</h2><div class="ly-bar"><label class="ly-f">Дорожки <input type="file" id="mtF" accept="audio/*" multiple></label><button type="button" class="ly-t" id="mtP" disabled>Играть / пауза</button></div><div id="mtBox" class="ms-mt-box" aria-label="Дорожки"></div><p id="mtM" class="dim" role="status" aria-live="polite">Загрузите 2+ аудиофайла.</p>';
  el.querySelector('.page').append(mtHost);
  let mt = null, mtUrls = [];
  const mtClear = () => { try { mt?.destroy(); } catch { /* */ } mt = null; mtUrls.forEach((u) => URL.revokeObjectURL(u)); mtUrls = []; };
  mtHost.querySelector('#mtF').addEventListener('change', async (e) => {
    const files = [...e.target.files].slice(0, 8); mtClear(); const box = mtHost.querySelector('#mtBox'); box.innerHTML = ''; if (!files.length) return;
    try { const { Multitrack } = await import('../../vendor/wavesurfer/multitrack.bundle.js');
      mtUrls = files.map((f) => URL.createObjectURL(f));
      mt = Multitrack.create(files.map((f, i) => ({ id: i, url: mtUrls[i], draggable: true, startPosition: 0, volume: 1, options: { waveColor: '#e9b465', progressColor: '#f17c4d', height: 56 } })), { container: box, minPxPerSec: 40, rightButtonDrag: false, cursorWidth: 2, trackBackground: '#1a1d26', trackBorderColor: '#454b5a' });
      mtHost.querySelector('#mtP').disabled = false; mtHost.querySelector('#mtM').textContent = 'Дорожек: ' + files.length + ' (перетаскивайте по времени)';
    } catch (err) { mtHost.querySelector('#mtM').textContent = 'Мультитрек не загрузился: ' + String(err && err.message || err).slice(0, 100); } }, { signal: ac.signal });
  mtHost.querySelector('#mtP').addEventListener('click', () => { if (!mt) return; if (mt.isPlaying()) mt.pause(); else mt.play(); }, { signal: ac.signal });
  const epHost = document.createElement('div'); el.querySelector('.page').append(epHost);
  const epOff = mountEndpointPanel(epHost, { title: 'Сервер K1: подкаст', items: [
    { id: 'pod', label: 'Подкаст из документа', url: '/v7/music/podcast' }] });
  /* Стемы (Demucs на K1, 4 wav): сырое аудио в теле POST /v7/music/stems; нужен вход (401 без него) */
  const stSec = document.createElement('section'); stSec.className = 'panel ep'; stSec.setAttribute('aria-label', 'Стемы (Demucs, K1)');
  stSec.innerHTML = '<h2 class="nx-il-font-size-16px">Стемы (Demucs, K1)</h2><div class="ly-bar"><label class="ly-f">Аудио <input type="file" id="stF" accept="audio/*"></label><button type="button" class="ly-t" id="stGo" disabled>Разделить на 4 стема</button></div><p class="dim">Файл отправляется на ваш сервер K1 только после нажатия кнопки. Нужен вход.</p><p role="status" class="ep-m" id="stM"></p>';
  epHost.after(stSec);
  const stF = stSec.querySelector('#stF'), stGo = stSec.querySelector('#stGo'), stM = stSec.querySelector('#stM');
  stF.addEventListener('change', () => { stGo.disabled = !stF.files[0]; stM.textContent = stF.files[0] ? stF.files[0].name + ' · ' + (stF.files[0].size / 1048576).toFixed(1) + ' МБ' : ''; }, { signal: ac.signal });
  stGo.addEventListener('click', async () => { const f = stF.files[0]; if (!f) return; stGo.disabled = true; stM.textContent = 'Отправка и разделение на K1 (может занять минуты)…';
    const r = await k1Post('/v7/music/stems', f, { timeout: 600000, signal: ac.signal }); stGo.disabled = false;
    if (r.cls.status !== 'LIVE') { stM.textContent = 'Стемы: ' + explain(r); return; }
    const L = mediaFromResponse(r.data); showResult(stM, L.length ? 'Готово: ' + L.length + ' файл(ов)' : 'Ответ получен, но файлы не распознаны (поля ответа не сверены с K1)', L, { audio: true }); }, { signal: ac.signal });
  const regions = RegionsPlugin.create(), timeline = TimelinePlugin.create({ height: 16, style: { color: tok('var(--nox-text-dim)') } });
  const mkWs = () => WaveSurfer.create({ container: $('#msW'), height: 110, waveColor: tok('var(--nox-text-dim)', .7), progressColor: tok('var(--nox-accent)'), cursorColor: tok('var(--nox-accent-2)'), barWidth: 2, barGap: 1, barRadius: 2, normalize: true, dragToSeek: true, plugins: [regions, timeline] });
  let ws = mkWs(), cur = null, loopR = null, spec = null, actx = null, an = null, raf = 0, srcNode = null; const msg = (t) => ($('#msM').textContent = t);
  regions.enableDragSelection({ color: tok('var(--nox-accent)', .25) });
  regions.on('region-created', (r) => { regions.getRegions().forEach((x) => x !== r && x.remove()); loopR = r; msg(`петля ${fmt(r.start)}–${fmt(r.end)}`); });
  regions.on('region-out', (r) => { if ($('#msLoop').checked && r === loopR) r.play(); });
  const bind = () => { ws.on('ready', () => { $('#msPlay').disabled = $('#msB').disabled = $('#msF').disabled = false; tm(); }); ws.on('timeupdate', tm); ws.on('play', () => { $('#msPlay').textContent = 'Пауза'; viz(); }); ws.on('pause', () => { $('#msPlay').textContent = 'Играть'; }); ws.on('finish', next); ws.on('error', (e) => msg('FAIL: ' + (e?.message || e))); };
  on($('#msW'), 'nox:wave-zoom', (e) => { try { ws.zoom(e.detail); } catch { /* до готовности трека */ } });
  const tm = () => { $('#msTm').textContent = `${fmt(ws.getCurrentTime())} / ${fmt(ws.getDuration() || 0)}`; }; bind();
  async function list() { const L = await db.tracks.orderBy('addedAt').toArray(); $('#msL').innerHTML = L.length ? L.map((t) => `<div class="ms-tr"><button class="wow-item" data-id="${t.id}" aria-current="${t.id === cur?.id}"><b>${esc(t.title)}</b><span class="dim mono">${fmtBytes(t.size)}</span></button><wa-button size="s" appearance="plain" data-rm="${t.id}" aria-label="Удалить трек">✕</wa-button></div>`).join('') : '<p class="dim">Плейлист пуст: добавьте аудио-файлы. Они остаются в браузере.</p>'; return L; }
  async function play(id) { const t = await db.tracks.get(id); if (!t) return; cur = t; $('#msT').textContent = t.title; msg('загрузка…'); regions.clearRegions(); loopR = null; try { await ws.loadBlob(t.blob); msg(''); ws.play().catch(() => msg('автозапуск запрещён браузером — нажмите «Играть»')); } catch (e) { msg('FAIL: ' + (e.message || e)); } list(); }
  async function next() { const L = await db.tracks.orderBy('addedAt').toArray(), i = L.findIndex((t) => t.id === cur?.id); if (i >= 0 && L[i + 1]) play(L[i + 1].id); }
  on($('#msAdd'), 'click', () => $('#msFile').click());
  on($('#msFile'), 'change', async (e) => { const fs = [...e.target.files]; for (const f of fs) await db.tracks.add({ title: f.name.replace(/\.[^.]+$/, ''), size: f.size, type: f.type, blob: f, addedAt: Date.now() }); e.target.value = ''; const L = await list(); if (!cur && L.length) play(L[0].id); });
  on($('#msL'), 'click', async (e) => { const rm = e.target.closest('[data-rm]'), b = e.target.closest('[data-id]'); if (rm) { const t = await db.tracks.get(+rm.dataset.rm); await db.tracks.delete(t.id); if (cur?.id === t.id) { ws.stop?.(); cur = null; $('#msT').textContent = 'Трек не выбран'; } list(); toastUndo('Трек удалён.', async () => { await db.tracks.put(t); list(); }); } else if (b) play(+b.dataset.id); });
  on($('#msPlay'), 'click', () => ws.playPause()); on($('#msB'), 'click', () => ws.skip(-10)); on($('#msF'), 'click', () => ws.skip(10));
  on($('#msVol'), 'input', (e) => ws.setVolume(+e.target.value)); ws.setVolume(.8);
  on($('#msSpec'), 'change', (e) => { const h = $('#msSp'); h.hidden = !e.target.checked; if (e.target.checked && !spec) { spec = ws.registerPlugin(SpectrogramPlugin.create({ container: h, labels: true, height: 140, fftSamples: 512, colorMap: 'roseus' })); } });
  on(el, 'keydown', (e) => { if (e.target.closest('input,textarea,wa-input')) return; if (e.code === 'Space' && cur) { e.preventDefault(); ws.playPause(); } if (e.key === 'ArrowRight' && cur) ws.skip(5); if (e.key === 'ArrowLeft' && cur) ws.skip(-5); });
  /* визуализатор: AnalyserNode на <audio> WaveSurfer; нет звука → пустая линия */
  function viz() { cancelAnimationFrame(raf); const cv = $('#msV'); if (!cv || REDUCE()) return; if (!actx) { try { actx = new AudioContext(); an = actx.createAnalyser(); an.fftSize = 128; srcNode = actx.createMediaElementSource(ws.getMediaElement()); srcNode.connect(an); an.connect(actx.destination); } catch (e) { msg('визуализатор недоступен: ' + e.message); return; } } actx.resume?.();
    const g = cv.getContext('2d'), buf = new Uint8Array(an.frequencyBinCount); const loop = () => { raf = requestAnimationFrame(loop); const w = cv.width = cv.clientWidth * devicePixelRatio, h = cv.height = cv.clientHeight * devicePixelRatio; an.getByteFrequencyData(buf); g.clearRect(0, 0, w, h); g.fillStyle = tok('var(--nox-accent)', .85); const bw = w / buf.length; buf.forEach((v, i) => { const bh = v / 255 * h; g.fillRect(i * bw + 1, h - bh, bw - 2, bh); }); if (!ws.isPlaying()) { cancelAnimationFrame(raf); } }; loop(); }
  let dead = false; const off = () => { if (dead) return; ws.setOptions({ waveColor: tok('var(--nox-text-dim)', .7), progressColor: tok('var(--nox-accent)'), cursorColor: tok('var(--nox-accent-2)') }); }; onWorld(off);
  const L = await list(); if (L.length) { cur = L[0]; $('#msT').textContent = L[0].title; try { await ws.loadBlob(L[0].blob); } catch (e) { msg('FAIL: ' + e.message); } list(); }
  return () => { epOff(); mtClear(); dead = true; ac.abort(); cancelAnimationFrame(raf); try { ws.destroy(); } catch { /* */ } actx?.close?.(); };
}
