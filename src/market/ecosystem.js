/* Экосистема NOX: сервисы VK-экосистемы → «органы» NOX (по NOX_ECOSYSTEM_FEATURES_TOP30 / TOP100 и реестру ROUTES).
   Каждая плитка — ярлык сервиса: иконка, название, статус (если источник отдаёт), переход. Цен и торговых бейджей нет: это не магазин.
   Состав групп — только существующие маршруты (проверяется в nox-catalog по ROUTES); счётчиков/статусов без источника нет. */
export const ECOSYSTEM = Object.freeze([
  { id: 'comm',  title: 'Общение',               vk: 'VK Мессенджер / MAX', ids: ['chat', 'voice', 'consilium', 'advisors'] },
  { id: 'media', title: 'Видео, музыка, фото',   vk: 'VK Видео / Клипы / Музыка', ids: ['cinema', 'music', 'photo', 'layers', 'flow', 'vedit', 'books'] },
  { id: 'feed',  title: 'Лента и события',       vk: 'VK Лента / Новости', ids: ['events', 'journal', 'history', 'favorites', 'search'] },
  { id: 'mini',  title: 'Студии и мини-приложения', vk: 'VK Mini Apps', ids: ['studio', 'draw', 'code', 'editor', 'notes', 'board', 'widgets', 'tools', 'docs', 'projects', 'constructor'] },
  { id: 'id',    title: 'Профиль и память',      vk: 'VK ID / Облако', ids: ['me', 'persona', 'memory', 'brain', 'settings', 'security'] },
  { id: 'sys',   title: 'Система',               vk: 'Сервисы платформы', ids: ['status', 'hw', 'dispatcher', 'training', 'downloads', 'install', 'system', 'pc', 'evidence', 'release', 'ai', 'world', 'scene', 'effects', 'atlas'] }
]);
export const groupOf = (routeId) => ECOSYSTEM.find((g) => g.ids.includes(routeId)) || null;
