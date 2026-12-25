/* NOX · Пульт Резонанса (колонка 5, «железный человек»): спидометры, кольца, датчики РЕАЛЬНОГО состояния NOX. Дизайнер-2.
   Источники (канон §OPUS-003 / CASC-012…014, паспорт): GET /v7/health (CPU/GPU/VRAM/RAM — поля ищутся по ключам) + /live/signals через api.liveStore:
   presence{state,pulse_hz} · cascade{stage,role,ms} · cores{long,working,task | c01…c08} · context{filled,limit,reserve} · advisors{r1,r2,srch,critic,assembler,draft,…:hot|warming|down} · idle · load{cpu,gpu} · ledger_tail.
   ЧЕСТНО (PRIN-007): каждый датчик — ТОЛЬКО из реального поля; поля нет → «н/д», дуга не рисуется; роли моделей показываются по РОЛЯМ (имена моделей — HOLD владельца).
   Рисование: SVG-кольца/спидометры + uPlot (задержка /v7/health, ≥2 живых замера). */
import { poll, liveStore } from '../api.js';
import uPlot from '../../vendor/uplot/uPlot.esm.js';
import { cssRgb } from '../worlds.js';

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const NA = 'н/д';
/* угол θ — по часовой от «12 часов» */
const pt = (cx, cy, r, th) => [cx + r * Math.sin(th * Math.PI / 180), cy - r * Math.cos(th * Math.PI / 180)];
const arc = (cx, cy, r, a0, a1) => { const [x0, y0] = pt(cx, cy, r, a0), [x1, y1] = pt(cx, cy, r, a1); return `M${x0.toFixed(2)} ${y0.toFixed(2)}A${r} ${r} 0 ${a1 - a0 > 180 ? 1 : 0} 1 ${x1.toFixed(2)} ${y1.toFixed(2)}`; };

/** спидометр 240°: pct == null → только шкала, «н/д», без дуги и стрелки */
function speedo(label, pct, text, unit, tip) {
  const na = pct == null, v = na ? 0 : Math.max(0, Math.min(100, pct)), a = -120 + 2.4 * v;
  let ticks = ''; for (let i = 0; i <= 10; i++) { const th = -120 + 24 * i, [x0, y0] = pt(50, 50, 33, th), [x1, y1] = pt(50, 50, i % 5 ? 36 : 39, th); ticks += `<line x1="${x0.toFixed(1)}" y1="${y0.toFixed(1)}" x2="${x1.toFixed(1)}" y2="${y1.toFixed(1)}"/>`; }
  const [nx, ny] = pt(50, 50, 28, a);
  return `<figure class="rz-g" data-na="${na ? 1 : 0}" title="${esc(tip)}"><svg viewBox="0 0 100 78" role="img" aria-label="${esc(label)}: ${na ? NA : esc(text) + unit}">
    <path class="tr" d="${arc(50, 50, 30, -120, 120)}"/>${na ? '' : `<path class="ar" d="${arc(50, 50, 30, -120, a)}"/>`}<g class="tk">${ticks}</g>
    ${na ? '' : `<line class="nd" x1="50" y1="50" x2="${nx.toFixed(1)}" y2="${ny.toFixed(1)}"/>`}<circle class="hb" cx="50" cy="50" r="2.6"/>
    <text class="vv" x="50" y="68">${na ? NA : esc(text)}</text>${!na && unit ? `<text class="uu" x="50" y="76">${esc(unit)}</text>` : ''}</svg><figcaption>${esc(label)}</figcaption></figure>`;
}
/** кольцо из n сегментов: states[i] ∈ ok|warm|down|na */
function segRing(label, states, center, sub, tip) {
  const n = states.length, gap = 6, w = 360 / n; let d = '';
  states.forEach((s, i) => { const a0 = i * w + gap / 2, a1 = (i + 1) * w - gap / 2; d += `<path class="sg ${s}" d="${arc(50, 50, 38, a0, a1)}"/>`; });
  return `<figure class="rz-g rz-r" title="${esc(tip)}"><svg viewBox="0 0 100 100" role="img" aria-label="${esc(label)}: ${esc(center)} ${esc(sub)}">${d}<text class="vv" x="50" y="52">${esc(center)}</text><text class="uu" x="50" y="64">${esc(sub)}</text></svg><figcaption>${esc(label)}</figcaption></figure>`;
}
/** кольцо-процент */
function pctRing(label, pct, center, sub, tip) {
  const na = pct == null;
  return `<figure class="rz-g rz-r" data-na="${na ? 1 : 0}" title="${esc(tip)}"><svg viewBox="0 0 100 100" role="img" aria-label="${esc(label)}: ${na ? NA : esc(center)}"><circle class="tr" cx="50" cy="50" r="38"/>${na ? '' : `<circle class="ar" cx="50" cy="50" r="38" pathLength="100" stroke-dasharray="${Math.max(0, Math.min(100, pct)).toFixed(1)} 100" transform="rotate(-90 50 50)"/>`}<text class="vv" x="50" y="52">${na ? NA : esc(center)}</text><text class="uu" x="50" y="64">${esc(sub)}</text></svg><figcaption>${esc(label)}</figcaption></figure>`;
}

