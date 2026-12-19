/* DSN-204 · Индикация модерации (вход и выход).
   Модерация всегда включена (канон: строка 6689, раздел P-в). Здесь нет переключателя и нет обхода.
   БЛОКЕР: эндпоинта статуса модерации в api.js и каноне нет (SEC-003, «уточнить»).
   Пока url не назначен — карточка показывает HOLD и блокирует отправку. Зелёная метка — только при LIVE + подтверждении parse(). */
import { call, STATUS } from './api.js';

export const MOD_VIEW = Object.freeze({
  CHECKED: 'checked',     // сервер подтвердил вход и выход
  REFUSED: 'refused',     // отказ модерации: причина, без кнопки обхода
  UNAVAILABLE: 'unavailable', // проверка недоступна — отправка остановлена
  LOADING: 'loading',     // проверяется
  OFFLINE: 'offline',     // проверка возможна только на сервере
  NO_ENDPOINT: 'no_endpoint', // блокер: url не назначен
});

export const MOD_TEXT = Object.freeze({
  checked: 'проверено модерацией: вход и выход',
  refused: 'Сообщение не прошло модерацию',
  unavailable: 'проверка недоступна, отправка остановлена',
  loading: 'проверяется…',
  offline: 'проверка возможна только на сервере',
  no_endpoint: 'статус модерации не подключён (блокер: эндпоинт не назначен, уточнить)',
});

/** Отправка разрешена только при подтверждённой проверке. */
export const canSend = (view) => view === MOD_VIEW.CHECKED;

/**
 * Перевод результата call() + парсера ответа в вид карточки.
 * parse(data) → { verdict: 'passed' | 'refused', reason? } | null — схему задаёт владелец/бэкенд, здесь не выдумывается.
 */
export function reduceModeration(res, parse) {
  const cls = res.cls; // res — результат call() из api.js: { cls, data, … }
  if (cls.status === STATUS.OFFLINE) return { view: MOD_VIEW.OFFLINE, reason: cls.reason };
  if (cls.status === STATUS.HOLD) return { view: MOD_VIEW.UNAVAILABLE, reason: cls.reason };
  if (cls.status === STATUS.FAIL || cls.status === STATUS.NA) return { view: MOD_VIEW.UNAVAILABLE, reason: cls.reason || 'нет данных проверки' };
  // LIVE: показываем «проверено» только если парсер прочитал подтверждение
  const v = parse ? parse(res.data ?? null) : null;
  if (v?.verdict === 'passed') return { view: MOD_VIEW.CHECKED, reason: '' };
  if (v?.verdict === 'refused') return { view: MOD_VIEW.REFUSED, reason: String(v.reason || 'причина не передана') };
  return { view: MOD_VIEW.UNAVAILABLE, reason: 'ответ не содержит подтверждённого вердикта' };
}

/**
 * opts.url   — эндпоинт статуса модерации (null → блокер)
 * opts.parse — парсер ответа (см. reduceModeration)
 * opts.onAppeal(reason) — «что можно изменить»: открывает подсказку по переформулировке; обхода нет
 */
export function mountModeration(root, opts = {}) {
  root.innerHTML = `
    <div class="ai-mod" data-view="${MOD_VIEW.LOADING}" role="status" aria-live="polite">
      <span class="ai-mod__text"></span>
      <div class="ai-mod__refusal" hidden>
        <p class="ai-mod__reason"></p>
        <button type="button" class="ai-mod__appeal">что можно изменить</button>
      </div>
    </div>`;
  const box = root.querySelector('.ai-mod'), text = root.querySelector('.ai-mod__text');
  const refusal = root.querySelector('.ai-mod__refusal'), reasonEl = root.querySelector('.ai-mod__reason');
  const appeal = root.querySelector('.ai-mod__appeal');
  appeal.addEventListener('click', () => opts.onAppeal?.(reasonEl.textContent));

  let timer = null, alive = true;
  function paint(view, reason = '') {
    box.dataset.view = view;
    text.textContent = MOD_TEXT[view];
    refusal.hidden = view !== MOD_VIEW.REFUSED;
    reasonEl.textContent = reason;
    root.dispatchEvent(new CustomEvent('moderation-state', { detail: { view, canSend: canSend(view) } }));
  }

  async function check() {
    if (!opts.url) { paint(MOD_VIEW.NO_ENDPOINT); return; }
    paint(MOD_VIEW.LOADING);
    const res = await call(opts.url);
    if (!alive) return;
    const r = reduceModeration(res, opts.parse);
    paint(r.view, r.reason);
  }

  check();
  if (opts.url && opts.pollMs) timer = setInterval(check, opts.pollMs);
  return {
    refresh: check,
    get canSend() { return canSend(box.dataset.view); },
    destroy() { alive = false; clearInterval(timer); root.innerHTML = ''; },
  };
}
