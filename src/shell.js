/* NOX · оболочка (K7): один документ, постоянная сцена, роутер, компоненты. Точка входа index.html. */
import { initWorlds, onWorld, setMood, isReduce } from './worlds.js';
import { startScene } from './scene.js';
import { initCinematic } from './cinematic.js';
import { call } from './api.js';
import './components/nox-state.js';
import './components/nox-consent.js';
import './components/nox-nav.js';
import './components/nox-palette.js';
import './components/nox-mini.js';
import './components/nox-presence.js';
import { startRouter } from './router.js';
import { applyScheme, getScheme, mountSchemeToggle } from './scheme.js';
import { initCanon } from './canon.js';

const $ = (s) => document.querySelector(s);
const LS = { g: (k, d) => { try { return localStorage.getItem(k) ?? d; } catch { return d; } } };
/* DSN-020: ожидание wa-button не блокирует старт оболочки (раньше — await до 4 с). Флаг dataset.waReady ставится, когда компонент готов или истёк таймаут. */
Promise.race([customElements.whenDefined('wa-button'), new Promise((r) => setTimeout(r, 4000))]).then(() => { document.documentElement.dataset.waReady = '1'; });
initWorlds();

/* ---- уровень сцены: пользователь > авто (GPU-эвристика); программный рендер → eco ---- */
function autoLevel() {
  try {
    const c = document.createElement('canvas'), g = c.getContext('webgl2') || c.getContext('webgl'); if (!g) return 'eco';
    const ext = g.getExtension('WEBGL_debug_renderer_info'), name = ext ? String(g.getParameter(ext.UNMASKED_RENDERER_WEBGL)) : '';
    g.getExtension('WEBGL_lose_context')?.loseContext();
    if (/swiftshader|llvmpipe|software|basic render/i.test(name)) return { level: 'eco', why: 'программный рендер: ' + name };
    if (navigator.connection?.saveData) return { level: 'eco', why: 'Save-Data: экономия трафика' };
    const mobile = matchMedia('(pointer:coarse)').matches || innerWidth < 700, mem = navigator.deviceMemory || 4, cores = navigator.hardwareConcurrency || 4;
    return { level: mobile ? 'eco' : mem >= 8 && cores >= 8 ? 'high' : 'on', why: name || 'GPU не раскрыт' };
  } catch { return { level: 'on', why: 'авто-определение не удалось' }; }
}
const qpref = LS.g('nox.quality', 'auto'), auto = qpref === 'auto' ? autoLevel() : null, level = qpref === 'auto' ? auto.level : qpref;
const NAMES = { eco: 'ECO', on: 'BALANCED', high: 'MAX' };
const chip = $('#sceneChip'), chipState = chip.querySelector('nox-state'), chipTxt = chip.querySelector('.txt');
const scene = await startScene({ canvas: $('#scene'), level, onStats: (fps, lv, adapted, flag) => {
  chipTxt.textContent = `${NAMES[lv]} · ${fps || '—'} к/с${adapted ? ' · снижено автоматически' : ''}`;
  if (flag === 'lost') chipState.apply({ status: 'FAIL', reason: 'контекст WebGL потерян', source: 'WebGL', ts: Date.now() });
} });
chipState.apply({ status: scene.ok ? 'LIVE' : 'FAIL', reason: scene.ok ? (auto ? 'авто: ' + auto.why : 'выбрано вручную') : scene.reason, source: 'three r186', ts: Date.now() });
chipTxt.textContent = scene.ok ? `${NAMES[level]}${isReduce() ? ' · reduce' : ''}` : 'сцена недоступна';
document.addEventListener('nox:quality', (e) => { const v = e.detail === 'auto' ? autoLevel().level : e.detail; scene.setLevel?.(v); document.documentElement.dataset.noxQEff = v; scene.autoAdapt?.(e.detail === 'auto'); });
onWorld(() => scene.start?.());                                   // смена мира/reduce → пересчёт режима цикла
document.documentElement.dataset.noxQEff = scene.level || level;
const cin = initCinematic({ scene, onStats: (fps, w, flag) => { if (w === 'helion') { chipTxt.textContent = `${NAMES[scene.level] || ''} · ${scene.fps || '—'} к/с`; chipState.apply({ status: scene.ok ? 'LIVE' : 'FAIL', reason: scene.ok ? 'сцена HELION (three r186)' : scene.reason, source: 'three r186', ts: Date.now() }); } else { chipTxt.textContent = `${w.toUpperCase()} · Canvas2D · ${flag === 'reduce' ? 'reduce' : (fps || '—') + ' к/с'}`; chipState.apply({ status: 'LIVE', reason: 'живая сцена мира (оригинал V29.3, Canvas2D)', source: 'nox-cinematic-worlds', ts: Date.now() }); } } });
window.noxCinematic = cin;
window.noxScene = scene;                                          // для проверяющего и отладки

