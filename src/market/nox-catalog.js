/* Каталог маркета из РЕАЛЬНОГО реестра разделов NOX (src/routes.js). Ничего не выдумано: каждый элемент — существующий раздел,
   кнопка «Открыть» ведёт в его маршрут. Рейтингов, установок, цен, отзывов нет. Сторонних приложений нет (решение §10.3 ТЗ маркета). */
import { ROUTES } from '../routes.js';
import { ECOSYSTEM, groupOf } from './ecosystem.js';
const GENRE = { media: 'Медиа', work: 'Работа', chat: 'Общение', data: 'Данные и память', system: 'Система', settings: 'Оформление' };
const hue = (id) => { let h = 0; for (const c of id) h = (h * 31 + c.charCodeAt(0)) % 360; return h; };
export function noxCatalog() {
  const items = ROUTES.filter((r) => r.page && r.id !== 'home' && r.id !== 'market' && !r.alias && r.area !== 'logo')
    .map((r) => ({ id: r.id, name: r.title, genre: groupOf(r.id)?.title || GENRE[r.cue] || 'Модули NOX', status: 'module', page: r.page, hue: hue(r.id), icon: r.icon, desc: 'Раздел NOX «' + r.label + '». Откройте, чтобы перейти.', badges: [], href: '#/' + r.id }));
  const by = (id) => items.find((a) => a.id === id);
  const hero = ['chat', 'cinema', 'consilium'].map(by).filter(Boolean).map((a) => ({ id: 'h-' + a.id, title: a.name, text: a.desc, hue: a.hue, appId: a.id }));
  return {
    hero,
    chips: ['Все', ...new Set(items.map((a) => a.genre))],
    shelves: [...ECOSYSTEM.map((g) => ({ id: g.id, title: g.title, items: g.ids.map(by).filter(Boolean) })), { id: 'other', title: 'Модули NOX', items: items.filter((a) => !groupOf(a.id)) }].filter((s) => s.items.length),
    collections: [], feed: []
  };
}
