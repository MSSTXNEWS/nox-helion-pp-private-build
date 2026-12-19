/* NOX · реестр лицензий vendor (src/licenses/registry.json, генерируется tools/gen_licenses.py). Только факты из файлов лицензий;
   «не найдено» показывается как есть. Решение владельца 02.12/19.12: GPL/AGPL/NC допустимы — такие записи с пометкой «принято». */
import { esc } from '../lib/db.js';
export const summarizeLicenses = (items) => {
  const by = {}; let missing = 0;
  for (const x of items || []) { const k = (x.spdx || []).join('+') || 'не найдено'; by[k] = (by[k] || 0) + 1; if ((x.spdx || []).includes('не найдено')) missing++; }
  return { total: (items || []).length, missing, by };
};
export function mountLicenses(host, { signal } = {}) {
  const d = document.createElement('details'); d.className = 'panel'; d.innerHTML = '<summary>Лицензии встроенных библиотек</summary><div class="lic-b" role="status">загрузка…</div>';
  host.append(d); let done = false;
  d.addEventListener('toggle', async () => {
    if (!d.open || done) return; done = true; const b = d.querySelector('.lic-b');
    try {
      const j = await (await fetch(new URL('./registry.json', import.meta.url), { signal })).json(), s = summarizeLicenses(j.items);
      b.removeAttribute('role');
      b.innerHTML = `<p class="dim">Записей: ${s.total}; без файла лицензии: ${s.missing}. Лицензия определена по тексту файла, не выдумана.</p><table class="gx-tbl"><thead><tr><th scope="col">Библиотека</th><th scope="col">Лицензия</th><th scope="col">Статус</th></tr></thead><tbody>${j.items.map((x) => `<tr><td>${esc(x.path)}</td><td>${esc(x.spdx.join(', '))}</td><td>${esc(x.accepted || x.status)}</td></tr>`).join('')}</tbody></table>`;
    } catch { b.textContent = 'Реестр не загрузился'; done = false; }
  }, { signal });
  return () => d.remove();
}
