/* NOX · P1: hero-подсветка главной — Paper Shaders MeshGradient (Apache-2.0, vendor/paper-shaders) в светлых тонах акцента. ECO/reduce-motion → один кадр; нет WebGL2 → CSS-градиент. Адаптер ≤40 строк. */
import { ShaderMount, meshGradientFragmentShader as FS, getShaderColorFromString as C, defaultObjectSizing as SZ } from '../../vendor/paper-shaders/index.js';
const cx = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
const rgb = (v) => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = '#fff'; cx.fillStyle = v; cx.fillRect(0, 0, 1, 1); return [...cx.getImageData(0, 0, 1, 1).data]; };
const mix = (a, k) => `rgb(${a.slice(0, 3).map((x) => Math.round(255 - (255 - x) * k)).join(',')})`;   // k=доля акцента на белом
const css = (n, d) => getComputedStyle(document.documentElement).getPropertyValue(n).trim() || d;
let m = null;
export function hero(view) {
  const head = view.querySelector('.hm-head'); if (!head || head.querySelector('.p1-hero')) return;
  const el = document.createElement('div'); el.className = 'p1-hero'; el.setAttribute('aria-hidden', 'true'); head.prepend(el);
  const ds = document.documentElement.dataset, still = matchMedia('(prefers-reduced-motion: reduce)').matches || ds.noxReduce === '1' || ds.noxQEff === 'eco';
  let ok = false; try { ok = !!document.createElement('canvas').getContext('webgl2'); } catch { /* */ } if (!ok) return el.setAttribute('data-css', '');
  const a = rgb(css('--accent', '#c2410c')), pal = [mix(a, .22), mix(a, .1), mix(rgb(css('--accent-text', '#9a3412')), .08), css('--s-1', '#fff')].map(C);
  m?.dispose?.(); m = new ShaderMount(el, FS, { u_colors: pal, u_colorsCount: 4, u_distortion: .8, u_swirl: .15, u_grainMixer: 0, u_grainOverlay: 0, u_fit: 2, u_scale: 1.2, u_rotation: 0, u_originX: .5, u_originY: .5, u_offsetX: 0, u_offsetY: 0, u_worldWidth: 0, u_worldHeight: 0 }, undefined, still ? 0 : .12);
}