/* ---- «сцена слушает»: приглушение при наборе, лёгкий наклон к курсору ---- */
let tt = 0; document.addEventListener('nox:typing', () => { scene.setDim?.(.28); clearTimeout(tt); tt = setTimeout(() => scene.setDim?.(0), 1600); });
addEventListener('pointermove', (e) => { if (!isReduce()) scene.setPointer?.(e.clientX / innerWidth * 2 - 1, e.clientY / innerHeight * 2 - 1); }, { passive: true });

/* ---- настроение: единый опрос mood_ui; нет данных → цвет мира (честно) ---- */
async function moodTick() {
  if (document.hidden) return; const r = await call('/v7/state/mood_ui'); window.__noxMood = r;
  const d = r.cls.status === 'LIVE' ? r.data?.data : null;
  setMood(d && d.scene && typeof d.scene.hue === 'number' ? { hue: d.scene.hue, bpm: d.music?.bpm, label: d.label } : null); scene.setMood?.(d?.music?.bpm ? { bpm: d.music.bpm } : null);
  document.dispatchEvent(new CustomEvent('nox:mood', { detail: r }));
}
moodTick(); setInterval(moodTick, 30000); document.addEventListener('nox:mood-follow', moodTick);

/* ---- орб присутствия (в логотипе) и центр уведомлений ---- */
document.querySelector('.tb-logo')?.append(document.createElement('nox-orb')); document.body.append(document.createElement('nox-notify'));
/* DSN-032: схема по умолчанию — ночная (D02); переключатель рядом с логотипом */
applyScheme(getScheme()); mountSchemeToggle(document.querySelector('.tb-logo')?.parentElement ?? document.body);
document.addEventListener('nox:presence', (e) => scene.setDim?.(e.detail.state === 'think' ? .18 : 0));

/* ---- PWA: service worker (workbox) только на https/localhost; счётчик ошибок для «Правды о сборке» ---- */
window.__noxErrs = []; addEventListener('error', (e) => window.__noxErrs.push(String(e.message || e.error))); addEventListener('unhandledrejection', (e) => window.__noxErrs.push('rejection: ' + String(e.reason?.message || e.reason)));
if ('serviceWorker' in navigator && (location.protocol === 'https:' || ['localhost', '127.0.0.1'].includes(location.hostname))) navigator.serviceWorker.register('./sw.js', { scope: './' }).then((r) => { window.__noxSW = r; }).catch((e) => { window.__noxSW = { error: String(e.message || e) }; });
addEventListener('beforeinstallprompt', (e) => { e.preventDefault(); window.__noxInstall = e; document.dispatchEvent(new CustomEvent('nox:installable')); });
addEventListener('appinstalled', () => { window.__noxInstall = null; document.dispatchEvent(new CustomEvent('nox:installable')); });

/* ---- рабочее место: плотность, режимы, клавиши, недавние ---- */
initCanon();

/* ---- роутер ---- */
startRouter({ view: $('#view'), scene, live: $('#live') });
document.documentElement.dataset.shell = 'ready';
