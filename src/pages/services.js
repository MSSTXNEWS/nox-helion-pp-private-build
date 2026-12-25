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
export function mount(el) {
  el.innerHTML = `<div class="page svc"><div class="page-h"><h1>Сервисы Release 2</h1><span class="dim mono">5 разделов · FUTURE / HOLD · без имитаций</span></div>
    <div class="svc-g">${S.map(([t, ic, d, c]) => `<article class="panel svc-t"><div class="svc-h">${icon(ic, 20)}<h2>${esc(t)}</h2><span class="svc-st" title="Раздел ещё не реализован">FUTURE</span></div><p>${esc(d)}</p><p class="dim"><b>Условие снятия HOLD:</b> ${esc(c)}</p></article>`).join('')}</div>
    <p class="dim">Это план, а не работающие функции: результаты и данные здесь не показываются, пока раздел не подключён. Работающие инструменты — в <a href="#/studios">Студиях</a>.</p></div>`;
}
