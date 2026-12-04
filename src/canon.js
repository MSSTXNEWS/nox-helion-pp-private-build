/* NOX · рабочее место (канон WEB V29.3 №20, 21, 25–28, 36, 38–40, 71, 76, 77, 79, 17, 80): режим концентрации, презентация, плотность,
   сочетания клавиш, обучающий тур (driver.js 1.x, MIT, vendor/), недавние страницы, снимок рабочего контекста. Всё локально. */
import { ROUTES, byId } from './routes.js';
import './fx.js';
const LS = { g: (k, d) => { try { return localStorage.getItem(k) ?? d; } catch { return d; } }, s: (k, v) => { try { v === '' || v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch { /* нет хранилища */ } } };
const J = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const root = document.documentElement, BASE = new URL('../vendor/', import.meta.url).href;
const live = (t) => { const l = document.getElementById('live'); if (l) l.textContent = t; };

/* ---------- плотность (WEB 79) ---------- */
export const DENSITY = [['compact', 'Компактная', 'меньше отступы и кегль (13.5 px)'], ['normal', 'Обычная', 'по умолчанию (15 px)'], ['airy', 'Просторная', 'крупнее отступы и кегль (16.5 px)']];
export const getDensity = () => { const d = LS.g('nox.density', 'normal'); return DENSITY.some((x) => x[0] === d) ? d : 'normal'; };
export function setDensity(d) { if (!DENSITY.some((x) => x[0] === d)) return; LS.s('nox.density', d === 'normal' ? '' : d); root.dataset.noxDensity = d; live('Плотность: ' + DENSITY.find((x) => x[0] === d)[1]); document.dispatchEvent(new CustomEvent('nox:density', { detail: d })); }

/* ---------- варианты компоновки «Резонанса» (A плотный / B кинематографичный / C фокус на диалоге) ---------- */
export const LAYOUTS = [['a', 'A · Плотный', '3 колонки, эталон'], ['b', 'B · Кинематограф', 'сцена на весь центр, чат стеклом, тонкие панели'], ['c', 'C · Фокус на диалоге', 'крупный чат, сцена-амбилайт, яркие акценты']];
export const getLayout = () => { const l = LS.g('nox.layout', 'a'); return LAYOUTS.some((x) => x[0] === l) ? l : 'a'; };
export function setLayout(l, { reload = false } = {}) { if (!LAYOUTS.some((x) => x[0] === l)) return; LS.s('nox.layout', l === 'a' ? '' : l); root.dataset.noxLayout = l; document.dispatchEvent(new CustomEvent('nox:layout', { detail: l })); live('Компоновка: ' + LAYOUTS.find((x) => x[0] === l)[1]); }
const fromUrl = () => { const q = new URLSearchParams(location.search).get('home') || new URLSearchParams((location.hash.split('?')[1]) || '').get('home'); if (q && LAYOUTS.some((x) => x[0] === q.toLowerCase())) setLayout(q.toLowerCase()); };

/* ---------- концентрация и презентация (WEB 20, 39) ---------- */
export const isFocus = () => root.dataset.noxFocus === '1';
export function setFocus(on, why = 'focus') {
  if (on) { root.dataset.noxFocus = '1'; root.dataset.noxMode = why; } else { delete root.dataset.noxFocus; delete root.dataset.noxMode; }
  let b = document.getElementById('noxFocusExit');
  if (on && !b) { b = document.createElement('button'); b.id = 'noxFocusExit'; b.type = 'button'; b.className = 'nox-focus-exit'; b.textContent = 'Выйти из режима (Esc)'; b.addEventListener('click', () => exitModes()); document.body.append(b); }
  if (!on) b?.remove(); live(on ? (why === 'present' ? 'Режим презентации включён. Esc — выход.' : 'Режим концентрации включён. Esc — выход.') : 'Обычный режим');
}
export async function setPresent(on) {
  if (on) { setFocus(true, 'present'); try { await root.requestFullscreen?.(); } catch { /* полноэкранный режим не разрешён — остаётся режим без панелей */ } }
  else { setFocus(false); if (document.fullscreenElement) { try { await document.exitFullscreen(); } catch { /* */ } } }
}
export function exitModes() { if (document.fullscreenElement) document.exitFullscreen().catch(() => {}); setFocus(false); }
document.addEventListener('fullscreenchange', () => { if (!document.fullscreenElement && root.dataset.noxMode === 'present') setFocus(false); });

/* ---------- недавние (WEB 21, 28) ---------- */
const RECENT = 'nox.recent';
export const recent = () => J(RECENT, []).filter((r) => byId(r.id));
function track() {
  const id = (location.hash.replace(/^#\/?/, '').split(/[?/]/)[0] || 'home'), r = byId(id); if (!r || r.action) return;
  const a = J(RECENT, []).filter((x) => x.id !== id); a.unshift({ id, ts: Date.now() }); LS.s(RECENT, JSON.stringify(a.slice(0, 12)));
  if (id !== 'home') LS.s('nox.last.hash', location.hash);
}

/* ---------- сочетания клавиш (WEB 38, 77) ---------- */
const NAV = { h: 'home', c: 'chat', s: 'settings', b: 'board', m: 'memory', e: 'editor', d: 'dispatcher', n: 'notes', p: 'projects', k: 'consilium', t: 'tools', a: 'atlas' };
export const SHORTCUTS = [
  ['Ctrl+K', 'поиск и команды (разделы, чаты, заметки, команды рабочего места)'], ['?', 'эта панель сочетаний'], ['Alt+F', 'режим концентрации (панели скрыты), Esc — выход'], ['Alt+N (в чате)', 'правая панель «Заметки»: показать/свернуть'], ['Alt+P', 'режим презентации (на весь экран), Esc — выход'], ['M', 'меню разделов (радиальное / плитки)'],
  ...Object.entries(NAV).map(([k, id]) => ['g, ' + k, 'перейти: ' + byId(id)?.title]), ['Ctrl+F (в чате)', 'поиск по открытому диалогу'], ['Enter / Shift+Enter (в чате)', 'отправить / перенос строки'], ['Tab (в чате)', 'принять серую подсказку'], ['Esc', 'закрыть окно, выйти из режима']
];
const typing = (e) => { const t = e.composedPath?.()[0] || e.target; return !!t && (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable || /^WA-(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)); };
let gPending = 0;
export function showShortcuts() {
  let d = document.getElementById('noxKeys'); if (d) { d.open = true; return; }
  d = document.createElement('wa-dialog'); d.id = 'noxKeys'; d.label = 'Сочетания клавиш'; d.lightDismiss = true;
  d.innerHTML = `<table class="keys"><caption class="sr-only">Сочетания клавиш NOX</caption><tbody>${SHORTCUTS.map(([k, t]) => `<tr><th scope="row"><kbd>${k.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</kbd></th><td>${t}</td></tr>`).join('')}</tbody></table>
    <div slot="footer"><wa-button id="keysTour" appearance="outlined">Обучающий тур</wa-button> <wa-button id="keysX" variant="brand">Закрыть</wa-button></div>`;
  document.body.append(d); d.querySelector('#keysX').addEventListener('click', () => (d.open = false)); d.querySelector('#keysTour').addEventListener('click', () => { d.open = false; startTour(); });
  requestAnimationFrame(() => { d.open = true; });
}
addEventListener('keydown', (e) => {
  if (e.defaultPrevented) return;
  if (e.key === 'Escape' && (isFocus() || document.fullscreenElement)) { exitModes(); return; }
  if (e.altKey && !e.ctrlKey && !e.metaKey) { const k = e.code; if (k === 'KeyF') { e.preventDefault(); setFocus(!isFocus(), 'focus'); } else if (k === 'KeyN') { if (root.dataset.route === 'chat') { e.preventDefault(); document.dispatchEvent(new CustomEvent('nox:notes-toggle')); } } else if (k === 'KeyP') { e.preventDefault(); setPresent(root.dataset.noxMode !== 'present'); } return; }
  if (e.ctrlKey || e.metaKey || typing(e)) return;
  if (e.key === '?') { e.preventDefault(); showShortcuts(); return; }
  if (e.key === 'm') { e.preventDefault(); showMenu(); return; }
  if (gPending) { const id = NAV[e.key.toLowerCase()]; clearTimeout(gPending); gPending = 0; if (id) { e.preventDefault(); location.hash = '#/' + id; } return; }
  if (e.key === 'g') gPending = setTimeout(() => { gPending = 0; }, 1200);
});

/* ---------- обучающий тур (WEB 40): driver.js, шаги привязаны к реальным элементам оболочки ---------- */
let drvP = null;
const loadDriver = () => drvP ??= new Promise((ok, no) => {
  if (window.driver?.js) return ok(window.driver.js.driver);
  const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = BASE + 'driver/driver.css'; document.head.append(l);
  const s = document.createElement('script'); s.src = BASE + 'driver/driver.js.iife.js'; s.onload = () => ok(window.driver.js.driver); s.onerror = () => { drvP = null; no(new Error('driver.js не загрузился')); }; document.head.append(s);
});
export const tourState = () => J('nox.tour.state', { seen: [] });
export async function startTour(opts = {}) {
  let driver; try { driver = await loadDriver(); } catch (e) { live(String(e.message)); return null; }
  const has = (s) => !!document.querySelector(s);
  const steps = [
    { element: '.tb-logo', popover: { title: 'Солнце — главная', description: 'Клик возвращает на главную. Рядом живой орб присутствия NOX.' } },
    { element: 'nox-dock', popover: { title: 'Нижняя пилюля', description: 'Основные разделы: Кинотеатр, Резонанс, Доска, Музыка, Голос и др. Состояния честные: нет данных — «н/д», нет сервера — OFFLINE/HOLD.' } },
    { element: 'nox-topbar', popover: { title: 'Верхнее меню', description: 'Диспетчер, Загрузки, Память, Поиск, Избранное, События, Настройки.' } },
    { element: '#sceneChip', popover: { title: 'Сцена', description: 'Показывает уровень качества и FPS. ECO/BALANCED/MAX меняются в «Цвет сцены».' } },
    { popover: { title: 'Ctrl+K и «?»', description: 'Ctrl+K — поиск по разделам, чатам, заметкам и командам. «?» — все сочетания. Alt+F — концентрация, Alt+P — презентация.' } }
  ].filter((s) => !s.element || has(s.element) && getComputedStyle(document.querySelector(s.element)).display !== 'none');
  const saved = J('nox.tour.state', { seen: [] }), from = opts.restart ? 0 : Math.min(saved.next || 0, steps.length - 1);
  const mark = (i) => { if (i < 0) return; const s = J('nox.tour.state', { seen: [] }); if (!s.seen.includes(i)) s.seen.push(i); s.next = i; LS.s('nox.tour.state', JSON.stringify(s)); };
  const d = driver({ showProgress: true, allowClose: true, nextBtnText: 'Далее', prevBtnText: 'Назад', doneBtnText: 'Готово', progressText: '{{current}} из {{total}}', steps,
    onHighlighted: (_el, _st, o) => mark(o.driver.getActiveIndex() ?? 0),
    onNextClick: (_el, _st, o) => { mark(o.driver.getActiveIndex() ?? 0); o.driver.moveNext(); }, onPrevClick: (_el, _st, o) => { mark(o.driver.getActiveIndex() ?? 0); o.driver.movePrevious(); },
    onDestroyed: () => { const s = J('nox.tour.state', { seen: [] }); if (s.seen.length >= steps.length) { s.next = 0; s.done = Date.now(); LS.s('nox.tour.done', String(s.done)); } LS.s('nox.tour.state', JSON.stringify(s)); document.dispatchEvent(new CustomEvent('nox:tour-end')); } });
  d.drive(from); window.__noxTour = d; return d;
}

/* ---------- снимок рабочего контекста (WEB 17) и возврат (WEB 80) ---------- */
const SNAP = 'nox.snapshot', SNAP_KEYS = ['nox.world', 'nox.color', 'nox.mat', 'nox.atm', 'nox.layer', 'nox.quality', 'nox.reduce', 'nox.density', 'nox.depth', 'nox.wow.cur', 'nox.chat.draft', 'nox.mood.follow'];
export function saveSnapshot() { const s = { ts: Date.now(), hash: location.hash || '#/home', ls: {} }; for (const k of SNAP_KEYS) { const v = LS.g(k, null); if (v !== null) s.ls[k] = v; } const f = document.querySelector('nox-chat #feed'); if (f) s.feed = f.scrollTop; LS.s(SNAP, JSON.stringify(s)); live('Снимок рабочего контекста сохранён'); return s; }
export const getSnapshot = () => J(SNAP, null);
export function restoreSnapshot() { const s = getSnapshot(); if (!s) { live('Снимка ещё нет'); return false; } for (const k of SNAP_KEYS) LS.s(k, s.ls[k] ?? ''); sessionStorage.setItem('nox.snap.go', s.hash); location.reload(); return true; }

/* ---------- команды для Ctrl+K ---------- */
export function commands() {
  const mk = (id, title, hay, run, status = 'готов') => ({ kind: 'рабочее место', id: 'ws-' + id, title, hay, icon: 'sparkles', status, go: run });
  return [
    mk('focus', 'Режим концентрации (Alt+F)', 'концентрация фокус скрыть панели', () => setFocus(!isFocus(), 'focus')), mk('present', 'Режим презентации (Alt+P)', 'презентация полный экран', () => setPresent(true)),
    ...DENSITY.map(([id, n]) => mk('den-' + id, 'Плотность: ' + n, 'плотность интерфейса профиль ' + n, () => setDensity(id))),
    ...LAYOUTS.map(([id, n]) => mk('lay-' + id, 'Компоновка Резонанса: ' + n, 'вариант компоновка главный экран резонанс ' + n, () => setLayout(id))), mk('keys', 'Сочетания клавиш (?)', 'горячие клавиши подсказки', showShortcuts), mk('tour', 'Обучающий тур', 'обучение тур помощь начать', () => startTour()), mk('menu-r', 'Меню разделов: радиальное', 'радиальное меню орбитальное разделы', () => showMenu('radial')), mk('menu-t', 'Меню разделов: плитки', 'плиточное меню плитки разделы', () => showMenu('tiles')),
    mk('backup', 'Резервная копия: экспорт', 'резервное копирование экспорт конфигурации бэкап', exportBackup),
    mk('snap', 'Сохранить снимок рабочего контекста', 'снимок контекст сохранить сессия', saveSnapshot), mk('snap-r', 'Вернуться к снимку контекста', 'снимок восстановить вернуться', restoreSnapshot, getSnapshot() ? 'готов' : 'нет снимка')
  ];
}

/* ---------- панель в «Настройки» ---------- */
export function settingsPanel(host) {
  const sec = document.createElement('section'); sec.className = 'panel'; sec.style.marginTop = '14px'; sec.setAttribute('aria-labelledby', 'hWb');
  sec.innerHTML = `<h2 id="hWb" style="font-size:18px">Рабочее место: плотность, режимы, обучение</h2><p class="dim">Профили плотности меняют отступы и кегль всего интерфейса. Режимы скрывают панели; Esc возвращает.</p>
    <h3 style="font-size:15px;margin:4px 0 6px">Компоновка «Резонанса»</h3><div class="tiles" id="lays" role="group" aria-label="Компоновка">${LAYOUTS.map(([id, n, d]) => `<button type="button" class="tile" data-lay="${id}" aria-pressed="${id === getLayout()}"><b>${n}</b><small>${d}</small></button>`).join('')}</div>
    <h3 style="font-size:15px;margin:14px 0 6px">Плотность</h3><div class="tiles" id="dens" role="group" aria-label="Плотность">${DENSITY.map(([id, n, d]) => `<button type="button" class="tile" data-den="${id}" aria-pressed="${id === getDensity()}"><b>${n}</b><small>${d}</small></button>`).join('')}</div>
    <p style="margin-top:12px"><wa-button id="wbFocus" appearance="outlined" size="s">Режим концентрации</wa-button> <wa-button id="wbPres" appearance="outlined" size="s">Презентация</wa-button> <wa-button id="wbKeys" appearance="outlined" size="s">Сочетания клавиш</wa-button> <wa-button id="wbTour" appearance="outlined" size="s">Обучающий тур</wa-button></p>
    <p><wa-button id="wbSnap" appearance="outlined" size="s">Сохранить снимок контекста</wa-button> <wa-button id="wbSnapR" appearance="outlined" size="s">Вернуться к снимку</wa-button> <span class="mono dim" id="wbSnapI"></span></p>
    <h3 style="font-size:15px;margin:14px 0 6px">Шрифт и масштаб</h3>
    <div class="tiles" id="fonts" role="group" aria-label="Шрифт">${FONTS.map(([id, n]) => `<button type="button" class="tile" data-font="${id}" aria-pressed="${id === getFont()}"><b>${n}</b></button>`).join('')}</div>
    <p style="margin-top:10px"><label for="wbScale">Масштаб интерфейса: <b id="wbScaleV">${Math.round(getScale() * 100)}%</b></label><br><input type="range" id="wbScale" min="85" max="140" step="5" value="${Math.round(getScale() * 100)}" style="width:min(360px,100%)"></p>
    <h3 style="font-size:15px;margin:14px 0 6px">Резервная копия и сброс</h3>
    <p class="dim">Копия — JSON: настройки (nox.*) и таблицы документов, холстов, схем, доски, закладок. Книги и треки (бинарные файлы) в копию не входят. Импорт проверяется целиком; чужие ключи отклоняются.</p>
    <p><wa-button id="wbExp" appearance="outlined" size="s">Экспорт копии</wa-button> <wa-button id="wbImp" appearance="outlined" size="s">Импорт копии…</wa-button><input type="file" id="wbFile" accept="application/json" hidden> <wa-button id="wbReset" appearance="outlined" variant="danger" size="s">Сбросить оформление</wa-button></p>
    <p class="mono dim" id="wbMsg" role="status" aria-live="polite"></p>`;
  const anchor = host.querySelector('#hP')?.closest('section'); (anchor ? anchor.before(sec) : host.querySelector('.page')?.append(sec));
  sec.querySelector('#wbScale').addEventListener('input', (e) => { const v = +e.target.value / 100; setScale(v); sec.querySelector('#wbScaleV').textContent = e.target.value + '%'; });
  sec.querySelector('#wbFile').addEventListener('change', async (e) => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; const t = await f.text(), msg = (x) => { sec.querySelector('#wbMsg').textContent = x; };
    const dry = await importBackup(t, { dry: true }); if (!dry.ok) return msg('Импорт отклонён: ' + dry.error);
    const { NoxConsent } = await import('./components/nox-consent.js'); const r = await NoxConsent.ask({ category: 'other', title: 'Импорт резервной копии', preview: `Копия от ${new Date(dry.ts).toLocaleString('ru-RU')}: ключей ${dry.keys}, строк в таблицах ${dry.rows}.\nСуществующие записи с теми же ключами будут перезаписаны.`, confirmLabel: 'Импортировать', execute: async () => { const x = await importBackup(t); if (!x.ok) throw new Error(x.error); return x.keys; } });
    if (r.executed) { msg('Импорт выполнен. Перезагрузка…'); setTimeout(() => location.reload(), 600); } else msg('Импорт отменён'); });
  const info = () => { const s = getSnapshot(); sec.querySelector('#wbSnapI').textContent = s ? 'снимок: ' + new Date(s.ts).toLocaleString('ru-RU') + ' · ' + s.hash : 'снимка нет'; }; info();
  sec.addEventListener('click', (e) => { const lt = e.target.closest('[data-lay]'); if (lt) { setLayout(lt.dataset.lay); sec.querySelectorAll('[data-lay]').forEach((b) => b.setAttribute('aria-pressed', String(b === lt))); return; } const t = e.target.closest('[data-den]'); if (t) { setDensity(t.dataset.den); sec.querySelectorAll('[data-den]').forEach((b) => b.setAttribute('aria-pressed', String(b === t))); return; }
    const ft = e.target.closest('[data-font]'); if (ft) { setFont(ft.dataset.font); sec.querySelectorAll('[data-font]').forEach((b) => b.setAttribute('aria-pressed', String(b === ft))); return; }
    const id = e.target.closest('wa-button')?.id; const msg = (t) => { sec.querySelector('#wbMsg').textContent = t; };
    if (id === 'wbExp') { exportBackup().then((b) => msg(`Копия сохранена: ключей ${Object.keys(b.ls).length}, таблиц ${Object.keys(b.db).length}`)); return; }
    if (id === 'wbImp') { sec.querySelector('#wbFile').click(); return; }
    if (id === 'wbReset') { import('./components/nox-consent.js').then(async ({ NoxConsent }) => { let saved = null; const r = await NoxConsent.ask({ category: 'other', title: 'Сбросить оформление', preview: 'Будут сброшены: мир, цвет, материал, атмосфера, слой, качество, плотность, шрифт, масштаб, глубина.\nЧаты, заметки, документы, холсты и доска НЕ затрагиваются.\nПосле сброса — кнопка «Отменить».', confirmLabel: 'Сбросить', execute: async () => { saved = resetPrefs(); return 'ключей: ' + Object.keys(saved).length; }, undo: async () => { restorePrefs(saved); location.reload(); } }); if (r.executed) location.reload(); }); return; }
    if (id === 'wbFocus') setFocus(true, 'focus'); else if (id === 'wbPres') setPresent(true); else if (id === 'wbKeys') showShortcuts(); else if (id === 'wbTour') startTour(); else if (id === 'wbSnap') { saveSnapshot(); info(); } else if (id === 'wbSnapR') restoreSnapshot(); });
}

export function initCanon() {
  root.dataset.noxDensity = getDensity(); applyTypography(); root.dataset.noxLayout = getLayout(); fromUrl(); addEventListener('hashchange', fromUrl);
  const go = sessionStorage.getItem('nox.snap.go'); if (go) { sessionStorage.removeItem('nox.snap.go'); if (location.hash !== go) location.hash = go; }
  track(); addEventListener('hashchange', track);
  window.noxCanon = { setLayout, getLayout, showMenu, exportBackup, importBackup, buildBackup, resetPrefs, setFont, setScale, setDensity, setFocus, setPresent, showShortcuts, startTour, saveSnapshot, restoreSnapshot, recent };
}

/* ---------- меню разделов: радиальное и плиточное (WEB 004, 017, 018, 023) ---------- */
const CORE8 = ['chat', 'memory', 'board', 'cinema', 'music', 'voice', 'constructor', 'settings'];
export function showMenu(mode) {
  document.getElementById('noxMenu')?.remove(); mode ||= LS.g('nox.menu.mode', 'radial');
  const fav = J('nox.fav', []).filter((id) => byId(id) && !CORE8.includes(id)).slice(0, 4), rc = recent().map((r) => r.id).filter((id) => !CORE8.includes(id) && !fav.includes(id)).slice(0, 4 - Math.min(fav.length, 4)), extra = [...fav, ...rc].slice(0, 4);
  const ids = [...CORE8, ...extra], o = document.createElement('div'); o.id = 'noxMenu'; o.className = 'nox-menu ' + mode; o.setAttribute('role', 'dialog'); o.setAttribute('aria-modal', 'true'); o.setAttribute('aria-label', 'Меню разделов');
  const R = 150, item = (id, i) => { const r = byId(id), ang = (-90 + i * (360 / CORE8.length)) * Math.PI / 180, st = mode === 'radial' && i < CORE8.length ? `style="--x:${Math.round(Math.cos(ang) * R)}px;--y:${Math.round(Math.sin(ang) * R)}px"` : ''; return `<a class="mn-i${CORE8.includes(id) ? '' : ' mn-x'}" href="#/${id}" data-id="${id}" ${st}><b>${r.label}</b><small>${CORE8.includes(id) ? 'основной' : fav.includes(id) ? 'избранное' : 'недавнее'}</small></a>`; };
  o.innerHTML = `<div class="mn-box"><div class="mn-h"><b>Разделы</b><span class="mn-m"><button type="button" data-m="radial" aria-pressed="${mode === 'radial'}">Радиально</button><button type="button" data-m="tiles" aria-pressed="${mode === 'tiles'}">Плитки</button><button type="button" data-x="1" aria-label="Закрыть меню">×</button></span></div>
    <div class="mn-ring">${ids.map(item).join('')}<span class="mn-core" aria-hidden="true"></span></div><p class="dim mn-n">8 основных разделов + избранное/недавние. Номера CoreID С01–С08 из канона не подключены (источника нет) — подписи по разделам. Esc — закрыть.</p></div>`;
  document.body.append(o); const first = o.querySelector('.mn-i'); first?.focus();
  const close = () => { o.remove(); document.removeEventListener('keydown', key, true); };
  const key = (e) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); } else if (['ArrowRight', 'ArrowDown', 'ArrowLeft', 'ArrowUp'].includes(e.key)) { const l = [...o.querySelectorAll('.mn-i')], i = l.indexOf(document.activeElement), d = (e.key === 'ArrowRight' || e.key === 'ArrowDown') ? 1 : -1; l[(i + d + l.length) % l.length].focus(); e.preventDefault(); } };
  document.addEventListener('keydown', key, true);
  o.addEventListener('click', (e) => { if (e.target.closest('[data-x]') || e.target === o) return close(); const m = e.target.closest('[data-m]'); if (m) { LS.s('nox.menu.mode', m.dataset.m); showMenu(m.dataset.m); return; } if (e.target.closest('.mn-i')) close(); });
}

