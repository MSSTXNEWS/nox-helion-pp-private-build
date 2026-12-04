/* NOX · РЕЗОНАНС — чипы продолжения (follow-up suggestions), redesign round 2.
   Источник 1 (приоритетный, если сервер пришлёт): done.followups | done.suggestions — массив строк либо {text|label}. Контракт ПРЕДЛОЖЕН бэкенду, сейчас сервер его не шлёт.
   Источник 2 (сейчас): локальные подсказки по СТРУКТУРЕ ответа (есть таблица → «график по таблице», нет схемы у длинного ответа → «нарисуй схему» и т. п.).
   Это не ответ модели; в подсказке чипа так и сказано. Ничего не отправляется без клика. */
export function followups(m, kinds = [], done = null) {
  const out = []; const seen = new Set(); const add = (label, text, src = 'local') => { const t = String(text || label).trim(); if (!t || seen.has(t) || out.length >= 4) return; seen.add(t); out.push({ label: String(label).trim().slice(0, 44), text: t, src }); };
  const srv = done && (done.followups || done.suggestions);
  if (Array.isArray(srv)) srv.slice(0, 4).forEach((x) => { const t = typeof x === 'string' ? x : (x && (x.text || x.label)); if (t) add(t.length > 44 ? t.slice(0, 43) + '…' : t, t, 'server'); });
  if (out.length) return out;
  const c = m.content || ''; const len = c.length; const has = (k) => kinds.includes(k);
  if (has('code')) { add('Разбери по шагам', 'Разбери этот код по шагам'); add('Добавь тесты', 'Добавь тесты к этому коду'); }
  if (has('table') && !has('chart')) add('График по таблице', 'Построй график по этой таблице');
  if (len > 500 && !has('diagram') && !has('code')) add('Нарисуй схему', 'Нарисуй схему этого ответа');
  if (has('sources')) add('Проверь источники', 'Проверь, насколько надёжны эти источники');
  if (has('diagram') || has('chart')) add('Опиши словами', 'Опиши эту диаграмму словами, по пунктам');
  if (len > 1400) add('Кратко', 'Сделай краткое резюме в 3 пунктах');
  add('Объясни проще', 'Объясни то же самое проще, на примере');
  add('Приведи пример', 'Приведи конкретный пример');
  add('Что дальше?', 'Что здесь стоит уточнить или проверить дальше?');
  return out;
}
export function followupsHtml(list, esc) {
  if (!list.length) return '';
  return `<div class="fu" role="group" aria-label="Продолжить диалог">${list.map((f, i) => `<button type="button" class="fu-c" style="--i:${i}" data-fu="${i}" aria-keyshortcuts="${i + 1}" title="${f.src === 'server' ? 'Вариант от сервера' : 'Локальная подсказка по структуре ответа (не ответ модели)'}"><span class="fu-t">${esc(f.label)}</span><kbd class="fu-k" aria-hidden="true">${i + 1}</kbd></button>`).join('')}</div>`;
}
