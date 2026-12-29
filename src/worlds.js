/* NOX · система 5 миров. Токены живут в tokens.css; здесь переключатель, 6 цветов, настроение и
   чтение токенов для сцены (OKLCH -> sRGB через canvas, без самописной математики цвета). */
export const WORLDS = [
  { id: 'helion',  name: 'HELION',  note: 'чёрное солнце, жидкий обсидиан' },
  { id: 'chronos', name: 'CHRONOS', note: 'латунь и время' },
  { id: 'somnium', name: 'SOMNIUM', note: 'перламутровое стекло, сон' },
  { id: 'forge',   name: 'FORGE',   note: 'угловой титан, жар' },
  { id: 'synapse', name: 'SYNAPSE', note: 'нейро-мембрана' }
];
export const COLORS = [
  { id: '', name: 'Цвет мира' }, { id: 'gold', name: 'Чёрное золото' }, { id: 'copper', name: 'Расплавленная медь' },
  { id: 'glacier', name: 'Песок и графит' }, { id: 'ion', name: 'Тлеющий уголь' }, { id: 'amethyst', name: 'Аметист' }, { id: 'platinum', name: 'Платина' }
];
const LEGACY_COLOR = { ember: 'copper', crimson: 'copper', violet: 'amethyst', azure: 'glacier', emerald: 'ion' }; /* миграция прежних 6 цветов */
/* 6 материалов кнопок × 12 атмосфер — независимо от мира (ТЗ V1.2: «6 материалов кнопок, 12 атмосфер»; сами названия/формулы — оформление исполнителя, не из ТЗ). Пусто = авто (материал по миру, без атмосферы). */
export const MATS = [
  { id: 'obsidian', name: 'Обсидиан', note: 'глянцевое тёмное стекло, блик сверху' }, { id: 'brass', name: 'Латунь', note: 'тёплый металл, тонкая кромка' },
  { id: 'pearl', name: 'Перламутр', note: 'радужная плёнка' }, { id: 'titanium', name: 'Титан', note: 'шлифованный холодный металл' },
  { id: 'glass', name: 'Стекло', note: 'матовое прозрачное, размытие фона' }, { id: 'ember', name: 'Жар', note: 'раскалённая кромка и свечение' }
];
export const WORLD_MAT = { helion: 'obsidian', chronos: 'brass', somnium: 'pearl', forge: 'titanium', synapse: 'glass' };
export const ATMS = [
  { id: 'haze', name: 'Дымка' }, { id: 'dusk', name: 'Закат' }, { id: 'dawn', name: 'Рассвет' }, { id: 'storm', name: 'Гроза' }, { id: 'aurora', name: 'Сияние' }, { id: 'embers', name: 'Угли' },
  { id: 'snow', name: 'Снег' }, { id: 'void', name: 'Пустота' }, { id: 'dust', name: 'Пыль' }, { id: 'neon', name: 'Зарево' }, { id: 'deep', name: 'Глубина' }, { id: 'sun', name: 'Зной' }
];
import { check } from './compat.js';
const root = document.documentElement;
const LS = { g(k, d) { try { return localStorage.getItem(k) ?? d; } catch { return d; } }, s(k, v) { try { v === '' || v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch { /* нет хранилища */ } } };
const bus = new EventTarget();
export const onWorld = (fn) => { bus.addEventListener('world', (e) => fn(e.detail)); };

let mood = null;
const c2d = document.createElement('canvas'); c2d.width = c2d.height = 1;
const ctx = c2d.getContext('2d', { willReadFrequently: true });
/** CSS-цвет (в т.ч. oklch) -> [r,g,b] 0..1; null, если браузер не понял */
export function cssRgb(css) {
  ctx.clearRect(0, 0, 1, 1); ctx.fillStyle = '#000'; ctx.fillStyle = css; ctx.fillRect(0, 0, 1, 1);
  const d = ctx.getImageData(0, 0, 1, 1).data; return [d[0] / 255, d[1] / 255, d[2] / 255];
}
/** палитра сцены из токенов (мир + цвет + настроение уже учтены в CSS) */
export function readScenePalette() {
  const cs = getComputedStyle(root), g = (n) => cs.getPropertyValue(n).trim();
  // --h анимируется (transition), поэтому берём вычисленные цвета: они уже подставлены браузером
  const probe = document.createElement('i'); probe.style.cssText = 'position:fixed;visibility:hidden;pointer-events:none';
  document.body.appendChild(probe);
  const get = (n) => { probe.style.color = `var(${n})`; return cssRgb(getComputedStyle(probe).color); };
  const p = { cor: get('--scene-cor'), hot: get('--scene-hot'), lava: get('--scene-lava'), nebA: get('--scene-neb-a'), nebB: get('--scene-neb-b'), pulseHz: parseFloat(g('--scene-pulse-hz')) || .5 };
  probe.remove(); return p;
}
export const getWorld = () => root.dataset.noxWorld || 'helion';
export function setWorld(id, { persist = true } = {}) {
  if (!WORLDS.some((w) => w.id === id)) id = 'helion';
  if (persist) { const r = checkNow({ world: id }); if (!r.ok) return r; }
  root.dataset.noxWorld = id; if (persist) LS.s('nox.world', id);
  notify(); return { ok: true, id, reasons: [], alt: {} };
}
export const getColor = () => root.dataset.noxColor || '';
export function setColor(id) { id ? (root.dataset.noxColor = id) : delete root.dataset.noxColor; LS.s('nox.color', id || ''); notify(); }
/** настроение из /v7/state/mood_ui: { hue, bpm, label } или null. Без данных — цвет мира (честно). */
export function setMood(m, follow = LS.g('nox.mood.follow', '1') === '1') {
  mood = m && typeof m.hue === 'number' ? m : null;
  if (mood && follow && !getColor()) root.style.setProperty('--nox-hue-user', String(Math.round(mood.hue)));
  else root.style.removeProperty('--nox-hue-user');
  notify();
}
export const getMood = () => mood;
export const getMat = () => root.dataset.noxMat || '';
export function setMat(id) { const r = checkNow({ mat: id || '' }); if (!r.ok) return r; MATS.some((m) => m.id === id) ? (root.dataset.noxMat = id) : delete root.dataset.noxMat; LS.s('nox.mat', root.dataset.noxMat || ''); effMat(); notify(); return r; }
export const getAtm = () => root.dataset.noxAtm || '';
export function setAtm(id) { ATMS.some((m) => m.id === id) ? (root.dataset.noxAtm = id) : delete root.dataset.noxAtm; LS.s('nox.atm', root.dataset.noxAtm || ''); logStyle(); }
export const getLayer = () => root.dataset.noxUiLayer || '';
export const getQ = () => { const q = LS.g('nox.quality', 'auto'); return q === 'auto' ? (root.dataset.noxQEff || 'on') : q; };
export const checkNow = (over = {}) => check({ world: getWorld(), mat: getMat(), layer: getLayer(), quality: getQ(), ...over }, WORLD_MAT);
/** слой FX (1 из 5). Несовместимое — не применяется: возвращает {ok:false, reasons, alt} */
export function setLayer(id) { const r = checkNow({ layer: id || '' }); if (!r.ok) return r; id ? (root.dataset.noxUiLayer = id) : delete root.dataset.noxUiLayer; LS.s('nox.layer', id || ''); notify(); return r; }
export function setReduce(on) { on ? root.dataset.noxReduce = '1' : delete root.dataset.noxReduce; LS.s('nox.reduce', on ? '1' : ''); notify(); }
export const isReduce = () => root.dataset.noxReduce === '1' || (matchMedia('(prefers-reduced-motion: reduce)').matches && root.dataset.noxMotion !== 'always');
function effMat() { root.dataset.noxMatEff = root.dataset.noxMat || WORLD_MAT[getWorld()] || 'obsidian'; }
/* style / style-boundaries / style-history (3.5.4): снимок оформления, журнал изменений (локально, 50 записей), пресеты, границы = матрица совместимости ТЗ V6 */
export const getStyle = () => ({ world: getWorld(), color: getColor(), mat: getMat(), atm: getAtm(), layer: getLayer(), quality: LS.g('nox.quality', 'auto') });
const sameStyle = (a, b) => ['world', 'color', 'mat', 'atm', 'layer', 'quality'].every((k) => (a?.[k] || '') === (b?.[k] || ''));
export const getStyleLog = () => { try { const j = JSON.parse(LS.g('nox.style.hist', '[]')); return Array.isArray(j) ? j.slice(-50) : []; } catch { return []; } };
export function logStyle(src = 'user') { const log = getStyleLog(), cur = getStyle(); if (log.length && sameStyle(log[log.length - 1], cur)) return; log.push({ ts: Date.now(), src, ...cur }); LS.s('nox.style.hist', JSON.stringify(log.slice(-50))); document.dispatchEvent(new CustomEvent('nox:style')); }
export const getPresets = () => { try { const j = JSON.parse(LS.g('nox.style.presets', '[]')); return Array.isArray(j) ? j.filter((x) => x && typeof x.name === 'string').slice(0, 20) : []; } catch { return []; } };
export function savePreset(name) { name = String(name || '').trim().slice(0, 30); if (!name) return false; const l = getPresets().filter((p) => p.name !== name); l.push({ name, ...getStyle() }); LS.s('nox.style.presets', JSON.stringify(l.slice(-20))); return true; }
export function deletePreset(name) { LS.s('nox.style.presets', JSON.stringify(getPresets().filter((p) => p.name !== name))); }
/** применить снимок: несовместимое НЕ применяется (причины в skipped), остальное применяется */
export function applyStyle(st) {
  const skipped = []; if (!st || typeof st !== 'object') return { ok: false, skipped: ['не снимок'] };
  setLayer(''); setMat('');
  if (WORLDS.some((w) => w.id === st.world)) { const r = setWorld(st.world); if (!r.ok) skipped.push('мир: ' + (r.reasons || []).join('; ')); }
  if (st.color === '' || COLORS.some((c) => c.id === st.color)) setColor(st.color || '');
  if (!st.mat || MATS.some((m) => m.id === st.mat)) { const r = setMat(st.mat || ''); if (!r.ok) skipped.push('материал: ' + (r.reasons || []).join('; ')); }
  if (!st.layer || LAYERS_OK(st.layer)) { const r = setLayer(st.layer || ''); if (!r.ok) skipped.push('слой: ' + (r.reasons || []).join('; ')); }
  setAtm(st.atm || ''); logStyle('preset'); return { ok: !skipped.length, skipped };
}
const LAYERS_OK = (l) => ['embers', 'lensing', 'steam', 'prism', 'signals'].includes(l);
function notify() {
  effMat(); logStyle();
  // ждём кадр: transition --h меняет значение плавно, сцена сама догонит палитру в цикле (см. scene.js)
  requestAnimationFrame(() => bus.dispatchEvent(new CustomEvent('world', { detail: { world: getWorld(), color: getColor(), mood } })));
}
export function initWorlds() {
  ensureD2Css(); initScheme(); /* Д2 */
  const w = LS.g('nox.world', 'helion'); root.dataset.noxWorld = WORLDS.some((x) => x.id === w) ? w : 'helion';
  const c0 = LS.g('nox.color', ''), c = LEGACY_COLOR[c0] || c0; if (c !== c0) LS.s('nox.color', c); if (c) root.dataset.noxColor = c;
  const m = LS.g('nox.mat', ''); if (MATS.some((x) => x.id === m)) root.dataset.noxMat = m; const a = LS.g('nox.atm', ''); if (ATMS.some((x) => x.id === a)) root.dataset.noxAtm = a;
  { const w0 = root.dataset.noxWorld, m0 = root.dataset.noxMat || ''; if (m0 && !check({ world: w0, mat: m0, layer: '', quality: 'on' }, WORLD_MAT).ok) { delete root.dataset.noxMat; LS.s('nox.mat', ''); } }
  const ly = LS.g('nox.layer', ''); if (ly && check({ world: root.dataset.noxWorld, mat: root.dataset.noxMat || '', layer: ly, quality: 'on' }, WORLD_MAT).ok) root.dataset.noxUiLayer = ly;
  if (LS.g('nox.reduce', '') === '1') root.dataset.noxReduce = '1';
  notify();
}

/* ---- Дизайнер-2: режимы схемы THEME-06…08 (День/Кино/OLED) через data-nox-scheme + слой d2.css. ----
   ⛔OWNER: дефолт = '' (тёмная «Затмение»/HELION как в эталоне). DEFAULT_SCHEME — единая константа, значение не решаем. 6 палитр миров не трогаем. */
export const DEFAULT_SCHEME = 'kino';   /* референсы владельца и ТЗ И-2: тёмная «чёрное солнце»; светлая остаётся в настройках */
export const SCHEMES = [
  { id: 'day', name: 'Свет', note: 'светлая база', sw: ['#f4f5f7', '#16181d', '#c2410c'] },
  { id: 'kino', name: 'Кино', note: 'тёмная: чёрное солнце, бронза (по умолчанию)', sw: ['#101115', '#f1ece4', '#d4905a'] },
  { id: 'oled', name: 'OLED', note: 'чистый чёрный', sw: ['oklch(0 0 0)', 'oklch(.93 .01 60)', 'oklch(.76 .15 55)'] },
  { id: 'bronze', name: 'Бронза', note: 'тёплый уголь, латунь', sw: ['oklch(.14 .02 60)', 'oklch(.94 .03 75)', 'oklch(.72 .12 62)'] },
  { id: 'deep', name: 'Песчаная ночь', note: 'тёмный песок, мягкий свет', sw: ['oklch(.12 .02 75)', 'oklch(.94 .015 75)', 'oklch(.75 .09 80)'] },
  { id: 'dawn', name: 'Рассвет', note: 'тёплый бордо, коралл', sw: ['oklch(.16 .03 15)', 'oklch(.95 .02 40)', 'oklch(.78 .14 40)'] },
  { id: 'neon', name: 'Угли-HUD', note: 'жаркий янтарь и красный', sw: ['oklch(.1 .02 40)', 'oklch(.95 .02 60)', 'oklch(.8 .18 45)'] }
];
export const getScheme = () => root.dataset.noxScheme || '';
export function setScheme(id) {
  id = SCHEMES.some((x) => x.id === id) ? id : DEFAULT_SCHEME; id ? (root.dataset.noxScheme = id) : delete root.dataset.noxScheme;
  LS.s('nox.scheme', id); root.style.colorScheme = id === 'day' ? 'light' : 'dark';
  const m = document.querySelector('meta[name="theme-color"]'); if (m) m.dataset.d2 ||= m.content; if (m) m.content = id === 'day' ? '#f4f5f7' : id === 'oled' ? '#000000' : (m.dataset.d2 || m.content);
  document.querySelectorAll('.kit-t[data-bs-theme]').forEach((k) => { k.dataset.bsTheme = id === 'day' ? 'light' : 'dark'; });   /* Tabler-наборы следуют схеме */
  document.dispatchEvent(new CustomEvent('nox:scheme', { detail: id })); requestAnimationFrame(() => bus.dispatchEvent(new CustomEvent('world', { detail: { world: getWorld(), color: getColor(), mood } })));
  return id;
}
function initScheme() { const v = LS.g('nox.scheme', DEFAULT_SCHEME) || DEFAULT_SCHEME; if (SCHEMES.some((x) => x.id === v) && v) { root.dataset.noxScheme = v; root.style.colorScheme = v === 'day' ? 'light' : 'dark'; } }
export function ensureD2Css() {
  if (document.getElementById('nox-d2-css')) return; const l = document.createElement('link'); l.id = 'nox-d2-css'; l.rel = 'stylesheet'; l.href = new URL('./ds2/d2.css', import.meta.url).href; document.head.append(l);
}
