// r33_3 · «без мыла, кино»: плоские векторные плитки и пейзажи заменяются кадрами из vendor/pics в полном разрешении под плотность экрана.
import { pick } from './pick.js';
const NS = 'http://www.w3.org/2000/svg';
const NAMES = { video: 'forge_night', studio: 'studio', history: 'memory', memory: 'memory', music: 'music', photo: 'photo', books: 'writer', studios: 'studios', services: 'spire', favorites: 'rings', board: 'board', cinema: 'video',
  chat: 'chat', consilium: 'consilium', notes: 'notes', code: 'code', docs: 'docs', projects: 'projects', voice: 'voice', translate: 'translate', legal: 'legal', training: 'training', dispatcher: 'dispatcher', writer: 'writer', home: 'home' };
const POOL = 'throne_dusk bastion_dusk city_giedi canyon_night colonnade_night forge_night gate_night arena_night ziggurat_dusk wall_dusk spire_night bastion_ash bridge_ash spire_giedi parade dispatcher throne bastion_night'.split(' ');
const hash = (s) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);
const nameFor = (el, seed) => { const h = (el.closest('a')?.getAttribute('href') || '').split(/[?#/]+/).filter(Boolean).pop(); return NAMES[h] || POOL[hash(h || seed) % POOL.length]; };
const frame = (name, el) => { const r = el.getBoundingClientRect(); return r.width ? pick(name, r.width, r.height) : pick(name, innerWidth, innerHeight); };

let k = 0;
/* обложки 120×120, пейзажи 600×300, «бастион» 1200×620 и планета 400×400 — внутрь того же svg ставится кадр (все стили размещения остаются) */
const ART = 'svg.q3-s[viewBox="0 0 120 120"],svg.q3-s[viewBox="0 0 600 300"],svg.q3-bastion,.ro-planet>svg.q3-s';
function photo(svg) {
  if (svg.dataset.r33) return;
  if (!svg.getBoundingClientRect().width) return;
  const box = svg.getAttribute('viewBox'), seed = location.hash + ':' + k++;
  if (box === '0 0 600 300' && svg.previousElementSibling?.dataset.r33) { svg.dataset.r33 = '1'; svg.style.display = 'none'; return; }   // скалы поверх пейзажа
  const name = svg.classList.contains('q3-bastion') ? 'bastion_night' : box === '0 0 400 400' ? 'city_giedi' : box === '0 0 120 120' ? (svg.getBoundingClientRect().width < 60 ? POOL[hash(seed) % POOL.length] : nameFor(svg, seed)) : POOL[hash(seed) % POOL.length];
  const img = document.createElementNS(NS, 'image');
  img.setAttribute('href', frame(name, svg));
  img.setAttribute('width', '100%'); img.setAttribute('height', '100%'); img.setAttribute('preserveAspectRatio', 'xMidYMid slice');
  svg.removeAttribute('viewBox'); svg.replaceChildren(img); svg.dataset.r33 = '1';
}
/* одноцветные плитки со значком: под значок — кадр, цвет остаётся лёгкой тонировкой */
function tint(el) {
  if (el.dataset.r33) return;
  if (!el.getBoundingClientRect().width || el.querySelector(':scope>svg[viewBox="0 0 120 120"],:scope>svg[data-r33]')) return;
  const c = getComputedStyle(el).backgroundColor, m = c.match(/\d+/g) || [20, 14, 11];
  el.style.setProperty('background', `linear-gradient(160deg,rgb(${m[0]} ${m[1]} ${m[2]}/.6),rgb(14 10 9/.35)),url("${frame(nameFor(el, location.hash + k++), el)}") center/cover ${c}`, 'important');
  el.dataset.r33 = '1';
}
/* блок вырос или изменил форму после выбора кадра (миниатюра или лежачий кадр в стоячем блоке) — берём кадр заново */
const PIC = /url\("([^"]*\/vendor\/pics\/(?:[tv]\/)?([a-z_]+)\.webp)"\)/;
const rank = (u) => (u.includes('/pics/t/') ? 0 : u.includes('/pics/v/') ? 1 : 2);
function repick(el) {
  const w = el.offsetWidth, h = el.offsetHeight;
  if (!w || !h) return;
  let bg = el.style.getPropertyValue('background-image') || getComputedStyle(el).backgroundImage;
  const m = bg.match(PIC);
  if (!m) return;
  const want = pick(m[2], w, h);
  if (rank(want) !== rank(m[1])) { bg = bg.replace(m[1], want); el.style.setProperty('background-image', bg, 'important'); }
  // очень длинный блок на телефоне: вместо растяжения стоячий кадр повторяется по высоте
  if (want.includes('/pics/v/') && h * devicePixelRatio > 2532 * 1.2) {
    el.style.setProperty('background-size', 'auto, 100% auto', 'important');
    el.style.setProperty('background-repeat', 'repeat, repeat-y', 'important');
  }
}
/* фон приложений (body::before берёт --nx-pic): на стоячем плотном экране — стоячий кадр */
function appBack() {
  const b = document.body;
  if (!b.className.includes('nx-p-') || innerHeight <= innerWidth * 1.15) return;
  const m = getComputedStyle(b).getPropertyValue('--nx-pic').match(/pics\/([a-z_]+)\.webp/);
  if (m) b.style.setProperty('--nx-pic', `url("${pick(m[1], innerWidth, innerHeight)}")`);
}
let queued = 0;
function run() {
  queued = 0;
  for (const s of document.querySelectorAll(ART)) photo(s);
  for (const e of document.querySelectorAll('.q3-face,.q3-big.g,.q3-big.v')) tint(e);
  for (const e of document.querySelectorAll('[data-art="1"],.hub,#empty,#ed,#container,#middle_area,[id^="d1"]')) repick(e);
  appBack();
  // кнопка «Спросить NOX»: тёмный текст на рыжем давал 4,4:1; фон чуть светлее (правила оформления перекрываются только инлайном)
  for (const e of document.querySelectorAll('.home .hm-row .hm-primary')) e.style.setProperty('background', '#c67b2c', 'important');
}
const soon = () => { if (!queued) queued = setTimeout(run, 80); };
new MutationObserver(soon).observe(document.body, { childList: true, subtree: true });
addEventListener('hashchange', soon);
addEventListener('resize', soon);
soon(); setTimeout(run, 1500); setTimeout(run, 4000);
