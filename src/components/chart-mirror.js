/* Текстовое зеркало графика: та же таблица и то же aria-описание, что и у графика, из ОДНОГО объекта данных.
   Нельзя показать график без зеркала: и график, и таблица, и описание строятся из normalize(data).
   Значения не выдумываются: нечисловое, пустое или отсутствующее → «н/д» (null). Ничего не интерполируется.

   Формат данных (ровно то, что пришло с сервера/из введённой таблицы):
     {
       title: 'Задержка ответа',          // подпись (строка)
       unit: 'мс',                         // единица (необязательно)
       source: '/v7/state/eval_top',       // откуда данные (необязательно, для зеркала)
       categories: ['10:00', '10:05'],     // подписи по оси X
       series: [{ name: 'p50', values: [120, null] }, { name: 'p95', values: [300, 410] }]
     }

   Экспорт:
     normalize(data)            → нормализованный объект (значения: number | null), список предупреждений
     toEchartsOption(data)      → option для ECharts (null = разрыв линии, не ноль)
     describe(data)             → aria-описание: одна-две строки фактов (мин/макс/последнее, н/д)
     buildTable(data, doc?)     → <table> с подписью, для вставки в DOM
     attachMirror(chartEl, data, doc?) → ставит aria-describedby на график и возвращает элемент описания
     <nox-chart-mirror>         → элемент: свойство .data = {...}, рисует описание + таблицу в <details> */

const isFiniteNum = (x) => typeof x === 'number' && Number.isFinite(x);
const toNum = (x) => {
  if (isFiniteNum(x)) return x;
  if (typeof x === 'string' && x.trim() !== '') { const n = Number(x.replace(',', '.')); return Number.isFinite(n) ? n : null; }
  return null;
};
const fmt = (v, unit) => (v === null ? 'н/д' : (Number.isInteger(v) ? String(v) : String(Math.round(v * 1000) / 1000)) + (unit ? ' ' + unit : ''));

/** Приводит данные к единой форме. Длины рядов выравниваются по categories; лишнее обрезается, нехватка → null (н/д). */
export function normalize(data) {
  const warnings = [];
  const d = data && typeof data === 'object' ? data : {};
  const categories = Array.isArray(d.categories) ? d.categories.map((c) => String(c ?? '')) : [];
  if (!Array.isArray(d.categories)) warnings.push('categories не массив: точек нет');
  const rawSeries = Array.isArray(d.series) ? d.series : [];
  if (!Array.isArray(d.series)) warnings.push('series не массив: рядов нет');
  const series = rawSeries.map((s, i) => {
    const src = s && typeof s === 'object' ? s : {};
    const vals = Array.isArray(src.values) ? src.values : [];
    if (vals.length !== categories.length) warnings.push(`ряд «${src.name ?? i}»: ${vals.length} значений при ${categories.length} категориях`);
    const values = categories.map((_, k) => toNum(vals[k]));
    return { name: String(src.name ?? 'ряд ' + (i + 1)), values };
  });
  const missing = series.reduce((n, s) => n + s.values.filter((v) => v === null).length, 0);
  return {
    title: String(d.title ?? 'График'), unit: d.unit ? String(d.unit) : '', source: d.source ? String(d.source) : '',
    categories, series, missing, warnings
  };
}

/** Опция ECharts из той же нормализованной формы. */
export function toEchartsOption(data) {
  const n = normalize(data);
  return {
    title: { text: n.title, left: 'center', textStyle: { fontSize: 13 } },
    tooltip: { trigger: 'axis', valueFormatter: (v) => fmt(v === undefined || v === null ? null : v, n.unit) },
    legend: { bottom: 0, data: n.series.map((s) => s.name) },
    grid: { left: 48, right: 16, top: 40, bottom: 40, containLabel: true },
    xAxis: { type: 'category', data: n.categories },
    yAxis: { type: 'value', name: n.unit, scale: false },
    series: n.series.map((s) => ({ name: s.name, type: 'line', data: s.values, connectNulls: false, showSymbol: n.categories.length < 60 }))
  };
}

