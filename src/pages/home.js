/* Главная: сцена — герой; поверх — честная полоса статусов и компактный «рабочий стол» (приветствие, продолжить, быстрые действия, недавние, первый запуск).
   Ничего не выдумываем: нет данных → н/д. Рабочий стол можно скрыть (персонализация, nox.home.hide). */
import { getWorld, WORLDS, getMood } from '../worlds.js';
import { ROUTES, byId } from '../routes.js';
import '../components/nox-status.js';
import { mountEco } from './home-eco.js';
import { loadCss } from '../lib/css.js';
loadCss('./src/home-eco.css');
import { recent, startTour, tourState, showMenu } from '../canon.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const J = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const LSg = (k, d) => { try { return localStorage.getItem(k) ?? d; } catch { return d; } };
const greet = () => { const h = new Date().getHours(); return h < 5 ? 'Доброй ночи' : h < 12 ? 'Доброе утро' : h < 18 ? 'Добрый день' : 'Добрый вечер'; };
const QUICK = [['chat', 'Новый разговор'], ['notes', 'Заметка'], ['board', 'Задача'], ['editor', 'Документ']];
export function mount(el) {
  const w = WORLDS.find((x) => x.id === getWorld()), hide = LSg('nox.home.hide', innerWidth < 700 ? '1' : '') === '1';
  const cont = LSg('nox.last.hash', ''), contId = cont.replace(/^#\/?/, '').split(/[?/]/)[0], contR = contId && contId !== 'home' ? byId(contId) : null;
  const rec = recent().filter((r) => r.id !== 'home').slice(0, 5), fav = J('nox.fav', []).filter((id) => byId(id)).slice(0, 5);
  const threads = J('nox.chat.threads', []).filter((t) => t.title !== 'Новый диалог').length, notes = J('nox.notes', []).length, tour = tourState();
  el.innerHTML = `<div class="home"><div class="home-strip" aria-label="Состояние">
    <span class="chip">Мир <b>${w.name}</b></span>
    <span class="chip">Тело <nox-state id="hBody" src="/v7/health" every="20000" compact></nox-state></span>
    <span class="chip">Связь <nox-status src="/v7/health" every="20000"></nox-status></span>
    <span class="chip">Настроение <b id="hMood">н/д</b></span>
    <span class="chip dim">Ctrl+K — поиск · «?» — клавиши · M — меню · солнце — главная</span>
    <button type="button" class="chip hm-tg" id="hmTg" aria-expanded="${!hide}" aria-controls="hmDesk">${hide ? 'Показать рабочий стол' : 'Скрыть рабочий стол'}</button></div>
    <section class="home-desk" id="hmDesk" aria-label="Рабочий стол" ${hide ? 'hidden' : ''}>
      <h1 class="hm-h">${greet()}, Создатель</h1>
      ${tour.done ? '' : `<div class="hm-card hm-first" role="note"><b>Первый запуск</b><span class="dim">Короткий тур по оболочке: ${tour.seen?.length ? 'пройдено шагов ' + tour.seen.length : 'займёт минуту'}.</span><button type="button" class="hm-b" id="hmTour">${tour.seen?.length ? 'Продолжить тур' : 'Начать тур'}</button></div>`}
      <div class="hm-row" role="group" aria-label="Быстрые действия">${QUICK.map(([id, t]) => `<a class="hm-b" href="#/${id}" data-quick="${id}">${t}</a>`).join('')}<button type="button" class="hm-b" id="hmMenu">Меню разделов</button></div>
      <div class="hm-grid">
        <div class="hm-card" id="hmCont"><b>Продолжить работу</b>${contR ? `<a href="#/${contR.id}" class="hm-l">${esc(contR.title)}</a><span class="dim">там вы остановились</span>` : '<span class="dim">пока нечего продолжать</span>'}</div>
        <div class="hm-card" id="hmRec"><b>Недавние</b>${rec.length ? rec.map((r) => `<a href="#/${r.id}" class="hm-l">${esc(byId(r.id).title)}</a>`).join('') : '<span class="dim">пока пусто</span>'}</div>
        <div class="hm-card" id="hmFav"><b>Избранное</b>${fav.length ? fav.map((id) => `<a href="#/${id}" class="hm-l">${esc(byId(id).title)}</a>`).join('') : '<span class="dim">нет — закрепите разделы в «Избранное»</span>'}</div>
        <div class="hm-card" id="hmAct"><b>Активность (этот браузер)</b><span class="mono">диалогов: ${threads} · заметок: ${notes}</span><span class="dim">активность сервера: н/д (нет связи — не имитируется)</span></div>
      </div></section></div>`;
  const eco = document.createElement('div'); el.querySelector('#hmDesk').append(eco); const ecoOff = mountEco(eco);
  const on = (e) => { const d = e.detail?.data?.data; el.querySelector('#hMood').textContent = d && (d.label || d.mood) ? (d.label || d.mood) : 'н/д'; };
  document.addEventListener('nox:mood', on); if (window.__noxMood) on({ detail: window.__noxMood });
  el.querySelector('#hmTg').addEventListener('click', (e) => { const d = el.querySelector('#hmDesk'), h = !d.hidden; d.hidden = h; try { localStorage.setItem('nox.home.hide', h ? '1' : ''); } catch { /* */ } e.currentTarget.textContent = h ? 'Показать рабочий стол' : 'Скрыть рабочий стол'; e.currentTarget.setAttribute('aria-expanded', String(!h)); });
  el.querySelector('#hmMenu').addEventListener('click', () => showMenu());
  el.querySelector('#hmTour')?.addEventListener('click', () => startTour());
  return () => { ecoOff(); document.removeEventListener('nox:mood', on); };
}
