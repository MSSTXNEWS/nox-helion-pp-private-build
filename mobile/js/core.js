/* NOX mobile: ядро (хелперы, хранилище, роутер по hash, оболочка, листы, тосты, настройки). */
import { lib } from './lib.js';

export const $ = (s, r = document) => r.querySelector(s);
export const $$ = (s, r = document) => [...r.querySelectorAll(s)];
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const ic = (n, cls = '') => `<svg class="i ${cls}" aria-hidden="true"><use href="#i-${n}"/></svg>`;
export const art = (n) => `<svg class="art" preserveAspectRatio="xMidYMid slice" style="width:100%;height:100%" viewBox="0 0 160 100" aria-hidden="true"><use href="#a${n}"/></svg>`;
export const orb = (s = 120, state = 'idle', cls = '') => `<div class="orb ${cls}" data-state="${state}" style="--s:${s}px" role="img" aria-label="Орб NOX, функциональное состояние: ${state}"><i class="glow"></i><i class="corona"></i><i class="ring"></i><div class="body"><i class="vein"></i><i class="vein v2"></i><i class="shade"></i><i class="spec"></i></div></div>`;
export const uid = () => Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4);
export const LS = { get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } } };
export const ago = (ts) => { const m = Math.round((Date.now() - ts) / 60000); return m < 1 ? 'только что' : m < 60 ? m + ' мин назад' : m < 1440 ? Math.round(m / 60) + ' ч назад' : new Date(ts).toLocaleDateString('ru-RU'); };

/* честное состояние (замена россыпи бейджей, MOB-045) */
export function state(status, reason = '', label = '') {
  const k = { LIVE: 'live', HOLD: 'hold', OFFLINE: 'bad', FAIL: 'bad', NA: 'na' }[status] || 'na';
  const t = { LIVE: 'LIVE', HOLD: 'НЕТ СВЯЗИ', OFFLINE: 'НЕТ СВЯЗИ', FAIL: 'ОШИБКА', NA: 'НЕТ ДАННЫХ' }[status] || status;
  return `<span class="st ${k}" role="status" title="${esc(reason)}">${esc(label || t)}</span>${reason ? `<small class="mut" style="display:block;color:var(--tx2);font:400 12px/16px Inter;margin-top:2px">${esc(reason)}</small>` : ''}`;
}
/* заглушка движка за флагом лицензии/решения владельца */
export const licBlock = (title, why) => `<div class="lic" data-lic><b>${esc(title)}</b><small>${esc(why)}</small><button class="btn s dis" disabled aria-disabled="true">${ic('lock')}Требует подключения (лицензия, решение владельца)</button></div>`;

/* ---------- хранилище: Dexie (Apache-2.0) с запасным localStorage ---------- */
let _db = null;
export async function store() {
  if (_db) return _db;
  const T = ['convs', 'notes', 'facts', 'tracks', 'tm'];
  try {
    const Dexie = await lib('dexie'); const d = new Dexie('nox-mobile'); d.version(1).stores({ convs: 'id,ts', notes: 'id,ts', facts: 'id,ts', tracks: 'id,ts', tm: 'id,ts' });
    await d.open(); _db = { kind: 'Dexie', t: (n) => d.table(n), raw: d };
  } catch {
    const mk = (n) => ({ toArray: async () => LS.get('nox.t.' + n, []), put: async (o) => { const a = LS.get('nox.t.' + n, []).filter((x) => x.id !== o.id); a.push(o); LS.set('nox.t.' + n, a); }, delete: async (id) => LS.set('nox.t.' + n, LS.get('nox.t.' + n, []).filter((x) => x.id !== id)), get: async (id) => LS.get('nox.t.' + n, []).find((x) => x.id === id), clear: async () => LS.set('nox.t.' + n, []) });
    const o = {}; T.forEach((n) => { o[n] = mk(n); }); _db = { kind: 'localStorage', t: (n) => o[n] };
  }
  return _db;
}
export const tbl = async (n) => (await store()).t(n);

