/* H8 · адаптер данных плиток <nox-market>.
   Источник: src/market/nox-catalog.js → noxCatalog() (реальный реестр src/routes.js, ROUTES).
   Поставщик по умолчанию в market.js: this.provider ||= { load: async () => noxCatalog() }.
   Модуль не импортирует проект (чтобы лежать вне дерева): каталог передаётся аргументом.
   Нет данных ≠ 0: поля без источника = null и помечены state.
   Плитки NOX — функции/студии/органы системы, не товары: цен, скидок и торговых фото нет и не будет (решение владельца 19.12). */

/* Схема плитки функции NOX: id, title, subtitle, icon, href, hue, state (+ tileState из источника: live/hold/no-data). Цен/бейджей/фото нет — это не магазин. */
export const TILE_SCHEMA = Object.freeze({
  id: 'string',        // = item.id (маршрут раздела)
  title: 'string',     // = item.name (r.title из ROUTES)
  subtitle: 'string',  // = item.genre (категория из GENRE)
  icon: 'string|null', // = item.icon (реальный источник визуала сегодня)
  href: 'string',      // = item.href ('#/' + id) — реальный маршрут раздела
  hue: 'number',       // = item.hue (детерминированный от id)
  state: 'string'      // 'ok' | 'no-data' — для скелетона/плейсхолдера
});

/* Текст состояния «нет данных» для UI (не выдуманное значение). */
export const NO_DATA_LABEL = 'Нет данных';

/* Состояние функции из реального источника (health/реестр): только из белого списка, иначе null → UI пишет «Раздел NOX». Ничего не выдумывается. */
export const TILE_STATES = Object.freeze({ live: 'Работает', hold: 'HOLD', 'no-data': 'Нет данных' });
export function cleanState(v) { return typeof v === 'string' && Object.hasOwn(TILE_STATES, v) ? v : null; }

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
    icon,
    href,
    hue,
    state: icon ? 'ok' : 'no-data',
    // поля совместимости с market.js (его текущий контракт):
    name: title,
    genre: subtitle,
    status: item.status ?? 'module',
    desc: item.desc ?? null,
    badges: [],
    tileState: cleanState(item.state),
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
