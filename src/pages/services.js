/* NOX · #/services «Сервисы Release 2» (DEF-113, §9.2.1, WEBC-003): 5 плиток FUTURE/HOLD с описанием и условием снятия. Результатов и данных не показываем — их нет. */
import { icon } from '../icons.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const S = [
  ['Genesis Discovery Lab', 'topology-star-ring-3', 'Лаборатория гипотез: генерация и отбор идей по заданной области.', 'модуль не построен; нужны серверный контракт и решение владельца'],
  ['Opportunity Invention Engine', 'sparkles', 'Поиск и сборка возможностей из ваших данных и целей.', 'нужен серверный движок и источники данных'],
  ['VUNEO', 'movie', 'Сервис Release 2 (описание — в каноне, реализации в сборке нет).', 'спецификация с Диска и решение владельца'],
  ['ИИ-юрист (BOE / EUR-Lex RAG)', 'scale', 'Ответы по нормам с цитатами только из загруженного корпуса.', 'корпус BOE/EUR-Lex не загружен — без него нормы не показываем'],
  ['Impact Factory', 'star', 'Фабрика проектов с измеримым эффектом и журналом результатов.', 'нужен серверный контракт и метрики эффекта']
];
const CAT = ['Лаборатории', 'Лаборатории', 'Медиа', 'Право', 'Проекты'], PIC = ['research', 'forge', 'video', 'legal', 'projects'];
const V = new URL('../../vendor/', import.meta.url).href;
export function mount(el) {
  const hero = (i, img) => `<div style="background-image:linear-gradient(transparent 55%,rgba(0,0,0,.85)),url(${V}pics/${img}.webp)"><b>${esc(S[i][0])}</b><small>${esc(S[i][2])}</small></div>`;
  const mini = (i, img) => `<div class="svc-pt" data-cat="${CAT[i]}" style="background-image:linear-gradient(transparent 45%,rgba(0,0,0,.88)),url(${V}pics/t/${img}.webp)">${esc(S[i][0])}</div>`;
  /* ref10: вкладки и поиск сверху · два баннера · блок 2×2 категорий + три картинки · «Выбор для вас» квадратами с подписью снизу; без цен и рейтингов */
  el.innerHTML = `<div class="page svc">
  <div class="svc-top" data-noart><h1>Сервисы Release 2</h1><div class="svc-chips" role="group" aria-label="Категории">${['Все', ...new Set(CAT)].map((c, i) => `<button type="button" aria-pressed="${!i}" data-c="${c}">${c}</button>`).join('')}</div><input type="search" class="svc-q" placeholder="Поиск" aria-label="Поиск по сервисам"></div>
  <div class="svc-hero">${hero(0, 'spire')}${hero(4, 'throne_dusk')}</div>
  <div class="svc-mid"><div class="svc-cats" data-noart>${['Лаборатории', 'Медиа', 'Право', 'Проекты'].map((c, i) => `<button type="button" data-c="${c}">${icon(['topology-star-ring-3', 'movie', 'scale', 'star'][i], 20)}<span>${c}</span></button>`).join('')}</div>${mini(1, 'studios')}${mini(2, 'video')}${mini(3, 'legal')}</div>
  <div class="svc-sh" data-noart><h2>Выбор для вас</h2></div>
  <div class="svc-row">${S.map(([t, ic, d, c], i) => `<article class="svc-c" data-cat="${CAT[i]}" title="${esc(d)}"><div class="svc-sq sq${i}">${icon(ic, 56)}</div><b>${esc(t)}</b><p>${esc(d)}</p><small>Нет данных: ${esc(c)}</small></article>`).join('')}</div></div>`;
  const flt = { c: 'Все', q: '' };
  const draw = () => el.querySelectorAll('.svc-c,.svc-pt').forEach((x) => { x.style.display = (flt.c === 'Все' || x.dataset.cat === flt.c) && x.textContent.toLowerCase().includes(flt.q) ? '' : 'none'; });
  el.onclick = (e) => { const b = e.target.closest('[data-c]'); if (!b || b.tagName !== 'BUTTON') return; flt.c = b.dataset.c; el.querySelectorAll('.svc-chips [data-c]').forEach((x) => x.setAttribute('aria-pressed', x.dataset.c === flt.c)); draw(); };
  el.querySelector('.svc-q').oninput = (e) => { flt.q = e.target.value.trim().toLowerCase(); draw(); };
  return () => { el.onclick = null; };
}
