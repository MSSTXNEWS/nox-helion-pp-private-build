/* NOX · раздел «Консилиум»: панель (2 ползунка + 4 переключателя + профили + план волн), чат-страница с живым монитором и читалка справа.
   Готовое: Web Awesome 3.15 (wa-slider/wa-switch/wa-button-group/wa-number-ticker/wa-progress-ring/wa-tab-group/wa-copy-button/wa-details),
   Motion 14 (пружинные появления), uPlot 1.6 (график ресурсов), marked 18 + DOMPurify 3 (читалка). Логика движка НЕ дублируется — клиент engine.js → POST /council + SSE + журнал.
   Нет движка → автономный режим: настройки и предварительный план, живые поля «Н/Д · журнал живого запуска недоступен». */
import { marked } from '../../vendor/marked.esm.js';
import DOMPurify from '../../vendor/purify.es.mjs';
import uPlot from '../../vendor/uplot/uPlot.esm.js';
import { icon } from '../icons.js';
import { mountMini } from '../components/nox-mini.js';
import * as M from '../consilium/model.js';
import * as E from '../consilium/engine.js';

marked.setOptions({ gfm: true, breaks: true });
DOMPurify.addHook('afterSanitizeAttributes', (n) => { if (n.tagName === 'A') { n.setAttribute('target', '_blank'); n.setAttribute('rel', 'noopener noreferrer'); } });
const md = (t) => DOMPurify.sanitize(marked.parse(t || ''), { USE_PROFILES: { html: true } });
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const LS = { j(k, d) { try { return JSON.parse(localStorage.getItem(k) ?? 'null') ?? d; } catch { return d; } }, w(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } } };
const NA = 'Н/Д · журнал живого запуска недоступен';
const REDUCE = () => matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.noxReduce === '1';
let motionP; const motion = () => (motionP ||= new Promise((ok) => { if (window.Motion) return ok(window.Motion); const s = document.createElement('script'); s.src = './vendor/motion/motion.js'; s.onload = () => ok(window.Motion); s.onerror = () => ok(null); document.head.append(s); }));
const pop = async (el) => { if (REDUCE() || !el) return; const m = await motion(); if (!m?.animate) return;
  try { const a = m.animate(el, { opacity: [0, 1], y: [8, 0], scale: [.985, 1] }, { type: 'spring', stiffness: 260, damping: 26 }); const clear = () => { el.style.removeProperty('opacity'); el.style.removeProperty('transform'); }; (a.finished || a).then?.(clear, clear); setTimeout(clear, 1500); } catch { el.style.removeProperty('opacity'); } };
const ST_RU = { thinking: 'думает', done: 'готов', failed: 'сбой', replaced: 'заменён' };

