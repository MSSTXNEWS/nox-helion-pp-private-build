/* NOX · Виджеты на ПК (ref03): гряда-график героем, кольца и плитки. Сетка — GridStack (перетащить, размер, скрыть, сброс), графики — ECharts. */
import { db } from '../../lib/db.js';
import { frame, glass, title, charts, gauge, glow, fade, script, esc, DIM, LINE, INK, HI, SAND, RED } from './pk.js';

const KEY = 'nox.widgets.pk2'; // клетка = половина плитки 2×1: размеры только 2×1 и 4×2
const DEF = [['clock', 0, 0, 2, 1], ['focus', 0, 1, 2, 1], ['ridge', 2, 0, 4, 2], ['tasks', 6, 0, 2, 1], ['cal', 6, 1, 2, 1], ['bars', 0, 2, 4, 2], ['store', 4, 2, 2, 1], ['heap', 6, 2, 2, 1], ['net', 4, 3, 2, 1], ['notes', 6, 3, 2, 1]];
const chart = '<div class="wg-ch"></div>';
const state = (src, every) => `<nox-state src="${src}" every="${every}" label="${src}"></nox-state>`;
const CAT = {
  ridge: ['Гряда активности · 14 дней', chart], clock: ['Время', '<div class="wg-time"></div><div class="wg-date"></div><div class="wg-sec"><i></i></div>'],
  tasks: ['Задачи с доски', chart], bars: ['События по дням · столбцы', chart], focus: ['Фокус', '<div class="pk-ft">25:00</div><button type="button" data-focus>Старт / сброс</button>'],
  store: ['Хранилище', chart], heap: ['Память вкладки', chart], battery: ['Батарея', chart], notes: ['Последние заметки', '<ul class="wg-list"></ul>'],
  cal: ['Месяц', '<div class="pk-mcal"></div>'], net: ['Сеть', '<div class="wg-big"></div><div class="wg-dim"></div>'],
  health: ['Тело (health)', state('/v7/health', 20000)], mood: ['Настроение', state('/v7/state/mood_ui', 30000)], presence: ['Присутствие', state('/presence/state', 30000)], queue: ['Очередь задач', state('/v7/state/act_queue', 30000)], scene: ['Сцена', '<div class="wg-big"></div>']
};
const LS = (k) => { try { return JSON.parse(localStorage.getItem(k)) || []; } catch { return []; } };
export async function mount(el, ctx) {
  const root = frame(el, 'widgets', 'bastion_dusk', `${title('widgets', 'Виджеты', 'живые данные этого браузера · раскладка хранится здесь', `<button type="button" data-edit aria-pressed="false">Настроить плитки</button><select id="wgAdd" aria-label="Добавить виджет"><option value="">+ виджет</option>${Object.entries(CAT).map(([k, v]) => `<option value="${k}">${esc(v[0])}</option>`).join('')}</select><button type="button" data-reset>Сбросить</button>`)}<div class="grid-stack"></div>`);
  if (!document.getElementById('gsCss')) { const l = document.createElement('link'); l.id = 'gsCss'; l.rel = 'stylesheet'; l.href = new URL('../../../vendor/gridstack/gridstack.min.css', import.meta.url).href; document.head.append(l); }
  const ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal });
  const [E] = await Promise.all([charts(), script('gridstack/gridstack-all.js')]);
  if (!root.isConnected) { E.dispose(); return; }
  const cell = Math.max(150, Math.floor((root.clientHeight - 74) / 4));
  const grid = window.GridStack.init({ column: 8, cellHeight: cell, margin: 5, float: true, staticGrid: true, animate: !matchMedia('(prefers-reduced-motion: reduce)').matches, resizable: { handles: 'se' } }, root.querySelector('.grid-stack'));
  let data = { cols: [], notes: [], days: Array.from({ length: 14 }, () => ({ 'доска': 0, 'заметки': 0, 'финансы': 0, 'диалоги': 0 })), store: null, bat: null }, fEnd = 0;
  const d0 = () => new Date().setHours(0, 0, 0, 0);
  const collect = async () => {
    const days = Array.from({ length: 14 }, () => ({ 'доска': 0, 'заметки': 0, 'финансы': 0, 'диалоги': 0 }));
    const add = (t, k) => { const x = +new Date(t || 0); if (!x) return; const i = x >= d0() ? 13 : 13 - Math.ceil((d0() - x) / 864e5); if (i >= 0) days[i][k]++; };
    const B = await db.boards.get('main').catch(() => null), cols = B?.cols || []; cols.forEach((c) => c.cards.forEach((k) => add(k.ts, 'доска')));
    const notes = LS('nox.notes'); notes.forEach((n) => add(n.ts || n.updated || n.at, 'заметки'));
    LS('nox.chat.threads').forEach((t) => add(t.ts, 'диалоги'));
    try { const { ndb } = await import('../../nx13/kit.js'); (await ndb.items.where('kind').equals('fin').toArray()).forEach((x) => add(x.day, 'финансы')); } catch { /* нет базы */ }
    const soon = (p) => Promise.race([p, new Promise((ok) => setTimeout(ok, 1500, null))]).catch(() => null);
    const [store, bat] = await Promise.all([soon(navigator.storage?.estimate()), soon(navigator.getBattery?.())]);
    data = { cols, notes, days, store, bat };
  };
  const q = (k) => root.querySelectorAll(`[data-k="${k}"] .gs-b`);
  const paint = (k) => q(k).forEach((b) => {
    const ch = b.querySelector('.wg-ch');
    if (k === 'ridge') {
      const names = ['доска', 'заметки', 'финансы', 'диалоги'], col = [HI, SAND, RED, '#8d7148'], sum = data.days.reduce((s, d) => s + names.reduce((a, n) => a + d[n], 0), 0);
      E.set(ch, { grid: { left: 34, right: 10, top: 30, bottom: 22 }, legend: { right: 6, top: 0, textStyle: { color: DIM, fontSize: 10 }, itemHeight: 2 }, tooltip: { trigger: 'axis', backgroundColor: '#1d1512', borderColor: LINE, textStyle: { color: INK } },
        xAxis: { type: 'category', boundaryGap: false, data: data.days.map((_, i) => new Date(d0() - (13 - i) * 864e5).getDate()), axisLabel: { color: DIM }, axisLine: { lineStyle: { color: LINE } }, axisTick: { show: false } },
        yAxis: { type: 'value', minInterval: 1, max: sum ? undefined : 10, axisLabel: { color: DIM }, splitLine: { lineStyle: { color: LINE } } },
        series: names.map((n, i) => ({ name: n, type: 'line', stack: 'a', smooth: .4, smoothMonotone: 'x', showSymbol: false, data: sum ? data.days.map((d) => d[n]) : [], lineStyle: { width: 2, color: col[i], ...glow(col[i], 16) }, itemStyle: { color: col[i] }, areaStyle: { color: fade(col[i], .7) } })),
        graphic: sum ? [] : [{ type: 'text', left: 'center', top: 'middle', style: { text: 'НЕТ ДАННЫХ', fill: DIM, font: '12px sans-serif' } }] });
    } else if (k === 'bars') {
      const names = ['доска', 'заметки', 'финансы', 'диалоги'], col = [HI, SAND, RED, '#8d7148'], sum = data.days.reduce((a, d) => a + names.reduce((x, n) => x + d[n], 0), 0);
      E.set(ch, { grid: { left: 34, right: 10, top: 30, bottom: 22 }, legend: { right: 6, top: 0, textStyle: { color: DIM, fontSize: 10 } }, tooltip: { trigger: 'axis', backgroundColor: '#1d1512', borderColor: LINE, textStyle: { color: INK } },
        xAxis: { type: 'category', data: data.days.map((_, i) => new Date(d0() - (13 - i) * 864e5).getDate()), axisLabel: { color: DIM }, axisLine: { lineStyle: { color: LINE } }, axisTick: { show: false } },
        yAxis: { type: 'value', minInterval: 1, max: sum ? undefined : 10, axisLabel: { color: DIM }, splitLine: { lineStyle: { color: LINE } } },
        series: names.map((n, i) => ({ name: n, type: 'bar', stack: 'a', barMaxWidth: 22, data: sum ? data.days.map((d) => d[n]) : [], itemStyle: { color: col[i] } })),
        graphic: sum ? [] : [{ type: 'text', left: 'center', top: 'middle', style: { text: 'НЕТ ДАННЫХ', fill: DIM, font: '12px sans-serif' } }] });
    } else if (k === 'tasks') {
      const n = data.cols.reduce((a, c) => a + c.cards.length, 0);
      E.set(ch, { grid: { left: 30, right: 8, top: 10, bottom: 20 }, xAxis: { type: 'category', data: data.cols.map((c) => c.title), axisLabel: { color: DIM, fontSize: 10 }, axisLine: { lineStyle: { color: LINE } }, axisTick: { show: false } },
        yAxis: { type: 'value', minInterval: 1, max: n ? undefined : 10, axisLabel: { color: DIM }, splitLine: { lineStyle: { color: LINE } } },
        series: [{ type: 'bar', barMaxWidth: 34, label: { show: !!n, position: 'top', color: INK }, data: n ? data.cols.map((c, i) => ({ value: c.cards.length, itemStyle: { color: [SAND, HI, RED][i % 3] } })) : [] }],
        graphic: n ? [] : [{ type: 'text', left: 'center', top: 'middle', style: { text: 'НЕТ ДАННЫХ', fill: DIM, font: '12px sans-serif' } }] });
    } else if (k === 'store') {
      const s = data.store, u = s?.usage ?? null; E.set(ch, gauge(s?.quota ? u / s.quota : null, u == null ? '—' : (u / 1048576).toFixed(1), 'МБ ЗАНЯТО', HI, 18));
    } else if (k === 'heap') {
      const m = performance.memory; E.set(ch, gauge(m ? m.usedJSHeapSize / m.jsHeapSizeLimit : null, m ? String(Math.round(m.usedJSHeapSize / 1048576)) : '—', 'МБ', SAND, 18));
    } else if (k === 'battery') {
      const p = data.bat?.level; E.set(ch, gauge(p ?? null, p == null ? '—' : Math.round(p * 100) + '%', data.bat?.charging ? 'ЗАРЯЖАЕТСЯ' : 'ЗАРЯД', RED, 18));
    } else if (k === 'notes') {
      const a = data.notes.slice(0, 5); b.querySelector('ul').innerHTML = a.length ? a.map((n) => `<li><a href="#/notes">${esc(String(n.t || n.title || 'Без названия').slice(0, 44))}</a></li>`).join('') : '<li class="pk-na">заметок пока нет</li>';
    } else if (k === 'cal') {
      const n = new Date(), y = n.getFullYear(), m = n.getMonth(), lead = (new Date(y, m, 1).getDay() + 6) % 7, len = new Date(y, m + 1, 0).getDate();
      b.querySelector('.pk-mcal').innerHTML = ['пн', 'вт', 'ср', 'чт', 'пт', 'сб', 'вс'].map((d) => `<em>${d}</em>`).join('') + '<i></i>'.repeat(lead) + Array.from({ length: len }, (_, i) => `<b class="${i + 1 === n.getDate() ? 'on' : ''}">${i + 1}</b>`).join('');
    } else if (k === 'net') {
      const c = navigator.connection; b.querySelector('.wg-big').textContent = navigator.onLine ? (c?.downlink ? c.downlink + ' Мбит/с' : 'в сети') : 'нет сети'; b.querySelector('.wg-dim').textContent = [c?.effectiveType, c?.rtt != null ? 'отклик ' + c.rtt + ' мс' : ''].filter(Boolean).join(' · ');
    }
  });
  const tick = () => {
    const n = new Date();
    root.querySelectorAll('[data-k=clock] .gs-b').forEach((b) => { b.querySelector('.wg-time').textContent = n.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }); b.querySelector('.wg-date').textContent = n.toLocaleDateString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long' }); b.querySelector('.wg-sec i').style.width = (n.getSeconds() / .59) + '%'; });
    const m = fEnd ? Math.max(0, fEnd - Date.now()) : 25 * 6e4; root.querySelectorAll('.pk-ft').forEach((f) => (f.textContent = `${String(Math.floor(m / 6e4)).padStart(2, '0')}:${String(Math.floor(m / 1000) % 60).padStart(2, '0')}`));
    const s = ctx.scene; root.querySelectorAll('[data-k=scene] .wg-big').forEach((x) => (x.textContent = s?.ok ? `${s.level} · ${s.fps || '—'} к/с` : 'сцена недоступна'));
  };
  const mk = (k, x, y, w = 2, h = 1) => {
    const it = document.createElement('div'); it.className = 'grid-stack-item'; it.setAttribute('gs-id', k);
    for (const [a, v] of [['gs-w', w], ['gs-h', h], ['gs-x', x], ['gs-y', y]]) if (v != null) it.setAttribute(a, v); if (x == null) it.setAttribute('gs-auto-position', 'true');
    it.innerHTML = `<div class="grid-stack-item-content"><section class="pk-p wg wg-${k}" data-k="${k}"><h2>${esc(CAT[k][0])}<button type="button" data-size aria-label="Размер: 2×1 или 4×2">⤢</button><button type="button" data-hide aria-label="Скрыть">✕</button></h2><div class="gs-b">${CAT[k][1]}</div></section></div>`;
    glass(it); grid.el.append(it); grid.makeWidget(it); paint(k); tick();
  };
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(grid.save(false).map((n) => [String(n.id), n.x, n.y, n.w, n.h]))); } catch { /* нет хранилища */ } };
  const repaint = () => ['ridge', 'bars', 'tasks', 'store', 'heap', 'battery', 'notes', 'net'].forEach(paint);
  let lay = LS(KEY); (lay.length ? lay : DEF).forEach(([k, ...p]) => CAT[k] && mk(k, ...p));
  grid.on('change added removed', save);
  collect().then(() => { if (!ac.signal.aborted) repaint(); }); // плитки видны сразу, данные — по мере готовности
  on(root, 'change', (e) => { if (e.target.id !== 'wgAdd' || !e.target.value) return; const k = e.target.value; e.target.value = ''; if (!root.querySelector(`[data-k="${k}"]`)) mk(k); });
  on(root, 'click', (e) => {
    const h = e.target.closest('[data-hide]'); if (h) grid.removeWidget(h.closest('.grid-stack-item'));
    const z = e.target.closest('[data-size]'); if (z) { const it = z.closest('.grid-stack-item'), big = it.gridstackNode.w > 2; grid.update(it, big ? { w: 2, h: 1 } : { w: 4, h: 2 }); paint(it.getAttribute('gs-id')); }
    const ed = e.target.closest('[data-edit]'); if (ed) { const on2 = ed.getAttribute('aria-pressed') !== 'true'; ed.setAttribute('aria-pressed', on2); ed.textContent = on2 ? 'Готово' : 'Настроить плитки'; root.classList.toggle('wg-edit', on2); grid.setStatic(!on2); }
    if (e.target.closest('[data-reset]')) { grid.off('change added removed'); grid.removeAll(); localStorage.removeItem(KEY); DEF.forEach(([k, ...p]) => mk(k, ...p)); grid.on('change added removed', save); }
    if (e.target.closest('[data-focus]')) { fEnd = fEnd ? 0 : Date.now() + 25 * 6e4; tick(); }
  });
  const t = setInterval(tick, 1000), t2 = setInterval(async () => { if (document.hidden) return; await collect(); repaint(); }, 15000);
  return () => { clearInterval(t); clearInterval(t2); ac.abort(); E.dispose(); grid.destroy(false); };
}
