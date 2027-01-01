/* NOX · Голос: студия по ТЗ (левая рейка | холст с кольцом | правый док) и ref04 (кольцо-часы).
   Готовое: @ricky0123/vad-web (ISC) + onnxruntime-web (MIT) → vendor/vad — фразы режутся по паузам на устройстве;
   uPlot (MIT) — настоящий уровень микрофона; augmented-ui — плашки. */
import uPlot from '../../vendor/uplot/uPlot.esm.js';
import { db } from '../lib/db.js';
import { uid } from './pro-db.js';
import { assets, glassify, orb } from '../consilium/cloud.js';

const url = (p) => new URL('../../vendor/vad/' + p, import.meta.url).href;
const script = (src) => new Promise((ok, no) => { if (document.querySelector(`script[data-src="${src}"]`)) return ok(); const s = document.createElement('script'); s.src = src; s.dataset.src = src; s.onload = ok; s.onerror = () => { s.remove(); no(new Error('не загрузилось: ' + src)); }; document.head.append(s); });
const RAIL = [['chat', 'Резонанс', 'M4 5h16v11H9l-5 4z'], ['advisors', 'Советники', 'M12 4a4 4 0 110 8 4 4 0 010-8zM4 20c1-5 15-5 16 0'], ['consilium', 'Консилиум', 'M12 3v4M12 17v4M3 12h4M17 12h4M12 8a4 4 0 110 8 4 4 0 010-8z'], ['translate', 'Перевод', 'M4 6h9M8 4v2c0 5-2 8-5 9M6 10c1 3 4 4 6 5M13 20l4-9 4 9M14.5 17h5'], ['settings', 'Настройки', 'M4 7h16M4 17h16M9 4v6M15 14v6']];
const PHRASES = ['Проверка связи, раз, два, три.', 'Какая сегодня погода?', 'Составь план на день.', 'Останови ответ.', 'Переведи на испанский.', 'Открой мои заметки.', 'Который сейчас час?', 'Повтори последнее.', 'Запиши мысль.', 'Сделай короче.', '¿Qué tiempo hace hoy?', 'Haz un plan para hoy.', 'Para la respuesta.', 'Traduce al ruso.', 'Abre mis notas.', '¿Qué hora es?', 'Repite, por favor.', 'Anota una idea.', 'Más corto.', 'Probando, uno, dos, tres.'];

export function decorate({ b, sig, root, redraw, cid }) {
  assets(); const $ = (s) => b.querySelector(s);
  root.classList.add('vx-nx'); b.closest('.page')?.classList.add('vx-page');
  const rail = document.createElement('nav'); rail.className = 'vx-rail'; rail.setAttribute('aria-label', 'Инструменты');
  rail.innerHTML = RAIL.map(([h, t, d]) => `<a href="#/${h}" title="${t}" aria-label="${t}"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.6"><path d="${d}"/></svg></a>`).join('');
  root.prepend(rail); glassify([rail, ...root.querySelectorAll('.ws-s,.ws-c,.ws-i')]);

  /* кольцо: настоящие часы вокруг орба */
  const wrap = $('.vx-orbwrap'); const clk = document.createElement('div'); clk.className = 'vx-clk'; wrap.append(clk);
  const tick = () => { clk.textContent = new Date().toLocaleTimeString('ru-RU'); }; tick(); const ct = setInterval(tick, 1000);

  /* график уровня: берём значение, которое уже считает орб (--lv) */
  const graph = document.createElement('div'); graph.className = 'vx-graph'; $('#vxLv').after(graph);
  const N = 120, x = Array.from({ length: N }, (_, i) => i), y = new Array(N).fill(0), o = $('#vxOrb');
  const u = new uPlot({ width: graph.clientWidth || 480, height: 70, legend: { show: false }, cursor: { show: false }, scales: { x: { time: false }, y: { range: [0, 1] } }, axes: [{ show: false }, { show: false }], series: [{}, { stroke: '#ffd49a', fill: 'rgba(232,162,84,.28)', width: 1.5, points: { show: false } }] }, [x, y], graph);
  const gt = setInterval(() => { if (document.hidden || o.dataset.on !== '1') return; y.shift(); y.push(Math.min(1, +o.style.getPropertyValue('--lv') || 0)); u.setData([x, y]); }, 100);
  const ro = new ResizeObserver(() => u.setSize({ width: graph.clientWidth || 480, height: 70 })); ro.observe(graph);

  /* слушать фразы: VAD */
  const box = document.createElement('div'); box.className = 'vx-vad';
  box.innerHTML = `<button type="button" id="vxVad" class="c5-btn" aria-pressed="false"><img class="c5-orb" alt="" src="${orb()}"><span>Слушать фразы<small id="vxVadS">режет речь по паузам, звук остаётся на устройстве</small></span></button>`;
  $('.vx-ctl').after(box);
  const note = (t) => { $('#vxVadS').textContent = t; };
  let vad = null, busy = false;
  const stopVad = async () => { const v = vad; vad = null; $('#vxVad')?.setAttribute('aria-pressed', 'false'); if (v) { try { await v.destroy(); } catch { /* уже остановлен */ } } };
  $('#vxVad').addEventListener('click', async () => {
    if (busy) return; if (vad) { await stopVad(); return note('остановлено'); }
    busy = true; note('загружаю распознавание пауз…');
    try {
      await script(url('ort.wasm.min.js')); await script(url('vad.min.js'));
      vad = await window.vad.MicVAD.new({ model: 'v5', baseAssetPath: url(''), onnxWASMBasePath: url(''), ortConfig: (ort) => { ort.env.wasm.numThreads = 1; }, startOnLoad: false,
        onSpeechStart: () => note('слышу речь…'),
        onSpeechEnd: async (a) => { const wav = window.vad.utils.encodeWAV(a, 1, 16000, 1, 16); await db.voice.put({ id: uid(), cid, name: 'Фраза ' + new Date().toLocaleTimeString('ru-RU'), blob: new Blob([wav], { type: 'audio/wav' }), mime: 'audio/wav', duration: a.length / 16000, pauses: [], ts: Date.now() }); note('фраза сохранена в «Записи»'); redraw(); } });
      await vad.start(); if (sig.aborted) return stopVad(); $('#vxVad').setAttribute('aria-pressed', 'true'); note('жду речь');
    } catch (e) { await stopVad(); note('Микрофон или распознавание пауз недоступны: ' + (e.message || e) + '. Текст можно ввести справа и озвучить.'); }
    finally { busy = false; }
  }, { signal: sig });

  const ph = document.createElement('details'); ph.className = 'vx-ph'; ph.open = true;
  ph.innerHTML = `<summary>Фразы-эталоны (${PHRASES.length})</summary>${PHRASES.map((t) => `<button type="button" class="c5-btn">${t}</button>`).join('')}`;
  $('#vxSet').append(ph);
  const stt = b.querySelector('#vxMain .px-grid article'); if (stt) $('#vxSet').prepend(stt);   /* расшифровка — справа (PG07) */
  ph.addEventListener('click', (e) => { const p = e.target.closest('.c5-btn'); if (!p) return; const t = $('#vxTts textarea, #vxTts wa-textarea, #vxTts input[type=text]'); if (t) { t.value = p.textContent; t.dispatchEvent(new Event('input', { bubbles: true })); } }, { signal: sig });
  sig.addEventListener('abort', () => { clearInterval(ct); clearInterval(gt); ro.disconnect(); u.destroy(); stopVad(); });
}
