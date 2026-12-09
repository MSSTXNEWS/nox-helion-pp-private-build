/* NOX · оболочка: светлая лёгкая тема по умолчанию (как ВК): шапка + левое меню + лента. Тяжёлое (three.js, сцена, Motion, палитра, мини-чат) — по требованию. */
import './ext/ui.js';
import { applyTheme, getTheme } from './theme.js';
applyTheme();                                                      // до первой отрисовки: нет «вспышки» не той темы
import { initWorlds, setMood } from './worlds.js';
import { call } from './api.js';
import './components/nox-state.js';
import './components/nox-role-chip.js';
import './components/nox-consent.js';
import './components/nox-frame.js';
import './components/nox-presence.js';
import { startIdleSignal } from './components/nox-idle.js';
import './components/nox-icon.js';
import { liveStore } from './lib/live.js';
import { parseNox, hashFor } from './routes.js';
import { startRouter } from './router.js';
import { initCanon } from './canon.js';
import './ds.js';
import './fx/index.js';

const $ = (s) => document.querySelector(s);
initWorlds();
const waP = import('../wa-lite.js');                                   // Web Awesome: отдельный чанк, грузится параллельно с оболочкой

/* ---- сцена: заглушка по умолчанию; настоящая (three.js) подгружается ТОЛЬКО в теме «Кино» ---- */
const stub = { ok: false, level: 'eco', reason: 'тема без WebGL', fps: 0 };
let real = null; const scene = new Proxy({}, { get: (_, k) => (real ? real[k] : stub[k]) });
const chip = $('#sceneChip');
let cinemaP = null;
async function syncTheme() {
  const t = getTheme(); applyTheme(t);
  const on = t === 'cinema'; chip.hidden = !on;
  if (on && !real) {
    cinemaP ||= import('./cinema-boot.js').then((m) => m.boot({ canvas: $('#scene'), chip })).then((s) => { real = s; s.setCue?.(document.documentElement.dataset.route === 'chat' ? 'chat' : 'home'); }).catch((e) => { chip.querySelector('.txt').textContent = 'сцена недоступна: ' + e.message; });
    await cinemaP;
  }
  if (!on && real) location.reload();                                  // выход из «Кино» = чистое освобождение WebGL
}
document.addEventListener('nox:theme', syncTheme); syncTheme();
window.noxScene = scene;

/* ---- тяжёлые части — по требованию ---- */
let palP = null; const loadPalette = () => (palP ||= import('./components/nox-palette.js'));
(window.requestIdleCallback || ((f) => setTimeout(f, 2500)))(() => loadPalette(), { timeout: 5000 });   // INP: палитра готова к первому Ctrl+K
document.addEventListener('nox:palette', (e) => { if (e.detail?.__after) return; if (!customElements.get('nox-palette')) loadPalette().then(() => document.dispatchEvent(new CustomEvent('nox:palette', { detail: { __after: 1 } }))); });
addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' && !customElements.get('nox-palette')) { e.preventDefault(); document.dispatchEvent(new CustomEvent('nox:palette')); } });
const idle = window.requestIdleCallback || ((f) => setTimeout(f, 600));
idle(() => { import('./components/nox-mini.js'); import('./nox-table.js').then((m) => m.initTables()); }, { timeout: 4000 });

/* ---- настроение: единый опрос mood_ui; нет данных → цвет мира (честно) ---- */
async function moodTick() {
  if (document.hidden) return; const r = await call('/v7/state/mood_ui'); window.__noxMood = r;
  const d = r.cls.status === 'LIVE' ? r.data?.data : null;
  setMood(d && d.scene && typeof d.scene.hue === 'number' ? { hue: d.scene.hue, bpm: d.music?.bpm, label: d.label } : null); scene.setMood?.(d?.music?.bpm ? { bpm: d.music.bpm } : null);
  document.dispatchEvent(new CustomEvent('nox:mood', { detail: r }));
}
moodTick(); setInterval(moodTick, 30000); document.addEventListener('nox:mood-follow', moodTick);

/* ---- орб присутствия (в логотипе) и центр уведомлений ---- */
document.querySelector('.hd-sp')?.after(document.createElement('nox-orb')); document.body.append(document.createElement('nox-notify'));
document.addEventListener('nox:presence', (e) => scene.setDim?.(e.detail.state === 'think' ? .18 : 0));

/* ---- PWA: service worker (workbox) только на https/localhost; счётчик ошибок для «Правды о сборке» ---- */
window.__noxErrs = []; addEventListener('error', (e) => window.__noxErrs.push(String(e.message || e.error))); addEventListener('unhandledrejection', (e) => window.__noxErrs.push('rejection: ' + String(e.reason?.message || e.reason)));
if (navigator.serviceWorker && (location.protocol === 'https:' || ['localhost', '127.0.0.1'].includes(location.hostname))) navigator.serviceWorker.register('./sw.js', { scope: './' }).then((r) => { window.__noxSW = r; }).catch((e) => { window.__noxSW = { error: String(e.message || e) }; });
addEventListener('beforeinstallprompt', (e) => { e.preventDefault(); window.__noxInstall = e; document.dispatchEvent(new CustomEvent('nox:installable')); });
addEventListener('appinstalled', () => { window.__noxInstall = null; document.dispatchEvent(new CustomEvent('nox:installable')); });

/* ---- рабочее место: плотность, режимы, клавиши, недавние ---- */
initCanon();

/* ---- «жизнь»: сигнал простоя 60 с (OwnerPort), единый liveStore, ссылки nox:// (K01) — общий код десктопа и мобилки ---- */
startIdleSignal(); liveStore.subscribe(() => {}); window.noxLive = liveStore;
document.addEventListener('click', (e) => { const a = e.target.closest?.('a[href^="nox://"]'); if (!a) return; const p = parseNox(a.getAttribute('href')); e.preventDefault(); if (p) location.hash = hashFor(p.id, p.q); });

/* ---- роутер (страницы монтируются, когда Web Awesome готов; оболочка уже на экране) ---- */
await Promise.race([waP.then(() => customElements.whenDefined('wa-button')), new Promise((r) => setTimeout(r, 4000))]);
$('#frame').addEventListener('click', (e) => { if (document.documentElement.classList.contains('side-open') && !e.target.closest('nox-side')) document.documentElement.classList.remove('side-open'); });
startRouter({ view: $('#view'), scene, live: $('#live') });
document.documentElement.dataset.shell = 'ready';