/* ---------- шрифт и масштаб (WEB 454, 455) ---------- */
export const FONTS = [['', 'По миру (авто)', ''], ['inter', 'Inter', "'Inter Variable','Inter'"], ['manrope', 'Manrope', "'Manrope Variable','Manrope'"], ['comfortaa', 'Comfortaa', "'Comfortaa Variable','Comfortaa'"], ['exo', 'Exo 2', "'Exo 2 Variable','Exo 2'"], ['tektur', 'Tektur', "'Tektur Variable','Tektur'"], ['cormorant', 'Cormorant', "'Cormorant Variable','Cormorant',Georgia,serif"]];
export const getFont = () => { const f = LS.g('nox.font', ''); return FONTS.some((x) => x[0] === f) ? f : ''; };
export const getScale = () => { const s = parseFloat(LS.g('nox.scale', '1')); return s >= .85 && s <= 1.4 ? s : 1; };
export function applyTypography() {
  const f = FONTS.find((x) => x[0] === getFont()); if (f && f[2]) { root.style.setProperty('--nox-font-body', f[2] + ',system-ui,sans-serif'); root.style.setProperty('--nox-font-head', f[2] + ',system-ui,sans-serif'); } else { root.style.removeProperty('--nox-font-body'); root.style.removeProperty('--nox-font-head'); }
  const s = getScale(); root.style.setProperty('--nox-scale', String(s)); root.style.fontSize = s === 1 ? '' : (16 * s) + 'px';
}
export const setFont = (id) => { LS.s('nox.font', id); applyTypography(); };
export const setScale = (s) => { LS.s('nox.scale', s === 1 ? '' : String(s)); applyTypography(); };

