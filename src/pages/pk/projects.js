/* NOX · Проекты: таблица (Tabulator) со спарклайном прогресса в строке (uPlot) и календарь этапов (FullCalendar).
   Этапы — те же, что у диаграммы Ганта (localStorage nox.gantt); вводит владелец. */
import { css, esc, HI } from './pk.js';
import uPlot from '../../../vendor/uplot/uPlot.esm.js';
import { TabulatorFull } from '../../../vendor/tabulator/tabulator_esm.min.js';
import { loadScript } from '../../lib/db.js';

const stages = () => { try { return JSON.parse(localStorage.getItem('nox.gantt')) || []; } catch { return []; } };
const addDay = (s) => new Date(Date.parse(s) + 864e5).toISOString().slice(0, 10);
let live = null;
export function drop() { live?.(); live = null; }
export async function mount(host, ps, threads) {
  drop(); css('projects');
  if (!document.getElementById('tabu-css')) { const l = document.createElement('link'); l.id = 'tabu-css'; l.rel = 'stylesheet'; l.href = new URL('../../../vendor/tabulator/tabulator_midnight.min.css', import.meta.url).href; document.head.prepend(l); }
  const box = document.createElement('div'); box.className = 'pk-prj';
  box.innerHTML = '<section class="panel"><h2>Таблица проектов</h2><div class="pk-prj-t"></div></section><section class="panel"><h2>Календарь этапов</h2><div class="pk-prj-c"></div></section>';
  host.append(box);
  const sparks = [];
  const spark = (cell) => { const v = cell.getValue(); if (!v.length) return '<span class="pk-dim">этапов нет</span>';
    const n = document.createElement('div'); cell.getElement().title = v.map((x) => x + '%').join(' · ');
    cell.getTable(); setTimeout(() => { if (!n.isConnected) return; const data = v.length > 1 ? v : [v[0], v[0]];
      sparks.push(new uPlot({ width: 120, height: 26, legend: { show: false }, cursor: { show: false }, axes: [{ show: false }, { show: false }], scales: { x: { time: false }, y: { range: [0, 100] } }, series: [{}, { stroke: HI, width: 2, fill: 'rgba(224,160,74,.22)', points: { show: false } }] }, [data.map((_, i) => i), data], n)); });
    return n; };
  const rows = () => { const S = stages(); return ps.map((p) => { const s = S.filter((x) => x.project === p.name).sort((a, b) => a.start.localeCompare(b.start)); return { id: p.id, name: p.name, n: s.length, progress: s.map((x) => x.progress || 0), dialogs: threads.filter((t) => t.project === p.name).length, files: (p.files || []).length }; }); };
  const table = new TabulatorFull(box.querySelector('.pk-prj-t'), { data: rows(), layout: 'fitColumns', placeholder: 'Нет данных', index: 'id', columns: [
    { title: 'Проект', field: 'name', widthGrow: 2, formatter: 'plaintext', minWidth: 140 }, { title: 'Этапы', field: 'n', width: 80 }, { title: 'Прогресс', field: 'progress', width: 150, headerSort: false, formatter: spark },
    { title: 'Диалоги', field: 'dialogs', width: 90 }, { title: 'Файлы', field: 'files', width: 80 }] });
  table.on('rowClick', (_e, row) => host.querySelector(`[data-open="${CSS.escape(row.getData().id)}"]`)?.click());
  await loadScript('./vendor/fullcalendar/index.global.min.js'); if (!box.isConnected) return table.destroy();
  const events = () => stages().filter((s) => ps.some((p) => p.name === s.project)).map((s) => ({ title: `${s.project}: ${s.name}`, start: s.start, end: addDay(s.end), allDay: true }));
  const cal = new window.FullCalendar.Calendar(box.querySelector('.pk-prj-c'), { initialView: 'dayGridMonth', locale: 'ru', firstDay: 1, height: 420, headerToolbar: { left: 'prev,next today', right: 'title' }, buttonText: { today: 'Сегодня' }, dayHeaderFormat: { weekday: 'short' }, events: events() });
  cal.render();
  const sync = () => setTimeout(() => { if (!box.isConnected) return; sparks.splice(0).forEach((u) => u.destroy()); table.replaceData(rows()); cal.removeAllEvents(); events().forEach((e) => cal.addEvent(e)); }, 60);
  host.closest('.cb')?.addEventListener('click', sync);
  live = () => { host.closest('.cb')?.removeEventListener('click', sync); sparks.splice(0).forEach((u) => u.destroy()); cal.destroy(); table.destroy(); };
}
