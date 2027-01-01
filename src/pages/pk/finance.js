/* NOX · Финансы на ПК (ref13). Графики — ECharts, таблица записей — Tabulator (вместо tanstack из ТЗ: он не в vendor). Данные — те же nx13 'fin'. */
import { ndb, all, put, del, dayKey, download, toast } from '../../nx13/kit.js';
import { frame, title, charts, gauge, glow, fade, css, esc, fmt, C, DIM, LINE, INK, HI, SAND, RED } from './pk.js';

const COL = [HI, RED, SAND, '#86321a', C.bronze, '#6f625c'];
const MON = ['янв', 'фев', 'мар', 'апр', 'май', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек'];
export async function mount(el, ctx) {
  let month = dayKey().slice(0, 7), edit = null, items = [], table = null, dead = false;
  const root = frame(el, 'finance', 'city_giedi', `${title('finance', 'Финансы', 'личные заметки · только этот браузер · не учёт и не совет', `<input type="month" id="fm" value="${month}" aria-label="Месяц"><button type="button" id="fx">CSV</button>`)}
    <div class="fn pk-in">
      <aside class="pk-p fn-cat"><h2>Расходы <em id="catN"></em></h2><div id="donut"></div><ul id="cats"></ul></aside>
      <section class="pk-p fn-flow"><h2>Поток месяца <span class="fn-leg"><i style="--c:${HI}"></i>остаток <i style="--c:${SAND}"></i>доход <i style="--c:${RED}"></i>расход</span></h2><div class="fn-big" id="flow"></div></section>
      <aside class="pk-p fn-rings"><div id="g1"></div><div id="g2"></div><div id="g3"></div></aside>
      <section class="pk-p fn-year"><h2>Суммы по месяцам <em id="yr"></em></h2><div id="year"></div></section>
      <section class="pk-p fn-list"><h2>Записи <em id="cnt"></em></h2><div id="rows"></div></section>
      <form class="pk-p fn-form" id="form" autocomplete="off"></form>
    </div>`);
  css('tab');
  const $ = (s) => root.querySelector(s);
  const inMonth = () => items.filter((x) => (x.day || '').startsWith(month));
  const sumOf = (a, t) => a.filter((x) => x.type === t).reduce((s, x) => s + (x.sum || 0), 0);
  const [E, { TabulatorFull }] = await Promise.all([charts(), import('../../../vendor/tabulator/tabulator_esm.min.js')]);
  if (!document.getElementById('tabu-css')) { const l = document.createElement('link'); l.id = 'tabu-css'; l.rel = 'stylesheet'; l.href = new URL('../../../vendor/tabulator/tabulator_midnight.min.css', import.meta.url).href; document.head.prepend(l); }
  if (dead || !root.isConnected) return () => { E.dispose(); };

  const form = () => {
    const v = edit || { day: dayKey(), type: 'расход' };
    $('#form').innerHTML = `<h2>${edit ? 'Правка записи' : 'Новая запись'}</h2>
      <div class="fn-type">${['расход', 'доход'].map((t) => `<label><input type="radio" name="type" value="${t}" ${v.type === t ? 'checked' : ''}><span>${t}</span></label>`).join('')}</div>
      <input name="sum" class="fn-sum" type="number" step="any" inputmode="decimal" placeholder="0" aria-label="Сумма" value="${esc(v.sum ?? '')}">
      <div class="fn-2"><input name="day" type="date" aria-label="Дата" value="${esc(v.day || '')}"><input name="cat" aria-label="Категория" placeholder="категория" list="fnc" value="${esc(v.cat || '')}"></div>
      <datalist id="fnc">${[...new Set(items.map((x) => x.cat).filter(Boolean))].map((c) => `<option value="${esc(c)}">`).join('')}</datalist>
      <input name="note" aria-label="Заметка" placeholder="заметка" value="${esc(v.note || '')}">
      <div class="fn-2"><button class="hot" type="submit">${edit ? 'Сохранить' : 'Добавить'}</button>${edit ? '<button type="button" data-cancel>Отмена</button>' : ''}</div>`;
  };

  table = new TabulatorFull($('#rows'), {
    data: [], layout: 'fitColumns', height: '100%', placeholder: 'Нет записей за месяц', index: 'id',
    columns: [
      { title: 'День', field: 'day', width: 70, formatter: (c) => esc(String(c.getValue() || '').slice(8, 10)) },
      { title: 'Категория', field: 'cat', widthGrow: 2, formatter: 'plaintext' },
      { title: 'Заметка', field: 'note', widthGrow: 2, formatter: 'plaintext' },
      { title: 'Сумма', field: 'sum', width: 120, hozAlign: 'right', sorter: 'number', formatter: (c) => { const x = c.getData(); return `<b class="${x.type === 'доход' ? 'in' : 'ex'}">${x.type === 'доход' ? '+' : '−'}${fmt(x.sum)}</b>`; } },
      { title: '', width: 40, headerSort: false, hozAlign: 'center', formatter: () => '✎', cellClick: async (_e, c) => { edit = await ndb.items.get(c.getData().id); form(); $('#form [name=sum]').focus(); } },
      { title: '', width: 40, headerSort: false, hozAlign: 'center', formatter: () => '✕', cellClick: async (_e, c) => { const id = c.getData().id; await del(id); if (edit?.id === id) edit = null; toast('Удалено'); load(); } }
    ]
  });
  const built = new Promise((ok) => table.on('tableBuilt', ok));

  const draw = () => {
    const m = inMonth(), has = !!m.length, inc = sumOf(m, 'доход'), exp = sumOf(m, 'расход'), bal = inc - exp, top = Math.max(inc, exp, 1);
    E.set($('#g1'), gauge(has ? inc / top : null, has ? fmt(inc) : '—', 'ДОХОДЫ', SAND));
    E.set($('#g2'), gauge(has ? exp / top : null, has ? fmt(exp) : '—', 'РАСХОДЫ', RED));
    E.set($('#g3'), gauge(has ? Math.max(0, bal) / top : null, has ? fmt(bal) : '—', 'БАЛАНС', HI));
    const [y, mm] = month.split('-').map(Number), n = new Date(y, mm, 0).getDate();
    const di = Array(n).fill(0), de = Array(n).fill(0); m.forEach((x) => { const d = +x.day.slice(8, 10) - 1; if (d >= 0 && d < n) (x.type === 'доход' ? di : de)[d] += x.sum || 0; });
    let acc = 0; const bl = di.map((v, i) => (acc += v - de[i]));
    const axis = { axisLine: { lineStyle: { color: LINE } }, axisTick: { show: false }, axisLabel: { color: DIM, fontSize: 10 } };
    const line = (name, data, color, area) => ({ name, type: 'line', smooth: .35, smoothMonotone: 'x', symbol: 'circle', showSymbol: false, data: has ? data : [], lineStyle: { width: 2.4, color, ...glow(color, 12) }, itemStyle: { color }, areaStyle: area ? { color: fade(color) } : undefined });
    E.set($('#flow'), {
      grid: { left: 48, right: 8, top: 14, bottom: 24 }, tooltip: { trigger: 'axis', backgroundColor: '#1d1512', borderColor: LINE, textStyle: { color: INK } },
      xAxis: { type: 'category', boundaryGap: false, data: Array.from({ length: n }, (_, i) => i + 1), ...axis, splitLine: { show: true, lineStyle: { color: LINE, type: 'dashed' } } },
      yAxis: { type: 'value', min: has ? undefined : 0, max: has ? undefined : 100, ...axis, splitLine: { lineStyle: { color: LINE } } },
      series: [line('остаток', bl, HI, true), line('доход', di, SAND), line('расход', de, RED, true)],
      graphic: has ? [] : [{ type: 'text', left: 'center', top: 'middle', style: { text: 'НЕТ ДАННЫХ ЗА МЕСЯЦ', fill: DIM, font: '12px sans-serif' } }]
    });
    const cat = {}; m.filter((x) => x.type === 'расход').forEach((x) => { const k = x.cat || 'без категории'; (cat[k] ||= { s: 0, d: Array(n).fill(0) }); cat[k].s += x.sum || 0; const d = +x.day.slice(8, 10) - 1; if (d >= 0 && d < n) cat[k].d[d] += x.sum || 0; });
    const cl = Object.entries(cat).sort((a, b) => b[1].s - a[1].s);
    $('#catN').textContent = cl.length || '';
    E.set($('#donut'), { series: [
      { type: 'pie', radius: ['56%', '82%'], padAngle: 2, label: { show: false }, data: cl.length ? cl.map(([k, c], i) => ({ name: k, value: c.s, itemStyle: { color: COL[i % COL.length] } })) : [{ value: 1, itemStyle: { color: 'rgba(255,220,170,.07)' } }], silent: !cl.length },
      { type: 'pie', radius: ['92%', '95%'], silent: true, label: { show: false }, data: Array.from({ length: 48 }, (_, i) => ({ value: 1, itemStyle: { color: i % 2 ? 'transparent' : LINE } })) },
      { type: 'pie', radius: [0, '38%'], silent: true, label: { show: false }, data: [{ value: 1, itemStyle: { color: '#050303', borderColor: HI, borderWidth: 1.5, ...glow('rgba(224,140,50,.85)', 22) } }] }
    ], tooltip: { backgroundColor: '#1d1512', borderColor: LINE, textStyle: { color: INK } } });
    $('#cats').innerHTML = cl.slice(0, 5).map(([k, c], i) => `<li style="--c:${COL[i % COL.length]}"><span>${esc(k)}</span><div data-spark="${i}"></div><b>${fmt(c.s)}</b></li>`).join('') || '<li class="pk-na">расходов нет</li>';
    cl.slice(0, 5).forEach(([, c], i) => E.set($(`[data-spark="${i}"]`), { grid: { left: 0, right: 0, top: 2, bottom: 2 }, xAxis: { type: 'category', show: false }, yAxis: { type: 'value', show: false }, series: [{ type: 'line', smooth: .3, showSymbol: false, data: c.d, lineStyle: { width: 1.4, color: COL[i % COL.length] }, areaStyle: { color: COL[i % COL.length], opacity: .2 } }] }));
    const months = Array.from({ length: 12 }, (_, i) => { const d = new Date(y, mm - 12 + i, 1); return { k: dayKey(d).slice(0, 7), l: MON[d.getMonth()] }; });
    const yv = months.map((q) => { const a = items.filter((x) => (x.day || '').startsWith(q.k)); return { ...q, i: sumOf(a, 'доход'), e: sumOf(a, 'расход') }; });
    $('#yr').textContent = `${months[0].k} — ${month}`;
    const bar = (name, key, c1, c2) => ({ name, type: 'bar', barWidth: 7, barGap: '30%', data: yv.map((q) => ({ value: q[key], m: q.k })), itemStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: c1 }, { offset: 1, color: c2 }] } } });
    E.set($('#year'), { grid: { left: 40, right: 4, top: 10, bottom: 22 }, tooltip: { trigger: 'axis', backgroundColor: '#1d1512', borderColor: LINE, textStyle: { color: INK } }, xAxis: { type: 'category', data: yv.map((q) => q.l), ...axis }, yAxis: { type: 'value', ...axis, splitNumber: 3, splitLine: { lineStyle: { color: LINE } } }, series: [bar('доход', 'i', SAND, '#a9661f'), bar('расход', 'e', '#c25a32', '#5c1517')] },
      (p) => { if (!p.data?.m) return; month = p.data.m; $('#fm').value = month; draw(); });
    $('#cnt').textContent = m.length || '';
    table.replaceData(m);
  };
  const load = async () => { items = (await all('fin')).sort((a, b) => (b.day || '').localeCompare(a.day || '')); draw(); form(); };
  ctx.on($('#fm'), 'change', (e) => { month = e.target.value || dayKey().slice(0, 7); draw(); });
  ctx.on($('#fx'), 'click', () => { const rows = [['дата', 'тип', 'сумма', 'категория', 'заметка'], ...inMonth().map((x) => [x.day, x.type, x.sum, x.cat || '', x.note || ''])]; download(`finance-${month}.csv`, '﻿' + rows.map((a) => a.map((v) => '"' + String(v ?? '').replace(/"/g, '""') + '"').join(',')).join('\n'), 'text/csv'); });
  ctx.on($('#form'), 'submit', async (e) => { e.preventDefault(); const f = new FormData(e.target), s = f.get('sum'); if (s === '' || !Number.isFinite(+s)) { toast('Заполните поле «Сумма»'); return; }
    const o = { ...(edit || {}), day: f.get('day') || dayKey(), type: f.get('type'), sum: +s, cat: String(f.get('cat')).trim(), note: String(f.get('note')).trim() }; await put('fin', o); edit = null; month = o.day.slice(0, 7); $('#fm').value = month; load(); });
  ctx.on($('#form'), 'click', (e) => { if (e.target.closest('[data-cancel]')) { edit = null; form(); } });
  await built; load();
  return () => { dead = true; E.dispose(); table.destroy(); };
}