const TPL = `
<div class="cs" data-reader="closed">
  <section class="cs-panel panel" aria-label="Панель консилиума">
    <div class="cs-h"><h1>Консилиум</h1><nox-state id="engState" compact label="Движок"></nox-state><wa-button id="engRetry" appearance="plain" size="s" title="Проверить движок" aria-label="Проверить движок"><span slot="start">${icon('refresh', 16)}</span></wa-button></div>
    <p class="dim cs-sub">Мега-панель: сколько советников и сколько волн. Движок считает, панель показывает.</p>
    <div class="cs-prof" role="group" aria-label="Профили"><div class="cs-profs">${M.PROFILES.map((p) => `<wa-button size="s" data-prof="${p.id}" appearance="outlined"><b>${p.label}</b>&nbsp;<span class="mono dim">${p.models}×${p.waves}</span></wa-button>`).join('')}</div></div>
    <div class="cs-sl"><wa-slider id="slM" label="Модели (советники)" min="${M.RANGE.models[0]}" max="${M.RANGE.models[1]}" step="1" value="5" with-markers with-tooltip></wa-slider><output id="vM" class="cs-v mono">5</output></div>
    <div class="cs-sl"><wa-slider id="slW" label="Волны" min="${M.RANGE.waves[0]}" max="${M.RANGE.waves[1]}" step="1" value="7" with-tooltip></wa-slider><output id="vW" class="cs-v mono">7</output></div>
    <div class="cs-cap"><div><span class="dim">верхняя граница экспертиз</span><div class="cs-capn"><wa-number-ticker id="capT" value="35" duration="500" easing="easeOutCubic"></wa-number-ticker></div></div><div class="mono dim" id="capF">5 × 7</div><wa-progress-ring id="capR" value="35" label="доля от максимума 200"></wa-progress-ring></div>
    <div class="cs-sw">
      <wa-switch id="swA" checked hint="пропуск пустых волн">Адаптивные волны</wa-switch>
      <wa-switch id="swS" checked hint="сильные модели в ключевых этапах">Старшие советники</wa-switch>
      <wa-switch id="swF" checked hint="верификация утверждений">Расширенная проверка фактов</wa-switch>
      <wa-switch id="swP" hint="больше слотов одновременно">Макс. параллельность</wa-switch>
    </div>
    <div class="cs-act"><wa-button id="copyCfg" appearance="outlined" size="s"><span slot="start">${icon('copy', 16)}</span>Копировать конфигурацию</wa-button><span id="copyOk" class="dim" role="status"></span></div>
    <div class="cs-limit" id="limit" hidden></div>
    <details class="cs-json" open><summary>Конфигурация (JSON)</summary><pre id="cfgJson" class="mono"></pre></details>
    <h2 class="cs-h2">План волн <span id="planSrc" class="dim mono"></span></h2>
    <div id="plan" class="cs-plan" role="list" aria-label="План волн"></div>
  </section>

  <section class="cs-main" aria-label="Чат консилиума">
    <div class="cs-thread panel" id="thread" aria-live="polite"><div class="cs-empty" id="empty"><div class="cs-orb" aria-hidden="true"></div><h2>Поставьте задачу совету</h2><p class="dim">Задача уходит в движок консилиума (<code>POST /council</code>) с конфигурацией слева. Каждый шаг волн виден здесь в реальном времени, любой ответ можно открыть справа и читать отдельно.</p></div></div>
    <div class="cs-composer panel"><wa-textarea id="task" rows="2" resize="auto" placeholder="Задача для консилиума…" label="Задача" with-label></wa-textarea>
      <div class="cs-cact"><wa-button id="runBtn" variant="brand"><span slot="start">${icon('player-play', 18)}</span>Запустить совет</wa-button><wa-button id="stopBtn" variant="danger" appearance="outlined" disabled><span slot="start">${icon('player-stop', 16)}</span>Стоп</wa-button><span id="runNote" class="dim"></span></div></div>
    <wa-details class="cs-mini" id="mini" summary="Мини-чат НОКС"><div id="miniHost"></div></wa-details>
  </section>

  <aside class="cs-reader panel" id="reader" aria-label="Читалка" hidden>
    <div class="cs-rh"><b>Читалка</b><span class="dim" id="rCount"></span><span class="nx-il-flex-1"></span><wa-button id="rClose" appearance="plain" size="s" aria-label="Закрыть читалку"><span slot="start">${icon('x', 18)}</span></wa-button></div>
    <wa-tab-group id="rTabs" placement="top"></wa-tab-group>
  </aside>
</div>`;