/* ---- извлечение полей /v7/health (форма ответа не зафиксирована — поиск по ключам) ---- */
function nums(o, p = '', out = [], d = 0) { if (o && typeof o === 'object' && d < 4) for (const [k, v] of Object.entries(o)) { const q = p ? p + '.' + k : k; if (typeof v === 'number' && isFinite(v)) out.push([q, v]); else if (v && typeof v === 'object') nums(v, q, out, d + 1); } return out; }
const pctKey = /(pct|percent|util|load|usage|used_p|%)/i;
const FIELDS = [['cpu', 'CPU', /cpu/i], ['gpu', 'GPU', /gpu(?!.*mem)/i], ['vram', 'VRAM', /vram|gpu.?mem/i], ['ram', 'RAM', /(^|[^a-z])(ram|mem(ory)?)([^a-z]|$)/i]];
function hwField(all, re, liveLoad) {
  const used = all.find(([p, v]) => re.test(p) && /used|usage|cur/i.test(p) && !pctKey.test(p) && v >= 0), tot = all.find(([p, v]) => re.test(p) && /total|max|limit|cap/i.test(p) && v > 0);
  if (used && tot && used[1] <= tot[1] * 1.001) return { pct: used[1] / tot[1] * 100, text: (used[1] / tot[1] * 100).toFixed(0), unit: '%', src: `${used[0]} / ${tot[0]}` };
  const hit = all.find(([p]) => re.test(p) && pctKey.test(p)) || all.find(([p]) => re.test(p));
  if (hit) { const ok = hit[1] >= 0 && hit[1] <= 100 && pctKey.test(hit[0]); return { pct: ok ? hit[1] : null, text: +hit[1].toFixed(1), unit: ok ? '%' : '', src: 'поле ' + hit[0] }; }
  if (typeof liveLoad === 'number' && liveLoad >= 0 && liveLoad <= 100) return { pct: liveLoad, text: +liveLoad.toFixed(0), unit: '%', src: '/live load' };
  return null;
}
/* ---- роли моделей (канон: HOT/WARM; имена моделей — HOLD) ---- */
const ROLES = [['body', 'тело'], ['fast', 'быстрая'], ['context', 'контекст'], ['r1', 'r1'], ['r2', 'r2'], ['srch', 'поиск'], ['critic', 'критик'], ['assembler', 'сборщик']];
const ROLE_ALIAS = { fast: ['fast', 'draft'], body: ['body', 'main'], context: ['context', 'ctx'], assembler: ['assembler', 'assemble'], srch: ['srch', 'search'] };
const norm = (v) => { const s = String(v ?? '').toLowerCase(); if (v === true) return 'ok'; if (v === false) return 'down'; return /^(hot|active|up|ok|live)$/.test(s) ? 'ok' : /^(warm|warming|loading|promot)/.test(s) ? 'warm' : /^(down|off|fail|error|cold|dead)$/.test(s) ? 'down' : 'na'; };
/* ---- стадии каскада (CAN-CASC-002…006): раскрытие → глубина → 2 советника ∥ поиск → критик → сборка ---- */
const STAGES = [['UNFOLD', 'раскрытие', /unfold|раскр/i], ['DEEPEN', 'глубина', /deepen|глуб|direction/i], ['ADV', 'советники', /advis|reason|r1|r2|srch|search|совет|поиск/i], ['CRITIC', 'критик', /critic|крит/i], ['ASSEMBLE', 'сборка', /assembl|wow|сборк/i]];
const hms = (ts) => new Date(ts).toLocaleTimeString('ru-RU');

