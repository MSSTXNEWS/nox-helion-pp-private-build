/* NOX · МОБИЛЬНАЯ ВЕРСИЯ по ВК-паттерну (MOB-001…080): верхняя панель 64 px (орб-аватар, поиск/STOP, колокол), нижний tab-bar 92 px (Пульт / Чат / центр / ИИ / Сервисы),
   листы (bottom-sheet), 10 экранов + студии-мини-аппы. База — тот же web-live: токены миров, сцена-солнце (в тёмной теме), <nox-state>, согласие+undo, <nox-chat>. */
import '../ext/ui.js';
import { icon, esc, $, $$, LS, state, hold, toast } from '../ext/ui.js';
import { initWorlds, onWorld, isReduce, setMood } from '../worlds.js';
import { call } from '../api.js';
import { applyTheme as applyT, getTheme } from '../theme.js';
applyT();
import posterUrl from './poster.webp';
import { startRouter } from '../router.js';
import Fuse from '../../vendor/fuse.mjs';
import '../components/nox-state.js'; import '../components/nox-consent.js'; import '../components/nox-presence.js';
import { initCanon } from '../canon.js';
import '../fx/index.js';
import '../ds.js';
import { ROUTES, byId, parseNox, hashFor } from '../routes.js';
import { startIdleSignal } from '../components/nox-idle.js';
import '../components/nox-icon.js';
import { liveStore } from '../lib/live.js';
import { sheet, haptic, radial, TABS, DESKTOP_ONLY } from './kit.js';
import { animate } from '../../vendor/motion/motion.js';
import * as MS from './screens.js';
const SUN = MS.SUN;
import { initMobileFx, refresh as mobRefresh, setOneHand } from './fx-m.js';
import { applyPrefs, viewSheet, calmWizard, privacySheet, paintSensDot, queue, queueSheet, shareSheet, miniSheet, syncQueue } from './extras.js';

const root = document.documentElement;
const $1 = (s) => document.querySelector(s);
initWorlds();
const waP = import('../../wa-lite.js');
await Promise.race([waP.then(() => customElements.whenDefined('wa-button')), new Promise((r) => setTimeout(r, 4000))]);
/* ---- сцена: по умолчанию светлая тема без WebGL; настоящая сцена (three.js) подгружается ТОЛЬКО в теме «Кино» ---- */
const stub = { ok: false, level: 'eco', reason: 'тема без WebGL', fps: 0 }; let real = null;
const scene = new Proxy({}, { get: (_, k) => (real ? real[k] : stub[k]) });
let cinemaP = null;
const syncTheme = async () => {
  const t = getTheme(); applyT(t); applyPrefs?.(); window.__mobTheme?.paint?.();
  /* AUD2-W14: на мобилке three НЕ грузится никогда — «чёрное солнце» = poster.webp + CSS-корона (energy-impact Low) */
  if (t === 'cinema') stub.reason = 'мобилка: сцена — постер, 3D не загружается (вес и тепло)';
};
{ const pz = document.createElement('div'); pz.id = 'poster'; pz.setAttribute('aria-hidden', 'true'); pz.style.backgroundImage = `url(${posterUrl})`; document.body.prepend(pz); }
window.noxScene = scene; document.addEventListener('nox:theme', syncTheme); syncTheme();
{ const idle = window.requestIdleCallback || ((f) => setTimeout(f, 600)); idle(() => import('../nox-table.js').then((m) => m.initTables()), { timeout: 4000 }); }
window.__mobTheme = { apply: () => { applyT(); applyPrefs(); }, applyTheme: () => applyT() };
let tt = 0; document.addEventListener('nox:typing', () => { scene.setDim?.(.28); clearTimeout(tt); tt = setTimeout(() => scene.setDim?.(0), 1600); });
addEventListener('pointermove', (e) => { if (!isReduce() && e.pointerType === 'mouse') scene.setPointer?.(e.clientX / innerWidth * 2 - 1, e.clientY / innerHeight * 2 - 1); }, { passive: true });
async function moodTick() { if (document.hidden) return; const r = await call('/v7/state/mood_ui'); window.__noxMood = r; const d = r.cls.status === 'LIVE' ? r.data?.data : null; setMood(d && d.scene && typeof d.scene.hue === 'number' ? { hue: d.scene.hue, bpm: d.music?.bpm, label: d.label } : null); scene.setMood?.(d?.music?.bpm ? { bpm: d.music.bpm } : null); document.dispatchEvent(new CustomEvent('nox:mood', { detail: r })); }
moodTick(); setInterval(moodTick, 30000);
document.addEventListener('nox:presence', (e) => scene.setDim?.(e.detail.state === 'think' ? .18 : 0));
initCanon();
document.body.append(document.createElement('nox-notify'));
window.__noxErrs = []; addEventListener('error', (e) => window.__noxErrs.push(String(e.message || e.error))); addEventListener('unhandledrejection', (e) => window.__noxErrs.push('rejection: ' + String(e.reason?.message || e.reason)));
/* экраны только мобильной версии: Пульт и ИИ */
ROUTES.push({ id: 'pulse', label: 'ПУЛЬТ', title: 'Пульт', area: 'hidden', grp: 'M', icon: 'sun', cue: 'home', tpl: 'T8', page: 'mob' }, { id: 'ai', label: 'ИИ', title: 'ИИ', area: 'hidden', grp: 'M', icon: 'brain', cue: 'brain', tpl: 'T8', page: 'mob' });
ROUTES.push({ id: 'memgraph', label: 'ГРАФ', title: 'Граф памяти', area: 'hidden', grp: 'M', icon: 'topology-star', cue: 'data', tpl: 'T8', page: 'mob' }); const mem = byId('memory'); if (mem) mem.page = 'mob'; const svc = byId('services'); if (svc) svc.page = 'mob';
window.__MOB = { go: (id) => go(id), openSearch: () => openSearch() };

