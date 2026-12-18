/* ПРЕДЛОЖЕНИЕ (не подключено по умолчанию): провайдер каталога по HTTP. Эндпоинт /api/market/catalog НЕ существует — нужно решение владельца
   и правка server/api.js (запрещено без слова владельца). Нет ответа → бросаем ошибку, UI покажет «ошибка/нет данных», а не подделку. */
export function httpProvider(url = '/api/market/catalog') {
  return { async load(signal) { const r = await fetch(url, { signal, credentials: 'same-origin' }); if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); } };
}