export async function mount(el, ctx) {
  el.innerHTML = `<div class="page cs-page">${TPL}</div>`;
  await Promise.all(['wa-slider', 'wa-switch', 'wa-tab-group', 'wa-details'].map((t) => Promise.race([customElements.whenDefined(t), new Promise((r) => setTimeout(r, 3000))])));
  const $ = (s) => el.querySelector(s), root = $('.cs');
  const ac = new AbortController(), sig = ac.signal;
  const saved = LS.j('nox.consilium.cfg', {});
  const S = { cfg: { models: saved.models ?? 5, waves: saved.waves ?? 7, adaptive: saved.adaptive ?? true, seniors: saved.seniors ?? true, fact_check: saved.fact_check ?? true, parallelism: saved.parallelism ?? false },
    reg: null, online: false, run: null, runAC: null, runEl: null, docs: [], tick: 0 };
  const cfg = () => M.makeConfig(S.cfg);

  /* ---------- панель ---------- */
  const sync = (src) => {
    const c = cfg(), cp = M.cap(c.models, c.waves), prof = M.matchProfile(c.models, c.waves);
    $('#slM').value = c.models; $('#slW').value = c.waves; $('#vM').textContent = c.models; $('#vW').textContent = c.waves;
    $('#swA').checked = c.adaptive; $('#swS').checked = c.seniors; $('#swF').checked = c.fact_check; $('#swP').checked = c.parallelism;
    const t = $('#capT'); t.setAttribute('value', cp); if ('value' in t) t.value = cp; $('#capF').textContent = `${c.models} × ${c.waves}`; $('#capR').value = Math.round(cp / (M.RANGE.models[1] * M.RANGE.waves[1]) * 100);
    el.querySelectorAll('[data-prof]').forEach((b) => { const on = b.dataset.prof === prof; b.setAttribute('aria-pressed', on); b.setAttribute('appearance', on ? 'filled' : 'outlined'); b.setAttribute('variant', on ? 'brand' : 'neutral'); });
    $('#cfgJson').textContent = JSON.stringify(c, null, 2);
    renderPlan(); LS.w('nox.consilium.cfg', S.cfg);
    const lim = M.engineLimit(c, S.reg?.panel_schema); const L = $('#limit'); L.hidden = !lim; L.innerHTML = lim ? `<nox-state status="HOLD" reason="${esc(lim)}" source="/council/registry" compact></nox-state> ${esc(lim)}. Запуск отклонён до исправления.` : '';
    updateRun();
  };
  const on = (n, ev, fn) => n.addEventListener(ev, fn, { signal: sig });
  on($('#slM'), 'input', (e) => { S.cfg.models = +e.target.value; sync(); });
  on($('#slW'), 'input', (e) => { S.cfg.waves = +e.target.value; sync(); });
  for (const [id, k] of [['#swA', 'adaptive'], ['#swS', 'seniors'], ['#swF', 'fact_check'], ['#swP', 'parallelism']]) on($(id), 'change', (e) => { S.cfg[k] = e.target.checked; sync(); });
  on(el, 'click', (e) => { const b = e.target.closest('[data-prof]'); if (!b) return; const p = M.PROFILES.find((x) => x.id === b.dataset.prof); S.cfg.models = p.models; S.cfg.waves = p.waves; sync(); });
  on($('#copyCfg'), 'click', async () => { const t = JSON.stringify(cfg()); try { await navigator.clipboard.writeText(t); $('#copyOk').textContent = 'скопировано'; } catch { const ta = document.createElement('textarea'); ta.value = t; document.body.append(ta); ta.select(); const ok = document.execCommand?.('copy'); ta.remove(); $('#copyOk').textContent = ok ? 'скопировано' : 'не удалось — выделите JSON ниже'; } setTimeout(() => ($('#copyOk').textContent = ''), 2500); });

  /* ---------- план волн ---------- */
  function planNow() { return M.planWaves(S.cfg.waves, S.reg?.wave_layouts); }
  function renderPlan() {
    const p = planNow(), live = S.run, cur = live?.wave != null ? M.waveOfStage(p.waves, live.wave) : -1;
    $('#planSrc').textContent = p.source === 'registry' ? '· из реестра движка' : p.source === 'registry+rules' ? '· реестр + правила' : '· предварительный (локально, движок не ответил)';
    $('#plan').innerHTML = p.waves.map((w, i) => {
      const st = live ? (w[0] === 'x' ? 'extra' : w.every((s) => live.waves[s]?.status === 'done') ? 'done' : w.some((s) => live.waves[s]) ? 'run' : 'wait') : (w[0] === 'x' ? 'extra' : 'wait');
      return `<div class="pw" role="listitem" data-st="${st}" ${i === cur ? 'aria-current="step"' : ''}><span class="pn">в${i + 1}</span><span class="pl">${M.waveLabel(w)}</span><span class="pc">${w[0] === 'x' ? 'доп' : w.map((s) => `<i>${s}</i>`).join('')}</span></div>`;
    }).join('');
  }

  /* ---------- состояние движка ---------- */
  async function probe() {
    const h = await E.health(); const st = $('#engState');
    S.online = h.cls.status === 'LIVE'; st.apply({ ...h.cls, status: S.online ? 'LIVE' : 'OFFLINE', source: (E.base() || location.origin) + '/council/health', reason: S.online ? `оркестратор: ${h.data?.orchestrator}; транспорт: ${h.data?.transport}; судья: ${h.data?.judge}` : (h.cls.reason || 'COUNCIL offline') });
    if (S.online) { const r = await E.registry(); S.reg = r.cls.status === 'LIVE' ? r.data : null; S.health = h.data; } else { S.reg = null; S.health = null; }
    $('#runNote').innerHTML = S.online ? '' : `<nox-state status="OFFLINE" reason="COUNCIL offline: ${esc(h.cls.reason)}" source="/council" compact></nox-state> COUNCIL offline — автономный режим: настройки и план работают, монитор: ${NA}.`;
    sync();
  }
  on($('#engRetry'), 'click', probe);
  const pi = setInterval(() => { if (!document.hidden && !S.run) probe(); }, 20000);

  /* ---------- запуск и монитор ---------- */
  const updateRun = () => { const lim = M.engineLimit(cfg(), S.reg?.panel_schema); $('#runBtn').disabled = !!S.run || !!lim; $('#stopBtn').disabled = !S.run; };
  const fmtSec = (s) => (s == null ? NA : s >= 60 ? `${Math.floor(s / 60)} мин ${Math.round(s % 60)} с` : `${s} с`);
  function bubble(cls, html) { const d = document.createElement('div'); d.className = 'msg ' + cls; d.innerHTML = html; $('#thread').append(d); $('#empty')?.remove(); $('#thread').scrollTop = 1e9; pop(d); return d; }

  function monitorHTML(run, task, c, id) {
    const p = M.planWaves(c.waves, S.reg?.wave_layouts).waves;
    return `<header class="mh"><b>${esc(task.length > 90 ? task.slice(0, 90) + '…' : task)}</b><span class="mono dim">${c.models}×${c.waves} · предел ${M.cap(c.models, c.waves)}</span><nox-state class="runState" compact></nox-state></header>
      <div class="mk"><div class="mc"><span class="dim">Текущая волна</span><b class="mwave">${NA}</b></div>
      <div class="mc"><span class="dim">Результат проверки</span><div class="mcheck">${NA}</div></div>
      <div class="mc"><span class="dim">Открытый вопрос</span><div class="mopen">${NA}</div></div>
      <div class="mc"><span class="dim">Потрачено</span><div class="mspent">${NA}</div></div>
      <div class="mc mc-w"><span class="dim">Основание следующего шага</span><div class="mbasis">${NA}</div></div></div>
      <div class="mwaves">${p.map((w, i) => `<span class="mw" data-i="${i}" data-st="${w[0] === 'x' ? 'extra' : 'wait'}" title="${M.waveLabel(w)}">${i + 1}</span>`).join('')}</div>
      <div class="madv"><span class="dim">Активные советники</span><ul class="advl"></ul></div>
      <div class="mdeg"></div><div class="mchart" hidden></div><div class="mfinal"></div>`;
  }
  function paint(box, run) {
    const q = (s) => box.querySelector(s), sm = M.summary(run), p = planNow().waves, cur = run.wave != null ? M.waveOfStage(p, run.wave) : -1;
    q('.runState').apply({ status: run.error ? 'FAIL' : run.finished ? 'LIVE' : run.started ? 'LIVE' : 'NA', reason: run.error || (run.finished ? 'сессия завершена' : run.started ? `идёт · режим ${run.mode} · судья ${run.judge}` : 'ожидание start'), source: `/council/${run.id || '…'}`, ts: Date.now() });
    q('.mwave').innerHTML = run.wave != null ? `волна ${cur >= 0 ? cur + 1 : '?'} из ${p.length} <span class="dim mono">· этап ${run.wave}${run.waves[run.wave]?.role ? ' · ' + esc(run.waves[run.wave].role) : ''}</span>` : (run.started ? 'старт…' : NA);
    q('.mcheck').innerHTML = sm.check ? `судья: <b>${esc(sm.check.judge)}</b>${sm.check.ranking.length ? ' · ' + sm.check.ranking.map((r) => `${esc(r.model)} ${Number(r.score).toFixed(2)}`).join(', ') : ''}${sm.check.usefulness != null ? `<br><span class="dim">полезность волны ${sm.check.usefulness}</span>` : ''}${S.health?.verifier ? `<br><span class="dim">верификатор: ${esc(S.health.verifier)}</span>` : ''}` : (run.started ? 'ещё нет завершённой волны' : NA);
    q('.mopen').innerHTML = sm.open ? [...sm.open.disputed.map((x) => `<div>спор: ${esc(x)}</div>`), ...sm.open.gaps.map((x) => `<div>пробел: ${esc(x)}</div>`)].join('') : (run.started ? (sm.basis ? 'открытых вопросов нет' : 'ещё нет осмысления NOX') : NA);
    q('.mspent').innerHTML = sm.spent ? `<b>${fmtSec(sm.spent.sec)}</b> · <b>${sm.spent.tokens}</b> ток.${sm.spent.left != null ? ` · волн осталось ${sm.spent.left}` : ''}${sm.spent.vram != null ? ` · VRAM своб. ${sm.spent.vram} ГБ` : ''}` : (run.started ? 'ещё нет замера' : NA);
    q('.mbasis').innerHTML = sm.basis ? `<b>${esc(sm.basis.next)}</b>${sm.basis.reason ? ' — ' + esc(sm.basis.reason) : ''}` : (run.started ? 'ещё нет решения' : NA);
    box.querySelectorAll('.mw').forEach((n) => { const i = +n.dataset.i, w = p[i]; if (!w || w[0] === 'x') return; n.dataset.st = w.every((s) => run.waves[s]?.status === 'done') ? 'done' : w.some((s) => run.waves[s]) ? 'run' : 'wait'; if (i === cur) n.setAttribute('aria-current', 'step'); else n.removeAttribute('aria-current'); });
    const act = run.advisors.slice(-14);
    q('.advl').innerHTML = act.length ? act.map((a, i) => `<li class="adv ${a.status}"><button class="adv-b" data-adv="${run.advisors.length - act.length + i}" ${a.text ? '' : 'disabled'}><span class="dot"></span><b class="mono">${esc(a.model)}</b><span class="dim">этап ${a.wave} · ${ST_RU[a.status] || esc(a.status)}${a.sec != null ? ' · ' + a.sec + ' с' : ''}${a.tokens ? ' · ' + a.tokens + ' ток.' : ''}${a.replaced_for ? ' · вместо ' + esc(a.replaced_for) : ''}</span>${a.text ? `<span class="adv-o">открыть справа</span>` : ''}</button></li>`).join('') : `<li class="dim">${run.started ? 'пока никто' : NA}</li>`;
    q('.mdeg').innerHTML = run.degraded.map((d) => `<div class="deg"><nox-state status="HOLD" reason="${esc(d.detail || d.reason)}" source="degraded" compact></nox-state> ${esc(d.reason)} → ${esc(d.action || '')} ${d.detail ? '<span class="dim">' + esc(d.detail) + '</span>' : ''}</div>`).join('');
    if (run.series.length >= 2) chart(box, run);
    if (run.final && !box.dataset.fin) { box.dataset.fin = '1'; const f = run.final; q('.mfinal').innerHTML = `<div class="fin"><div class="fh"><b>Итог совета</b><span class="mono dim">${esc(f.levels?.label || '')} · ${esc(f.source || '')}${f.truncated ? ' · обрезан' : ''}${f.degraded ? ' · degraded' : ''}</span></div><div class="fb md">${md(f.text)}</div><wa-button size="s" appearance="outlined" data-fin><span slot="start">${icon('layout-sidebar-right', 16)}</span>Открыть справа</wa-button></div>`; pop(q('.fin')); openDoc({ id: 'final-' + run.id, title: 'Итог совета', sub: f.levels?.label || '', text: f.text }); }
  }
  let uInst = new WeakMap();
  function chart(box, run) {
    const h = box.querySelector('.mchart'); h.hidden = false; const xs = run.series.map((s) => s.sec), ys = run.series.map((s) => s.tokens);
    let u = uInst.get(box);
    if (!u) { const cs = getComputedStyle(document.documentElement), ac = cs.getPropertyValue('--nox-accent').trim() || '#ffa040', tx = cs.getPropertyValue('--nox-text-dim').trim() || '#bbb';
      u = new uPlot({ width: Math.max(260, h.clientWidth || 360), height: 120, legend: { show: false }, cursor: { show: true }, scales: { x: { time: false } },
        axes: [{ stroke: tx, grid: { stroke: 'rgba(255,255,255,.07)' }, label: 'с', size: 34 }, { stroke: tx, grid: { stroke: 'rgba(255,255,255,.07)' }, label: 'токены', size: 56 }],
        series: [{}, { stroke: ac, width: 2, fill: ac + '33', points: { show: true, size: 5 }, label: 'токены' }] }, [xs, ys], h); uInst.set(box, u); }
    else u.setData([xs, ys]);
    document.dispatchEvent(new CustomEvent('nox:chart-data', { detail: { host: h, title: 'токены по времени', head: ['сек', 'токены'], rows: xs.map((x, k) => [x, ys[k]]) } }));
  }
  on($('#thread'), 'click', (e) => {
    const a = e.target.closest('.adv-b'); const rr = a?.closest('.msg')?._run; if (a && rr) { const x = rr.advisors[+a.dataset.adv]; if (x?.text) openDoc({ id: `adv-${rr.id}-${x.wave}-${x.model}-${a.dataset.adv}`, title: x.model, sub: `этап ${x.wave} · ${ST_RU[x.status] || x.status}`, text: x.text }); return; }
    const f = e.target.closest('[data-fin]'); if (f) { const m = f.closest('.msg'); const fin = m?._run?.final; if (fin) openDoc({ id: 'final-' + m._run.id, title: 'Итог совета', sub: fin.levels?.label || '', text: fin.text }); }
  });

  async function start() {
    const task = $('#task').value.trim(); if (!task) { $('#runNote').textContent = 'Введите задачу.'; $('#task').focus(); return; }
    if (S.run) return; const c = cfg(), rc = M.requestConfig(c);
    const run = M.emptyRun(); S.run = run; S.runAC = new AbortController();
    bubble('user', `<div class="md">${md(task)}</div>`);
    const box = bubble('mon', monitorHTML(run, task, c)); box._run = run; S.runEl = box; paint(box, run); renderPlan(); updateRun();
    $('#runNote').textContent = 'запуск…';
    let q = 0; const flush = () => { q = 0; paint(box, run); renderPlan(); };
    const onEvent = (ev, d) => { M.reduce(run, ev, d); if (!q) q = requestAnimationFrame(flush); };
    const res = await E.run({ task, config: rc, signal: S.runAC.signal, onEvent, onId: (id) => { LS.w('nox.consilium.last', { id, task, cfg: c, at: Date.now() }); } });
    cancelAnimationFrame(q); paint(box, run); renderPlan();
    if (!res.ok && !run.started) { box.querySelector('.runState').apply({ status: res.ended === 'offline' ? 'OFFLINE' : 'FAIL', reason: res.error, source: '/council', ts: Date.now() }); S.online = res.ended !== 'offline' && S.online; if (res.ended === 'offline') { $('#engState').apply({ status: 'OFFLINE', reason: 'COUNCIL offline: ' + res.error, source: '/council', ts: Date.now() }); } box.querySelector('.mh').insertAdjacentHTML('afterend', `<p class="hold-note">${esc(res.error || 'запуск не удался')}. ${res.ended === 'offline' ? 'Автономный режим: ' + NA + '.' : ''}</p>`); }
    else if (!run.finished) box.querySelector('.runState').apply({ status: 'HOLD', reason: res.error || 'поток прервался; журнал на сервере ещё может быть доступен — «Восстановить»', source: '/council/' + run.id, ts: Date.now() });
    $('#runNote').textContent = run.finished ? 'готово' : ''; S.run = null; updateRun(); renderPlan();
  }
  on($('#runBtn'), 'click', start);
  on($('#stopBtn'), 'click', async () => { if (!S.run?.id) { S.runAC?.abort(); return; } $('#runNote').textContent = 'останавливаю…'; const r = await E.stop(S.run.id); $('#runNote').textContent = r.cls.status === 'LIVE' ? (r.data?.stopped ? 'остановлено' : r.data?.reason || '') : 'стоп не принят: ' + r.cls.reason; });
  on(document, 'nox:stop', () => { if (S.run) $('#stopBtn').click(); }); /* глобальный STOP в верхнем меню */
  on($('#task'), 'keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') start(); });

  /* восстановление из журнала после перезагрузки */
  async function restore() {
    const last = LS.j('nox.consilium.last', null); if (!last?.id || !S.online) return;
    const run = M.emptyRun(); const box = bubble('mon', monitorHTML(run, last.task || '(восстановлено)', last.cfg || cfg())); box._run = run;
    const r = await E.journal(last.id); if (r.http === 404 || r.cls.status !== 'LIVE') { box.remove(); return; }
    S.run = run; bubble('sys', 'Восстановлено из журнала движка.'); S.runEl = box;
    const out = await E.resume(last.id, 0, (ev, d) => { M.reduce(run, ev, d); paint(box, run); renderPlan(); }, { signal: sig });
    paint(box, run); S.run = null; updateRun(); if (!out.ok) box.querySelector('.runState').apply({ status: 'HOLD', reason: out.error, source: '/council/' + last.id, ts: Date.now() });
  }

  /* ---------- читалка справа ---------- */
  const tabs = $('#rTabs');
  function openDoc(d) {
    let doc = S.docs.find((x) => x.id === d.id);
    if (!doc) { doc = d; S.docs.push(doc);
      const tab = document.createElement('wa-tab'); tab.panel = doc.id; tab.textContent = doc.title.length > 22 ? doc.title.slice(0, 22) + '…' : doc.title;
      const pan = document.createElement('wa-tab-panel'); pan.name = doc.id;
      pan.innerHTML = `<div class="rd-h"><div><b>${esc(doc.title)}</b> <span class="dim mono">${esc(doc.sub || '')}</span></div><div class="rd-a"><wa-copy-button value="${esc(doc.text)}" copy-label="Копировать" success-label="Скопировано"></wa-copy-button><wa-button size="s" appearance="plain" data-dl aria-label="Скачать .md"><span slot="start">${icon('download', 16)}</span></wa-button><wa-button size="s" appearance="plain" data-x aria-label="Закрыть вкладку"><span slot="start">${icon('x', 16)}</span></wa-button></div></div><article class="md rd-b">${md(doc.text)}</article>`;
      pan.querySelector('[data-dl]').addEventListener('click', () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([doc.text], { type: 'text/markdown' })); a.download = (doc.title.replace(/[^\p{L}\p{N}_-]+/gu, '_') || 'doc') + '.md'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); });
      pan.querySelector('[data-x]').addEventListener('click', () => closeDoc(doc.id));
      tabs.append(tab, pan); }
    reader(true); requestAnimationFrame(() => { tabs.active = doc.id; tabs.updateComplete?.then?.(() => tabs.show?.(doc.id)); });
  }
  function closeDoc(id) { S.docs = S.docs.filter((x) => x.id !== id); tabs.querySelector(`wa-tab[panel="${CSS.escape(id)}"]`)?.remove(); tabs.querySelector(`wa-tab-panel[name="${CSS.escape(id)}"]`)?.remove(); if (S.docs.length) tabs.show?.(S.docs[S.docs.length - 1].id); else reader(false); $('#rCount').textContent = S.docs.length ? S.docs.length + ' откр.' : ''; }
  function reader(open) { $('#reader').hidden = !open; root.dataset.reader = open ? 'open' : 'closed'; $('#rCount').textContent = S.docs.length ? S.docs.length + ' откр.' : ''; }
  on($('#rClose'), 'click', () => reader(false));
  on(document, 'keydown', (e) => { if (e.key === 'Escape' && !$('#reader').hidden && e.target === document.body) reader(false); });

  /* ---------- мини-чат НОКС (общий компонент nox-mini.js: /api/turn, тот же conversation_id) ---------- */
  const miniClean = mountMini($('#miniHost'), { toTask: (t) => { $('#task').value = t; $('#task').focus(); } });

  { let dr = ''; try { dr = localStorage.getItem('nox.consilium.draft') || ''; localStorage.removeItem('nox.consilium.draft'); } catch { /* */ } $('#task').value = dr; if (dr) { $('#runNote').textContent = 'задача подставлена из другого раздела'; } }
  sync(); await probe(); restore();
  return () => { ac.abort(); clearInterval(pi); S.runAC?.abort(); miniClean?.(); };
}