/* ---- каркас ---- */
const view = $('#view'), top = $('#mTop'), bar = $('#mBar');
top.innerHTML = `<button class="m-av" id="mAv" aria-label="Меню разделов (долгое нажатие — радиальное)" aria-haspopup="dialog"><span class="sun sun-s" aria-hidden="true">${SUN}</span><span id="mQ" class="m-badge" hidden></span></button>
  <div class="m-ttl" id="mTtl">NOX</div>
  <button class="m-ic" id="mSearch" aria-label="Поиск">${icon('search', 22)}</button>
  <button class="m-ic m-stop" id="mStop" aria-label="Остановить (всегда доступно)">${icon('player-stop', 22)}<span>STOP</span></button>
  <button class="m-ic m-priv" id="mPriv" aria-label="Сенсоры" hidden>${icon('eye', 20)}</button>
  <button class="m-ic" id="mBell" aria-label="События">${icon('bell', 22)}</button>`;
bar.innerHTML = '<span class="m-ind" aria-hidden="true"></span>' + TABS.map((t) => t.center ? `<button class="m-tab m-center" id="mCenter" data-tab="center" aria-label="Орб NOX: нажмите — написать, удерживайте — разделы" aria-haspopup="menu"><span class="m-cbtn m-orb" aria-hidden="true"><span class="sun sun-m">${SUN}</span></span></button>` : `<button class="m-tab" data-tab="${t.id}" aria-label="${t.t}">${icon(t.ic, 24)}<span>${t.t}</span></button>`).join('');
$('#mPriv').addEventListener('click', privacySheet); paintSensDot();
$('#mSearch').addEventListener('click', () => { haptic(); openSearch(); });
$('#mBell').addEventListener('click', () => { haptic(); document.dispatchEvent(new CustomEvent('nox:notify')); });
$('#mStop').addEventListener('click', () => { haptic(20); document.dispatchEvent(new CustomEvent('nox:stop')); });
document.addEventListener('nox:busy', (e) => { const b = !!(e.detail?.busy ?? e.detail); $('#mStop').classList.toggle('busy', b); });
bar.addEventListener('click', (e) => { const b = e.target.closest('[data-tab]'); if (!b) return; haptic(); const t = b.dataset.tab; if (t === 'center') { if (cur === 'chat') { document.querySelector('nox-chat #inp')?.focus(); } else go('chat'); return; } go(t); });
/* центр tab-bar = орб (ВО-13): тап — написать в чат; удержание — радиальное меню CORE8 веером вокруг орба, выбор протягиванием */
const CORE8 = [['chat', 'Резонанс', 'messages'], ['memory', 'Память', 'database'], ['board', 'Доска', 'layout-kanban'], ['cinema', 'Кинотеатр', 'movie'], ['music', 'Музыка', 'music'], ['voice', 'Голос', 'microphone'], ['constructor', 'Конструктор', 'topology-star-ring-3'], ['settings', 'Настройки', 'settings']];
const tagsSheet = () => sheet({ title: 'Быстрые теги', html: `<div class="m-tags">${['#идея', '#задача', '#вопрос', '#перевод', '#юр', '#заметка'].map((t) => `<button class="chip" data-t="${t}">${t}</button>`).join('')}</div>`, onMount: (el, close) => el.addEventListener('click', (e) => { const t = e.target.closest('[data-t]')?.dataset.t; if (!t) return; close(); go('chat'); setTimeout(() => { const i = document.querySelector('nox-chat #inp'); if (i) { i.value = (i.value ? i.value + ' ' : '') + t + ' '; i.dispatchEvent(new Event('input')); i.focus(); } }, 700); }) });
{ let to = 0, fired = false; const c = $('#mCenter');
  c.addEventListener('pointerdown', () => { fired = false; to = setTimeout(() => { fired = true; haptic(30); const r = c.getBoundingClientRect(), R = Math.min(118, (innerWidth - 74) / 2); radial(c, CORE8, (id) => { haptic(15); go(id); }, { cx: innerWidth / 2, cy: Math.max(R + 80, r.top - R - 26) }); }, 460); });
  ['pointerup', 'pointerleave', 'pointercancel'].forEach((e) => c.addEventListener(e, () => clearTimeout(to)));
  c.addEventListener('contextmenu', (e) => e.preventDefault());
  c.addEventListener('click', (e) => { if (fired) { e.stopImmediatePropagation(); fired = false; } }, true);
  if (!LS.g('nox.orb.coach', false)) { LS.s('nox.orb.coach', true); setTimeout(() => toast('Орб внизу: нажмите — написать, удерживайте и проведите пальцем — разделы'), 2500); } }
