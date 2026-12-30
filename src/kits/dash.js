/* NOX · Системный дашборд на ГОТОВЫХ блоках Tabler 1.8.2 (MIT): page-header, stat-chart, stat-tile, table-card, datagrid-card — разметка дословно из демо.
   Адаптер: наполнение живыми полями (/v7/*, /live) и график ECharts в слот блока. Нет данных → «н/д» + причина, ничего не имитируется. */
import { call, poll, liveStore } from '../api.js';
import { FIELDS, nums, pctKey } from '../ds2/pult.js';
import { SETS, show } from '../ds2/livefields.js';
import { icon, iconPh } from '../icons.js';
import { kitRoot, kitJs, block, esc } from './kit.js';
import * as tb from './tb.js';
const SRC = { status: ['/v7/health', '/v7/state/mood_ui', '/presence/state'], dispatcher: ['/v7/state/dsp_state', '/v7/health'], hw: ['/v7/health'], system: ['/v7/state/eval_top', '/v7/state/self_atlas', '/v7/health'] };
const BADGE = { LIVE: ['success', 'LIVE'], HOLD: ['warning', 'HOLD'], OFFLINE: ['secondary', 'OFFLINE'], FAIL: ['danger', 'FAIL'], NA: ['secondary', 'н/д'] };
const H = (html) => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; };
/* «События» и «Журнал» (маршруты events и journal) читают одно хранилище nox.journal.
   Здесь — одна лента: все записи (без обрезки до 50), фильтр по категории, статус уведомлений /v7/state/notify (реальный ответ или н/д). Ничего не удаляется. */
