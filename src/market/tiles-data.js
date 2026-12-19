/* H20 · адаптер данных плиток <nox-market> — плитки = функции, студии и органы NOX.
   Источник: src/market/nox-catalog.js → noxCatalog() (реальный реестр src/routes.js, ROUTES).
   Магазина нет: цен, фото, бейджей и скидок в плитках НЕТ и не будет (решение владельца 19.12).
   Статус берётся только из реального поля маршрута page:
     page — тип страницы, не состояние: «Работает» из него НЕ выводится (только из источника tiles-source.js)
     page === 'hold' → 'hold'    (честная заглушка HOLD)
     иначе           → 'no-data' (поля статуса в каталоге нет → «Нет данных», а не выдуманное «работает»)
   Нет данных ≠ 0: поля без источника = null. */

export const STATUS_LABEL = Object.freeze({
  works: 'Работает',
  hold: 'HOLD: нет эндпоинта',
  'no-data': 'Нет данных'
});

/* Статус из реального поля маршрута. Неизвестное значение → 'no-data'. */
export function toStatus(page) {
  if (page === 'hold') return 'hold';
  return 'no-data';
}

/* Статус из внешнего источника (tiles-source.js): live/hold/no-data из белого списка, иначе null → берём из page. */
export function toStatusFromSource(v) { return v === 'live' ? 'works' : v === 'hold' ? 'hold' : v === 'no-data' ? 'no-data' : null; }

/* Счётчик событий: только конечное целое ≥0 из реального источника (item.events). Иначе null — счётчика нет. */
export function toCount(n) {
  return Number.isInteger(n) && n >= 0 ? n : null;
}

/* Одна запись каталога → плитка. Мок-записи отбрасываются. */
export function toTile(item) {
  if (!item || item.mock === true || item.status === 'mock') return null;
  const icon = typeof item.icon === 'string' && item.icon ? item.icon : null;
  const href = typeof item.href === 'string' && item.href ? item.href : '#/' + item.id;
  const hue = Number.isFinite(item.hue) ? item.hue : 220;
  const title = String(item.name ?? '');
  const genre = String(item.genre ?? '');
  const status = toStatusFromSource(item.state) || toStatus(item.page);
  return {
    id: String(item.id),
    title,
    subtitle: genre,
    icon,                       // Tabler-имя из ROUTES; null → «Нет данных» вместо значка
    href,                       // быстрое действие «Открыть»
    hue,
    status,                     // 'works' | 'hold' | 'no-data'
    events: toCount(item.events), // счётчик событий или null
    state: icon ? 'ok' : 'no-data',
    // поля совместимости с market.js:
    name: title,
    genre,
    desc: item.desc ?? null,
    moderation: item.moderation
  };
}

/* Каталог целиком → { hero, chips, shelves, collections, feed }. Витрины/лента — только из реального каталога. */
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
    href: '#/' + h.appId
  }));
  return {
    hero,
    chips: [...(catalog?.chips || [])],
    shelves,
    collections: [],
    feed: []
  };
}

/* Провайдер для <nox-market>: provider.load(signal) → данные в формате market.js. */
export function tilesProvider(getCatalog) {
  return {
    async load(signal) {
      if (signal?.aborted) throw new DOMException('Aborted', 'AbortError');
      const catalog = await getCatalog();
      return toTilesCatalog(catalog);
    }
  };
}
