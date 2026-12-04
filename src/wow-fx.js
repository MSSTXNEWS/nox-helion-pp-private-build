/* NOX · WOW-слой (ветка web-live-wow-assets). Всё лениво: ничего не грузится, пока не нужно.
   Готовые библиотеки (vendor/, закреплены версии, лицензии в vendor/licenses): OGL (WebGL aurora), Floating UI (подсказки), Notyf (тосты),
   CountUp (числа), canvas-confetti (салют), AutoAnimate (списки). Правила: prefers-reduced-motion / data-nox-reduce / ECO → эффекты ВЫКЛ;
   WebGL ставится на паузу вне экрана и во вкладке в фоне; DPR ≤ 1.5; в путь стриминга (delta) ничего не добавлено. */
const BASE = new URL('../vendor/', import.meta.url).href;
const root = document.documentElement;
const LS = (k, d) => { try { return localStorage.getItem(k) ?? d; } catch { return d; } };
export const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches || root.dataset.noxReduce === '1';
export const eco = () => root.dataset.noxQEff === 'eco';
export const fxOn = () => LS('nox.wow.fx', '1') !== '0' && !reduced();
export const heavyOn = () => fxOn() && !eco();
const once = new Map(); const lazy = (k, f) => { if (!once.has(k)) once.set(k, f().catch((e) => { once.delete(k); throw e; })); return once.get(k); };
const loadCss = (href) => new Promise((ok) => { if (document.querySelector(`link[href="${href}"]`)) return ok(); const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = href; l.onload = ok; l.onerror = ok; document.head.append(l); });
const accent = () => { const h = parseFloat(getComputedStyle(root).getPropertyValue('--h')) || 40; return h; };
const oklch2rgb = (L, C, H) => { const a = C * Math.cos(H * Math.PI / 180), b = C * Math.sin(H * Math.PI / 180); const l = (L + .3963377774 * a + .2158037573 * b) ** 3, m = (L - .1055613458 * a - .0638541728 * b) ** 3, s = (L - .0894841775 * a - 1.291485548 * b) ** 3; const lin = [4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l - .7034186147 * m + 1.707614701 * s]; return lin.map((v) => Math.min(1, Math.max(0, v <= .0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - .055))); };

/* ---------- ACTIONS: единый реестр действий (палитра Ctrl/Cmd+K берёт отсюда) ---------- */
export const ACTIONS = [
  { id: 'wow-fx', title: () => 'Эффекты: ' + (LS('nox.wow.fx', '1') === '0' ? 'включить' : 'выключить'), hay: 'эффекты анимации аврора wow fx', icon: 'sparkles', run: () => { const off = LS('nox.wow.fx', '1') !== '0'; try { localStorage.setItem('nox.wow.fx', off ? '0' : '1'); } catch { /* */ } document.dispatchEvent(new CustomEvent('nox:wow-fx', { detail: !off })); toast(off ? 'Эффекты выключены' : 'Эффекты включены'); } },
  { id: 'wow-confetti', title: () => 'Салют', hay: 'салют конфетти праздник confetti', icon: 'sparkles', run: () => celebrate() },
  { id: 'wow-toast', title: () => 'Проверить уведомление', hay: 'тост уведомление toast', icon: 'bell', run: () => toast('Уведомление работает', 'success') }
];

/* ---------- тосты: Notyf (MIT) ---------- */
let notyf;
export async function toast(text, variant = 'neutral') {
  const live = document.getElementById('live'); if (live) live.textContent = text;
  try {
    if (!notyf) { await loadCss(BASE + 'notyf/notyf.min.css'); await loadCss(new URL('./wow-fx.css', import.meta.url).href); const { Notyf } = await lazy('notyf', () => import('../vendor/notyf/notyf.es.js')); notyf = new Notyf({ duration: 4000, position: { x: 'center', y: 'bottom' }, dismissible: true, ripple: !reduced(), types: [{ type: 'neutral', className: 'nx-t-n', background: 'transparent', icon: false }, { type: 'success', className: 'nx-t-s', background: 'transparent', icon: false }, { type: 'warning', className: 'nx-t-w', background: 'transparent', icon: false }, { type: 'danger', className: 'nx-t-d', background: 'transparent', icon: false }] }); }
    notyf.open({ type: ['success', 'warning', 'danger'].includes(variant) ? variant : 'neutral', message: String(text) });
    return true;
  } catch { return false; }
}

