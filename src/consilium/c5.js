/* Консилиум → пять колонок (ТЗ «чат 5 колонок», центр по ref05): переставляет готовые блоки страницы, логику не трогает.
   Облако = заданная конфигурация: волны × советники (не выдуманные ответы). */
import { assets, glassify, cloud } from './cloud.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const COL = ['#e8a254', '#c9a57a', '#d9764a', '#f0c060', '#b2402c'];
function graph(c) {
  const nodes = [{ id: 'nox', name: 'свод совета', color: '#fff0d6', val: 9 }], links = [];
  const n = Math.min(c.models, 8), w = Math.min(c.waves, 12);
  for (let i = 0; i < w; i++) for (let j = 0; j < n; j++) {
    const id = `${i}.${j}`; nodes.push({ id, name: `волна ${i + 1} · советник ${j + 1}`, color: COL[j % COL.length], val: 2 });
    links.push({ source: i ? `${i - 1}.${j}` : 'nox', target: id }); if (j) links.push({ source: `${i}.${j - 1}`, target: id });
  }
  return { nodes, links };
}
export function columns(root, el, sig) {
  assets(); root.classList.add('c5');
  const q = (s) => root.querySelector(s), panel = q(':scope>aside:not(#reader)'), mid = q(':scope>section'), reader = q('#reader');
  const col = (label, cls = '') => { const d = document.createElement('div'); d.className = 'c5-col ' + cls; d.setAttribute('role', 'group'); d.setAttribute('aria-label', label); return d; };
  const A = col('Советы и советники'), B = col('Настройки совета'), C = col('Лента и ввод', 'c5-mid'), D = col('Ход совета'), E = col('Споры и вердикт');
  A.innerHTML = '<h2 class="c5-h">Прошлые советы</h2><div class="c5-hist"></div>';
  const roster = q('#roster'); A.append(roster.previousElementSibling, roster, q('#blind'));
  B.append(panel);
  const cl = document.createElement('div'); cl.className = 'c5-cloud'; cl.setAttribute('role', 'img'); cl.setAttribute('aria-label', 'Схема совета: волны и советники');
  C.append(cl, ...mid.children); C.querySelector('.cs-orb')?.remove();
  D.innerHTML = '<h2 class="c5-h">Стадии и план волн</h2>'; D.append(q('#rail')?.parentElement || C.querySelector('#rail').parentElement, panel.querySelector('#plan').closest('[data-accordion]') || panel.querySelector('#plan').parentElement);
  E.innerHTML = '<h2 class="c5-h">Споры и вердикт</h2>'; E.append(C.querySelector('#vrow'), C.querySelector('#sbs'), ...[C.querySelector('#accMini')].filter(Boolean));
  mid.remove(); root.append(A, B, C, D, E, reader); glassify([A, B, C, D, E]);
  const hist = A.querySelector('.c5-hist');
  const draw = () => { let h = []; try { h = JSON.parse(localStorage.getItem('nox.consilium.history')) || []; } catch { h = []; }
    hist.innerHTML = h.length ? h.map((x, i) => `<button type="button" class="c5-btn" data-h="${i}"><span>${esc(x.task).slice(0, 70)}<small>${new Date(x.at).toLocaleDateString('ru-RU')}</small></span></button>`).join('') : '<small>Советов ещё не было</small>';
    hist.onclick = (e) => { const b = e.target.closest('[data-h]'), t = root.querySelector('#task'); if (b && t) { t.value = h[+b.dataset.h].task; t.focus(); } }; };
  draw(); document.addEventListener('nox:council-history', draw, { signal: sig });
  let cur = '', api = null, pending = null;
  return { config(c) {
    const k = c.models + 'x' + c.waves; if (k === cur) return; cur = k;
    if (api) return api.set(graph(c));
    const first = !pending; pending = c;
    if (first) cloud(cl, graph(c), sig).then((a) => { api = a; if (a && pending !== c) a.set(graph(pending)); });
  } };
}
