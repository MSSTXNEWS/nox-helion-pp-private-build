/* NOX · Панели мозга (пакет 3.5.2 / 3.5.4 / 3.8.2): радар черт, PAD (только чтение) + потолки, тепловая карта сенсориума, радар eval_top.
   ECharts 6 (Apache-2.0, vendor/echarts). ЗАКОН: рисуем ТОЛЬКО то, что пришло с сервера. Нет данных → «н/д» и причина, график не выдумывается.
   Источники (MAP.md): /api/traits (:8098), /brain/selfstate, /v7/state/eval_top, /v7/state/mood_ui. Формы ответов не зафиксированы → парсер терпимый, нераспознанное показывается как «формат не распознан». */
import { call } from '../api.js';
import { loadScript, esc } from '../lib/db.js';
import '../components/chart-mirror.js';
const css = (v, d) => getComputedStyle(document.documentElement).getPropertyValue(v).trim() || d;
const isNum = (x) => typeof x === 'number' && isFinite(x);
const body = (r) => (r.data && typeof r.data === 'object' ? (r.data.data && typeof r.data.data === 'object' ? r.data.data : r.data) : null);
/** первый вложенный объект {имя:число} (≥3 пар) под ключами-кандидатами или на верхнем уровне */
function numMap(o, keys) { if (!o || typeof o !== 'object') return null; for (const k of keys) { const v = o[k]; if (v && typeof v === 'object' && !Array.isArray(v)) { const m = Object.entries(v).filter(([, x]) => isNum(x)); if (m.length >= 3) return m; } if (Array.isArray(v) && v.length >= 3 && v.every((x) => x && typeof x === 'object' && isNum(x.value ?? x.v ?? x.score) && (x.name ?? x.id ?? x.trait))) return v.map((x) => [x.name ?? x.id ?? x.trait, x.value ?? x.v ?? x.score]); } const top = Object.entries(o).filter(([, x]) => isNum(x)); return top.length >= 3 ? top : null; }
const pad = (o) => { if (!o) return null; const s = o.pad || o.PAD || o.mood || o; const g = (...k) => { for (const x of k) if (isNum(s[x])) return s[x]; return null; }; const p = g('p', 'pleasure', 'valence'), a = g('a', 'arousal'), d = g('d', 'dominance'); return p == null && a == null && d == null ? null : { p, a, d, ceil: o.ceilings || o.caps || null, cort: o.cort ?? o.CORT ?? null, anx: o.anxiety ?? o.тревога ?? null }; };
function heat(o) { const s = o && (o.sensorium || o.senses || o.sensations); if (!s || typeof s !== 'object') return null; const gs = Object.entries(s).filter(([, v]) => v && typeof v === 'object' && !Array.isArray(v)); if (gs.length < 2) return null; const cols = [...new Set(gs.flatMap(([, v]) => Object.keys(v)))]; const data = []; gs.forEach(([g, v], y) => cols.forEach((c, x) => { if (isNum(v[c])) data.push([x, y, v[c]]); })); return data.length ? { rows: gs.map(([g]) => g), cols, data } : null; }

