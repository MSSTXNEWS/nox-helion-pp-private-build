/* NOX · наша графика внутри карточек и панелей: свой кадр на каждый блок (по адресу страницы и порядку) */
import { pick } from './pick.js';
export const ART = 'board bridge chat code consilium dispatcher docs forge home legal memory music notes photo projects research rings spire studio studios throne training translate video voice wall writer bastion_dusk spire_night wall_dusk throne_dusk bridge_ash arena_night forge_night city_giedi ziggurat_dusk canyon_night bastion_ash gate_night spire_giedi colonnade_night'.split(' ');
const SKIP = 'button,input,textarea,select,option,table,thead,tbody,tr,td,th,canvas,svg,img,video,iframe,a.btn,pre,code,.hm-tile,.leaflet-container,.cm-editor,.monaco-editor,nox-state,[data-noart]';
const hash = (s) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);
const alpha = (c) => { const m = c.match(/[\d.]+/g); return !m ? 0 : m.length < 4 ? 1 : +m[3]; };
const BUDGET = 12; // мс на один кусок работы (в простое или по таймеру)

let n = 0, key = '';
let queue = [], qi = 0, scheduled = false;

/* наблюдатель: кадры вне экрана не крутятся (их анимация на паузе, видимый вид не меняется) */
const io = 'IntersectionObserver' in window ? new IntersectionObserver((list) => {
  for (const e of list) { if (e.isIntersecting) delete e.target.dataset.artOff; else e.target.dataset.artOff = '1'; }
}) : null;

const idle = (fn) => ('requestIdleCallback' in window ? requestIdleCallback(fn, { timeout: 120 }) : setTimeout(fn, 16));

/* одна порция: сначала только чтение размеров и стилей, затем запись — без переразметки на каждом элементе */
function slice() {
  scheduled = false;
  const view = document.querySelector('#view');
  if (!view) { queue = []; qi = 0; return; }
  if (document.body.dataset.nxflat) { queue = []; qi = 0; for (const el of view.querySelectorAll('[data-art]')) { el.style.removeProperty('background-image'); delete el.dataset.art; } return; }   // ref90: у HUD и студий кадров в блоках нет
  if (key !== location.hash) { key = location.hash; n = 0; }
  const t0 = performance.now();
  const chosen = new Set(), batch = [];
  while (qi < queue.length && performance.now() - t0 < BUDGET) {
    const el = queue[qi++];
    if (el === view || !el.isConnected || !view.contains(el)) continue;
    if (el.dataset.art !== undefined || el.matches(SKIP) || el.closest('.nxs')) continue;   // свои экраны nxs рисуют графику сами
    const w = el.offsetWidth, h = el.offsetHeight;
    if (w < 170 || h < 90 || (w > innerWidth * .92 && h > innerHeight * .8)) continue;
    let depth = 0; for (let p = el.parentElement; p && p !== view; p = p.parentElement) if (p.dataset.art === '1' || chosen.has(p)) depth++;
    if (depth > 1) continue;
    const s = getComputedStyle(el);
    if (s.backgroundImage.includes('url(')) continue;
    if (alpha(s.backgroundColor) < .2 && !(parseFloat(s.borderTopWidth) && parseFloat(s.borderTopLeftRadius) >= 6)) continue;
    chosen.add(el); batch.push(el);
  }
  const base = hash(location.hash || '#/home');
  for (const el of batch) {
    const i = base + n++ * 7;
    el.dataset.art = '1';
    el.style.setProperty('background-image', `linear-gradient(180deg,rgb(14 11 9/.62),rgb(14 11 9/.34) 55%,rgb(14 11 9/.62)),url("${pick(ART[i % ART.length], el.offsetWidth, el.offsetHeight)}")`, 'important');
    el.style.setProperty('background-size', 'cover, cover', 'important');
    el.style.setProperty('background-repeat', 'no-repeat', 'important');
    el.style.setProperty('--art-pos', `${(i * 37) % 101}% ${(i * 53) % 101}%`);
    io && io.observe(el);
  }
  if (qi < queue.length) schedule();
  else { queue = []; qi = 0; }
}
function schedule() { if (!scheduled) { scheduled = true; idle(slice); } }

/* полный проход по #view: при смене маршрута и один раз после первой отрисовки (размеры уже известны) */
function fullPass() {
  const view = document.querySelector('#view'); if (!view) return;
  queue = [...view.querySelectorAll('*')]; qi = 0; schedule();
}
/* дешёвый проход: только новые узлы внутри #view */
function addedPass(nodes) {
  const view = document.querySelector('#view'); if (!view) return;
  for (const node of nodes) {
    if (node.nodeType !== 1 || !view.contains(node)) continue;
    queue.push(node);
    for (const d of node.querySelectorAll('*')) queue.push(d);
  }
  if (queue.length > qi) schedule();
}

let pendingNodes = [];
let mt = 0;
const onMutations = (list) => {
  for (const m of list) for (const node of m.addedNodes) pendingNodes.push(node);
  if (!mt) mt = setTimeout(() => { mt = 0; const nodes = pendingNodes; pendingNodes = []; addedPass(nodes); }, 120);
};
new MutationObserver(onMutations).observe(document.body, { childList: true, subtree: true });

/* блоки, которые раскладка показывает позже (без вставки узлов), ловим повторными полными проходами после смены маршрута */
let late = [];
const onRoute = () => { if (key !== location.hash) { key = location.hash; n = 0; } fullPass(); late.forEach(clearTimeout); late = [2500, 6000, 12000].map((ms) => setTimeout(fullPass, ms)); };
addEventListener('hashchange', onRoute);
document.addEventListener('nox:route-ready', onRoute);
onRoute();

/* вкладка скрыта: все анимации на паузе; вернулась — снова */
const syncHidden = () => { document.documentElement.dataset.nxHidden = document.hidden ? '1' : ''; };
document.addEventListener('visibilitychange', syncHidden); syncHidden();

/* пустые плееры: наш кадр вместо чёрного окна */
const POSTER = new URL('../../vendor/pics/video.webp', import.meta.url).href;
setInterval(() => { if (document.hidden) return; document.querySelectorAll('#view video:not([poster]):not([src])').forEach((v) => { if (!v.srcObject && !v.querySelector('source')) v.poster = POSTER; }); }, 1500);
/* телефон: кнопка команд не закрывает текст во время прокрутки */
let sc = 0, scOn = false;
addEventListener('scroll', () => {
  if (!scOn) { scOn = true; document.body.classList.add('nx-scrolling'); }
  clearTimeout(sc); sc = setTimeout(() => { scOn = false; document.body.classList.remove('nx-scrolling'); }, 900);
}, { capture: true, passive: true });
