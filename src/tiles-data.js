/* H8 · адаптер данных плиток <nox-market>.
   Источник: src/market/nox-catalog.js → noxCatalog() (реальный реестр src/routes.js, ROUTES).
   Поставщик по умолчанию в market.js: this.provider ||= { load: async () => noxCatalog() }.
   Модуль не импортирует проект (чтобы лежать вне дерева): каталог передаётся аргументом.
   Нет данных ≠ 0: поля без источника = null и помечены state.
   OWNER_DECISION: price / image / badge — данных в проекте нет (см. RESULT.md). */

/* Схема плитки. Поля price/image/badge = null, пока владелец не даст источник. */
export const TILE_SCHEMA = Object.freeze({
  id: 'string',        // = item.id (маршрут раздела)
  title: 'string',     // = item.name (r.title из ROUTES)
  subtitle: 'string',  // = item.genre (категория из GENRE)
  price: 'null',       // OWNER_DECISION: нет источника (в каталоге цен нет, решение владельца — не показывать)
  image: 'null',       // OWNER_DECISION: нет источника; плитка показывает иконку item.icon (Tabler-имя из ROUTES)
  icon: 'string|null', // = item.icon (реальный источник визуала сегодня)
  badge: 'null',       // OWNER_DECISION: item.badges в реальном каталоге всегда []
  href: 'string',      // = item.href ('#/' + id) — реальный маршрут раздела
  hue: 'number',       // = item.hue (детерминированный от id)
  state: 'string'      // 'ok' | 'no-data' — для скелетона/плейсхолдера
});

/* Текст состояния «нет данных» для UI (не выдуманное значение). */
export const NO_DATA_LABEL = 'Нет данных';

/* Одна запись каталога → плитка по схеме (поля схемы + поля, которые market.js читает сегодня:
   name/genre/desc/status/badges/hue/icon/href). Мок-записи отбрасываются. */
export function toTile(item) {
  if (!item || item.mock === true || item.status === 'mock') return null;
  const icon = typeof item.icon === 'string' && item.icon ? item.icon : null;
  const href = typeof item.href === 'string' && item.href ? item.href : '#/' + item.id;
  const hue = Number.isFinite(item.hue) ? item.hue : 220;
  const title = String(item.name ?? '');
  const subtitle = String(item.genre ?? '');
  return {
    id: String(item.id),
    title,
    subtitle,
    price: null,
    image: null,
    icon,
    badge: null,
    href,
    hue,
    state: icon ? 'ok' : 'no-data',
    // поля совместимости с market.js (его текущий контракт):
    name: title,
    genre: subtitle,
    status: item.status ?? 'module',
    desc: item.desc ?? null,
    badges: [],
    moderation: item.moderation
  };
}

/* Каталог целиком (результат noxCatalog()) → { hero, chips, shelves, collections, feed }.
   Полки/категории берутся из каталога как есть; shelves[].items — плитки по схеме. */
export function toTilesCatalog(catalog) {
  const shelves = (catalog?.shelves || []).map((s) => ({
    id: s.id,
    title: s.title,
    items: (s.items || []).map(toTile).filter(Boolean)
  }));
  const hero = (catalog?.hero || []).map((h) => ({
    id: h.id,
    title: h.title,
    text: h.text,
    hue: Number.isFinite(h.hue) ? h.hue : 220,
    appId: h.appId,
    href: '#/' + h.appId,
    image: null,           // OWNER_DECISION: нет источника обложки
    state: 'ok'
  }));
  return {
    hero,
    chips: [...(catalog?.chips || [])],
    shelves,
    collections: [],       // в реальном каталоге пусто (нет источника)
    feed: []               // в реальном каталоге пусто (нет источника)
  };
}

/* Провайдер для <nox-market>: provider.load(signal) → данные в формате market.js.
   Передайте функцию, которая возвращает noxCatalog() (сам проект импортирует её).
   Пример в проекте: provider = { load: async () => toTilesCatalog(noxCatalog()) }.
   market.js при этом читает только поля, которые он сегодня использует (name/genre/icon/href/hue). */
export function tilesProvider(getCatalog) {
  return {
    async load(signal) {
      if (signal?.aborted) throw new DOMException('Aborted', 'AbortError');
      const catalog = await getCatalog();
      return toTilesCatalog(catalog);
    }
  };
}