const readJournal = () => { try { const a = JSON.parse(localStorage.getItem('nox.journal')); return Array.isArray(a) ? a : []; } catch { return []; } };
async function mergedTimeline(root, sig) {
  await tb.ready(root);   // блоки tb.card/tb.table/tb.empty грузятся из того же набора Tabler
  const wrap = document.createElement('div'); wrap.className = 'row row-cards mt-0'; root.querySelector('.container-xl').append(wrap);   // своя строка под сеткой: не наезжает на карточки
  const host = document.createElement('div'); host.className = 'col-12'; wrap.append(host);
  const cell = (s) => esc(s ?? 'н/д');
  const draw = (cat = '') => {
    const every = readJournal().slice().sort((a, b) => (b.ts || 0) - (a.ts || 0));
    const catOf = (x) => x.cat || 'без категории';
    const cats = [...new Set(every.map(catOf))].sort();
    const rows = every.filter((x) => !cat || catOf(x) === cat);
    const opts = ['<option value="">все категории</option>', ...cats.map((c) => `<option value="${esc(c)}"${c === cat ? ' selected' : ''}>${esc(c)}</option>`)].join('');
    const state = (x) => (x.ok === false ? '<span class="badge bg-danger-lt">не выполнено</span>' : x.ok ? '<span class="badge bg-success-lt">выполнено</span>' : '<span class="badge bg-secondary-lt">н/д</span>');
    const body = `<div class="d-flex gap-2 align-items-center flex-wrap mb-2"><label class="small" for="evCat">Категория</label><select class="form-select form-select-sm" id="evCat" style="max-width:240px;min-height:44px">${opts}</select><span class="small text-secondary">показано ${rows.length} из ${every.length} · ничего не удалено</span></div>` +
      (rows.length
        ? tb.table(['Время', 'Категория', 'Событие', 'Итог', 'Квитанция'], rows.map((x) => [cell(x.ts ? new Date(x.ts).toLocaleString('ru-RU') : null), cell(catOf(x)), cell(x.title || JSON.stringify(x).slice(0, 160)), state(x), `<span class="mono small">${cell(x.receipt ? JSON.stringify(x.receipt).slice(0, 120) : null)}</span>`]))
        : tb.empty('Событий нет', 'Записи появятся после действий с вашим согласием.')) +
      '<div class="mt-3 small" id="evNotify"><span class="text-secondary">уведомления: запрос…</span></div>';
    host.innerHTML = tb.card('События и журнал', 'одна лента: журнал действий и уведомления K1', body);
  };
  host.addEventListener('change', (e) => { if (e.target.id === 'evCat') draw(e.target.value); }, { signal: sig });
  draw();
  call('/v7/state/notify').then((r) => {
    const n = host.querySelector('#evNotify'); if (!n) return;
    n.innerHTML = `уведомления K1: ${tb.badge(r.cls.status)} <span class="text-secondary">${cell(r.cls.status === 'LIVE' ? 'ответ получен' : r.cls.reason)}</span>`;
  });
}
export async function mount(el, route, sig) {
  const root = await kitRoot(el, 'tabler'), id = route.id, rows = {}, lat = [], st = { ok: 0, all: 0 };
  const [hd, chart, tile, tbl, grid] = await Promise.all(['page-header', 'stat-chart', 'stat-tile', 'table-card', 'datagrid-card'].map((n) => block('tabler', n)));
  const head = H(hd); head.querySelector('.page-pretitle').textContent = 'NOX HELION · ' + route.tpl; head.querySelector('.page-title').textContent = route.title;
  head.querySelector('.col-auto').innerHTML = '<nox-state id="kLive" compact label="/live"></nox-state>';
  const c1 = H(chart); c1.querySelector('.subheader').textContent = 'Ответ /v7/health, мс'; c1.querySelector('.me-auto').remove(); c1.querySelector('style')?.remove();
  const slot = c1.querySelector('#chart-visitors'); slot.removeAttribute('id'); slot.style.height = '96px'; c1.classList.add('h-100');
  const IC = { ok: 'heart-rate-monitor', cpu: 'cpu', gpu: 'sparkles', vram: 'memory', ram: 'hard-drives', live: 'broadcast' };
  const tiles = [['ok', 'успешных опросов'], ...FIELDS.map(([k, l]) => [k, l]), ['live', 'канал /live']].map(([k, l]) => { const t = H(tile); t.dataset.k = k;
    t.querySelector('.avatar').innerHTML = ['vram', 'ram', 'live'].includes(k) ? iconPh(IC[k], 22) : icon(IC[k], 22); t.querySelector('.fw-medium').textContent = '—'; t.querySelector('.text-secondary').textContent = l; return t.outerHTML; });
  c1.querySelector('.h1').textContent = '—'; c1.querySelector('.text-secondary').textContent = 'Ждём первый ответ';   // демо-числа шаблона Tabler не показываем
  const t2 = H(tbl); t2.querySelector('.card-title').textContent = 'Источники'; t2.querySelector('.card-subtitle').textContent = 'Опрос каждые 20 с. Статус — из тела ответа и транспорта, не придумывается.';
  t2.querySelector('thead tr').innerHTML = '<th>Эндпоинт</th><th>Статус</th><th>мс</th><th>Причина</th>';
  const tb = t2.querySelector('tbody'); tb.innerHTML = '';
  const g2 = H(grid), set = SETS[id]; g2.querySelector('.card-title').textContent = 'Живые сигналы /live'; g2.querySelector('.card-header').insertAdjacentHTML('beforeend', '<span class="card-subtitle ms-auto mb-0 small"></span>'); g2.querySelector('.datagrid').innerHTML = set.map(([k, t]) => `<div class="datagrid-item" data-k="${k}"><div class="datagrid-title">${esc(t)}</div><div class="datagrid-content text-secondary">н/д</div></div>`).join('');
  root.innerHTML = ''; root.append(head);
  root.insertAdjacentHTML('beforeend', `<div class="page-body mt-0"><div class="container-xl"><div class="row row-deck row-cards"><div class="col-lg-5"></div><div class="col-lg-7"><div class="row row-cards row-deck">${tiles.map((t) => `<div class="col-6 col-md-4">${t}</div>`).join('')}</div></div><div class="col-12" data-s="t"></div><div class="col-12" data-s="g"></div></div></div></div>`);
  root.querySelector('.col-lg-5').append(c1); root.querySelector('[data-s=t]').append(t2); root.querySelector('[data-s=g]').append(g2);
  if (id === 'dispatcher') mergedTimeline(root, sig);   // «События» + «Журнал» — одна лента, без обрезки (см. mergedTimeline)
  const put = (k, v, note) => { const t = root.querySelector(`.card-sm[data-k="${k}"]`); if (!t) return; t.querySelector('.fw-medium').textContent = v ?? '—'; if (note) t.querySelector('.text-secondary').textContent = note; };
  let ch = null; await kitJs('../echarts/echarts.min.js'); const paintChart = () => { if (lat.length < 2 || !window.echarts) { slot.innerHTML = '<div class="text-secondary small p-3">График появится, когда сервер ответит дважды и более</div>'; return; }
    if (!ch) { slot.innerHTML = ''; ch = echarts.init(slot); sig.addEventListener('abort', () => ch.dispose()); }
    ch.setOption({ grid: { left: 36, right: 8, top: 8, bottom: 18 }, xAxis: { type: 'category', show: false, data: lat.map((_, i) => i) }, yAxis: { type: 'value', axisLabel: { color: '#9c8f80', fontSize: 10 }, splitLine: { lineStyle: { color: 'rgba(212,150,84,.15)' } } }, series: [{ type: 'line', data: lat, smooth: true, showSymbol: false, lineStyle: { color: '#ff9e4d', width: 2 }, areaStyle: { color: 'rgba(198,131,60,.25)' } }] }); };
  const row = (u, r) => { const [c, l] = BADGE[r.cls.status] || BADGE.NA; const tr = rows[u] ||= tb.appendChild(document.createElement('tr'));
    tr.innerHTML = `<td class="mono">${esc(u)}</td><td><span class="badge bg-${c}-lt">${l}</span></td><td class="text-secondary">${r.net ? 'н/д' : r.ms}</td><td class="text-secondary">${r.cls.status === 'LIVE' ? esc(r.cls.reason || '—') : 'сервер не подключён'}</td>`; };
  SRC[id].forEach((u) => { const stop = poll(u, (r) => { row(u, r); if (u !== '/v7/health') return; const live = r.cls.status === 'LIVE'; st.all++; if (live) { st.ok++; lat.push(r.ms); if (lat.length > 60) lat.shift(); }
    c1.querySelector('.h1').textContent = r.net ? '—' : r.ms; c1.querySelector('.text-secondary').textContent = live ? 'LIVE · измерено клиентом' : 'Сервер не подключён — замеров пока нет'; put('ok', `${st.ok}/${st.all}`, 'успешных опросов');
    const all = live ? nums(r.data?.data && typeof r.data.data === 'object' ? r.data.data : r.data) : []; for (const [k, l, re] of FIELDS) { const h = all.find(([p]) => re.test(p)); put(k, h ? +h[1].toFixed(1) + (pctKey.test(h[0]) ? '%' : '') : null, h ? 'поле ' + h[0] : live ? l + ' · поля нет в ответе' : l + ' · ' + r.cls.status); } paintChart(); }, 20000); sig.addEventListener('abort', stop); });
  const un = liveStore.subscribe((S) => { root.querySelector('#kLive')?.apply?.({ status: S.status, reason: S.reason, source: '/live/signals', ts: S.ts }); const ok = S.status === 'LIVE'; put('live', ok ? 'LIVE' : '—', ok ? 'канал /live' : 'канал /live · ждёт сервер');
    g2.querySelector('.card-subtitle')?.replaceChildren(ok ? 'канал /live: LIVE' : 'ждём сервер NOX (канал /live не подключён)');
    for (const [k] of set) { const v = show(liveStore.field(k)) ?? '—', c = g2.querySelector(`[data-k="${k}"] .datagrid-content`); if (c) { c.textContent = v === 'н/д' ? '—' : v; c.classList.toggle('text-secondary', v === 'н/д'); } } }); sig.addEventListener('abort', un);
}
