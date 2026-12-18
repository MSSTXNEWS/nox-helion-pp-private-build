/* МАКЕТНЫЕ данные витрины. Не реальные приложения: все записи mock:true и подписаны «Приложение N». Для разработки/приёмки вёрстки.
   Реальный провайдер: см. provider-http.js (предложение, сервер/api.js не трогаем). Рейтингов/установок/цен нет намеренно. Состав витрины: модули NOX и мини-аппы; сторонние приложения не обещаем. */
const GENRES = ['Модули NOX', 'Мини-аппы', 'Медиа', 'Инструменты'];
let n = 0;
const app = (g) => { n++; return { id: 'mock-' + n, name: 'Приложение ' + n, genre: GENRES[g % GENRES.length], status: 'mock', hue: (n * 47) % 360, mock: true, badges: n % 5 === 0 ? ['Выбор редакции'] : [], desc: 'Макетная плитка для проверки вёрстки. Реальных данных нет.' }; };
const many = (c) => Array.from({ length: c }, (_, i) => app(i));
export function mockCatalog() {
  n = 0;
  return {
    mock: true,
    hero: [1, 2, 3].map((i) => ({ id: 'h' + i, title: 'Витрина ' + i + ' (макет)', text: 'Крупная карточка карусели. Здесь будет подборка недели.', hue: i * 90, appId: 'mock-' + i, mock: true })),
    chips: ['Все', ...GENRES],
    shelves: [
      { id: 'finds', title: 'Избранные находки', items: many(10) },
      { id: 'core', title: 'Основные приложения', items: many(10) },
      { id: 'work', title: 'Для продуктивной работы', items: many(10) },
      { id: 'create', title: 'Для творчества', items: many(10) }
    ],
    collections: [{ id: 'c1', title: 'Начало работы (макет)', hue: 210 }, { id: 'c2', title: 'Выбор редакции (макет)', hue: 40 }, { id: 'c3', title: 'Новое за неделю (макет)', hue: 300 }],
    feed: Array.from({ length: 40 }, (_, i) => ({ id: 'f' + i, title: 'Запись ленты ' + (i + 1) + ' (макет)', text: 'Обновление приложения или подборка. Макетный текст без выдуманных фактов.', hue: (i * 31) % 360, mock: true }))
  };
}