/* ---- аватар-орб: тап → плитки CORE8 (4×2), долгое нажатие → радиальное меню с выбором перетаскиванием ---- */
const av = $('#mAv'); let lp = 0, lpFired = false;
av.addEventListener('pointerdown', (e) => { lpFired = false; lp = setTimeout(() => { lpFired = true; haptic(30); radial(av, CORE8, (id) => { haptic(15); go(id); }); }, 480); });
['pointerup', 'pointerleave', 'pointercancel'].forEach((ev) => av.addEventListener(ev, () => clearTimeout(lp)));
av.addEventListener('click', () => { if (lpFired) return; haptic(); sheet({ title: 'Разделы NOX', html: `<div class="m-core">${CORE8.map(([id, t, ic]) => `<button data-go="${id}" class="m-ct ${DESKTOP_ONLY.has(id) ? 'dsk' : ''}">${icon(ic, 26)}<span>${t}</span>${DESKTOP_ONLY.has(id) ? '<i>на десктопе</i>' : ''}</button>`).join('')}</div><div class="m-list" style="margin-top:10px">${[['mini', 'Мини-чат', 'message-circle'], ['share', 'Принять файл или текст', 'upload'], ['queue', 'Очередь действий', 'clock'], ['priv', 'Приватность сенсоров', 'eye'], ['view', 'Вид и доступность', 'palette'], ['calm', 'Спокойный режим', 'leaf'], ['memgraph', 'Граф памяти 2D', 'topology-star'], ['services', 'Все сервисы', 'layout-dashboard'], ['refresh', 'Обновить экран', 'refresh'], ['onehand', 'Режим одной руки', 'chevron-up']].map(([k, t, ic]) => `<button class="m-row" data-x="${k}">${icon(ic, 20)}<span><b>${t}</b></span>${icon('chevron', 16)}</button>`).join('')}</div><p class="dim" style="text-align:center;font-size:var(--t-2)">Тап по орбу — плитки · долгое нажатие — радиальное меню</p>`, onMount: (el, close) => el.addEventListener('click', (e) => { const g = e.target.closest('[data-go]')?.dataset.go, x = e.target.closest('[data-x]')?.dataset.x; if (g) { close(); go(g); } else if (x) { close(); setTimeout(() => ({ mini: miniSheet, share: shareSheet, queue: queueSheet, priv: privacySheet, view: viewSheet, calm: calmWizard, memgraph: () => go('memgraph'), services: () => go('services'), refresh: () => mobRefresh(go), onehand: () => setOneHand(!root.dataset.onehand) })[x](), 260); } }) }); });