/* ---------- подсказки: Floating UI (MIT), делегирование, одна на страницу ---------- */
let tipEl, tipFor, tipCleanup;
const TIP_SEL = '[data-tip],nox-chat .ch-tg [aria-label],nox-chat .acts [aria-label],nox-chat [title]:not(wa-input):not(textarea)';
export function installTips() {
  if (installTips.done) return; installTips.done = true;
  const hide = () => { tipCleanup?.(); tipCleanup = null; tipFor = null; if (tipEl) { tipEl.hidden = true; } };
  const show = async (t) => {
    if (t === tipFor) return; if (t.hasAttribute('title')) { t.dataset.tip = t.getAttribute('title'); t.removeAttribute('title'); }
    const text = t.dataset.tip || t.getAttribute('aria-label'); if (!text) return; tipFor = t;
    const fui = await lazy('fui', () => import('../vendor/floating-ui/floating-ui-dom.mjs')); if (tipFor !== t) return;
    if (!tipEl) { await loadCss(new URL('./wow-fx.css', import.meta.url).href); tipEl = document.createElement('div'); tipEl.className = 'nx-tip'; tipEl.setAttribute('role', 'tooltip'); tipEl.id = 'nxTip'; document.body.append(tipEl); }
    tipEl.textContent = text; tipEl.hidden = false; tipEl.dataset.show = '0'; t.setAttribute('aria-describedby', 'nxTip');
    tipCleanup = fui.autoUpdate(t, tipEl, () => fui.computePosition(t, tipEl, { placement: 'top', middleware: [fui.offset(8), fui.flip(), fui.shift({ padding: 8 })] }).then(({ x, y }) => { Object.assign(tipEl.style, { left: x + 'px', top: y + 'px' }); tipEl.dataset.show = '1'; }));
  };
  let timer = 0;
  const on = (e) => { const t = e.target.closest?.(TIP_SEL); if (!t) return; clearTimeout(timer); timer = setTimeout(() => show(t), e.type === 'focusin' ? 0 : 350); };
  const off = (e) => { const t = e.target.closest?.(TIP_SEL); if (t && e.relatedTarget && t.contains(e.relatedTarget)) return; clearTimeout(timer); if (t) t.removeAttribute('aria-describedby'); hide(); };
  document.addEventListener('pointerover', (e) => { if (e.pointerType !== 'touch') on(e); }, { passive: true });
  document.addEventListener('pointerout', off, { passive: true }); document.addEventListener('focusin', on); document.addEventListener('focusout', off);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') hide(); }); document.addEventListener('pointerdown', hide, { passive: true });
}

/* ---------- числа: CountUp (MIT) ---------- */
export async function ticker(el, to) {
  to = Number(to) || 0; if (!fxOn()) { el.textContent = String(to); return; }
  try { const { CountUp } = await lazy('countup', () => import('../vendor/countup/countup.mjs')); const c = new CountUp(el, to, { duration: 1.1, useGrouping: true, separator: ' ' }); if (!c.error) c.start(); else el.textContent = String(to); } catch { el.textContent = String(to); }
}

/* ---------- салют: canvas-confetti (ISC); disableForReducedMotion ---------- */
export async function celebrate(origin = { x: .5, y: .75 }) {
  if (!fxOn()) return false;
  try { const confetti = (await lazy('confetti', () => import('../vendor/confetti/confetti.mjs'))).default; const h = accent(); const cols = [oklch2rgb(.78, .16, h), oklch2rgb(.85, .13, h + 40), oklch2rgb(.7, .18, h - 30), [1, 1, 1]].map((c) => '#' + c.map((v) => Math.round(v * 255).toString(16).padStart(2, '0')).join(''));
    confetti({ particleCount: eco() ? 40 : 110, spread: 75, startVelocity: 38, origin, colors: cols, disableForReducedMotion: true, ticks: 160, scalar: .9, zIndex: 10000 }); return true; } catch { return false; }
}

/* ---------- списки: AutoAnimate (MIT) ---------- */
export async function autoAnim(el) { if (!fxOn() || !el) return; try { const m = await lazy('aa', () => import('../vendor/auto-animate/auto-animate.mjs')); (m.default || m.autoAnimate)(el, { duration: 160 }); } catch { /* без анимации */ } }

/* ---------- aurora: OGL (Unlicense). Лениво, пауза вне экрана/вкладки, DPR ≤ 1.5, ≈30 кадров/с ---------- */
const VERT = 'attribute vec2 position;attribute vec2 uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}';
const FRAG = `precision mediump float;varying vec2 vUv;uniform float uT;uniform vec2 uR;uniform vec3 uA;uniform vec3 uB;uniform vec2 uM;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float v=0.,a=.5;for(int i=0;i<4;i++){v+=a*n(p);p=p*2.02+vec2(3.1,1.7);a*=.5;}return v;}
void main(){vec2 p=vUv*vec2(uR.x/uR.y,1.)*1.6;float t=uT*.06;
 vec2 q=vec2(fbm(p+vec2(0.,t)),fbm(p+vec2(5.2,1.3)-t));float f=fbm(p+2.2*q+uM*.15);
 float cx=1.-smoothstep(.15,.5,abs(vUv.x-.5));float band=smoothstep(.12,.7,f)*smoothstep(0.,.45,vUv.y)*(1.-smoothstep(.6,1.,vUv.y)*.7)*cx;
 vec3 c=mix(uA,uB,clamp(q.x*1.6+vUv.x*.5,0.,1.))*band*1.6;
 float g=h(gl_FragCoord.xy+uT)*.02;gl_FragColor=vec4(c+g*band,band*.85);}`;
