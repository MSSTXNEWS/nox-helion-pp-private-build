/* NOX · Инструменты (3.1.6 tools/calculations; 3.4.3 Graphs): всё считается в браузере, на сервер ничего не уходит.
   Калькулятор и конвертер единиц — math.js 15 (Apache-2.0, vendor/mathjs, бандл esbuild; опасные функции выключены по рекомендации автора).
   Графики — ECharts 6 (Apache-2.0, vendor/echarts): столбцы/линия/круг из введённой таблицы, цвета — токены мира, экспорт PNG.
   Пресеты: столбцы/стопка/горизонтально/линия/область/круг/кольцо/радар/точки, несколько рядов, 3 палитры (мир, Okabe–Ito, моно), CSV (Papaparse). HOLD (честно): генерация PPTX/PDF-шаблонов, бренд-ассеты — нет источника/решения. */
import { esc, loadScript } from '../lib/db.js';
import { cssRgb } from '../worlds.js';
import '../components/chart-mirror.js';
let mathP; const getMath = () => (mathP ||= import('../../vendor/mathjs/mathjs.bundle.js').then(({ create, all }) => {
  const m = create(all), ev = m.evaluate.bind(m);
  m.import({ import: () => { throw new Error('import отключён'); }, createUnit: () => { throw new Error('createUnit отключён'); }, evaluate: () => { throw new Error('evaluate отключён'); }, parse: () => { throw new Error('parse отключён'); }, simplify: () => { throw new Error('simplify отключён'); }, derivative: () => { throw new Error('derivative отключён'); } }, { override: true });
  return { m, ev };
}));
const UNITS = [['Длина', 'km', 'mi'], ['Масса', 'kg', 'lb'], ['Температура', 'degC', 'degF'], ['Объём', 'l', 'gal'], ['Скорость', 'km/h', 'mph'], ['Данные', 'GB', 'MiB'], ['Время', 'h', 'min'], ['Энергия', 'kWh', 'J']];
const PRESETS = [['bar', 'Столбцы'], ['stack', 'Стопка'], ['hbar', 'Горизонтально'], ['line', 'Линия'], ['area', 'Область'], ['pie', 'Круг'], ['donut', 'Кольцо'], ['radar', 'Радар'], ['scatter', 'Точки']];
const PALS = [['world', 'Мир'], ['oi', 'Доступная (Okabe–Ito)'], ['mono', 'Моно']];
const OI = ['#0072B2', '#E69F00', '#009E73', '#CC79A7', '#56B4E9', '#D55E00', '#F0E442', '#999999'];
const tok = (v) => { const p = document.createElement('i'); document.body.append(p); p.style.setProperty('color', v); const [r, g, b] = cssRgb(getComputedStyle(p).color); p.remove(); return `rgb(${r * 255 | 0},${g * 255 | 0},${b * 255 | 0})`; };
export async function mount(el) {
  el.innerHTML = `<div class="page"><div class="page-h"><h1>Инструменты</h1><nox-state status="LIVE" reason="считается в этом браузере; на сервер не уходит" source="math.js 15 · ECharts 6"></nox-state></div>
  <wa-tab-group><wa-tab panel="calc">Калькулятор</wa-tab><wa-tab panel="unit">Единицы</wa-tab><wa-tab panel="graph">Графики</wa-tab><wa-tab panel="hold">Шаблоны / бренд</wa-tab>
   <wa-tab-panel name="calc"><section class="panel"><p class="dim">Выражения math.js: <span class="mono">sqrt(2)^3 + 5!</span>, <span class="mono">12.5 km to mi</span>, <span class="mono">det([[1,2],[3,4]])</span>. По одному выражению в строке; переменные сохраняются в сессии (<span class="mono">a = 5</span>).</p>
     <wa-textarea id="tcIn" rows="4" label="Выражения" resize="auto"></wa-textarea><div class="wow-bar"><wa-button id="tcRun" variant="brand">Посчитать</wa-button><wa-button id="tcClr" appearance="outlined">Очистить журнал</wa-button></div>
     <ol id="tcOut" class="mono nx-il-margin-10px-0-0 nx-il-padding-left-20px" aria-live="polite"></ol></section></wa-tab-panel>
   <wa-tab-panel name="unit"><section class="panel"><div class="wow-bar"><div class="tiles" id="tuK" role="group" aria-label="Тип величины"></div></div><div class="wow-bar"><label class="dim">Значение <input id="tuV" type="number" value="1" step="any" aria-label="Значение" class="nx-il-width-120px"></label><label class="dim">из <input id="tuA" aria-label="Из" class="nx-il-width-90px"></label><label class="dim">в <input id="tuB" aria-label="В" class="nx-il-width-90px"></label><wa-button id="tuGo" variant="brand">Конвертировать</wa-button></div>
     <p class="mono nx-il-margin-top-12px" id="tuR" role="status" aria-live="polite"></p></section></wa-tab-panel>
   <wa-tab-panel name="graph"><section class="panel"><p class="dim">Таблица по строке (запятая, «;» или Tab): «подпись;значение» или с заголовком и несколькими рядами «Месяц;Продажи;Расходы». Данные — только ваши, ничего не подставляется.</p>
     <wa-textarea id="tgIn" rows="6" label="Данные" resize="auto"></wa-textarea>
     <div class="wow-bar"><div class="tiles" id="tgT" role="group" aria-label="Пресет графика">${PRESETS.map(([k, n], i) => `<button type="button" class="tile" data-t="${k}" aria-pressed="${i === 0}"><b>${n}</b></button>`).join('')}</div></div>
     <div class="wow-bar"><div class="tiles" id="tgP" role="group" aria-label="Палитра">${PALS.map(([k, n], i) => `<button type="button" class="tile" data-p="${k}" aria-pressed="${i === 0}"><b>${n}</b></button>`).join('')}</div></div>
     <div class="wow-bar"><wa-input id="tgTt" label="Заголовок" placeholder="Заголовок" class="nx-il-min-width-200px"></wa-input><wa-button id="tgCsv" appearance="outlined">Загрузить CSV…</wa-button><input type="file" id="tgF" accept=".csv,.tsv,.txt,text/csv" hidden aria-label="CSV-файл"><wa-button id="tgDraw" variant="brand">Построить</wa-button><wa-button id="tgPng" appearance="outlined" disabled>Скачать PNG</wa-button></div>
     <div id="tgC" class="nx-il-height-320px nx-il-margin-top-10px" role="img" aria-label="График"></div><p class="mono dim" id="tgM" role="status"></p></section></wa-tab-panel>
   <wa-tab-panel name="hold"><section class="panel"><nox-state status="HOLD" reason="PPTX/PDF-студия и бренд-ассеты: нет решения по движку и нет источника шаблонов (SOURCE_REQUIRED)" source="inventory 3.4.3"></nox-state><p class="dim nx-il-margin-top-8px">Без бэкенда и утверждённых шаблонов ничего не имитируется. Готовые кандидаты на потом: PptxGenJS (MIT), pdf-lib (MIT).</p></section></wa-tab-panel></wa-tab-group></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal });
  $('#tgIn').value = 'Янв;12\nФев;19\nМар;7\nАпр;24';
  // калькулятор
  let scope = {}; const out = $('#tcOut');
  on($('#tcRun'), 'click', async () => { const { ev } = await getMath(); for (const line of $('#tcIn').value.split('\n').map((x) => x.trim()).filter(Boolean)) { const li = document.createElement('li'); try { const r = ev(line, scope); li.textContent = `${line} = ${typeof r === 'function' ? '[функция]' : String(r?.toString ? r.toString() : r)}`; } catch (e) { li.textContent = `${line} → ошибка: ${e.message}`; li.style.setProperty('color', 'var(--nox-danger,#f66)'); } out.prepend(li); } });
  on($('#tcClr'), 'click', () => { out.innerHTML = ''; scope = {}; });
  // единицы
  let uk = 0; $('#tuK').innerHTML = UNITS.map(([n], i) => `<button type="button" class="tile" data-k="${i}" aria-pressed="${i === 0}"><b>${n}</b></button>`).join(''); const setU = () => { const u = UNITS[uk]; $('#tuA').value = u[1]; $('#tuB').value = u[2]; $('#tuK').querySelectorAll('.tile').forEach((b) => b.setAttribute('aria-pressed', String(+b.dataset.k === uk))); }; setU(); on($('#tuK'), 'click', (e) => { const b = e.target.closest('[data-k]'); if (b) { uk = +b.dataset.k; setU(); } });
  let gt = 'bar', gp = 'world'; on($('#tgT'), 'click', (e) => { const b = e.target.closest('[data-t]'); if (b) { gt = b.dataset.t; $('#tgT').querySelectorAll('.tile').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); } });
  on($('#tgP'), 'click', (e) => { const b = e.target.closest('[data-p]'); if (b) { gp = b.dataset.p; $('#tgP').querySelectorAll('.tile').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); } });
  on($('#tuGo'), 'click', async () => { const { m } = await getMath(); try { const v = Number($('#tuV').value), r = m.unit(v, $('#tuA').value).to($('#tuB').value); $('#tuR').textContent = `${v} ${$('#tuA').value} = ${m.format(r.toNumber($('#tuB').value), { precision: 8 })} ${$('#tuB').value}`; } catch (e) { $('#tuR').textContent = 'ошибка: ' + e.message; } });
  // графики
  let chart = null; const msg = (t) => ($('#tgM').textContent = t);
  const num = (x) => Number(String(x ?? '').trim().replace(',', '.')), isNum = (x) => String(x ?? '').trim() !== '' && Number.isFinite(num(x));
  on($('#tgCsv'), 'click', () => $('#tgF').click());
  on($('#tgF'), 'change', async (e) => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; if (f.size > 2e6) return msg('FAIL: файл больше 2 МБ'); await loadScript('./vendor/papaparse/papaparse.min.js'); const r = window.Papa.parse(await f.text(), { skipEmptyLines: true }); $('#tgIn').value = r.data.slice(0, 2000).map((x) => x.join(';')).join('\n'); msg(`CSV: строк ${Math.min(r.data.length, 2000)}${r.errors.length ? `, предупреждений разбора ${r.errors.length}` : ''}`); });
  on($('#tgDraw'), 'click', async () => { let rows = $('#tgIn').value.split('\n').map((l) => l.split(/[;\t,]/).map((x) => x.trim())).filter((r) => r.length >= 2 && r[0] !== '');
    let head = null; if (rows.length > 1 && rows[0].slice(1).some((c) => !isNum(c))) head = rows.shift(); rows = rows.filter((r) => isNum(r[1]));
    if (!rows.length) { msg('нет корректных строк «подпись;число»'); return; } const ns = Math.max(...rows.map((r) => r.length)) - 1, names = Array.from({ length: ns }, (_, i) => head?.[i + 1] || (ns > 1 ? `Ряд ${i + 1}` : 'Значение')), cats = rows.map((r) => r[0]), ser = names.map((_, i) => rows.map((r) => (isNum(r[i + 1]) ? num(r[i + 1]) : null)));
    await loadScript('./vendor/echarts/echarts.min.js'); chart?.dispose(); chart = window.echarts.init($('#tgC'), null, { renderer: 'canvas' });
    const acc = tok('var(--nox-accent)'), dim = tok('var(--nox-text-dim)'), txt = tok('var(--nox-text)'), t = gt, [ar, ag, ab] = acc.match(/\d+/g).map(Number), mono = [0, 1, 2, 3, 4, 5].map((i) => { const k = i * .13, m = (c) => Math.round(c * (1 - k) + 136 * k); return `rgb(${m(ar)},${m(ag)},${m(ab)})`; });
    const colors = gp === 'oi' ? OI : gp === 'mono' ? mono : [acc, tok('var(--nox-accent-2)'), '#8a8a8a', '#c9a35c', '#5c9bc9', '#9b5cc9'];
    const base = { animation: !document.documentElement.dataset.noxReduce, backgroundColor: 'transparent', color: colors, title: { text: $('#tgTt').value, left: 'center', textStyle: { color: txt } }, textStyle: { color: dim }, tooltip: { trigger: ['pie', 'donut', 'scatter'].includes(t) ? 'item' : 'axis' }, legend: ns > 1 || ['pie', 'donut'].includes(t) ? { bottom: 0, textStyle: { color: dim } } : undefined, aria: { enabled: true } };
    const ax = { type: 'category', data: cats, axisLabel: { color: dim } }, vx = { type: 'value', axisLabel: { color: dim }, splitLine: { lineStyle: { color: 'rgba(128,128,128,.2)' } } };
    let o;
    if (t === 'pie' || t === 'donut') o = { ...base, series: [{ type: 'pie', radius: t === 'donut' ? ['38%', '65%'] : '65%', data: cats.map((name, i) => ({ name, value: ser[0][i] })), label: { color: dim } }] };
    else if (t === 'radar') { const mx = Math.max(...ser.flat().filter((x) => x != null), 1) * 1.15; o = { ...base, radar: { indicator: cats.map((name) => ({ name, max: mx })), axisName: { color: dim } }, series: [{ type: 'radar', data: names.map((name, i) => ({ name, value: ser[i] })) }] }; }
    else if (t === 'scatter') o = { ...base, xAxis: { ...vx, type: rows.every((r) => isNum(r[0])) ? 'value' : 'category', data: undefined }, yAxis: vx, series: names.map((name, i) => ({ name, type: 'scatter', symbolSize: 10, data: rows.map((r, j) => [isNum(r[0]) ? num(r[0]) : r[0], ser[i][j]]) })) };
    else if (t === 'hbar') o = { ...base, xAxis: vx, yAxis: { ...ax, inverse: true }, series: names.map((name, i) => ({ name, type: 'bar', data: ser[i] })) };
    else o = { ...base, xAxis: ax, yAxis: vx, series: names.map((name, i) => ({ name, type: t === 'bar' || t === 'stack' ? 'bar' : 'line', smooth: t === 'line' || t === 'area', stack: t === 'stack' ? 'a' : undefined, areaStyle: t === 'area' ? { opacity: .25 } : undefined, data: ser[i] })) };
    chart.setOption(o); { let mr = $('#tgMir'); if (!mr) { mr = document.createElement('nox-chart-mirror'); mr.id = 'tgMir'; $('#tgM').after(mr); } mr.data = { title: $('#tgTt').value || t, source: 'введённая таблица', categories: cats.map(String), series: names.map((name, i) => ({ name, values: ser[i] })) }; } $('#tgC').setAttribute('aria-label', `График «${$('#tgTt').value || t}»: ${cats.length} точек, рядов ${ns}`); $('#tgPng').disabled = false; msg(`точек: ${cats.length}, рядов: ${ns}${head ? ' (заголовок распознан)' : ''}`); });
  on($('#tgPng'), 'click', () => { if (!chart) return; const a = document.createElement('a'); a.href = chart.getDataURL({ type: 'png', pixelRatio: 2, backgroundColor: '#0b0b0f' }); a.download = 'nox-chart.png'; a.click(); });
  new ResizeObserver(() => chart?.resize()).observe($('#tgC'));
  return () => { ac.abort(); chart?.dispose(); };
}
