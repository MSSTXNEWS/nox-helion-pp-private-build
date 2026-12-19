/* DSN-215 · Приватный контур: метка LOCAL_ONLY / ВНЕШНИЙ и индикатор AIRGAP.
   Fail-closed: статус по умолчанию «неизвестно», а не «безопасно».
   БЛОКЕР: формат метки scope и эндпоинт AIRGAP на :8200 в каноне не определены («уточнить», DSN-215).
   Пока source не назначен — показывается «неизвестно» и HOLD. Ничего не угадываем из имени поля. */
import { call, STATUS } from './api.js';

export const SCOPE = Object.freeze({ LOCAL_ONLY: 'LOCAL_ONLY', PUBLIC: 'PUBLIC' });

export const SCOPE_TEXT = Object.freeze({
  LOCAL_ONLY: 'LOCAL',
  EXTERNAL: 'ВНЕШНИЙ',
  UNKNOWN: 'неизвестно',
});

/** Бейдж для сообщения/вложения. Всё, что не равно явному PUBLIC, — «неизвестно» (не «локально» и не «внешний»). */
export function scopeBadge(scope) {
  if (scope === SCOPE.LOCAL_ONLY) return SCOPE_TEXT.LOCAL_ONLY;
  if (scope === SCOPE.PUBLIC) return SCOPE_TEXT.EXTERNAL;
  return SCOPE_TEXT.UNKNOWN;
}

/** Внешний вызов разрешён только при явном PUBLIC. Ложное «локально» — самая опасная ошибка. */
export const canCallExternal = (scope) => scope === SCOPE.PUBLIC;

/** Обёртка для внешних запросов: при LOCAL_ONLY или неизвестном scope запрос не уходит. */
export function guardExternal(scope, url, init) {
  if (!canCallExternal(scope)) throw new Error(`заблокировано: scope=${scopeBadge(scope)}, внешний вызов не разрешён`);
  return fetch(url, init);
}

export const AIRGAP_TEXT = Object.freeze({
  ok: 'стена AIRGAP: в норме',
  blocked: 'заблокировано firewall',
  unknown: 'неизвестно',
  offline: 'внешний контур недоступен, всё локально',
  hold: 'статус AIRGAP не подключён (блокер: эндпоинт и формат не определены, уточнить)',
});

/**
 * opts.url   — эндпоинт AIRGAP/scope (null → блокер, показываем «неизвестно»)
 * opts.parse — parse(data) → { airgap: 'ok'|'blocked', scope?: 'LOCAL_ONLY'|'PUBLIC' } | null
 */
export function mountScope(root, opts = {}) {
  root.innerHTML = `
    <span class="ai-scope" data-scope="UNKNOWN"><span class="ai-scope__badge">${SCOPE_TEXT.UNKNOWN}</span></span>
    <span class="ai-airgap" data-airgap="unknown" role="status" aria-live="polite">${AIRGAP_TEXT.hold}</span>`;
  const badge = root.querySelector('.ai-scope__badge'), wrap = root.querySelector('.ai-scope');
  const gate = root.querySelector('.ai-airgap');

  function paintAirgap(key, scope = null) {
    gate.dataset.airgap = key;
    gate.textContent = AIRGAP_TEXT[key];
    const label = scope ? scopeBadge(scope) : SCOPE_TEXT.UNKNOWN;
    badge.textContent = label; wrap.dataset.scope = scope || 'UNKNOWN';
  }

  async function check() {
    if (!opts.url) { paintAirgap('hold'); return; }
    const res = await call(opts.url);
    const cls = res.cls;
    if (cls.status === STATUS.OFFLINE) { paintAirgap('offline'); return; }
    if (cls.status !== STATUS.LIVE) { paintAirgap('unknown'); return; }   // HOLD/FAIL/NA — не «ok»
    const v = opts.parse ? opts.parse(res.data ?? null) : null;
    if (!v) { paintAirgap('unknown'); return; }
    paintAirgap(v.airgap === 'blocked' ? 'blocked' : v.airgap === 'ok' ? 'ok' : 'unknown', v.scope ?? null);
  }

  check();
  return { refresh: check, destroy() { root.innerHTML = ''; } };
}