const CARDS = [
  { id: 'traits', t: 'Радар черт', sub: 'TRAITS · /api/traits', url: '/api/traits' },
  { id: 'pad', t: 'Самочувствие (PAD, только чтение)', sub: '/brain/selfstate', url: '/brain/selfstate' },
  { id: 'sens', t: 'Сенсориум (тепловая карта)', sub: '/brain/selfstate', url: '/brain/selfstate' },
  { id: 'eval', t: 'Оценка (eval_top)', sub: '/v7/state/eval_top', url: '/v7/state/eval_top' }
];
export async function mount(el) {
  el.innerHTML = `<div class="page"><div class="page-h"><h1>Панели мозга</h1><span class="dim">только то, что пришло с сервера; нет данных — «н/д»</span><wa-button id="brR" size="s" appearance="outlined">Обновить</wa-button></div>
  <div class="br-grid">${CARDS.map((c) => `<section class="panel br-card" id="c-${c.id}"><div class="br-h"><h2>${c.t}</h2><nox-state compact></nox-state><span class="mono dim">${c.sub}</span></div><div class="br-b"><span class="dim">загрузка…</span></div></section>`).join('')}</div></div>`;
  const charts = []; let dead = false;
  await loadScript('./vendor/echarts/echarts.min.js'); const ec = window.echarts;
  const tx = css('--nox-text', '#eee'), dim = css('--nox-text-dim', '#aaa'), ac = css('--nox-accent', '#fa0'), line = 'rgba(255,255,255,.12)';
  const na = (id, st, why) => { const c = el.querySelector('#c-' + id); c.querySelector('nox-state').apply({ ...st, reason: why || st.reason }); c.querySelector('.br-b').innerHTML = `<p class="hold-note">н/д · ${esc(st.status)}: ${esc(why || st.reason)}</p>`; };
  const mk = (id, opt, h = 300, mir = null) => { const c = el.querySelector('#c-' + id), b = c.querySelector('.br-b'); b.innerHTML = `<div class="br-ch" style="height:${h}px"></div>`; const ch = ec.init(b.firstChild, null, { renderer: 'canvas' }); ch.setOption({ backgroundColor: 'transparent', textStyle: { color: tx, fontFamily: css('--nox-font-body', 'sans-serif') }, ...opt }); charts.push(ch); if (mir) { const m = document.createElement('nox-chart-mirror'); b.append(m); m.data = mir; b.firstChild.setAttribute('role', 'img'); b.firstChild.setAttribute('aria-label', mir.title || id); } return ch; };
  const radar = (id, m, name) => { const mx = Math.max(1, ...m.map((x) => x[1])), top = m.length > 24 ? [...m].sort((a, b) => b[1] - a[1]).slice(0, 24) : m, max = mx <= 1 ? 1 : mx <= 100 ? Math.max(100, mx) : mx;
    mk(id, { tooltip: {}, radar: { indicator: top.map(([n]) => ({ name: String(n).slice(0, 18), max })), axisName: { color: dim }, splitLine: { lineStyle: { color: line } }, splitArea: { show: false }, axisLine: { lineStyle: { color: line } } }, series: [{ type: 'radar', name, data: [{ value: top.map((x) => x[1]), name }], symbolSize: 5, lineStyle: { color: ac, width: 2 }, itemStyle: { color: ac }, areaStyle: { color: ac, opacity: .22 } }] }, 320, { title: name, categories: top.map((x) => String(x[0])), series: [{ name, values: top.map((x) => x[1]) }] }); };
  async function load() {
    charts.splice(0).forEach((c) => c.dispose());
    const R = {}; await Promise.all(CARDS.map(async (c) => { R[c.url] ||= await call(c.url); }));
    const set = (c, r) => el.querySelector('#c-' + c.id + ' nox-state').apply(r.cls);
    for (const c of CARDS) { const r = R[c.url]; set(c, r); const d = r.cls.status === 'LIVE' ? body(r) : null; if (!d) { na(c.id, r.cls, r.cls.status === 'LIVE' ? 'ответ без данных' : r.cls.reason); continue; }
      if (c.id === 'traits') { const m = numMap(d, ['traits', 'values', 'sliders']); m ? radar('traits', m, 'черты') : na('traits', { status: 'NA' }, 'формат ответа /api/traits не распознан (нужен объект имя→число)'); }
      if (c.id === 'eval') { const m = numMap(d, ['scores', 'eval', 'top', 'metrics']); m ? radar('eval', m, 'eval_top') : na('eval', { status: 'NA' }, 'формат eval_top не распознан'); }
      if (c.id === 'pad') { const p = pad(d); if (!p) { na('pad', { status: 'NA' }, 'в selfstate нет PAD'); continue; }
        const g = (n, v, col) => ({ type: 'gauge', center: [col, '58%'], radius: '62%', min: -1, max: 1, startAngle: 200, endAngle: -20, progress: { show: true, width: 10, itemStyle: { color: ac } }, axisLine: { lineStyle: { width: 10, color: [[1, line]] } }, pointer: { show: false }, axisTick: { show: false }, splitLine: { show: false }, axisLabel: { show: false }, detail: { valueAnimation: true, fontSize: 20, color: tx, offsetCenter: [0, '10%'], formatter: v === null ? 'н/д' : '{value}' }, title: { offsetCenter: [0, '60%'], color: dim, fontSize: 12 }, data: [{ value: v === null ? 0 : +v.toFixed(2), name: n }] });
        mk('pad', { series: [g('Удовольствие (P)', p.p, '17%'), g('Возбуждение (A)', p.a, '50%'), g('Доминирование (D)', p.d, '83%')] }, 230, { title: 'PAD', categories: ['P', 'A', 'D'], series: [{ name: 'значение', values: [p.p, p.a, p.d] }] });
        el.querySelector('#c-pad .br-b').insertAdjacentHTML('beforeend', `<p class="dim mono nx-il-margin-6px-0-0">${p.cort != null ? 'CORT ' + esc(p.cort) + ' · ' : ''}${p.anx != null ? 'тревога ' + esc(p.anx) + ' · ' : ''}${p.ceil ? 'потолки: ' + esc(JSON.stringify(p.ceil)) : 'потолки не переданы'} · значения только для чтения</p>`); }
      if (c.id === 'sens') { const h = heat(d); if (!h) { na('sens', { status: 'NA' }, 'в selfstate нет сенсориума (группы → ощущения)'); continue; }
        const vals = h.data.map((x) => x[2]); mk('sens', { tooltip: { position: 'top' }, grid: { left: 110, right: 20, top: 10, bottom: 70 }, xAxis: { type: 'category', data: h.cols, axisLabel: { color: dim, rotate: 50, fontSize: 10 }, splitArea: { show: false } }, yAxis: { type: 'category', data: h.rows, axisLabel: { color: dim } }, visualMap: { min: Math.min(...vals), max: Math.max(...vals), calculable: true, orient: 'horizontal', left: 'center', bottom: 0, textStyle: { color: dim }, inRange: { color: ['#1a0d06', ac, '#fff3d6'] } }, series: [{ type: 'heatmap', data: h.data, itemStyle: { borderColor: 'rgba(0,0,0,.4)', borderWidth: 1 }, emphasis: { itemStyle: { shadowBlur: 10, shadowColor: ac } } }] }, 340, { title: 'Сенсориум', categories: h.cols.map(String), series: h.rows.map((r, yi) => ({ name: String(r), values: h.cols.map((_, xi) => { const e = h.data.find((d) => d[0] === xi && d[1] === yi); return e ? e[2] : null; }) })) }); }
    }
  }
  el.querySelector('#brR').addEventListener('click', load);
  const ro = new ResizeObserver(() => charts.forEach((c) => c.resize())); ro.observe(el);
  await load();
  return () => { dead = true; ro.disconnect(); charts.forEach((c) => c.dispose()); };
}
