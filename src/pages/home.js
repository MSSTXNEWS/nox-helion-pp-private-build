/* Главная: сцена — герой; поверх — честная полоса статусов и компактный «рабочий стол» (приветствие, продолжить, быстрые действия, недавние, первый запуск).
   Ничего не выдумываем: нет данных → н/д. Рабочий стол можно скрыть (персонализация, nox.home.hide). */
import { getWorld, WORLDS, getMood } from '../worlds.js';
import { ROUTES, byId } from '../routes.js';
import { recent, startTour, tourState, showMenu } from '../canon.js';
import { liveStore } from '../api.js';
import { icon } from '../icons.js';
import '../ds2/ui.js';
import { desk } from '../kits/homedesk.js';
import { deviceMetrics } from '../kits/device-metrics.js';
import { omni } from './omni.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const J = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const LSg = (k, d) => { try { return localStorage.getItem(k) ?? d; } catch { return d; } };
const greet = () => { const h = new Date().getHours(); return h < 5 ? 'Доброй ночи' : h < 12 ? 'Доброе утро' : h < 18 ? 'Добрый день' : 'Добрый вечер'; };
const QUICK = [['chat', 'Спросить NOX'], ['notes', 'Заметка'], ['board', 'Задача'], ['editor', 'Документ']];
/* Живые плитки (ref02/ref11): разные размеры, лицо — картинка из vendor/pics, оборот — только реальные локальные данные; нет данных → «Нет данных». */
const PICS = 'board chat code consilium dispatcher docs home legal memory music notes photo projects research studio studios training translate video voice writer'.split(' ');
const PIC_ALT = { editor: 'writer', journal: 'docs', widgets: 'projects', status: 'dispatcher', cinema: 'video', advisors: 'throne', services: 'spire', search: 'rings' };
const pic = (id) => `./vendor/pics/t/${PICS.includes(id) ? id : PIC_ALT[id] || 'home'}.webp`;
// [маршрут, название, размер]
const GROUPS = [
  ['Разум', [['chat', 'Резонанс', 'l'], ['memory', 'Память', 's'], ['dispatcher', 'Диспетчер', 's'], ['voice', 'Голос', 's'], ['consilium', 'Консилиум', 's'], ['advisors', 'Помощник', 'w'], ['status', 'Статус NOX', 'w']]],
  ['Работа', [['board', 'Доска', 'w'], ['notes', 'Заметки', 's'], ['projects', 'Проекты', 's'], ['code', 'Код-студия', 'w'], ['editor', 'Редактор', 's'], ['journal', 'Журнал', 's'], ['training', 'Обучение', 'w'], ['widgets', 'Виджеты', 'w']]],
  ['Творчество', [['services', 'Сервисы', 'l'], ['studios', 'Студии', 's'], ['music', 'Музыка', 's'], ['writer', 'Писатель', 'w'], ['cinema', 'Кинотеатр', 'w'], ['video', 'Видео', 'w']]]
];
const arr = (k) => { const v = J(k, []); return Array.isArray(v) ? v : []; };
const ago = (ts) => { if (!ts) return ''; const m = Math.max(0, Math.round((Date.now() - ts) / 6e4)); return m < 1 ? 'только что' : m < 60 ? `${m} мин назад` : m < 1440 ? `${Math.floor(m / 60)} ч назад` : `${Math.floor(m / 1440)} дн назад`; };
const NODATA = 'Нет данных';
/* Данные этого браузера для плиток и мобильной главной. */
function localData() {
  const threads = arr('nox.chat.threads').filter((t) => t.title !== 'Новый диалог'), notes = arr('nox.notes'), journal = arr('nox.journal');
  const at = (x) => +new Date(x?.ts || x?.u || x?.updated || x?.created || 0) || 0;
  // активность по дням за 14 суток (диалоги, заметки, журнал); нет ни одной записи с датой → null
  const d0 = new Date().setHours(0, 0, 0, 0);
  const perDay = (a) => { const days = Array(14).fill(0); let seen = 0; for (const x of a) { const t = at(x); if (!t) continue; const k = t >= d0 ? 13 : 13 - Math.ceil((d0 - t) / 864e5); if (k >= 0 && k <= 13) { days[k]++; seen++; } } return seen ? days : null; };
  const newest = (a) => [...a].sort((x, y) => at(y) - at(x))[0];
  return {
    recent: recent().filter((r) => r.id !== 'home').slice(0, 8).map((r) => ({ id: r.id, title: byId(r.id).title.replace(/ \(.*/, ''), ago: ago(r.ts) })),
    threads: threads.length, notes: notes.length, journal: journal.length,
    days: perDay([...threads, ...notes, ...journal]), series: { chat: perDay(threads), notes: perDay(notes), dispatcher: perDay(journal) },
    lastThread: newest(threads)?.title || '', lastNote: newest(notes)?.t || newest(notes)?.title || ''
  };
}
/* асинхронные счётчики (IndexedDB); ошибка или нет хранилища → null = «Нет данных» */
async function dbData() {
  const out = { projects: null, due: null, tasks: null, cols: null, storage: null };
  await Promise.all([
    import('../mem/store.js').then(async ({ mdb }) => { out.projects = await mdb.projects.count(); }),
    import('../nx13/kit.js').then(async (nx) => { out.due = (await nx.all('card')).filter((c) => c.fsrs && new Date(c.fsrs.due) <= new Date()).length; }),
    import('../lib/db.js').then(async ({ db }) => { const B = await db.boards.get('main'); if (B?.cols) { out.tasks = B.cols.reduce((n, c) => n + (c.id === 'done' ? 0 : c.cards.length), 0); out.cols = B.cols.map((c) => c.cards.length); } }),
    navigator.storage?.estimate?.().then((e) => { if (e?.quota) out.storage = { used: e.usage, quota: e.quota }; })
  ].map((p) => p?.catch(() => {})));
  return out;
}
const DATA_TILES = ['chat', 'notes', 'memory', 'board', 'projects', 'dispatcher'];
const tileData = (id, d, a) => {
  const n = (v, t) => v ? [String(v), t] : null;
  return ({ chat: n(d.threads, d.lastThread || 'диалогов в браузере'), notes: n(d.notes, d.lastNote || 'заметок'), memory: n(a?.due, 'карточек к повтору'), board: n(a?.tasks, 'задач в работе'), projects: n(a?.projects, 'проектов'), dispatcher: n(d.journal, 'записей журнала') })[id];
};
// ref07: плоские цветные плитки с крупным значком в палитре канона; часть плиток — кадры (как фото-плитки на Start)
const FACE = { chat: 'ph', memory: 'c2', dispatcher: 'c6', voice: 'c3', consilium: 'c4', advisors: 'c1', status: 'c6', board: 'c1', notes: 'c5', projects: 'c2', code: 'ph', editor: 'c4', journal: 'c3', training: 'c2', widgets: 'c6', services: 'ph', studios: 'c1', music: 'c3', writer: 'c5', cinema: 'ph', video: 'c2' };
const tileHtml = (d, [id, t, size], i) => {
  const r = d.recent.find((x) => x.id === id);
  return `<a class="hm-tile hm-t-${size} hm-f-${FACE[id] || 'c6'}" href="#/${id}" data-tile="${id}" style="--i:${i}"><img src="${pic(id)}" alt="" decoding="async"><span class="hm-ic" aria-hidden="true">${icon(byId(id).icon, size === 's' ? 34 : 46)}</span>${DATA_TILES.includes(id) || r ? `<span class="hm-live" data-live="${id}"><b>${NODATA}</b><small>${r ? 'открыт ' + r.ago : ''}</small></span>` : ''}<span class="hm-tile-t">${esc(t)}</span></a>`;
};
const tilesHtml = (d) => { let i = 0; return GROUPS.map(([name, list]) => `<div class="hm-group" role="group" aria-label="${name}"><h2>${name}</h2><div class="hm-tile-grid">${list.filter(([id]) => byId(id)).map((t) => tileHtml(d, t, i++)).join('')}</div></div>`).join(''); };
const TILE_CSS = 'hm-tiles-css';
function tilesCss() { if (document.getElementById(TILE_CSS)) return; const l = document.createElement('link'); l.id = TILE_CSS; l.rel = 'stylesheet'; l.href = new URL('./home-tiles.css', import.meta.url).href; document.head.append(l); }
export function mount(el) {
  if (!matchMedia('(max-width: 759px)').matches) return start(el);   // ПК: готовая оболочка OmniDash (ref26_12 01–04, 10)
  tilesCss();
  const w = WORLDS.find((x) => x.id === getWorld()), hide = LSg('nox.home.hide', '') === '1';
  const cont = LSg('nox.last.hash', ''), contId = cont.replace(/^#\/?/, '').split(/[?/]/)[0], contR = contId && contId !== 'home' ? byId(contId) : null;
  const rec = recent().filter((r) => r.id !== 'home').slice(0, 6), fav = J('nox.fav', []).filter((id) => byId(id)).slice(0, 5);
  const threads = J('nox.chat.threads', []).filter((t) => t.title !== 'Новый диалог').length, notes = J('nox.notes', []).length, tour = tourState();
  const recL = rec.slice(0, 3).map((r) => `<a href="#/${r.id}" class="hm-l">${esc(byId(r.id).title)}</a>`).join(''), favL = fav.map((id) => `<a href="#/${id}" class="hm-l hm-fav">${esc(byId(id).title)}</a>`).join('');
  // вариант композиции: явный выбор (nox.home.hv) → иначе по миру; /live-настроение, если пришло, сдвигает вариант (нет данных → вариант мира, честно)
  const hv0 = LSg('nox.home.hv', ''), hvBase = hv0 !== '' ? (+hv0 || 0) % 4 : Math.max(0, WORLDS.findIndex((x) => x.id === getWorld())) % 4, tod = (() => { const h = new Date().getHours(); return h < 6 ? 'night' : h < 12 ? 'morn' : h < 18 ? 'day' : 'eve'; })();
  // герой по ref11: пейзаж на весь экран, приветствие, ряд «Продолжить» — только из реальной истории этого браузера
  const data = localData();
  const jump = data.recent.length ? `<div class="nx-jump">${data.recent.slice(0, 6).map((r) => `<a href="#/${r.id}"><img src="${pic(r.id)}" alt="" decoding="async"><b>${esc(r.title)}<small>${r.ago}</small></b></a>`).join('')}</div>` : `<div class="nx-none"><b>${NODATA}</b><span>История этого браузера пуста — открытые разделы появятся здесь.</span><a href="#/chat">Открыть Резонанс</a></div>`;
  const hero = `<div class="nx-bg" aria-hidden="true"><i></i></div><section class="nx-hero" data-noart><header class="nx-top"><div><time class="nx-clock" id="nxClock"></time><h1 class="hm-h">${greet()}, ${esc(LSg('nox.user.name', '') || 'Создатель')}</h1></div>
      <div class="hm-row" role="group" aria-label="Быстрые действия">${QUICK.map(([id, t], i) => `<a class="hm-b${i ? '' : ' hm-primary'}" href="#/${id}" data-quick="${id}">${t}</a>`).join('')}<button type="button" class="hm-b" id="hmMenu">Меню разделов</button>${tour.done ? '' : `<button type="button" class="hm-b hm-first" id="hmTour">${tour.seen?.length ? 'Продолжить тур (' + tour.seen.length + ')' : 'Первый запуск: тур'}</button>`}</div></header><button type="button" class="nx-search" id="hmSearch"><span>Поиск по разделам, командам и своим записям</span><kbd>Ctrl+K</kbd></button></section>
    <section class="hm-tiles" data-noart aria-label="Разделы">${tilesHtml(data)}</section>
    <section class="nx-cont" data-noart aria-label="Продолжить"><h2>Продолжить</h2>${jump}</section>`;
  el.innerHTML = `<div class="home" data-noart data-hv="${hvBase}" data-tod="${tod}">${hero}<div class="home-strip hud-l" aria-label="Состояние">
    <span class="chip">Мир <b>${w.name}</b></span>
    <span class="chip">Тело <nox-seal id="hBody" src="/v7/health" every="20000" label=""></nox-seal></span>
    <span class="chip">Настроение <b id="hMood" class="num">н/д</b></span>
    <span class="chip">Сервер <nox-seal id="hLive" status="NA" reason="ожидание /live"></nox-seal><b id="hLiveT" class="num">н/д</b></span>
    <span class="chip dim hm-keys">Ctrl+K поиск · ? клавиши · M меню</span>
    <button type="button" class="chip hm-tg" id="hmTg" aria-expanded="${!hide}" aria-controls="hmDesk">${hide ? 'показать стол' : 'скрыть стол'}</button></div>
    <section class="home-desk" id="hmDesk" aria-label="Рабочий стол" ${hide ? 'hidden' : ''}>
      <div class="hm-grid">
        <div class="hm-card slab hud" id="hmCont"><span class="hud-l">Продолжить</span>${contR ? `<a href="#/${contR.id}" class="hm-l hm-big">${esc(contR.title)}</a>` : '<span class="dim">пока нечего продолжать</span>'}
          ${recL || favL ? `<div class="hm-chips">${recL}${favL}</div>` : ''}</div>
        <div class="hm-card slab hud" id="hmDay"><span class="hud-l">Итоги дня</span><nox-daily></nox-daily></div>
        <div class="hm-card slab hud" id="hmRecent"><span class="hud-l">Недавнее</span>${rec.length ? `<ul class="hm-ul">${rec.map((r) => `<li><a href="#/${r.id}">${esc(byId(r.id).title)}</a></li>`).join('')}</ul>` : '<span class="dim">Пока пусто — откройте любой раздел, и он появится здесь.</span>'}</div>
        <div class="hm-card slab hud" id="hmFav"><span class="hud-l">Избранное</span>${fav.length ? `<ul class="hm-ul">${fav.map((id) => `<li><a href="#/${id}">${esc(byId(id).title)}</a></li>`).join('')}</ul>` : '<span class="dim">Отмечайте разделы звёздочкой — быстрый доступ будет здесь. </span><a href="#/favorites" class="hm-l">Открыть избранное</a>'}</div>
        <div class="hm-card slab hud" id="hmDev"><span class="hud-l">Это устройство</span><div class="dm" id="hmDevBody"></div><span class="dim hm-note">Браузер: диалогов ${threads} · заметок ${notes}. Данные не покидают устройство.</span></div>
      </div></section>
    <div class="hm-stats" aria-label="Данные этого браузера">
        <div class="hm-stat"><span>Карточек к повтору</span><b id="hmDue" class="num">н/д</b></div>
        <div class="hm-stat"><span>Проектов</span><b id="hmPrj" class="num">н/д</b></div>
        <div class="hm-stat"><span>Диалогов</span><b class="num">${threads}</b></div>
        <div class="hm-stat"><span>Записей журнала</span><b class="num">${J('nox.journal', []).length}</b></div>
      </div><div class="nox-dawn" aria-hidden="true"></div></div>`;
  const extra = dbData();
  if (matchMedia('(max-width: 759px)').matches) import('./mhome.js').then((m) => m.mountFeed(el.querySelector('.home'), { data, extra, greet: greet(), name: LSg('nox.user.name', '') || 'Создатель' }));
  const fill = (a) => el.querySelectorAll('[data-live]').forEach((n) => {
    const id = n.dataset.live, v = tileData(id, data, a);
    if (v) { n.querySelector('b').textContent = v[0]; n.querySelector('small').textContent = v[1]; n.classList.add('has'); }
    else if (!DATA_TILES.includes(id)) { n.querySelector('b').textContent = data.recent.find((x) => x.id === id).ago; n.querySelector('small').textContent = 'последнее открытие'; n.classList.add('has'); }
  });
  fill(null);
  // счётчики из локальных хранилищ: пока не загружены — «н/д», ошибка чтения — тоже «н/д»
  extra.then((a) => {
    if (!el.isConnected) return;
    fill(a);
    if (a.projects != null) el.querySelector('#hmPrj').textContent = String(a.projects);
    if (a.due != null) el.querySelector('#hmDue').textContent = String(a.due);
  });
  const clock = () => { const c = el.querySelector('#nxClock'); if (c) c.textContent = new Date().toLocaleString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' }); };
  clock(); const clockT = setInterval(clock, 15000);
  const stLive = liveStore.subscribe((S) => {   // presence из /live; поля нет → «н/д» (PRIN-007)
    const pr = liveStore.field('presence'), st = typeof pr === 'string' ? pr : pr && typeof pr === 'object' ? (pr.state || pr.status) : undefined, sl = el.querySelector('#hLive'); if (!sl) return;
    sl.apply(S); el.querySelector('#hLiveT').textContent = st ? String(st) : 'н/д';

  });
  const on = (e) => { const d = e.detail?.data?.data, m = d && (d.label || d.mood); el.querySelector('#hMood').textContent = m ? m : 'н/д'; if (m && hv0 === '') { let h = 0; for (const c of String(m)) h = (h * 31 + c.charCodeAt(0)) >>> 0; el.querySelector('.home')?.setAttribute('data-hv', String((hvBase + 1 + h % 3) % 4)); } };
  document.addEventListener('nox:mood', on); if (window.__noxMood) on({ detail: window.__noxMood });
  el.querySelector('#hmTg').addEventListener('click', (e) => { const d = el.querySelector('#hmDesk'), h = !d.hidden; d.hidden = h; try { localStorage.setItem('nox.home.hide', h ? '1' : ''); } catch { /* */ } e.currentTarget.textContent = h ? 'показать стол' : 'скрыть стол'; e.currentTarget.setAttribute('aria-expanded', String(!h)); });
  el.querySelector('#hmMenu').addEventListener('click', () => showMenu());
  el.querySelector('#hmSearch').addEventListener('click', () => document.dispatchEvent(new CustomEvent('nox:palette')));
  el.querySelector('#hmTour')?.addEventListener('click', () => startTour());
  const offDev = deviceMetrics(el.querySelector('#hmDevBody'));
  let off = () => {}; desk(el).then((f) => { off = f; }).catch((e) => console.warn('desk', e));   // W1-01/02: Пульс дня + GridStack-стол (карточки поверх сцены)
  return () => { clearInterval(clockT); document.removeEventListener('nox:mood', on); stLive(); off(); offDev(); };
}

/* ПК-главная: готовая библиотека (apps/library) с нашими разделами и кадрами. */
const title = (id, t) => t || byId(id).title.replace(/ \(.*/, '');
const item = ([id, t]) => ({ id, title: title(id, t), pic: PICS.includes(id) ? id : PIC_ALT[id] || 'home' });
function start(el) {   // готовая кино-главная: Swiper + vanilla-tilt + VFX-JS (apps/home)
  const f = document.createElement('iframe');
  f.src = './apps/home/index.html'; f.title = 'Главная';
  f.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;border:0;z-index:55;background:transparent;color-scheme:dark';
  el.append(f);
  return () => f.remove();
}