export function mountResonancePult(host, signal) {
  if (!host || host.querySelector('.rz-p')) return;
  const box = document.createElement('div'); box.className = 'rz-p'; host.append(box);
  let health = null, lat = [], ts = [], u = null, mood = null;
  const render = () => {
    const live = liveStore.state, L = (n) => liveStore.field(n), hOk = health && health.cls.status === 'LIVE';
    const hd = hOk ? (health.data?.data && typeof health.data.data === 'object' ? health.data.data : health.data) : null, all = hd ? nums(hd) : [];
    const load = L('load') || {};
    /* --- сервер --- */
    const hw = FIELDS.map(([k, label, re]) => { const f = hOk || load ? hwField(all, re, k === 'cpu' || k === 'gpu' ? load[k] : undefined) : null; return speedo(label, f ? f.pct : null, f ? f.text : '', f ? f.unit : '', f ? `${label}: ${f.src}` : `${label}: ${hOk ? 'поля нет в /v7/health' : 'нет данных /v7/health'} — н/д`); }).join('');
    /* --- ядра C01–C08 (карта core_map: поле cores.c01…c08; нет — н/д) --- */
    const cr = L('cores'), cs = Array.from({ length: 8 }, (_, i) => { const k = 'c0' + (i + 1); return cr && typeof cr === 'object' && k in cr ? norm(typeof cr[k] === 'object' ? cr[k]?.status ?? cr[k]?.state : cr[k]) : 'na'; });
    const nC = cs.filter((x) => x === 'ok').length, kC = cs.filter((x) => x !== 'na').length;
    const mem = ['long', 'working', 'task'].map((k) => { const v = cr && typeof cr === 'object' && k in cr ? cr[k] : undefined; return `<span class="rz-led ${v === undefined ? 'na' : v ? 'ok' : ''}" title="память ${k.toUpperCase()}: ${v === undefined ? NA : v ? 'попадание (hit)' : 'нет попадания'}"><i></i>${k === 'working' ? 'work' : k}</span>`; }).join('');
    /* --- модели по ролям --- */
    const ad = L('advisors'), rs = ROLES.map(([k]) => { const keys = ROLE_ALIAS[k] || [k]; const kk = ad && typeof ad === 'object' ? keys.find((x) => x in ad) : null; return kk ? norm(ad[kk]) : 'na'; });
    const hot = rs.filter((x) => x === 'ok').length, known = rs.filter((x) => x !== 'na').length;
    const roleList = ROLES.map(([, n], i) => `<span class="rz-role ${rs[i]}" title="роль ${n}: ${{ ok: 'HOT', warm: 'WARM / поднимается', down: 'down', na: 'н/д (поля нет в /live)' }[rs[i]]}"><i></i>${n}</span>`).join('');
    /* --- контекст --- */
    const cx = L('context'), cp = cx && cx.limit > 0 && typeof cx.filled === 'number' ? cx.filled / cx.limit * 100 : null;
    /* --- присутствие / каскад / простой / журнал --- */
    const pr = L('presence'), hz = pr && typeof pr.pulse_hz === 'number' && pr.pulse_hz > 0 ? Math.min(4, Math.max(.25, pr.pulse_hz)) : 0;
    const cc = L('cascade'), stg = cc && cc.stage != null ? String(cc.stage) : '', si = stg ? STAGES.findIndex((x) => x[2].test(stg)) : -1;
    const stages = STAGES.map(([, n], i) => `<li class="${i === si ? 'on' : i < si ? 'done' : ''}">${n}</li>`).join('');
    const idle = L('idle'), led = L('ledger_tail');
    const ok = (s) => (s && s.status === 'LIVE');
    box.innerHTML = `
      <section class="rz-s" aria-label="Присутствие и каскад"><div class="rz-sh"><span class="col-t">Присутствие · каскад</span></div>
        <div class="rz-pres"><span class="rz-pulse ${hz ? 'on' : ''}" style="${hz ? `--hz:${(1 / hz).toFixed(2)}s` : ''}" aria-hidden="true"></span><span class="mono">${pr && pr.state != null ? esc(pr.state) : NA}${hz ? ' · ' + hz.toFixed(2) + ' Гц' : ''}</span><span class="mono dim">${idle && typeof idle === 'object' ? 'простой: ' + (idle.active === false ? 'нет' : idle.active ? 'да' : '') + (idle.since != null ? ' с ' + esc(idle.since) : '') : 'простой: ' + NA}</span></div>
        <ol class="rz-stg" aria-label="Стадии каскада${stg ? ': ' + esc(stg) : ': н/д'}">${stages}</ol>${cc && (cc.role || cc.ms != null) ? `<div class="mono dim rz-line">${cc.role ? 'роль ' + esc(cc.role) : ''}${cc.ms != null ? ' · ' + esc(cc.ms) + ' мс' : ''}${si < 0 && stg ? ' · стадия «' + esc(stg) + '»' : ''}</div>` : ''}</section>
      <section class="rz-s" aria-label="Ядра и модели"><div class="rz-sh"><span class="col-t">Ядра · модели</span></div>
        <div class="rz-two">${segRing('Ядра C01–C08', cs, kC ? `${nC}/${kC}` : NA, kC ? 'в строю' : 'нет данных', cr ? 'cores.c01…c08' : 'нет поля cores.c01…c08 в /live (карта ядер — HOLD) — н/д')}
        ${segRing('Модели · роли', rs, known ? `${hot}/${known}` : NA, known ? 'HOT' : 'нет данных', ad ? 'advisors{…}: HOT / warming / down; имена моделей — HOLD' : 'нет поля advisors в /live — н/д')}</div>
        <div class="rz-leds">${mem}</div><div class="rz-roles">${roleList}</div></section>
      <section class="rz-s" aria-label="Сервер"><div class="rz-sh"><span class="col-t">Сервер</span><span class="mono dim">${hOk ? health.ms + ' мс' : esc(health?.cls?.status === 'OFFLINE' ? 'нет связи' : NA)}</span></div>
        <div class="rz-grid">${hw}${pctRing('Контекст', cp, cp == null ? NA : cp.toFixed(0) + '%', cx && cx.reserve != null ? 'резерв ' + cx.reserve : '', cp == null ? 'нет поля context{filled,limit} в /live — н/д' : `${cx.filled} / ${cx.limit}`)}</div>
        <div class="rz-spark"><span class="col-t">задержка /v7/health, мс</span><div class="u" id="rzU">${lat.length < 2 ? `<span class="mono dim">${NA} — нужно ≥2 живых замера</span>` : ''}</div></div></section>
      <div class="rz-foot mono"><span class="st ${hOk ? 'ok' : ''}"><i></i>/v7/health: ${esc(health ? health.cls.status : 'NA')}</span><span class="st ${ok(live) ? 'ok' : ''}" title="${esc(live.reason || '')}"><i></i>/live: ${esc(live.status)}</span>${Array.isArray(led) ? `<span class="st ok"><i></i>журнал ${led.length}</span>` : ''}${mood ? `<span class="st ok"><i></i>${esc(mood)}</span>` : ''}</div>`;
    const h2 = box.querySelector('#rzU');
    if (lat.length >= 2 && h2) {
      u?.destroy(); const pr2 = document.createElement('i'); pr2.style.cssText = 'position:fixed;visibility:hidden;color:var(--nox-accent)'; document.body.append(pr2);
      const [r0, g0, b0] = cssRgb(getComputedStyle(pr2).color).map((x) => Math.round(x * 255)); pr2.remove();
      u = new uPlot({ width: Math.max(120, h2.clientWidth || 220), height: 56, legend: { show: false }, cursor: { show: false }, scales: { x: { time: false } },
        axes: [{ show: false }, { size: 32, stroke: getComputedStyle(document.documentElement).getPropertyValue('--nox-text-dim').trim() || '#999', font: '10px monospace', grid: { stroke: 'rgba(128,128,128,.14)' } }],
        series: [{}, { stroke: `rgb(${r0},${g0},${b0})`, width: 1.4, fill: `rgba(${r0},${g0},${b0},.14)` }] }, [ts, lat], h2);
    }
  };
  render();
  const stopH = poll('/v7/health', (r) => { health = r; if (r.cls.status === 'LIVE') { lat.push(r.ms); ts.push(Math.round(Date.now() / 1000)); if (lat.length > 60) { lat.shift(); ts.shift(); } } render(); }, 20000);
  const unsub = liveStore.subscribe(() => render());
  const onMood = (e) => { const d = e.detail?.data?.data; mood = e.detail?.cls?.status === 'LIVE' && d && (d.label || d.mood) ? String(d.label || d.mood) : null; render(); };
  document.addEventListener('nox:mood', onMood); if (window.__noxMood) onMood({ detail: window.__noxMood });
  signal?.addEventListener('abort', () => { stopH(); unsub(); u?.destroy(); document.removeEventListener('nox:mood', onMood); box.remove(); }, { once: true });
}
