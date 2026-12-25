/* W8-72: текстовое зеркало графика ECharts — те же числа таблицей (<details>), figure-роль и aria-label. Только из опций самого графика, без добавленных данных. */
const e = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export function mirrorRows(opt) {
  const S = [].concat(opt.series || []), rows = [], ax = [].concat(opt.xAxis || []).find((a) => a?.data)?.data;
  S.forEach((s) => { const d = s.data || []; if (opt.radar?.indicator && d[0]?.value) opt.radar.indicator.forEach((ind, i) => rows.push([s.name || d[0].name || 'ряд', ind.name, d[0].value[i]]));
    else d.forEach((v, i) => { const val = v && typeof v === 'object' && !Array.isArray(v) ? v.value : v; rows.push([s.name || 'ряд', v?.name ?? ax?.[i] ?? i + 1, Array.isArray(val) ? val.join(' / ') : val]); }); });
  return rows;
}
export function mirror(box, opt, title = 'График') {
  const r = mirrorRows(opt); box.setAttribute('role', 'figure'); box.setAttribute('aria-label', `${title}: ${r.length} значений, таблица ниже`);
  box.querySelector('.p1b-mir')?.remove();
  box.insertAdjacentHTML('beforeend', `<details class="p1b-mir small"><summary>Данные графика (текстом)</summary>${r.length ? `<table class="table table-sm"><thead><tr><th scope="col">Ряд</th><th scope="col">Точка</th><th scope="col">Значение</th></tr></thead><tbody>${r.slice(0, 80).map((x) => `<tr><td>${e(x[0])}</td><td>${e(x[1])}</td><td>${e(x[2] ?? 'н/д')}</td></tr>`).join('')}</tbody></table>` : '<p>н/д — у графика нет значений.</p>'}</details>`);
}
