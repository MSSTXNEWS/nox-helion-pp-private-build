/* NOX · Решения на ПК (ref13): взвешенная матрица, вклад критериев, профили вариантов, устойчивость (Монте-Карло ±30% весов). Графики — ECharts. */
import { lsGet, lsSet } from '../../nx13/kit.js';
import { frame, title, charts, gauge, glow, fade, esc, DIM, LINE, INK, HI, SAND, RED, C } from './pk.js';

const COL = [HI, RED, SAND, '#86321a', C.bronze, '#6f625c', '#f0c27a', '#5c1517'];
const RUNS = 300;
export function mount(el) {
  const S = lsGet('nx13.decide', { opts: ['Вариант A', 'Вариант B'], crit: [['Стоимость', 5], ['Скорость', 3], ['Риск', 4]], sc: {} });
  const root = frame(el, 'decide', 'ziggurat_dusk', `${title('decide', 'Решения', 'веса и оценки задаёте вы · расчёт в этом браузере',
    '<button type="button" data-d="ao">+ вариант</button><button type="button" data-d="ac">+ критерий</button>')}
    <div class="dc pk-in">
      <section class="pk-p dc-main"><h2>Взвешенный итог <em id="lead"></em></h2><div id="bars"></div></section>
      <section class="pk-p dc-rad"><h2>Профили вариантов</h2><div id="radar"></div></section>
      <section class="pk-p dc-st"><h2>Устойчивость <em>±30% весов</em></h2><div id="ring"></div><div id="share"></div></section>
      <section class="pk-p dc-mx"><h2>Матрица <em>вес 0–5 · оценка 0–10</em></h2><div class="dc-scroll" id="mx"></div></section>
    </div>`);
  const $ = (s) => root.querySelector(s);
  const calc = (w) => S.opts.map((o, oi) => S.crit.reduce((s, c, ci) => s + (Number(S.sc[oi + ':' + ci]) || 0) * w[ci], 0));
  let E, dead = false;

  const matrix = (win) => {
    const f = document.activeElement?.closest?.('#mx') && document.activeElement.dataset.f;
    $('#mx').innerHTML = `<table><thead><tr><th>Критерий</th><th>Вес</th>${S.opts.map((o, i) => `<th class="${i === win ? 'win' : ''}"><span><i style="--c:${COL[i % 8]}"></i><input data-f="o${i}" data-o="${i}" value="${esc(o)}" aria-label="Вариант ${i + 1}">${S.opts.length > 2 ? `<button type="button" data-ro="${i}" aria-label="Убрать вариант">✕</button>` : ''}</span></th>`).join('')}</tr></thead>
      <tbody>${S.crit.map((c, ci) => `<tr><td><span>${S.crit.length > 1 ? `<button type="button" data-rc="${ci}" aria-label="Убрать критерий">✕</button>` : ''}<input data-f="n${ci}" data-cn="${ci}" value="${esc(c[0])}" aria-label="Критерий"></span></td>
        <td class="dc-w"><input class="glass-range" type="range" min="0" max="5" step="1" data-f="w${ci}" data-cw="${ci}" value="${Number(c[1]) || 0}" aria-label="Вес"><b>${Number(c[1]) || 0}</b></td>
        ${S.opts.map((o, oi) => `<td class="${oi === win ? 'win' : ''}"><input type="number" min="0" max="10" placeholder="–" data-f="s${oi}_${ci}" data-s="${oi}:${ci}" value="${S.sc[oi + ':' + ci] ?? ''}" aria-label="Оценка 0–10"></td>`).join('')}</tr>`).join('')}</tbody></table>`;
    if (f) $(`[data-f="${f}"]`)?.focus();
  };
  const draw = () => {
    const w = S.crit.map((c) => Number(c[1]) || 0), tot = calc(w), top = Math.max(...tot), win = top > 0 ? tot.indexOf(top) : -1;
    const share = S.opts.map(() => 0);
    if (win >= 0) for (let n = 0; n < RUNS; n++) { const p = calc(w.map((x) => x * (0.7 + Math.random() * 0.6))); share[p.indexOf(Math.max(...p))]++; }
    matrix(win);
    $('#lead').textContent = win >= 0 ? `впереди «${S.opts[win]}» · ${top.toFixed(0)}` : '';
    $('#share').innerHTML = win >= 0 ? S.opts.map((o, i) => `<p><span>${esc(o)}</span><b>${Math.round(share[i] / RUNS * 100)}%</b><i style="--c:${COL[i % 8]};width:${share[i] / RUNS * 100}%"></i></p>`).join('') : '<p class="pk-na">поставьте оценки в матрице</p>';
    if (!E) return;
    E.set($('#ring'), gauge(win >= 0 ? share[win] / RUNS : null, win >= 0 ? Math.round(share[win] / RUNS * 100) + '%' : '—', win >= 0 ? 'остаётся первым' : 'нет оценок', HI, 30));
    E.set($('#bars'), {
      grid: { left: 40, right: 14, top: 36, bottom: 28 },
      legend: { top: 0, right: 0, textStyle: { color: DIM, fontSize: 11 }, icon: 'rect', itemWidth: 12, itemHeight: 3 },
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, backgroundColor: 'rgba(16,12,10,.94)', borderColor: LINE, textStyle: { color: INK } },
      xAxis: { type: 'category', data: S.opts, axisLine: { lineStyle: { color: LINE } }, axisTick: { show: false }, axisLabel: { color: INK } },
      yAxis: { type: 'value', splitLine: { lineStyle: { color: LINE } }, max: win >= 0 ? null : 10 },
      series: S.crit.map((c, ci) => ({ name: c[0], type: 'bar', stack: 't', barMaxWidth: 74, data: S.opts.map((o, oi) => (Number(S.sc[oi + ':' + ci]) || 0) * w[ci]), itemStyle: { color: COL[ci % 8], borderColor: '#140e0a', borderWidth: 1, ...(ci === 0 ? glow(COL[0], 8) : {}) }, emphasis: { focus: 'series' } })),
      graphic: win >= 0 ? [] : [{ type: 'text', left: 'center', top: 'middle', style: { text: 'НЕТ ОЦЕНОК', fill: DIM, font: '12px sans-serif' } }]
    });
    E.set($('#radar'), {
      tooltip: { backgroundColor: 'rgba(16,12,10,.94)', borderColor: LINE, textStyle: { color: INK } },
      radar: { radius: '68%', center: ['50%', '52%'], indicator: S.crit.map((c) => ({ name: c[0], max: 10 })), axisName: { color: INK, fontSize: 11 }, splitLine: { lineStyle: { color: LINE } }, splitArea: { show: false }, axisLine: { lineStyle: { color: LINE } } },
      series: [{ type: 'radar', symbolSize: 4, data: S.opts.map((o, oi) => ({ name: o, value: S.crit.map((c, ci) => Number(S.sc[oi + ':' + ci]) || 0), itemStyle: { color: COL[oi % 8] }, lineStyle: { width: 2, ...glow(COL[oi % 8]) }, areaStyle: { color: fade(COL[oi % 8], .3) } })) }]
    });
  };
  const save = () => { lsSet('nx13.decide', S); draw(); };
  /* убрать вариант/критерий: оценки сдвигаются вместе с индексами */
  const drop = (axis, k) => {
    const next = {};
    for (const [key, v] of Object.entries(S.sc)) { const p = key.split(':').map(Number); if (p[axis] === k) continue; if (p[axis] > k) p[axis]--; next[p.join(':')] = v; }
    S.sc = next; (axis ? S.crit : S.opts).splice(k, 1); save();
  };
  root.addEventListener('change', (e) => {
    const t = e.target;
    if (t.dataset.o != null) S.opts[+t.dataset.o] = t.value;
    else if (t.dataset.cn != null) S.crit[+t.dataset.cn][0] = t.value;
    else if (t.dataset.cw != null) S.crit[+t.dataset.cw][1] = Number(t.value);
    else if (t.dataset.s) S.sc[t.dataset.s] = t.value === '' ? '' : Math.max(0, Math.min(10, Number(t.value)));
    else return;
    setTimeout(save, 0); /* перерисовка после blur: иначе innerHTML снимает поле посреди события */
  });
  root.addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.d === 'ao') { S.opts.push('Вариант ' + ('ABCDEFGH'[S.opts.length] || S.opts.length + 1)); save(); }
    else if (b.dataset.d === 'ac') { S.crit.push(['Критерий ' + (S.crit.length + 1), 3]); save(); }
    else if (b.dataset.ro != null) drop(0, +b.dataset.ro);
    else if (b.dataset.rc != null) drop(1, +b.dataset.rc);
  });
  draw();
  charts().then((c) => { if (dead || !root.isConnected) return c.dispose(); E = c; draw(); });
  return () => { dead = true; E?.dispose(); };
}
