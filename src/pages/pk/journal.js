/* NOX · Журнал (ref15): гистограмма активности за 14 суток по типам и радар типов — ECharts; фильтр типов общий с таблицей. */
import { charts, css, HI, SAND, RED, DIM, LINE, INK, C } from './pk.js';
const COL = [HI, SAND, RED, C.bronze, '#86321a', '#6f625c'];
export async function mount(sec, j, at, kind, sig) {
  css('journal');
  const box = sec.querySelector('.j15-b'); box.className = 'j15-ch'; box.innerHTML = '<div class="j15-h"></div><div class="j15-r"></div>';
  const E = await charts(); if (sig.aborted) return E.dispose(); sig.addEventListener('abort', () => E.dispose());
  const d0 = new Date().setHours(0, 0, 0, 0), days = Array.from({ length: 14 }, (_, i) => d0 - (13 - i) * 864e5), types = [...new Set(j.map(kind))];
  const tip = { backgroundColor: 'rgba(16,12,10,.94)', borderColor: LINE, textStyle: { color: INK } };
  const draw = (only) => {
    const T = types.filter((t) => !only || t === only), n = (t, d) => j.filter((x) => kind(x) === t && at(x) >= d && at(x) < d + 864e5).length;
    E.set(sec.querySelector('.j15-h'), { grid: { left: 30, right: 6, top: 8, bottom: 22 }, tooltip: { ...tip, trigger: 'axis' },
      xAxis: { type: 'category', data: days.map((d) => new Date(d).getDate()), axisLine: { lineStyle: { color: LINE } }, axisTick: { show: false }, axisLabel: { color: DIM, fontSize: 10 } },
      yAxis: { type: 'value', minInterval: 1, max: j.length ? null : 4, splitLine: { lineStyle: { color: LINE } }, axisLabel: { color: DIM, fontSize: 10 } },
      graphic: j.length ? [] : [{ type: 'text', left: 'center', top: 'middle', style: { text: 'НЕТ ДАННЫХ', fill: SAND, font: '11px sans-serif' } }],
      series: T.map((t) => ({ name: t, type: 'bar', stack: 'a', barMaxWidth: 18, data: days.map((d) => n(t, d)), itemStyle: { color: COL[types.indexOf(t) % COL.length] } })) });
    const names = [...types.slice(0, 8), ...['—', '—', '—'].slice(types.length)], v = names.map((t) => j.filter((x) => kind(x) === t && (!only || t === only)).length);
    E.set(sec.querySelector('.j15-r'), { tooltip: tip, radar: { radius: '68%', indicator: names.map((name) => ({ name, max: Math.max(4, ...v) })), axisName: { color: DIM, fontSize: 10 }, splitArea: { show: false }, splitLine: { lineStyle: { color: LINE } }, axisLine: { lineStyle: { color: LINE } } },
      series: [{ type: 'radar', symbolSize: 4, data: types.length ? [{ name: 'записей', value: v }] : [], itemStyle: { color: HI }, lineStyle: { color: HI, width: 2 }, areaStyle: { color: 'rgba(224,160,74,.28)' } }] });
  };
  draw('');
  sec.querySelector('.seg')?.addEventListener('click', (e) => { const c = e.target.closest('[data-jt]'); if (c) draw(c.dataset.jt); }, { signal: sig });
}
