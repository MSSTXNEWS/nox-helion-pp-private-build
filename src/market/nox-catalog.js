/* Каталог маркета из РЕАЛЬНОГО реестра разделов NOX (src/routes.js). Ничего не выдумано: каждый элемент — существующий раздел,
   кнопка «Открыть» ведёт в его маршрут. Рейтингов, установок, цен, отзывов нет. Сторонних приложений нет (решение §10.3 ТЗ маркета). */
import { ROUTES } from '../routes.js';
const GENRE = { media: 'Медиа', work: 'Работа', chat: 'Общение', data: 'Данные и память', system: 'Система', settings: 'Оформление' };
const SHELVES = [
  ['studios', 'Студии и медиа', ['Медиа', 'Оформление']],
  ['work', 'Для работы', ['Работа', 'Общение']],
  ['data', 'Данные и память', ['Данные и память']],
  ['system', 'Система', ['Система']]
];
const hue = (id) => { let h = 0; for (const c of id) h = (h * 31 + c.charCodeAt(0)) % 360; return h; };
export function noxCatalog() {
  const items = ROUTES.filter((r) => r.page && r.id !== 'home' && r.id !== 'market' && r.area !== 'logo')
    .map((r) => ({ id: r.id, name: r.title, genre: GENRE[r.cue] || 'Модули NOX', status: 'module', hue: hue(r.id), icon: r.icon, desc: 'Раздел NOX «' + r.label + '». Откройте, чтобы перейти.', badges: [], href: '#/' + r.id }));
  const by = (id) => items.find((a) => a.id === id);
  const hero = ['chat', 'scene', 'consilium'].map(by).filter(Boolean).map((a) => ({ id: 'h-' + a.id, title: a.name, text: a.desc, hue: a.hue, appId: a.id }));
  return {
    hero,
    chips: ['Все', ...new Set(items.map((a) => a.genre))],
    shelves: SHELVES.map(([id, title, g]) => ({ id, title, items: items.filter((a) => g.includes(a.genre)) })),
    collections: [], feed: []
  };
}