export async function aurora(host) {
  if (!heavyOn() || !host || host.querySelector('.wow-aurora')) return () => {};
  let ogl; try { ogl = await lazy('ogl', () => import('../vendor/ogl/ogl.mjs')); } catch { return () => {}; }
  if (!host.isConnected) return () => {};
  await loadCss(new URL('./wow-fx.css', import.meta.url).href);
  const cv = document.createElement('canvas'); cv.className = 'wow-aurora'; cv.setAttribute('aria-hidden', 'true'); host.prepend(cv);
  let renderer; try { renderer = new ogl.Renderer({ canvas: cv, alpha: true, premultipliedAlpha: true, antialias: false, dpr: Math.min(devicePixelRatio || 1, 1.5), powerPreference: 'low-power' }); } catch { cv.remove(); return () => {}; }
  const gl = renderer.gl; if (!gl) { cv.remove(); return () => {}; }
  const h = accent(); const A = oklch2rgb(.66, .19, h), B = oklch2rgb(.74, .15, h + 30);
  const program = new ogl.Program(gl, { vertex: VERT, fragment: FRAG, transparent: true, depthTest: false, uniforms: { uT: { value: 0 }, uR: { value: [1, 1] }, uA: { value: A }, uB: { value: B }, uM: { value: [0, 0] } } });
  const mesh = new ogl.Mesh(gl, { geometry: new ogl.Triangle(gl), program });
  const resize = () => { const w = (host.clientWidth + 180) || 1, hh = (host.clientHeight + 140) || 1; renderer.setSize(w, hh); cv.style.width = cv.style.height = ''; program.uniforms.uR.value = [w, hh]; };
  const ro = new ResizeObserver(resize); ro.observe(host); resize();
  let raf = 0, vis = true, last = 0, t0 = performance.now(); const mv = (e) => { program.uniforms.uM.value = [e.clientX / innerWidth - .5, e.clientY / innerHeight - .5]; };
  const frame = (now) => { raf = 0; if (!cv.isConnected) return stop(); if (!vis || document.hidden) return; if (now - last >= 33) { last = now; program.uniforms.uT.value = (now - t0) / 1000; renderer.render({ scene: mesh }); } raf = requestAnimationFrame(frame); };
  const kick = () => { if (!raf && vis && !document.hidden) raf = requestAnimationFrame(frame); };
  const io = new IntersectionObserver(([en]) => { if (!cv.isConnected) return stop(); vis = en.isIntersecting; kick(); }); io.observe(cv);
  const vc = () => kick(); document.addEventListener('visibilitychange', vc); addEventListener('pointermove', mv, { passive: true });
  const stop = () => { cancelAnimationFrame(raf); raf = 0; vis = false; io.disconnect(); ro.disconnect(); document.removeEventListener('visibilitychange', vc); removeEventListener('pointermove', mv); document.removeEventListener('nox:wow-fx', onfx); gl.getExtension('WEBGL_lose_context')?.loseContext(); cv.remove(); };
  const onfx = () => { if (!fxOn()) stop(); }; document.addEventListener('nox:wow-fx', onfx);
  mq.addEventListener?.('change', onfx); renderer.render({ scene: mesh }); kick();
  host.dataset.aurora = 'on';
  return stop;
}
const mq = matchMedia('(prefers-reduced-motion: reduce)');

/* ---------- пустое состояние чата: aurora + живые числа + анимация списка ---------- */
export function decorateEmpty(e) {
  installTips();
  const n = (k) => { try { return (JSON.parse(localStorage.getItem(k)) || []).length; } catch { return 0; } };
  const st = document.createElement('div'); st.className = 'wow-stats'; st.setAttribute('aria-label', 'Ваши данные в этом браузере');
  st.innerHTML = [['диалогов', n('nox.chat.threads')], ['заметок', n('nox.notes')], ['действий в журнале', n('nox.journal')]].map(([l, v]) => `<span><b data-to="${v}">${v}</b> ${l}</span>`).join('');
  e.querySelector('.sug')?.after(st); st.querySelectorAll('b').forEach((b) => ticker(b, b.dataset.to));
  aurora(e); autoAnim(e.querySelector('.sug'));
}
installTips();