/* ---------- настройки ---------- */
export const cfg = {
  get theme() { return LS.get('nox.theme', 'light'); }, set theme(v) { LS.set('nox.theme', v); applyTheme(); },
  get rm() { return LS.get('nox.rm', false); }, set rm(v) { LS.set('nox.rm', v); applyTheme(); },
  get quality() { return LS.get('nox.quality', 'BAL'); }, set quality(v) { LS.set('nox.quality', v); applyTheme(); },
  get webSpeech() { return LS.get('nox.webspeech', false); }, set webSpeech(v) { LS.set('nox.webspeech', v); },
  get world() { return LS.get('nox.world', 'HELION'); }, set world(v) { LS.set('nox.world', v); }
};
export function applyTheme() {
  const t = cfg.theme === 'auto' ? (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light') : cfg.theme;
  document.documentElement.setAttribute('data-theme', t);
  const rm = cfg.rm || matchMedia('(prefers-reduced-motion: reduce)').matches || cfg.quality === 'ECO';
  document.documentElement.setAttribute('data-rm', rm ? 'on' : 'off');
}

/* ---------- toast / sheet ---------- */
let _tt;
export function toast(msg) { const t = $('#toast'); t.textContent = msg; t.hidden = false; clearTimeout(_tt); _tt = setTimeout(() => { t.hidden = true; }, 3200); }
let _sheet = null;
export function sheet(html, mount) {
  closeSheet(); const prev = document.activeElement;
  const w = document.createElement('div');
  w.innerHTML = `<div class="scrim" data-close></div><div class="sheet" role="dialog" aria-modal="true" tabindex="-1">${html}</div>`;
  const s = $('.sheet', w); document.body.append(...w.children); _sheet = { s, scrim: $$('.scrim').pop(), prev };
  let y0 = null; s.addEventListener('touchstart', (e) => { if (s.scrollTop <= 0) y0 = e.touches[0].clientY; }, { passive: true });
  s.addEventListener('touchend', (e) => { if (y0 !== null && e.changedTouches[0].clientY - y0 > 90) closeSheet(); y0 = null; }, { passive: true });
  _sheet.scrim.addEventListener('click', closeSheet);
  s.addEventListener('keydown', (e) => { if (e.key === 'Tab') { const f = $$('button,input,textarea,select,a[href],[tabindex="0"]', s).filter((x) => !x.disabled); if (!f.length) return; const a = f[0], z = f[f.length - 1]; if (e.shiftKey && document.activeElement === a) { z.focus(); e.preventDefault(); } else if (!e.shiftKey && document.activeElement === z) { a.focus(); e.preventDefault(); } } });
  (s.querySelector('[autofocus]') || s).focus(); mount?.(s); return s;
}
export function closeSheet() { if (!_sheet) return; _sheet.s.remove(); _sheet.scrim.remove(); try { _sheet.prev?.focus(); } catch { /* */ } _sheet = null; }
addEventListener('keydown', (e) => { if (e.key === 'Escape') closeSheet(); });

/* ---------- реестр сервисов (клиентский, MOB-018) ---------- */
export const SERVICES = [
  { id: 'chat', t: 'Чат', s: 'Резонанс', g: 'Работа', i: 'chat', c: '#c2570a', go: '#/chat' },
  { id: 'writer', t: 'Писатель', s: 'Tiptap', g: 'Работа', i: 'pen', c: '#7a3fd0', go: '#/studio/writer', studio: 1 },
  { id: 'translate', t: 'Перевод', s: '3 слоя', g: 'Работа', i: 'swap', c: '#0b7aa8', go: '#/translate', studio: 1 },
  { id: 'legal', t: 'Юр-студия', s: 'с цитатами', g: 'Работа', i: 'shield', c: '#a02f6a', go: '#/studio/legal', studio: 1 },
  { id: 'board', t: 'Мир', s: 'лента и доска', g: 'Работа', i: 'board', c: '#0d7a45', go: '#/world' },
  { id: 'photo', t: 'Фото', s: 'правка, фон', g: 'Медиа', i: 'cam', c: '#d0491f', go: '#/studio/photo', studio: 1 },
  { id: 'video', t: 'Видео', s: 'обрезка, MP4', g: 'Медиа', i: 'film', c: '#b3262a', go: '#/studio/video', studio: 1 },
  { id: 'music', t: 'Музыка', s: 'плеер, волна', g: 'Медиа', i: 'music', c: '#2f5fd0', go: '#/studio/music', studio: 1 },
  { id: 'design', t: 'Дизайн', s: 'шаблоны', g: 'Медиа', i: 'layers', c: '#8a5a00', go: '#/studio/design', studio: 1 },
  { id: 'cinema', t: 'Кино', s: 'локальное', g: 'Медиа', i: 'film', c: '#6b2fd0', go: '#/cinema' },
  { id: 'voice', t: 'Голос', s: 'ИИ-ассистент', g: 'Система', i: 'mic', c: '#c2570a', go: '#/ai' },
  { id: 'memory', t: 'Память', s: 'что я знаю', g: 'Система', i: 'users', c: '#0b7aa8', go: '#/memory' },
  { id: 'self', t: 'Кто я', s: 'о сборке', g: 'Система', i: 'lock', c: '#4b5162', go: '#/self' },
  { id: 'settings', t: 'Настройки', s: 'миры, движение', g: 'Система', i: 'sliders', c: '#4b5162', go: '#/settings' }
];
export const DESKTOP_ONLY = ['Конструктор', 'Ателье (холст)', 'Код-студия', 'Excalidraw-холст', 'PC CONTROL'];

/* ---------- роутер ---------- */
const ROUTES = {}; let _cleanup = null, _cur = '';
export const route = (name, def) => { ROUTES[name] = def; };
export const go = (h) => { if (location.hash === h) render(); else location.hash = h; };
const TABS = [['home', 'Пульт', 'home', '#/home'], ['chat', 'Чат', 'chat', '#/chat'], null, ['ai', 'ИИ', 'spark', '#/ai'], ['services', 'Сервисы', 'grid', '#/services']];
const TABMAP = { home: 'home', chat: 'chat', ai: 'ai', services: 'services', studio: 'services', world: 'services', cinema: 'services', memory: 'services', self: 'services', translate: 'services', settings: 'services' };

export function shell() {
  $('#app').innerHTML = `<div class="scr"><main class="bd" id="view" tabindex="-1"></main>
  <nav class="tb" aria-label="Основная навигация">${TABS.map((t) => t ? `<button class="tab" data-tab="${t[0]}" data-go="${t[3]}"><span class="pl">${ic(t[2])}</span><b>${t[1]}</b></button>` : `<button class="cta" id="cta" aria-label="Голос: говорить с NOX">${ic('mic')}</button>`).join('')}</nav></div><div id="toast" hidden role="status" aria-live="polite"></div>`;
  $('#cta').addEventListener('click', () => { sessionStorage.setItem('nox.autolisten', '1'); go('#/ai'); });
}
async function render() {
  const h = location.hash || '#/home'; const [, name = 'home', ...rest] = h.split('/'); const def = ROUTES[name] || ROUTES.home;
  try { _cleanup?.(); } catch { /* */ } _cleanup = null; closeSheet();
  const v = $('#view'); v.className = 'bd' + (def.full ? ' nopad' : ''); v.innerHTML = ''; v.scrollTop = 0; _cur = name;
  $$('.tab').forEach((t) => { if (t.dataset.tab === (TABMAP[name] || 'home')) t.setAttribute('aria-current', 'page'); else t.removeAttribute('aria-current'); });
  const doRender = async () => { try { _cleanup = (await def.render(v, rest)) || null; } catch (e) { v.innerHTML = `<div class="pad" style="padding-top:40px">${state('FAIL', 'Экран не открылся: ' + e.message)}<p style="margin-top:12px"><button class="btn" data-go="#/home">На Пульт</button></p></div>`; console.warn(e); } v.focus({ preventScroll: true }); };
  if (document.startViewTransition && !matchMedia('(prefers-reduced-motion: reduce)').matches && document.documentElement.dataset.rm !== 'on') document.startViewTransition(doRender); else await doRender();
}
/* делегирование: data-go, data-act */
export const ACTS = {};
document.addEventListener('click', (e) => {
  const g = e.target.closest('[data-go]'); if (g && !g.disabled) { e.preventDefault(); closeSheet(); go(g.dataset.go); return; }
  const a = e.target.closest('[data-act]'); if (a && ACTS[a.dataset.act]) { e.preventDefault(); ACTS[a.dataset.act](a, e); }
});
export function boot() { applyTheme(); shell(); addEventListener('hashchange', render); if (!location.hash) location.hash = '#/home'; else render(); }

/* шапка внутренних экранов */
export const header = (title, sub = '', right = '', back = '#/services') => `<div class="hd"><button class="ib" data-go="${back}" aria-label="Назад">${ic('back')}</button><div class="ht"><b>${esc(title)}</b>${sub ? `<small>${esc(sub)}</small>` : ''}</div>${right}</div>`;

/* ---------- markdown: marked + DOMPurify (готовое), запас: экранированный текст ---------- */
export async function md(text) {
  try { const [marked, DP] = await Promise.all([lib('marked'), lib('dompurify')]); return DP.sanitize(marked.parse(text, { breaks: true, gfm: true })); }
  catch { return '<p>' + esc(text).replace(/\n/g, '<br>') + '</p>'; }
}
export async function share(text, title = 'NOX') {
  try { if (navigator.share) { await navigator.share({ title, text }); return; } await navigator.clipboard.writeText(text); toast('Скопировано'); } catch (e) { if (e.name !== 'AbortError') toast('Не удалось поделиться'); }
}
export function download(name, blob) { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.append(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 2000); }
export function pickFile(accept, multiple = false) { return new Promise((res) => { const i = document.createElement('input'); i.type = 'file'; i.accept = accept; i.multiple = multiple; i.onchange = () => res(multiple ? [...i.files] : i.files[0] || null); i.click(); }); }