/* ---- поиск (MOB-013): листом, по разделам, листам блокнота и диалогам ---- */
async function openSearch() {
  const items = ROUTES.filter((r) => r.page && r.id !== 'home').map((r) => ({ id: r.id, t: r.title, k: r.label, d: DESKTOP_ONLY.has(r.id) }));
   const fz = new Fuse(items, { keys: ['t', 'k', 'id'], threshold: .35 });
  sheet({ title: 'Поиск', full: true, html: `<wa-input id="sq" size="m" placeholder="Раздел, лист блокнота, диалог" with-clear autofocus></wa-input><div id="sr" class="m-res"></div>`, onMount: (el, close) => { const q = el.querySelector('#sq'), r = el.querySelector('#sr');
    const draw = () => { const v = String(q.value || '').trim(); const rs = v ? fz.search(v).map((x) => x.item).slice(0, 20) : items.slice(0, 12);
      const nb = v ? LS.g('nox.nb.sheets', []).filter((s) => (s.title + ' ' + s.body.replace(/<[^>]+>/g, ' ')).toLowerCase().includes(v.toLowerCase())).slice(0, 5) : [];
      const th = v ? LS.g('nox.chat.threads', []).filter((t) => (t.title || '').toLowerCase().includes(v.toLowerCase())).slice(0, 5) : [];
      r.innerHTML = [...rs.map((i) => `<button class="m-row" data-go="${i.id}">${icon(byId(i.id)?.icon || 'star', 20)}<span><b>${esc(i.t)}</b>${i.d ? '<i class="dskt">только на десктопе</i>' : ''}</span>${icon('chevron', 16)}</button>`), ...nb.map((s) => `<button class="m-row" data-nb="${s.id}">${icon('note', 20)}<span><b>${esc(s.title)}</b><i class="dskt">лист блокнота</i></span></button>`), ...th.map((t) => `<button class="m-row" data-th="${t.id}">${icon('messages', 20)}<span><b>${esc(t.title)}</b><i class="dskt">диалог</i></span></button>`)].join('') || '<p class="dim">Ничего не найдено.</p>'; };
    q.addEventListener('input', draw); draw(); setTimeout(() => q.focus?.(), 250);
    r.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; close(); if (b.dataset.go) go(b.dataset.go); else if (b.dataset.nb) { go('chat'); setTimeout(() => { document.querySelector('nox-notebook')?.open?.(b.dataset.nb); chatOpen('col5'); }, 800); } else if (b.dataset.th) { go('chat'); setTimeout(() => document.querySelector('nox-chat')?.switchThread?.(b.dataset.th), 700); } }); } });
}
document.addEventListener('nox:palette', () => openSearch());