/* ---------- резервная копия, импорт, сброс (WEB 469, 470, 518, 519, 520) ---------- */
const PREF_KEYS = ['nox.world', 'nox.color', 'nox.mat', 'nox.atm', 'nox.layer', 'nox.quality', 'nox.reduce', 'nox.density', 'nox.font', 'nox.scale', 'nox.mood.follow', 'nox.depth', 'nox.menu.mode'];
const JSON_TABLES = ['docs', 'canvases', 'graphs', 'boards', 'evidence', 'bookmarks', 'watch'], BLOB_TABLES = ['books', 'tracks'];
export async function buildBackup() {
  const { db } = await import('./lib/db.js'), ls = {}; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (k.startsWith('nox.') && !k.startsWith('nox.snap') && k !== 'nox.tour.state') ls[k] = localStorage.getItem(k); }
  const tables = {}; for (const t of JSON_TABLES) { try { tables[t] = await db.table(t).toArray(); } catch { tables[t] = []; } }
  return { format: 'nox-backup', v: 1, ts: Date.now(), app: 'NOX HELION web', ls, db: tables, excluded: { tables: BLOB_TABLES, why: 'книги и треки — бинарные файлы, в JSON-копию не входят' } };
}
export async function exportBackup() {
  const b = await buildBackup(), a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(b)], { type: 'application/json' })); a.download = 'nox-backup-' + new Date().toISOString().slice(0, 10) + '.json'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 3000);
  jr('Резервная копия: экспорт', true, `ключей ${Object.keys(b.ls).length}, таблиц ${Object.keys(b.db).length}`); return b;
}
function jr(title, ok, receipt) { try { const a = J('nox.journal', []); a.push({ ts: Date.now(), cat: 'system', title, ok, receipt, initiator: 'владелец' }); LS.s('nox.journal', JSON.stringify(a.slice(-200))); document.dispatchEvent(new CustomEvent('nox:journal')); } catch { /* */ } }
export function validateBackup(o) {
  if (!o || typeof o !== 'object' || o.format !== 'nox-backup') return 'не копия NOX (format ≠ nox-backup)'; if (o.v !== 1) return 'версия копии ' + o.v + ' не поддерживается';
  if (!o.ls || typeof o.ls !== 'object' || Array.isArray(o.ls)) return 'нет раздела ls'; for (const [k, v] of Object.entries(o.ls)) { if (!/^nox\.[\w.-]{1,80}$/.test(k)) return 'недопустимый ключ: ' + k.slice(0, 40); if (typeof v !== 'string' || v.length > 2e6) return 'недопустимое значение ключа ' + k; }
  for (const [t, rows] of Object.entries(o.db || {})) { if (!JSON_TABLES.includes(t)) return 'неизвестная таблица: ' + t; if (!Array.isArray(rows) || rows.some((r) => !r || typeof r !== 'object' || (r.id == null && r.key == null))) return 'таблица ' + t + ': строки без ключа'; }
  return '';
}
export async function importBackup(text, { dry = false } = {}) {
  if (text.length > 25e6) return { ok: false, error: 'файл больше 25 МБ' }; let o; try { o = JSON.parse(text); } catch { return { ok: false, error: 'не JSON' }; }
  const err = validateBackup(o); if (err) { jr('Резервная копия: импорт отклонён', false, err); return { ok: false, error: err }; }
  if (dry) return { ok: true, keys: Object.keys(o.ls).length, rows: Object.values(o.db || {}).reduce((s, r) => s + r.length, 0), ts: o.ts };
  const { db } = await import('./lib/db.js'); const before = await buildBackup();
  for (const [k, v] of Object.entries(o.ls)) LS.s(k, v); for (const [t, rows] of Object.entries(o.db || {})) { await db.table(t).bulkPut(rows); }
  jr('Резервная копия: импорт', true, `ключей ${Object.keys(o.ls).length}`); return { ok: true, keys: Object.keys(o.ls).length, before };
}
export function resetPrefs() { const saved = {}; for (const k of PREF_KEYS) { const v = LS.g(k, null); if (v !== null) saved[k] = v; LS.s(k, ''); } jr('Сброс настроек оформления', true, `ключей ${Object.keys(saved).length}`); return saved; }
export function restorePrefs(saved) { for (const [k, v] of Object.entries(saved)) LS.s(k, v); jr('Сброс настроек: отмена', true, 'возвращено'); }
