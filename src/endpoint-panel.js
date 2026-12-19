/* Панель действий, зависящих от серверного эндпоинта K1: кнопка → реальный запрос; не LIVE → честный HOLD с причиной (никакого «успеха» без ответа).
   items: [{ id, label, url, method?, body?, render?(data) → строка }]. */
import { call } from './api.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export function mountEndpointPanel(host, { title, items }) {
  host.innerHTML = `<section class="panel ep" aria-label="${esc(title)}"><h2 class="nx-il-font-size-16px">${esc(title)}</h2><div class="ly-bar">${items.map((i) => `<button type="button" class="ly-t" data-id="${esc(i.id)}">${esc(i.label)}</button>`).join('')}</div><p class="dim ep-m" role="status" aria-live="polite">Статус: не запрашивалось</p></section>`;
  const m = host.querySelector('.ep-m'), ac = new AbortController();
  host.addEventListener('click', async (e) => {
    const b = e.target.closest('[data-id]'); if (!b) return; const it = items.find((x) => x.id === b.dataset.id); if (!it) return;
    m.textContent = 'Запрос…'; const r = await call(it.url, { method: it.method || 'GET', body: it.body, timeout: 8000 });
    m.textContent = r.cls.status === 'LIVE' ? (it.render ? it.render(r.data) : 'Ответ получен') : `HOLD: ${it.label} — ${r.cls.reason || r.cls.status} (${it.url})`;
  }, { signal: ac.signal });
  return () => ac.abort();
}