/* ---- маршрутизация: реальный роутер web-live; мобильная обвязка слушает route-ready ---- */
let cur = '';
export function go(id) { if (location.hash.replace(/^#\/?/, '').split(/[?/]/)[0] === id) return; location.hash = '#/' + id; }
window.__mobGo = go;
document.addEventListener('nox:route-ready', async (e) => {
  const id = e.detail; const prev = cur; cur = id; const r = byId(id) || { title: id };
  const tab = TABS.find((t) => t.id === id)?.id || (id === 'home' ? 'pulse' : 'services'); $$('.m-tab', bar).forEach((b) => b.setAttribute('aria-current', String(b.dataset.tab === tab)));
  moveInd();
  const isTab = TABS.some((t) => t.id === id); const title = r.title.replace(/ \(.*/, '').replace(/^Студия «(.+)»$/, '$1');
  $('#mTtl').innerHTML = isTab ? `<span class="m-logo">NOX</span>` : `<button class="m-back" aria-label="Назад">${icon('back', 22)}</button><span>${esc(title)}</span>`;
  $('#mTtl .m-back')?.addEventListener('click', () => { haptic(); if (history.length > 1 && prev && prev !== id) history.back(); else go('services'); });
  root.dataset.route = id; view.dataset.screen = id;
  setTimeout(() => view.querySelectorAll('#feed,nox-daily,.tbl-w').forEach((e) => { if (!e.hasAttribute('tabindex')) { e.tabIndex = 0; if (!e.getAttribute('aria-label')) e.setAttribute('aria-label', e.id === 'feed' ? 'Лента диалога' : 'Прокручиваемый блок'); e.setAttribute('role', e.getAttribute('role') || 'region'); } }), 900);
  if (id === 'chat') await chatSetup(view);
  /* листы блокнота/виджетов, поиск и пр. не должны оставаться от прошлого экрана */
});
/* индикатор активной вкладки: пятно перетекает пружиной Motion */
let indInit = false;
function moveInd() { const a = bar.querySelector('.m-tab[aria-current=true]:not(.m-center)'), ind = bar.querySelector('.m-ind'); if (!ind) return; if (!a) { ind.style.opacity = '0'; return; } const x = a.offsetLeft + a.offsetWidth / 2 - ind.offsetWidth / 2; if (!indInit || isReduce()) { ind.style.transform = `translateX(${x}px)`; ind.style.opacity = '1'; indInit = true; return; } ind.style.opacity = '1'; animate(ind, { x }, { type: 'spring', stiffness: 460, damping: 34 }); }
addEventListener('resize', () => { indInit = false; moveInd(); });
/* светлая тема: постер сцены (статичный кадр) */
/* чат: 5 колонок → сегмент-табы + bottom-sheets (MOB-047) */
const SEG = [['chat', 'Чат'], ['projects', 'Диалоги'], ['col5', 'Блокнот + виджеты'], ['commands', 'Команды'], ['templates', 'Заготовки']];
function chatOpen(k) { const c = document.querySelector('nox-chat'); const d = c?.drawers?.[k]; if (d) { d.open = true; return true; } return false; }
async function chatSetup(host) {
  const c = host.querySelector('nox-chat'); await customElements.whenDefined('nox-chat'); await new Promise((r) => setTimeout(r, 120));
  const seg = document.createElement('div'); seg.className = 'm-seg'; seg.setAttribute('role', 'tablist'); seg.innerHTML = SEG.map(([k, t], i) => `<button role="tab" data-k="${k}" aria-selected="${i === 0}">${t}</button>`).join(''); host.prepend(seg);
  /* блокнот сверху (ВО-06, MOB-056): лента листов над чатом; тап — лист блокнота+виджетов */
  const nbTop = document.createElement('div'); nbTop.className = 'm-nbtop'; seg.after(nbTop);
  const paintNb = () => { const all = LS.g('nox.nb.sheets', []).filter((s) => !s.archived).sort((a, b) => (b.pinned ? 1 : 0) - (a.pinned ? 1 : 0) || (b.ts || 0) - (a.ts || 0)); nbTop.innerHTML = `<button class="m-nbt-h" data-nb="all" aria-label="Открыть блокнот и виджеты">${icon('note', 18)}<b>Блокнот</b><em>${all.length}</em></button><div class="m-nbt-c" role="list">${all.slice(0, 8).map((s) => `<button class="chip" role="listitem" data-nb="${s.id}">${s.pinned ? '• ' : ''}${esc((s.title || 'Лист').slice(0, 24))}</button>`).join('') || '<span class="dim">пусто — создайте первый лист</span>'}</div><button class="m-nbt-a" data-nb="new" aria-label="Новый лист блокнота">${icon('plus', 18)}</button>`; };
  paintNb(); const nbT = setInterval(() => { if (!host.isConnected) clearInterval(nbT); else if (!document.hidden && !document.querySelector('.m-sheet[open]')) paintNb(); }, 2500);
  nbTop.addEventListener('click', (e) => { const b = e.target.closest('[data-nb]'); if (!b) return; haptic(); const nb = document.querySelector('nox-notebook'), k = b.dataset.nb; if (k === 'new') { nb?.add?.(); paintNb(); } else if (k !== 'all') nb?.open?.(k); fix(); chatOpen('col5'); $$('button', seg).forEach((x) => x.setAttribute('aria-selected', String(x.dataset.k === 'col5'))); });
  const fix = () => { for (const d of Object.values(c.drawers || {})) { d.placement = 'bottom'; d.classList.add('m-sheet'); } }; fix();
  seg.addEventListener('click', (e) => { const b = e.target.closest('[data-k]'); if (!b) return; haptic(); $$('button', seg).forEach((x) => x.setAttribute('aria-selected', String(x === b))); if (b.dataset.k === 'chat') { for (const d of Object.values(c.drawers || {})) d.open = false; } else { fix(); chatOpen(b.dataset.k); } });
  host.addEventListener('wa-after-hide', (e) => { if (e.target.classList?.contains('m-sheet')) { $$('button', seg).forEach((x) => x.setAttribute('aria-selected', String(x.dataset.k === 'chat'))); } });
  /* режимы чата: fast / deliberate / deep / council — чип-строка над композером (MOB-049) */
  /* M05: голос и вложение — в одном «+» слева от поля; запись идёт штатной кнопкой #vcBtn (стоп виден только во время записи) */
  { const iw = c.querySelector('.inwrap'); if (iw && !iw.querySelector('.m-plus')) { const pb = document.createElement('button'); pb.type = 'button'; pb.className = 'm-plus'; pb.setAttribute('aria-label', 'Добавить: голос или вложение'); pb.setAttribute('aria-haspopup', 'dialog'); pb.innerHTML = icon('plus', 20); iw.prepend(pb);
    pb.addEventListener('click', () => { haptic(); const sh = sheet({ title: 'Добавить', html: `<div class="m-list"><button class="m-row" data-a="voice">${icon('microphone', 20)}<span><b>Голос</b><i class="dim">записать; расшифровка — HOLD (нет распознавателя)</i></span></button><button class="m-row" data-a="file">${icon('paperclip', 20)}<span><b>Вложение</b><i class="dim">выбрать файл; передача ядру — HOLD (нет канала загрузки)</i></span></button></div><input type="file" id="mpF" hidden>` });
      setTimeout(() => { const box = document.querySelector('.m-sheetx'); box?.addEventListener('click', (e) => { const b = e.target.closest('[data-a]'); if (!b) return; if (b.dataset.a === 'voice') { box.querySelector('.m-ic')?.click(); setTimeout(() => c.querySelector('#vcBtn')?.click(), 320); } else box.querySelector('#mpF')?.click(); }); box?.querySelector('#mpF')?.addEventListener('change', (e) => { const f = e.target.files?.[0]; if (f) { box.querySelector('.m-ic')?.click(); toast(`Файл «${f.name}» (${Math.max(1, Math.round(f.size / 1024))} КБ) выбран. Отправка ядру: HOLD — канал загрузки не подключён, файл никуда не ушёл.`); } }); }, 60); }); } }
  const comp = c.querySelector('.composer'); if (comp && !comp.querySelector('.m-modes')) { const m = document.createElement('div'); m.className = 'm-modes'; m.setAttribute('role', 'radiogroup'); m.setAttribute('aria-label', 'Режим ответа'); const D = [['0', 'Быстро'], ['1', 'Обдуманно'], ['2', 'Глубоко'], ['3', 'Совет']]; m.innerHTML = D.map(([i, t]) => `<button class="chip" role="radio" data-i="${i}" aria-checked="false">${t}</button>`).join(''); comp.prepend(m); const dl = c.querySelector('#depth'); const sync = () => $$('[data-i]', m).forEach((b) => b.setAttribute('aria-checked', String(b.dataset.i === String(dl.value)))); m.insertAdjacentHTML('beforeend', '<button class="chip" data-q="1" aria-label="Отправить позже, когда будет сеть">В очередь</button><button class="chip" data-tg="1" aria-label="Быстрые теги">#</button>'); sync(); m.addEventListener('click', (e) => { if (e.target.closest('[data-tg]')) { haptic(); tagsSheet(); return; } if (e.target.closest('[data-q]')) { const i = c.querySelector('#inp'); const v = String(i?.value || '').trim(); if (!v) { toast('Сначала напишите сообщение'); return; } queue.add(v); i.value = ''; i.dispatchEvent(new Event('input')); toast('В очереди: уйдёт, когда будет сеть'); if (navigator.onLine) syncQueue(true); return; } let b = e.target.closest('[data-i]'); if (!b) return; if (matchMedia('(orientation:landscape) and (max-height:520px)').matches && b.getAttribute('aria-checked') === 'true') b = m.querySelector(`[data-i="${(+b.dataset.i + 1) % 4}"]`); haptic(); dl.value = b.dataset.i; dl.dispatchEvent(new Event('input')); dl.dispatchEvent(new Event('change')); sync(); }); dl.addEventListener('input', sync); }
}
if (!location.hash || location.hash === '#') history.replaceState(null, '', '#/pulse');
/* ---- «жизнь»: сигнал простоя 60 с (OwnerPort), единый liveStore, ссылки nox:// (K01) — общий код десктопа и мобилки ---- */
startIdleSignal(); liveStore.subscribe(() => {}); window.noxLive = liveStore;
document.addEventListener('click', (e) => { const a = e.target.closest?.('a[href^="nox://"]'); if (!a) return; const p = parseNox(a.getAttribute('href')); e.preventDefault(); if (p) location.hash = hashFor(p.id, p.q); });

startRouter({ view, scene, live: $1('#live') });
document.addEventListener('nox:refresh', () => { moodTick(); syncQueue(true); });
initMobileFx({ view, bar, top, go, cur: () => cur });
/* фон-мостик (BRIDGE-BG-01..04) по схеме: миры и «Кино» — мостик; «День» — аура без мостика; OLED — чистый #000 без фона */
{ const bgSync = () => { const sc = root.dataset.noxScheme; const v = sc === 'world' ? 'bridge' : sc === 'kino' ? '' : 'none'; v ? (root.dataset.noxBg = v) : root.removeAttribute('data-nox-bg'); };
  new MutationObserver(bgSync).observe(root, { attributes: true, attributeFilter: ['data-nox-scheme'] }); bgSync(); }
/* M03: edge-swipe back — жест от левого края (пассивный, скролл не перехватывает): закрывает верхнюю шторку, иначе шаг назад по истории */
{ let ex = 0, ey = 0, on = false; document.addEventListener('touchstart', (e) => { const t = e.touches[0]; on = e.touches.length === 1 && t.clientX < 18; ex = t.clientX; ey = t.clientY; }, { passive: true });
  document.addEventListener('touchend', (e) => { if (!on) return; on = false; const t = e.changedTouches[0]; if (t.clientX - ex < 72 || Math.abs(t.clientY - ey) > 56) return; const top = [...document.querySelectorAll('dialog.m-sheetx')].pop(); if (top) { top.querySelector('.m-ic')?.click(); haptic(); } else if (location.hash && !/^#\/?(pulse)?$/.test(location.hash)) { haptic(); history.back(); } }, { passive: true }); }
document.documentElement.dataset.shell = 'ready';
/* свайп между вкладками (жест, MOB-008): только по пустым зонам, не по горизонтально прокручиваемым элементам */
{ let x0 = 0, y0 = 0, ok = false; const order = TABS.filter((t) => !t.center).map((t) => t.id); const idOf = () => (cur === 'home' ? 'pulse' : cur);
  view.addEventListener('touchstart', (e) => { const t = e.target; ok = !t.closest('.tr-swipe,.m-car,textarea,input,canvas,.tbl-w,[contenteditable],wa-slider,.nb,.wr-ed,.m-seg') && e.touches.length === 1; x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
  view.addEventListener('touchend', (e) => { if (!ok || !TABS.some((t) => t.id === idOf())) return; const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0; if (Math.abs(dx) < 90 || Math.abs(dy) > 50) return; const i = order.indexOf(idOf()), n = order[i + (dx < 0 ? 1 : -1)]; if (n) { haptic(); go(n); } }, { passive: true }); }
