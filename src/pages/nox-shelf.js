/* NOX · общий корень страниц-витрин (#/services, #/studios): Shadow DOM, чтобы старые декоративные слои src/fill/* не ложились поверх.
   Движки готовые: Swiper (vendor/swiper) — полки, Motion (vendor/motion) — появление. Своё — только палитра и значки (nox-kit). */
import { C, G, glyph } from './nox-kit.js';
export { C, G, glyph };
const V = new URL('../../vendor/', import.meta.url).href;
export const pic = (n, big) => `${V}pics/${big ? '' : 't/'}${n}.webp`;
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const AUG = 'data-augmented-ui="tl-clip br-clip border"';
const SRC = new URL('../', import.meta.url).href;
const libs = new Map();
const lib = (src, name) => window[name] ? Promise.resolve(window[name]) : libs.get(name) || libs.set(name, new Promise((ok, no) => { const s = document.createElement('script'); s.src = V + src; s.onload = () => ok(window[name]); s.onerror = no; document.head.append(s); })).get(name);
export const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const BASE = `:host{display:block;height:100%;position:relative;z-index:2;background:#0b0908;--tile-radius:0px;--ease-out:cubic-bezier(.2,.8,.2,1)}
*{box-sizing:border-box;margin:0;padding:0}
.scene{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.root{position:relative;height:100%;overflow-y:auto;overflow-x:hidden;color:#eadcc4;font:400 14px/1.35 Inter,system-ui,sans-serif;scrollbar-width:thin;scrollbar-color:#3a2f28 transparent}
a{color:inherit;text-decoration:none}button{font:inherit;color:inherit;background:none;border:0;cursor:pointer;text-align:left}
:is(a,button,input,summary):focus-visible{outline:2px solid #e0a352;outline-offset:2px}
h1{font-weight:200;font-size:46px;letter-spacing:.02em}h2{font-weight:300;font-size:22px}
.st-gl{width:44px;height:44px;color:#f1e3cb}.g-spin,.g-rev{transform-origin:24px 24px;animation:spin 18s linear infinite}.g-rev{animation-direction:reverse}.g-pulse{animation:pulse 3.6s ease-in-out infinite}.g-dash{stroke-dasharray:7 4;animation:dash 6s linear infinite}
html .tile .tile-face,.tile .tile-face{position:absolute}
@keyframes spin{to{transform:rotate(360deg)}}@keyframes pulse{50%{opacity:.45}}@keyframes dash{to{stroke-dashoffset:-44}}
.q{width:min(320px,26vw);height:40px;background:rgba(12,9,7,.42);border:1px solid rgba(255,226,180,.45);color:#eadcc4;padding:0 14px;font:inherit}
.q::placeholder{color:#a8967a}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}`;
export function root(el, css, html, scene) {
  el.dataset.noart = ''; el.style.height = '100%';
  const host = document.createElement('div'); host.dataset.noart = ''; el.replaceChildren(host);
  const sh = host.attachShadow({ mode: 'open' });
  /* материал — общий src/glass.css + augmented-ui; живые плитки — выдержка из Tilefolio (MIT) */
  sh.innerHTML = [V + 'swiper/swiper-bundle.min.css', V + 'augmented-ui/augmented-ui.min.css', V + 'ready/tilefolio/nox-tiles.css', SRC + 'glass.css'].map((h) => `<link rel="stylesheet" href="${h}">`).join('') + `<style>${BASE}${css}</style>${scene ? `<img class="scene" src="${pic(scene, 1)}" alt="">` : ''}<div class="root">${html}</div>`;
  return sh;
}
/* полки: Swiper; возвращает функцию уборки */
export function shelves(sh, sel, opt) {
  const made = []; let dead = false;
  lib('swiper/swiper-bundle.min.js', 'Swiper').then((S) => { if (dead) return; sh.querySelectorAll(sel).forEach((n) => made.push(new S(n, typeof opt === 'function' ? opt(n) : opt))); });
  return () => { dead = true; made.forEach((s) => s.destroy(true, false)); };
}
/* появление: Motion stagger */
export function enter(sh, sel) {
  if (reduced()) return;
  lib('motion/motion.js', 'Motion').then((M) => { const a = [...sh.querySelectorAll(sel)]; if (a.length) M.animate(a, { opacity: [0, 1], y: [26, 0] }, { delay: M.stagger(0.045), duration: 0.6, ease: [0.2, 0.7, 0.2, 1] }); }).catch(() => {});
}
/* жизнь плиток: по одной переворачиваются в разном ритме */
export function flipper(sh, sel, ms = 1900, cls = 'is-flipped') {
  let last = null;
  const t = setInterval(() => { if (document.hidden || reduced()) return; const a = [...sh.querySelectorAll(sel)].filter((n) => !n.matches(':hover,:focus-visible,[aria-pressed=true]')); if (!a.length) return; const n = a[Math.floor(Math.random() * a.length)]; if (n === last) return; last = n; n.classList.toggle(cls); }, ms);
  return () => clearInterval(t);
}
