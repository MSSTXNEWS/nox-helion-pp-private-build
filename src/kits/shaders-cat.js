/* NOX · каталог шейдерных эффектов (Paper Shaders, Apache-2.0, vendor/paper-shaders): живые превью mesh-gradient / swirl в цветах текущей темы.
   Всё локально (WebGL2 в этом браузере). reduce-motion или ECO → один статичный кадр (speed 0). Нет WebGL → честное «н/д». */
import { ShaderMount, meshGradientFragmentShader, swirlFragmentShader, getShaderColorFromString as C, defaultObjectSizing as SZ } from '../../vendor/paper-shaders/index.js';
const cv = (n, d) => getComputedStyle(document.documentElement).getPropertyValue(n).trim() || d;
export function mountShaderCatalog(host, sig) {
  if (!document.getElementById('art-css')) { const l = document.createElement('link'); l.id = 'art-css'; l.rel = 'stylesheet'; l.href = new URL('../art/art.css', import.meta.url).href; document.head.append(l); }
  const css = document.documentElement.dataset, still = matchMedia('(prefers-reduced-motion: reduce)').matches || css.noxReduce === '1' || css.noxQEff === 'eco', sp = still ? 0 : 1;
  let ok = false; try { const c = document.createElement('canvas'); ok = !!c.getContext('webgl2'); } catch { /* */ }
  if (!ok) { host.innerHTML = '<p class="dim" role="status">н/д · WebGL2 недоступен в этом браузере — каталог шейдеров не показан.</p>'; return; }
  const pal = [cv('--accent', '#c2410c'), cv('--s-3', '#eef0f3'), cv('--accent-text', '#9a3412'), cv('--s-2', '#f7f8fa')].map(C);
  const defs = [['Mesh-градиент', 'фон героя и карточек', meshGradientFragmentShader, { u_colors: pal, u_colorsCount: 4, u_distortion: .8, u_swirl: .1, u_grainMixer: 0, u_grainOverlay: 0, ...u(SZ) }],
    ['Swirl', 'вихревые полосы для шапок разделов', swirlFragmentShader, { u_colorBack: C(cv('--s-1', '#fff')), u_colors: pal, u_colorsCount: 4, u_bandCount: 4, u_twist: .1, u_center: .2, u_proportion: .5, u_softness: 1, u_noiseFrequency: .4, u_noise: .2, ...u(SZ) }]];
  host.innerHTML = defs.map(([n, d]) => `<figure class="shc"><div class="shc-v" role="img" aria-label="Превью: ${n}"></div><figcaption><b>${n}</b> <span class="dim">${d}</span></figcaption></figure>`).join('');
  const ms = [...host.querySelectorAll('.shc-v')].map((el, i) => new ShaderMount(el, defs[i][2], defs[i][3], undefined, .35 * sp));
  sig.addEventListener('abort', () => ms.forEach((m) => m.dispose?.()));
}
function u(s) { return { u_fit: { none: 0, contain: 1, cover: 2 }[s.fit], u_scale: s.scale, u_rotation: s.rotation, u_originX: s.originX, u_originY: s.originY, u_offsetX: s.offsetX, u_offsetY: s.offsetY, u_worldWidth: s.worldWidth, u_worldHeight: s.worldHeight }; }
