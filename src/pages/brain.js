/* NOX · Панели мозга (пакет 3.5.2 / 3.5.4 / 3.8.2): радар черт, PAD (только чтение) + потолки, тепловая карта сенсориума, радар eval_top.
   ECharts 6 (Apache-2.0, vendor/echarts). ЗАКОН: рисуем ТОЛЬКО то, что пришло с сервера. Нет данных → «н/д» и причина, график не выдумывается.
   Источники (MAP.md): /api/traits (:8098), /brain/selfstate, /v7/state/eval_top, /v7/state/mood_ui. Формы ответов не зафиксированы → парсер терпимый, нераспознанное показывается как «формат не распознан». */
import { mirror } from '../p1b/mirror.js';
import { call, liveStore } from '../api.js';
import '../ds2/ui.js';
import * as tb from '../kits/tb.js';
import * as facts from '../kits/facts.js';
import { iconPh } from '../icons.js';
import { loadScript, esc } from '../lib/db.js';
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
const gcell = (v) => (isNum(v) ? String(v) : v && typeof v === 'object' ? (v.count ?? v.n ?? v.items ?? v.size ?? v.total ?? null) : typeof v === 'string' ? v : null);
const CORES = [['long', 'LONG', 'долгая память: проекция единой S03'], ['working', 'WORKING', 'рабочая: текущая сессия и контекст'], ['task', 'TASK', 'задачная: пока идёт задача']];
export async function mount(el) {
  await tb.ready(el); const chip = (id) => `<span id="${id}" data-s="na" class="badge bg-secondary-lt">н/д</span>`;
  el.innerHTML = '<div class="page">' + tb.header('Память и мозг', 'S03 · M0–M7 · провенанс · только то, что пришло с сервера', '<nox-seal text size="14" id="bmSeal" status="NA" reason="ожидание /live"></nox-seal> <button id="brR" type="button" class="btn">Обновить</button>') + `<div class="page-body mt-0"><div class="container-xl"><div class="row row-cards">
    <div class="col-12"><div class="row row-cards row-deck" id="bmCores"></div></div>
    <div class="col-lg-8">${tb.card('Слои M0–M7', 'bi-temporal · replay', '<div class="row g-2" id="bmM"></div>', { actions: chip('mSrc') })}</div>
    <div class="col-lg-4">${tb.card('Доступ (ACL)', 'LAYER-017 · чувствительное', '<div class="h1 mb-1"><span id="aclN" class="mono">н/д</span></div><div class="text-secondary">заблокировано/отклонено; н/д, пока /live не отдаёт acl</div>', { actions: chip('s03Src') })}</div>
    <div class="col-12" id="bmProv">${tb.card('Провенанс: «откуда знаю» и граф связей', '/memory/api · cytoscape', `<div id="bmProvB">${tb.empty('н/д', 'нужен /memory/api и provenance.install_hook (HOLD)')}</div>`, { actions: chip('pSrc') })}</div>
    ${CARDS.map((c) => `<div class="col-lg-6">${tb.card(c.t, c.sub, '<div class="br-b"><span class="text-secondary">загрузка…</span></div>', { actions: '<nox-seal text size="14"></nox-seal>', at: { id: 'c-' + c.id, 'data-src': c.url } })}</div>`).join('')}</div></div></div></div>`;
  const charts = []; let dead = false, cy = null;
  const setChip = (id, s, t) => { const n = el.querySelector(id); if (n) { n.dataset.s = s; n.textContent = t; n.className = 'badge bg-' + ({ live: 'success', hold: 'warning' }[s] || 'secondary') + '-lt'; } };
  const unLive = liveStore.subscribe((S) => {   // ядра, слои, ACL из /live; нет поля → «н/д» (PRIN-007)
    if (!el.querySelector('#bmCores')) return;
    const cores = liveStore.field('cores'), mem = liveStore.field('memory'), acl = liveStore.field('acl') ?? mem?.acl, why = S.status === 'LIVE' ? 'поля нет в ответе /live' : S.reason || 'канал /live не подтверждён';
    el.querySelector('#bmSeal').apply?.({ status: S.status, reason: S.reason || '', source: '/live' });
    setChip('#s03Src', cores && typeof cores === 'object' ? 'live' : 'na', cores && typeof cores === 'object' ? '/live · cores' : 'н/д · HOLD');
    el.querySelector('#bmCores').innerHTML = CORES.map(([k, n, d]) => { const raw = cores && typeof cores === 'object' ? (cores[k] ?? cores[n] ?? cores[n.toLowerCase()]) : undefined, v = gcell(raw), sub = raw && typeof raw === 'object' ? Object.entries(raw).filter(([, x]) => isNum(x)).slice(0, 3).map(([a, x]) => `${esc(a)} ${x}`).join(' · ') : '';
      return `<div class="col-md-4">${tb.tile(k, v != null ? v : 'н/д', n + ' · ' + (v != null ? sub || d : why), iconPh('memory', 22))}</div>`; }).join('');
    const layers = Array.isArray(mem?.layers) ? mem.layers : Array.isArray(liveStore.field('layers')) ? liveStore.field('layers') : (mem?.layers && typeof mem.layers === 'object' ? Object.entries(mem.layers).map(([k, x]) => ({ id: k, ...(typeof x === 'object' ? x : { n: x }) })) : null);
    setChip('#mSrc', layers?.length ? 'live' : 'na', layers?.length ? '/live · memory.layers' : 'н/д · HOLD: нет эндпоинта слоёв');
    el.querySelector('#bmM').innerHTML = [0, 1, 2, 3, 4, 5, 6, 7].map((i) => { const L = layers?.find((x, j) => String(x.id ?? x.layer ?? x.name ?? j).toUpperCase().replace('M', '') === String(i)), v = L ? gcell(L.n ?? L.count ?? L.size ?? L) : null;
      return `<div class="col-6 col-md-3">${tb.tile('m' + i, v != null ? v : 'н/д', 'M' + i + (L ? '' : ' · не измерено'), iconPh('memory', 22))}</div>`; }).join('');
    const n = isNum(acl?.blocked) ? acl.blocked : isNum(acl?.rejected) ? acl.rejected : isNum(acl) ? acl : null;
    el.querySelector('#aclN').textContent = n != null ? String(n) : 'н/д'; el.querySelector('#aclN').className = n != null ? 'mono' : 'gl-na';
  });
  /* провенанс + граф: факты S03 (POST /memory/api op:list); узлы — факты и источники; нет фактов → без рисунка */
  async function prov() {
    const B = el.querySelector('#bmProvB'); cy?.destroy(); cy = null;
    const r = await call('/memory/api', { method: 'POST', body: { op: 'list' }, timeout: 6000 });
    const d = r.cls.status === 'LIVE' ? body(r) : null, items = Array.isArray(d) ? d : Array.isArray(d?.items) ? d.items : Array.isArray(d?.facts) ? d.facts : Array.isArray(r.data) ? r.data : Array.isArray(r.data?.items) ? r.data.items : null;
    if (!items?.length) { setChip('#pSrc', 'na', 'н/д · HOLD'); B.innerHTML = tb.empty('н/д', `${r.cls.status === 'LIVE' ? 'фактов нет или формат не распознан' : r.cls.reason} · «откуда знаю» требует provenance.install_hook (HOLD); граф не рисуется без реальных связей · POST /memory/api {op:'list'}`); return; }
    setChip('#pSrc', 'live', `${items.length} фактов`);
    const pv = (x) => x.provenance || x.prov || x.source || null, fact = (x, i) => String(x.text ?? x.fact ?? x.value ?? x.key ?? x.id ?? 'факт ' + (i + 1));
    B.innerHTML = tb.table(['ID', 'Факт', 'Источник', 'Действия'], items.slice(0, 8).sort((a, b) => facts.pinned(b.id) - facts.pinned(a.id)).map((x, j) => [`<code>${esc(x.id ?? 'F' + (j + 1))}</code>${facts.pinned(x.id) ? ' ★' : ''}`, esc(fact(x, j).slice(0, 110)), pv(x) ? tb.badge('LIVE', String(typeof pv(x) === 'object' ? (pv(x).source ?? pv(x).kind ?? 'источник') : pv(x)).slice(0, 24)) : tb.badge('NA', 'источник н/д'), facts.actions(x.id ?? 'F' + (j + 1))])) + '<div id="bmG" style="height:320px;margin-top:8px"></div>';
    if (!B.dataset.fb) { B.dataset.fb = 1; facts.bind(B, prov); }
    await loadScript('./vendor/cytoscape/cytoscape.min.js');
    const nodes = [], edges = [], seen = new Set(); items.slice(0, 60).forEach((x, i) => { const id = 'f' + i; nodes.push({ data: { id, label: fact(x, i).slice(0, 24), k: 'fact' } }); const p = pv(x); if (p) { const sk = 's:' + (typeof p === 'object' ? (p.source ?? p.key ?? p.sha ?? JSON.stringify(p)) : p); if (!seen.has(sk)) { seen.add(sk); nodes.push({ data: { id: sk, label: String(sk.slice(2)).slice(0, 20), k: 'src' } }); } edges.push({ data: { source: id, target: sk } }); } });
    if (!edges.length) { el.querySelector('#bmG').outerHTML = tb.empty('н/д', 'у фактов нет провенанса — связей для графа нет'); return; }
    cy = window.cytoscape({ container: el.querySelector('#bmG'), elements: [...nodes, ...edges], layout: { name: 'cose', animate: false, padding: 24 }, maxZoom: 1.3, style: [{ selector: 'node', style: { label: 'data(label)', color: '#cdbfae', 'font-size': 9, 'background-color': '#ff9e4d', width: 10, height: 10, 'text-valign': 'bottom', 'text-margin-y': 3 } }, { selector: 'node[k="src"]', style: { 'background-color': '#7bd88f', shape: 'round-rectangle' } }, { selector: 'edge', style: { width: 1, 'line-color': 'rgba(212,150,84,.45)' } }] });
  }
  await loadScript('./vendor/echarts/echarts.min.js'); const ec = window.echarts;
  const ac0 = css('--nox-accent', '#fa0'), dim0 = css('--nox-text-dim', '#aaa');
  const tx = css('--nox-text', '#eee'), dim = css('--nox-text-dim', '#aaa'), ac = css('--nox-accent', '#fa0'), line = 'rgba(255,255,255,.12)';
  const na = (id, st, why) => { const c = el.querySelector('#c-' + id); c.querySelector('nox-seal').apply({ ...st, reason: why || st.reason }); c.querySelector('.br-b').innerHTML = tb.empty('н/д', `${why || st.reason} · ${c.dataset.src || ''}`); };
  const mk = (id, opt, h = 300) => { const c = el.querySelector('#c-' + id), b = c.querySelector('.br-b'); b.innerHTML = `<div class="br-ch" style="height:${h}px"></div>`; const ch = ec.init(b.firstChild, null, { renderer: 'canvas' }); ch.setOption({ backgroundColor: 'transparent', textStyle: { color: tx, fontFamily: css('--nox-font-body', 'sans-serif') }, ...opt }); charts.push(ch); try { mirror(b, opt, c.querySelector('.card-title')?.textContent || 'График'); } catch { /* зеркало необязательно */ } return ch; };
  const radar = (id, m, name) => { const mx = Math.max(1, ...m.map((x) => x[1])), top = m.length > 24 ? [...m].sort((a, b) => b[1] - a[1]).slice(0, 24) : m, max = mx <= 1 ? 1 : mx <= 100 ? Math.max(100, mx) : mx;
    mk(id, { tooltip: {}, radar: { indicator: top.map(([n]) => ({ name: String(n).slice(0, 18), max })), axisName: { color: dim }, splitLine: { lineStyle: { color: line } }, splitArea: { show: false }, axisLine: { lineStyle: { color: line } } }, series: [{ type: 'radar', name, data: [{ value: top.map((x) => x[1]), name }], symbolSize: 5, lineStyle: { color: ac, width: 2 }, itemStyle: { color: ac }, areaStyle: { color: ac, opacity: .22 } }] }, 320); };
  async function load() {
    charts.splice(0).forEach((c) => c.dispose()); prov();
    const R = {}; await Promise.all(CARDS.map(async (c) => { R[c.url] ||= await call(c.url); }));
    const set = (c, r) => (el.querySelector('#c-' + c.id).dataset.src = c.url, el.querySelector('#c-' + c.id + ' nox-seal').apply(r.cls));
    for (const c of CARDS) { const r = R[c.url]; set(c, r); const d = r.cls.status === 'LIVE' ? body(r) : null; if (!d) { na(c.id, r.cls, r.cls.status === 'LIVE' ? 'ответ без данных' : r.cls.reason); continue; }
      if (c.id === 'traits') { const m = numMap(d, ['traits', 'values', 'sliders']); m ? radar('traits', m, 'черты') : na('traits', { status: 'NA' }, 'формат ответа /api/traits не распознан (нужен объект имя→число)'); }
      if (c.id === 'eval') { const m = numMap(d, ['scores', 'eval', 'top', 'metrics']); m ? radar('eval', m, 'eval_top') : na('eval', { status: 'NA' }, 'формат eval_top не распознан'); }
      if (c.id === 'pad') { const p = pad(d); if (!p) { na('pad', { status: 'NA' }, 'в selfstate нет PAD'); continue; }
        const g = (n, v, col) => ({ type: 'gauge', center: [col, '58%'], radius: '62%', min: -1, max: 1, startAngle: 200, endAngle: -20, progress: { show: true, width: 10, itemStyle: { color: ac } }, axisLine: { lineStyle: { width: 10, color: [[1, line]] } }, pointer: { show: false }, axisTick: { show: false }, splitLine: { show: false }, axisLabel: { show: false }, detail: { valueAnimation: true, fontSize: 20, color: tx, offsetCenter: [0, '10%'], formatter: v === null ? 'н/д' : '{value}' }, title: { offsetCenter: [0, '60%'], color: dim, fontSize: 12 }, data: [{ value: v === null ? 0 : +v.toFixed(2), name: n }] });
        mk('pad', { series: [g('Удовольствие (P)', p.p, '17%'), g('Возбуждение (A)', p.a, '50%'), g('Доминирование (D)', p.d, '83%')] }, 230);
        el.querySelector('#c-pad .br-b').insertAdjacentHTML('beforeend', `<p class="dim mono" style="margin:6px 0 0">${p.cort != null ? 'CORT ' + esc(p.cort) + ' · ' : ''}${p.anx != null ? 'тревога ' + esc(p.anx) + ' · ' : ''}${p.ceil ? 'потолки: ' + esc(JSON.stringify(p.ceil)) : 'потолки не переданы'} · значения только для чтения</p>`); }
      if (c.id === 'sens') { const h = heat(d); if (!h) { na('sens', { status: 'NA' }, 'в selfstate нет сенсориума (группы → ощущения)'); continue; }
        const vals = h.data.map((x) => x[2]); mk('sens', { tooltip: { position: 'top' }, grid: { left: 110, right: 20, top: 10, bottom: 70 }, xAxis: { type: 'category', data: h.cols, axisLabel: { color: dim, rotate: 50, fontSize: 10 }, splitArea: { show: false } }, yAxis: { type: 'category', data: h.rows, axisLabel: { color: dim } }, visualMap: { min: Math.min(...vals), max: Math.max(...vals), calculable: true, orient: 'horizontal', left: 'center', bottom: 0, textStyle: { color: dim }, inRange: { color: ['#1a0d06', ac, '#fff3d6'] } }, series: [{ type: 'heatmap', data: h.data, itemStyle: { borderColor: 'rgba(0,0,0,.4)', borderWidth: 1 }, emphasis: { itemStyle: { shadowBlur: 10, shadowColor: ac } } }] }, 340); }
    }
  }
  el.querySelector('#brR').addEventListener('click', load);
  const ro = new ResizeObserver(() => charts.forEach((c) => c.resize())); ro.observe(el);
  await load();
  return () => { dead = true; cy?.destroy(); unLive(); ro.disconnect(); charts.forEach((c) => c.dispose()); };
}
