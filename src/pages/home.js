/* Главная: сцена — герой; поверх — честная полоса статусов и компактный «рабочий стол» (приветствие, продолжить, быстрые действия, недавние, первый запуск).
   Ничего не выдумываем: нет данных → н/д. Рабочий стол можно скрыть (персонализация, nox.home.hide). */
import { getWorld, WORLDS, getMood } from '../worlds.js';
import { ROUTES, byId } from '../routes.js';
import { recent, startTour, tourState, showMenu } from '../canon.js';
import { liveStore } from '../api.js';
import '../ds2/ui.js';
import { desk } from '../kits/homedesk.js';
import { deviceMetrics } from '../kits/device-metrics.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const J = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const LSg = (k, d) => { try { return localStorage.getItem(k) ?? d; } catch { return d; } };
const greet = () => { const h = new Date().getHours(); return h < 5 ? 'Доброй ночи' : h < 12 ? 'Доброе утро' : h < 18 ? 'Добрый день' : 'Добрый вечер'; };
const QUICK = [['chat', 'Спросить NOX'], ['notes', 'Заметка'], ['board', 'Задача'], ['editor', 'Документ']];
/* Плитки разделов: картинки из vendor/pics (ТЗ PG01). Ссылка только на существующий маршрут; без картинки плитки нет. */
const TILES = [['chat', 'chat', 'Резонанс'], ['studios', 'studios', 'Студии'], ['projects', 'projects', 'Проекты'], ['memory', 'memory', 'Память'], ['board', 'board', 'Доска'], ['code', 'code', 'Код-студия'], ['training', 'training', 'Обучение'], ['dispatcher', 'dispatcher', 'Диспетчер'], ['notes', 'notes', 'Заметки'], ['music', 'music', 'Музыка'], ['voice', 'voice', 'Голос'], ['writer', 'writer', 'Писатель'], ['video', 'video', 'Видео']];
const tilesHtml = () => TILES.filter(([id]) => byId(id)).map(([id, pic, t], i) => `<a class="hm-tile${i === 0 ? ' hm-tile-wide' : ''}" href="#/${id}"><img src="./vendor/pics/${pic}.webp" alt="" loading="lazy" decoding="async" width="640" height="480"><span class="hm-tile-t">${esc(t)}</span></a>`).join('');
const TILE_CSS = 'hm-tiles-css';
function tilesCss() { if (document.getElementById(TILE_CSS)) return; const l = document.createElement('link'); l.id = TILE_CSS; l.rel = 'stylesheet'; l.href = new URL('./home-tiles.css', import.meta.url).href; document.head.append(l); }
export function mount(el) {
  tilesCss();
  const w = WORLDS.find((x) => x.id === getWorld()), hide = LSg('nox.home.hide', '') === '1';
  const cont = LSg('nox.last.hash', ''), contId = cont.replace(/^#\/?/, '').split(/[?/]/)[0], contR = contId && contId !== 'home' ? byId(contId) : null;
  const rec = recent().filter((r) => r.id !== 'home').slice(0, 6), fav = J('nox.fav', []).filter((id) => byId(id)).slice(0, 5);
  const threads = J('nox.chat.threads', []).filter((t) => t.title !== 'Новый диалог').length, notes = J('nox.notes', []).length, tour = tourState();
  const recL = rec.slice(0, 3).map((r) => `<a href="#/${r.id}" class="hm-l">${esc(byId(r.id).title)}</a>`).join(''), favL = fav.map((id) => `<a href="#/${id}" class="hm-l hm-fav">${esc(byId(id).title)}</a>`).join('');
  // вариант композиции: явный выбор (nox.home.hv) → иначе по миру; /live-настроение, если пришло, сдвигает вариант (нет данных → вариант мира, честно)
  const hv0 = LSg('nox.home.hv', ''), hvBase = hv0 !== '' ? (+hv0 || 0) % 4 : Math.max(0, WORLDS.findIndex((x) => x.id === getWorld())) % 4, tod = (() => { const h = new Date().getHours(); return h < 6 ? 'night' : h < 12 ? 'morn' : h < 18 ? 'day' : 'eve'; })();
  el.innerHTML = `<div class="home" data-hv="${hvBase}" data-tod="${tod}"><div class="home-strip hud-l" aria-label="Состояние">
    <span class="chip">Мир <b>${w.name}</b></span>
    <span class="chip">Тело <nox-seal id="hBody" src="/v7/health" every="20000" label=""></nox-seal></span>
    <span class="chip">Настроение <b id="hMood" class="num">н/д</b></span>
    <span class="chip">Сервер <nox-seal id="hLive" status="NA" reason="ожидание /live"></nox-seal><b id="hLiveT" class="num">н/д</b></span>
    <span class="chip dim hm-keys">Ctrl+K поиск · ? клавиши · M меню</span>
    <button type="button" class="chip hm-tg" id="hmTg" aria-expanded="${!hide}" aria-controls="hmDesk">${hide ? 'показать стол' : 'скрыть стол'}</button></div>
    <section class="home-desk" id="hmDesk" aria-label="Рабочий стол" ${hide ? 'hidden' : ''}>
      <div class="hm-head"><h1 class="hm-h">${greet()}, ${esc(LSg('nox.user.name', '') || 'Создатель')}</h1>
        <div class="hm-row" role="group" aria-label="Быстрые действия">${QUICK.map(([id, t], i) => `<a class="hm-b${i ? '' : ' hm-primary'}" href="#/${id}" data-quick="${id}">${t}</a>`).join('')}<button type="button" class="hm-b" id="hmMenu">Меню разделов</button>${tour.done ? '' : `<button type="button" class="hm-b hm-first" id="hmTour">${tour.seen?.length ? 'Продолжить тур (' + tour.seen.length + ')' : 'Первый запуск: тур'}</button>`}</div></div>
      <div class="hm-grid">
        <div class="hm-card slab hud" id="hmCont"><span class="hud-l">Продолжить</span>${contR ? `<a href="#/${contR.id}" class="hm-l hm-big">${esc(contR.title)}</a>` : '<span class="dim">пока нечего продолжать</span>'}
          ${recL || favL ? `<div class="hm-chips">${recL}${favL}</div>` : ''}</div>
        <div class="hm-card slab hud" id="hmDay"><span class="hud-l">Итоги дня</span><nox-daily></nox-daily></div>
        <div class="hm-card slab hud" id="hmRecent"><span class="hud-l">Недавнее</span>${rec.length ? `<ul class="hm-ul">${rec.map((r) => `<li><a href="#/${r.id}">${esc(byId(r.id).title)}</a></li>`).join('')}</ul>` : '<span class="dim">Пока пусто — откройте любой раздел, и он появится здесь.</span>'}</div>
        <div class="hm-card slab hud" id="hmFav"><span class="hud-l">Избранное</span>${fav.length ? `<ul class="hm-ul">${fav.map((id) => `<li><a href="#/${id}">${esc(byId(id).title)}</a></li>`).join('')}</ul>` : '<span class="dim">Отмечайте разделы звёздочкой — быстрый доступ будет здесь. </span><a href="#/favorites" class="hm-l">Открыть избранное</a>'}</div>
        <div class="hm-card slab hud" id="hmDev"><span class="hud-l">Это устройство</span><div class="dm" id="hmDevBody"></div><span class="dim hm-note">Браузер: диалогов ${threads} · заметок ${notes}. Данные не покидают устройство.</span></div>
      </div></section>
    <section class="hm-tiles" aria-label="Разделы"><div class="hm-tile-grid">${tilesHtml()}</div>
      <div class="hm-stats" aria-label="Данные этого браузера">
        <div class="hm-stat"><span>Карточек к повтору</span><b id="hmDue" class="num">н/д</b></div>
        <div class="hm-stat"><span>Проектов</span><b id="hmPrj" class="num">н/д</b></div>
        <div class="hm-stat"><span>Диалогов</span><b class="num">${threads}</b></div>
        <div class="hm-stat"><span>Записей журнала</span><b class="num">${J('nox.journal', []).length}</b></div>
      </div></section><div class="nox-dawn" aria-hidden="true"></div></div>`;
  // счётчики из локальных хранилищ: пока не загружены — «н/д», ошибка чтения — тоже «н/д»
  (async () => {
    const [{ mdb }, nx] = await Promise.all([import('../mem/store.js'), import('../nx13/kit.js')]);
    const n = await mdb.projects.count(), due = (await nx.all('card')).filter((c) => c.fsrs && new Date(c.fsrs.due) <= new Date()).length;
    if (!el.isConnected) return;
    el.querySelector('#hmPrj').textContent = String(n); el.querySelector('#hmDue').textContent = String(due);
  })().catch(() => {});
  const stLive = liveStore.subscribe((S) => {   // presence из /live; поля нет → «н/д» (PRIN-007)
    const pr = liveStore.field('presence'), st = typeof pr === 'string' ? pr : pr && typeof pr === 'object' ? (pr.state || pr.status) : undefined, sl = el.querySelector('#hLive'); if (!sl) return;
    sl.apply(S); el.querySelector('#hLiveT').textContent = st ? String(st) : 'н/д';

  });
  const on = (e) => { const d = e.detail?.data?.data, m = d && (d.label || d.mood); el.querySelector('#hMood').textContent = m ? m : 'н/д'; if (m && hv0 === '') { let h = 0; for (const c of String(m)) h = (h * 31 + c.charCodeAt(0)) >>> 0; el.querySelector('.home')?.setAttribute('data-hv', String((hvBase + 1 + h % 3) % 4)); } };
  document.addEventListener('nox:mood', on); if (window.__noxMood) on({ detail: window.__noxMood });
  el.querySelector('#hmTg').addEventListener('click', (e) => { const d = el.querySelector('#hmDesk'), h = !d.hidden; d.hidden = h; try { localStorage.setItem('nox.home.hide', h ? '1' : ''); } catch { /* */ } e.currentTarget.textContent = h ? 'показать стол' : 'скрыть стол'; e.currentTarget.setAttribute('aria-expanded', String(!h)); });
  el.querySelector('#hmMenu').addEventListener('click', () => showMenu());
  el.querySelector('#hmTour')?.addEventListener('click', () => startTour());
  const offDev = deviceMetrics(el.querySelector('#hmDevBody'));
  let off = () => {}; desk(el).then((f) => { off = f; }).catch((e) => console.warn('desk', e));   // W1-01/02: Пульс дня + GridStack-стол (карточки поверх сцены)
  return () => { document.removeEventListener('nox:mood', on); stLive(); off(); offDev(); };
}
