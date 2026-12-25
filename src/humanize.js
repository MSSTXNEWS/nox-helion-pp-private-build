/* NOX · человеческие статусы: убирает из ВИДИМОГО текста жаргон (HOLD/404/GET /v7/...), техподробности остаются в tooltip/«Для администратора». */
export const STATUS_RU = { LIVE: 'Работает', HOLD: 'Нет связи', OFFLINE: 'Нет связи', FAIL: 'Ошибка', NA: 'Нет данных' };
export const statusRu = (s) => STATUS_RU[s] || s;
export function human(t) {
  return String(t ?? '')
    .replace(/\b(?:GET|POST|PUT|DELETE)\s+\/[^\s,;)«»"']*/g, 'серверный запрос')
    .replace(/\/(?:v7|api|memory|presence|voice|planner|council)\/[^\s,;)«»"']*/g, 'серверный запрос')
    .replace(/\bэндпоинт\w*/gi, 'серверная функция')
    .replace(/\s*\((?:код\s*)?(?:404|405|501|503)\)/g, '')
    .replace(/\bHOLD\b[:.]?\s*/g, '')
    .replace(/бэкенд/gi, 'сервер')
    .replace(/\s{2,}/g, ' ').trim();
}
