/* Честная страница-заглушка по шаблону T1–T8: показывает, что сюда переносится (ID из пакета), и статус HOLD. Не имитирует данные. */
import { TEMPLATES } from '../routes.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export function mount(el, { route }) {
  el.innerHTML = `<div class="page" role="region" aria-labelledby="holdH"><div class="page-h"><h1 id="holdH">${esc(route.title)}</h1>
    <nox-state status="HOLD" reason="раздел ещё не перенесён в новую оболочку (очередь проверяющего/страничного исполнителя)" source="BUILD_LOG.md"></nox-state></div>
    <div class="panel"><p class="hold-note" role="status"><b>HOLD.</b> Раздел входит в переделку и ещё не собран. Здесь не показываются выдуманные данные.</p>
      <dl style="display:grid;grid-template-columns:max-content 1fr;gap:6px 18px;margin:12px 0 0">
        <dt class="dim">Шаблон</dt><dd style="margin:0">${route.tpl} — ${TEMPLATES[route.tpl] || ''}</dd>
        <dt class="dim">Функции пакета</dt><dd style="margin:0" class="mono">${esc(route.pkg || '—')}</dd>
        <dt class="dim">Что берём готовым</dt><dd style="margin:0">${esc(route.next || 'см. NOX_WEB_REBUILD_PACKAGE.md §3')}</dd>
        <dt class="dim">Был в старой сборке</dt><dd style="margin:0" class="mono">web_unify/webroot/*.html (прямая ссылка остаётся)</dd></dl></div></div>`;
}