/** Одно-два предложения фактов из тех же данных. Без оценок и без интерпретации. */
export function describe(data) {
  const n = normalize(data);
  const pts = n.categories.length;
  if (!pts || !n.series.length) return `${n.title}: данных нет (н/д). График не рисуется.`;
  const parts = n.series.map((s) => {
    const known = s.values.map((v, k) => ({ v, k })).filter((x) => x.v !== null);
    if (!known.length) return `«${s.name}»: н/д во всех точках`;
    const min = Math.min(...known.map((x) => x.v)), max = Math.max(...known.map((x) => x.v));
    const last = known[known.length - 1];
    return `«${s.name}»: мин ${fmt(min, n.unit)}, макс ${fmt(max, n.unit)}, последнее ${fmt(last.v, n.unit)} (${n.categories[last.k]})`;
  });
  const miss = n.missing ? `; н/д в ${n.missing} точках` : '';
  const src = n.source ? ` Источник: ${n.source}.` : '';
  return `${n.title}: ${pts} точек, рядов ${n.series.length}. ${parts.join('; ')}${miss}.${src}`;
}

/** <table> с подписью: первая колонка — категория, далее по одной колонке на ряд. */
export function buildTable(data, doc = globalThis.document) {
  const n = normalize(data);
  const t = doc.createElement('table');
  t.className = 'nox-mirror-table';
  const cap = doc.createElement('caption'); cap.textContent = n.title + (n.unit ? ` (${n.unit})` : '');
  t.append(cap);
  const thead = doc.createElement('thead'); const hr = doc.createElement('tr');
  for (const h of ['Категория', ...n.series.map((s) => s.name)]) { const th = doc.createElement('th'); th.scope = 'col'; th.textContent = h; hr.append(th); }
  thead.append(hr); t.append(thead);
  const tb = doc.createElement('tbody');
  n.categories.forEach((c, k) => {
    const tr = doc.createElement('tr');
    const th = doc.createElement('th'); th.scope = 'row'; th.textContent = c; tr.append(th);
    for (const s of n.series) { const td = doc.createElement('td'); td.textContent = fmt(s.values[k], n.unit); if (s.values[k] === null) td.dataset.missing = '1'; tr.append(td); }
    tb.append(tr);
  });
  t.append(tb);
  return t;
}

let mirrorSeq = 0;
/** Ставит график и зеркало в связь: chartEl.setAttribute('aria-describedby', id описания). Возвращает элемент описания. */
export function attachMirror(chartEl, data, doc = globalThis.document) {
  const id = 'nxm' + (++mirrorSeq);
  const el = doc.createElement('p');
  el.id = id; el.className = 'nox-mirror-desc'; el.textContent = describe(data);
  chartEl?.setAttribute?.('aria-describedby', id);
  return el;
}

if (typeof HTMLElement !== 'undefined' && !customElements.get('nox-chart-mirror')) {
  class NoxChartMirror extends HTMLElement {
    #data = null;
    #root = null;
    set data(v) { this.#data = v; this.#paint(); }
    get data() { return this.#data; }
    connectedCallback() { this.#root ??= this.attachShadow({ mode: 'open' }); this.#paint(); }
    #paint() {
      if (!this.#root) return;
      const doc = this.ownerDocument;
      this.#root.innerHTML = '';
      const st = doc.createElement('style');
      st.textContent = `:host{display:block;font:13px/1.4 var(--nox-font-body,sans-serif);color:var(--nox-text,#ddd)}
        p{margin:.25em 0}details{margin-top:.4em}summary{cursor:pointer;color:var(--nox-text-dim,#aaa)}
        table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
        th,td{border-bottom:1px solid var(--nox-line,#333);padding:.25em .5em;text-align:right}
        th[scope=row],th[scope=col]:first-child{text-align:left}
        td[data-missing]{color:var(--nox-text-dim,#8a8a8a)}caption{text-align:left;padding:.25em 0;font-weight:600}`;
      this.#root.append(st);
      if (!this.#data) {
        const p = doc.createElement('p'); p.textContent = 'Данных нет (н/д). График не рисуется.'; this.#root.append(p); return;
      }
      const p = doc.createElement('p'); p.id = 'desc'; p.textContent = describe(this.#data);
      const det = doc.createElement('details'); const sm = doc.createElement('summary'); sm.textContent = 'Таблица данных';
      det.append(sm, buildTable(this.#data, doc));
      this.#root.append(p, det);
      this.setAttribute('role', 'group');
      this.setAttribute('aria-label', describe(this.#data));
    }
  }
  customElements.define('nox-chart-mirror', NoxChartMirror);
}
