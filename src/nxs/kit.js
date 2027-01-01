/* NOX · nxs — таблица (Tabulator) и диаграмма Ганта (frappe-gantt), общие для проектных экранов */
import { h, css, mod, script, nodata } from './core.js';
export async function table(P, box, columns, data, { edit, height } = {}) {
  css('vendor/tabulator/tabulator_midnight.min.css');
  if (!document.getElementById('nxs-tab')) document.head.append(h('style', { id: 'nxs-tab' }, '.nxs .tabulator{background:transparent;border:1px solid #e8a25433;font-size:12px;margin:0}.nxs .tabulator .tabulator-header,.nxs .tabulator .tabulator-header .tabulator-col,.nxs .tabulator .tabulator-header .tabulator-col input,.nxs .tabulator .tabulator-header .tabulator-col select{background:#22160e;color:#e8b878;border-color:#e8a25422}.nxs .tabulator .tabulator-tableholder .tabulator-table{background:transparent;color:#f3e9dc}.nxs .tabulator-row,.nxs .tabulator-row.tabulator-row-even{background:#ffffff06;border-bottom:1px solid #ffffff10;min-height:34px}.nxs .tabulator-row .tabulator-cell{border-color:#ffffff10}.nxs .tabulator-row:hover{background:#e8a25422!important}.nxs .tabulator-placeholder span{color:#b3a28e!important;font-size:12px!important;font-weight:400!important}.nxs .tabulator-cell input,.nxs .tabulator-cell select{color:#fff3df;background:#140d08}.tabulator-edit-list{background:#1a120c!important;color:#f3e9dc!important}'));
  const { TabulatorFull } = await mod('vendor/tabulator/tabulator_esm.min.js'); if (P.dead) return null;
  const el = h('div'); box.append(el);
  const t = new TabulatorFull(el, { data, columns, layout: 'fitColumns', responsiveLayout: 'collapse', placeholder: 'Записей нет', height, maxHeight: height ? undefined : 420 });
  await new Promise((ok) => t.on('tableBuilt', ok));
  if (edit) t.on('cellEdited', (c) => edit(c.getRow().getData()));
  const ro = new ResizeObserver(() => { if (el.offsetWidth) t.redraw(); }); ro.observe(box); P.off(() => { ro.disconnect(); t.destroy(); });
  return t;
}
export const delCol = (fn) => ({ title: '', formatter: () => '<span style="color:#c9a585;cursor:pointer" aria-label="Удалить">×</span>', width: 34, headerSort: false, hozAlign: 'center', cellClick: (_, c) => fn(c.getRow().getData()) });
export async function gantt(P, box, tasks, onDate) {
  css('vendor/gantt/frappe-gantt.css');
  if (!document.getElementById('nxs-gantt')) document.head.append(h('style', { id: 'nxs-gantt' }, '.nxs .gantt-container{--g-bar-color:#8f4a1f;--g-bar-border:#e8a254;--g-progress-color:#c9772f;--g-header-background:#1b120c;--g-row-color:transparent;--g-border-color:#ffffff14;--g-tick-color:#ffffff12;--g-tick-color-thick:#ffffff24;--g-row-border-color:#ffffff10;--g-text-dark:#f3e9dc;--g-text-muted:#c9b8a2;--g-text-light:#fff;--g-actions-background:#2a1b10;--g-handle-color:#f3c77a;--g-weekend-highlight-color:#ffffff08;--g-today-highlight:#f3c77a;--g-popup-actions:#2a1b10;--g-arrow-color:#c98f52;background:transparent}.nxs .gantt .grid-background,.nxs .gantt .grid-row{fill:transparent}.nxs .gantt .bar-label{fill:#fff3df}.nxs .gantt-container .popup-wrapper{background:#1a120c;color:#f3e9dc;border:1px solid #e8a254}.nxs .gantt-container .grid-header,.nxs .gantt-container .upper-header,.nxs .gantt-container .lower-header{background:#1b120c}'));
  await script('vendor/gantt/frappe-gantt.umd.js'); if (P.dead) return;
  if (!tasks.length) { box.replaceChildren(h('p.mut', null, 'Диаграмма появится, когда будет хотя бы одна задача со сроками.')); return; }
  box.replaceChildren(); const el = h('div'); box.append(el);
  try { new window.Gantt(el, tasks.map((t) => ({ ...t })), { view_mode: 'Week', container_height: 140 + tasks.length * 48, language: 'ru', readonly_progress: false, on_date_change: (t, s, e) => onDate?.(t.id, s.toLocaleDateString('sv'), e.toLocaleDateString('sv')) }); } catch (e) { box.replaceChildren(nodata(e.message)); }
}
