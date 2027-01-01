/* NOX · раздел «Консилиум»: панель (2 ползунка + 4 переключателя + профили + план волн), чат-страница с живым монитором и читалка справа.
   Готовое: Web Awesome 3.15 (wa-slider/wa-switch/wa-button-group/wa-number-ticker/wa-progress-ring/wa-tab-group/wa-copy-button/wa-details),
   Motion 14 (пружинные появления), uPlot 1.6 (график ресурсов), marked 18 + DOMPurify 3 (читалка). Логика движка НЕ дублируется — клиент engine.js → POST /council + SSE + журнал.
   Нет движка → автономный режим: настройки и предварительный план, живые поля «Н/Д · журнал живого запуска недоступен». */
import { marked } from '../../vendor/marked.esm.js';
import '../components/nox-suggest.js';
import '../components/nox-cascade.js';
import DOMPurify from '../../vendor/purify.es.mjs';
import uPlot from '../../vendor/uplot/uPlot.esm.js';
import { icon } from '../icons.js';
import { call } from '../api.js';
import { answer } from '../ai.js';
import { cardsHTML } from '../consilium/cards.js';
import { mountMini } from '../components/nox-mini.js';
import * as M from '../consilium/model.js';
import * as E from '../consilium/engine.js';
import { fb } from '../kits/fb.js';
import { columns } from '../consilium/c5.js';

marked.setOptions({ gfm: true, breaks: true });
DOMPurify.addHook('afterSanitizeAttributes', (n) => { if (n.tagName === 'A') { n.setAttribute('target', '_blank'); n.setAttribute('rel', 'noopener noreferrer'); } });
const md = (t) => DOMPurify.sanitize(marked.parse(t || ''), { USE_PROFILES: { html: true } });
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const LS = { j(k, d) { try { return JSON.parse(localStorage.getItem(k) ?? 'null') ?? d; } catch { return d; } }, w(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } } };
const NA = 'Н/Д · журнал живого запуска недоступен';
const REDUCE = () => matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.noxReduce === '1';
let motionP; const motion = () => (motionP ||= new Promise((ok) => { if (window.Motion) return ok(window.Motion); const s = document.createElement('script'); s.src = './vendor/motion/motion.js'; s.onload = () => ok(window.Motion); s.onerror = () => ok(null); document.head.append(s); }));
const pop = async (el) => { if (REDUCE() || !el) return; const m = await motion(); if (!m?.animate) return;
  try { const a = m.animate(el, { opacity: [0, 1], y: [8, 0], scale: [.985, 1] }, { type: 'spring', stiffness: 260, damping: 26 }); const clear = () => { el.style.opacity = ''; el.style.transform = ''; }; (a.finished || a).then?.(clear, clear); setTimeout(clear, 1500); } catch { el.style.opacity = ''; } };
const ST_RU = { thinking: 'думает', done: 'готов', failed: 'сбой', replaced: 'заменён' };

/* Раскладка = ГОТОВЫЕ блоки Flowbite 5 (sidebar, button-group, range, toggle, list-group, progress, stepper, accordion, chatroom-input); классы берутся из блоков через kits/fb.js, перекраска «Затмение» — kits/eclipse-flowbite-theme.css */
const TPL = (U, ph = 'h-5') => `
<aside class="${U.side.replace('border-e', 'border')} rounded-base min-h-0 min-w-0 overflow-y-auto flex flex-col gap-4 px-4!" aria-label="Панель консилиума">
  <div class="flex items-center gap-2"><h1 class="text-2xl font-semibold text-heading">Консилиум</h1><nox-state id="engState" compact label="Движок"></nox-state><button id="engRetry" type="button" class="${U.ibtn} ms-auto" title="Проверить движок" aria-label="Проверить движок">${icon('refresh', 16)}</button></div>
  <p class="text-sm text-body-subtle -mt-2">Мега-панель: сколько советников и сколько волн. Движок считает, панель показывает.</p>
  <div class="${U.group} w-full" role="group" aria-label="Профили">${M.PROFILES.map((p) => `<button type="button" data-prof="${p.id}" aria-pressed="false" class="${U.ghost} flex-1 flex-col items-center px-1! first:rounded-s-base last:rounded-e-base aria-pressed:bg-brand aria-pressed:text-white aria-pressed:border-brand"><span class="block text-xs font-semibold">${p.label}</span><span class="block font-mono text-[11px] opacity-70">${p.models}×${p.waves}</span></button>`).join('')}</div>
  <h2 class="flex items-center gap-2 text-xs uppercase tracking-widest text-body-subtle">Советники ${U.badge('gray', 'н/д', 'ms-auto data-[s=live]:bg-success-soft data-[s=live]:text-fg-success-strong" id="rosSrc" data-s="na')}</h2>
  <div id="roster" class="${U.list} w-full *:last:border-b-0" role="list" aria-label="Роли совета"></div>
  <div id="blind" class="flex items-start gap-2 text-sm text-body-subtle"></div>
  ${U.range('slM', 'Модели (советники)', M.RANGE.models[0], M.RANGE.models[1], 5, 'vM')}
  ${U.range('slW', 'Волны', M.RANGE.waves[0], M.RANGE.waves[1], 7, 'vW')}
  <div class="${U.card.replace('bg-neutral-primary-soft', 'bg-brand-softer')} flex items-center gap-4"><div class="flex-1"><span class="text-xs text-body-subtle">верхняя граница экспертиз</span><div id="capT" class="font-mono text-4xl font-semibold text-fg-brand">35</div><div id="capF" class="font-mono text-xs text-body-subtle">5 × 7</div></div><div class="w-24"><div class="${U.bar}"><div id="capR" class="${U.barIn}" style="width:17%" aria-label="доля от максимума 200"></div></div></div></div>
  <div class="grid gap-3">${U.toggle('swA', 'Адаптивные волны', 'пропуск пустых волн', 1)}${U.toggle('swS', 'Старшие советники', 'сильные модели в ключевых этапах', 1)}${U.toggle('swF', 'Расширенная проверка фактов', 'верификация утверждений', 1)}${U.toggle('swP', 'Макс. параллельность', 'больше слотов одновременно', 0)}</div>
  <div class="flex items-center gap-3"><button id="copyCfg" type="button" class="${U.btn} inline-flex items-center gap-2">${icon('copy', 16)}Копировать конфигурацию</button><span id="copyOk" class="text-sm text-body-subtle" role="status"></span></div>
  <div id="limit" class="rounded-base border border-warning-subtle bg-warning-soft p-3 text-sm text-fg-warning" hidden></div>
  ${U.acc('accCfg', 'Конфигурация (JSON)', '<pre id="cfgJson" class="max-h-64 overflow-auto font-mono text-xs text-body"></pre>')}
  ${U.acc('accPlan', 'План волн <span id="planSrc" class="ms-2 font-mono text-xs text-body-subtle"></span>', '<div id="plan" class="grid gap-1.5" role="list" aria-label="План волн"></div>', 1)}
</aside>

<section class="flex min-h-0 min-w-0 flex-col gap-3" aria-label="Чат консилиума">
  <div class="${U.card}"><ol id="rail" class="${U.ol.replace('sm:space-x-8', 'sm:space-x-4')} grid! grid-cols-2 gap-3 sm:flex!" role="list" aria-label="Стадии совета A→B→C→D→V→E"></ol></div>
  <div id="vrow"></div>
  <div id="sbs"></div>
  <div id="thread" class="${U.card} flex min-h-52 flex-1 flex-col gap-3 overflow-y-auto" aria-live="polite"><div class="m-auto max-w-md p-5 text-center" id="empty"><div class="cs-orb" aria-hidden="true"></div><h2 class="mt-3 mb-1 text-xl font-semibold text-heading">Поставьте задачу совету</h2><p class="text-sm text-body-subtle">Задача уходит в движок консилиума (<code class="font-mono text-fg-brand">POST /council</code>) с конфигурацией слева. Каждый шаг волн виден здесь в реальном времени, любой ответ можно открыть справа и читать отдельно.</p></div></div>
  <div class="${U.card} flex flex-col gap-2"><nox-suggest for="#task" mode="council"></nox-suggest><label for="task" class="sr-only">Задача</label><textarea id="task" rows="2" class="${U.area}" placeholder="Задача для консилиума…"></textarea>
    <div class="flex flex-wrap items-center gap-2"><button id="runBtn" type="button" class="${U.btn} inline-flex items-center gap-2 disabled:pointer-events-none disabled:opacity-50">${icon('player-play', 18)}Запустить совет</button><button id="stopBtn" type="button" class="${U.ghost} rounded-base! border text-fg-danger disabled:opacity-40" disabled>${icon('player-stop', 16)} Стоп</button><button id="disBtn" type="button" class="${U.ghost} rounded-base! border" title="Показать спорные пункты последнего запуска (спор между советниками). Принудительный «режим диспута» запускает сервер — HOLD">${icon('scale', 16)} Диспут</button><span id="runNote" class="text-sm text-body-subtle"></span></div></div>
  ${U.acc('accMini', 'Мини-чат НОКС', '<div id="miniHost"></div>')}
</section>

<aside id="reader" class="${U.card} flex min-h-0 min-w-0 flex-col gap-2 overflow-hidden" aria-label="Читалка" hidden>
  <div class="flex items-center gap-2"><b class="text-heading">Читалка</b><span class="text-xs text-body-subtle" id="rCount"></span><span class="flex-1"></span><button id="rClose" type="button" class="${U.ibtn}" aria-label="Закрыть читалку">${icon('x', 18)}</button></div>
  <wa-tab-group id="rTabs" placement="top"></wa-tab-group>
</aside>`;

export async function mount(el, ctx) {
  el.innerHTML = '<div class="page cs-page"><div id="csKit" class="kit-fill"><div id="csRoot" class="grid min-h-0 min-w-0 flex-1 grid-cols-1 grid-rows-[minmax(0,1fr)] gap-3 max-[1180px]:grid-rows-[none] min-[1181px]:grid-cols-[minmax(300px,380px)_minmax(0,1fr)] min-[1181px]:data-[reader=open]:grid-cols-[minmax(300px,360px)_minmax(0,1fr)_minmax(320px,.8fr)]" data-reader="closed"></div></div></div>';
  const U = await fb(el.querySelector('#csKit')); el.querySelector('#csRoot').innerHTML = TPL(U); U.accordion();
  await Promise.race([customElements.whenDefined('wa-tab-group'), new Promise((r) => setTimeout(r, 3000))]);
  const $ = (s) => el.querySelector(s), root = $('#csRoot');
  const ac = new AbortController(), sig = ac.signal;
  const c5 = columns(el.querySelector('#csRoot'), el, sig);
  const saved = LS.j('nox.consilium.cfg', {});
  const S = { cfg: { models: saved.models ?? 5, waves: saved.waves ?? 7, adaptive: saved.adaptive ?? true, seniors: saved.seniors ?? true, fact_check: saved.fact_check ?? true, parallelism: saved.parallelism ?? false },
    reg: null, online: false, run: null, runAC: null, runEl: null, docs: [], tick: 0 };
  const cfg = () => M.makeConfig(S.cfg);

  /* ---------- панель ---------- */
  const sync = (src) => {
    const c = cfg(), cp = M.cap(c.models, c.waves), prof = M.matchProfile(c.models, c.waves);
    $('#slM').value = c.models; $('#slW').value = c.waves; $('#vM').textContent = c.models; $('#vW').textContent = c.waves;
    $('#swA').checked = c.adaptive; $('#swS').checked = c.seniors; $('#swF').checked = c.fact_check; $('#swP').checked = c.parallelism;
    $('#capT').textContent = cp; $('#capF').textContent = `${c.models} × ${c.waves}`; $('#capR').style.width = Math.round(cp / (M.RANGE.models[1] * M.RANGE.waves[1]) * 100) + '%';
    el.querySelectorAll('[data-prof]').forEach((b) => { const on = b.dataset.prof === prof; b.setAttribute('aria-pressed', on); b.setAttribute('appearance', on ? 'filled' : 'outlined'); b.setAttribute('variant', on ? 'brand' : 'neutral'); });
    $('#cfgJson').textContent = JSON.stringify(c, null, 2);
    renderPlan(); renderRoster(); renderRail(); LS.w('nox.consilium.cfg', S.cfg); c5?.config(c);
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
      return `<div class="${U.row.replace('border-b', 'border')} rounded-base px-3! py-1.5! data-[st=run]:border-brand data-[st=run]:bg-brand-softer data-[st=done]:border-success-subtle data-[st=extra]:border-dashed aria-[current=step]:border-brand" role="listitem" data-st="${st}" ${i === cur ? 'aria-current="step"' : ''}><span class="w-9 font-mono text-xs text-fg-brand">в${i + 1}</span><span class="flex-1 text-sm">${M.waveLabel(w)}</span><span class="flex gap-1">${w[0] === 'x' ? U.badge('warning', 'доп') : w.map((x) => U.badge(st === 'done' ? 'success' : 'gray', x, 'font-mono')).join('')}</span></div>`;
    }).join('');
  }

  /* ---------- ростер ролей, рейка стадий A→B→C→D→V→E, споры V ---------- */
  const ROLES = [['r1', 'Рассуждение 1', ['r1', 'reason1']], ['r2', 'Рассуждение 2', ['r2', 'reason2']], ['srch', 'Поиск', ['srch', 'search', 'поиск']], ['critic', 'Критик', ['critic', 'критик']], ['asm', 'Сборщик', ['assembler', 'assemble', 'сборщик', 'asm']], ['ver', 'Верификатор', ['verifier', 'verify', 'верификатор']]];
  const ST6 = [['A', 'раскрытие'], ['B', 'глубина'], ['C', 'советники ∥ поиск'], ['D', 'критик'], ['V', 'проверка'], ['E', 'сборка']];
  S.turn = null;
  const arrOf = (v) => (Array.isArray(v) ? v : v && typeof v === 'object' ? Object.entries(v).map(([k, x]) => (x && typeof x === 'object' ? { role: k, ...x } : { role: k, status: x })) : []);
  function renderRoster() {
    const src = S.turn?.roles || S.turn?.advisors || S.reg?.roles || S.reg?.advisors || null, list = arrOf(src), run = S.run || S.runEl?._run;
    const find = (keys) => list.find((x) => keys.includes(String(x.role ?? x.id ?? x.name ?? '').toLowerCase()));
    const live = (keys) => run?.advisors?.some((a) => keys.some((k) => String(a.role || '').toLowerCase() === k) && a.status === 'thinking');
    $('#roster').innerHTML = ROLES.map(([id, label, keys]) => { const f = find(keys), on = live(keys), st = on ? 'run' : f ? 'live' : 'na', t = on ? 'работает' : f ? ST_RU[f.status] || esc(f.status || 'в реестре') : 'н/д';
      const dot = { run: 'bg-brand animate-pulse', live: 'bg-success', na: 'bg-neutral-quaternary-medium' }[st];
      const en = !(LS.j('nox.consilium.rolesOff', [])).includes(id);
      return `<div role="listitem" data-s="${st}" class="${U.row} gap-2"><label class="rp-hit"><input type="checkbox" data-rolepick="${id}" ${en ? 'checked' : ''} aria-label="Включить роль «${label}» в состав" title="Состав ролей: выбор хранится локально; передача в движок — HOLD (поле состава не входит в схему панели)"></label><i class="size-2 shrink-0 rounded-full ${dot}"></i><b class="font-medium text-heading">${label}</b><small class="ms-auto text-xs text-body-subtle" title="Имя модели скрыто: решение владельца (⛔OWNER)">${t} · имя HOLD</small><button type="button" disabled class="${U.ibtn}" title="HOLD: закрепить советника в ходе — серверная функция (CR-043)" aria-label="Закрепить советника — HOLD">${icon('pin', 14)}</button><button type="button" disabled class="${U.ibtn}" title="HOLD: сменить модель советника — серверная функция, имена моделей скрыты (⛔OWNER)" aria-label="Сменить модель — HOLD">${icon('refresh', 14)}</button></div>`; }).join('');
    const rs = $('#rosSrc'); rs.dataset.s = list.length ? 'live' : 'na'; rs.textContent = list.length ? (S.turn?.roles || S.turn?.advisors ? '/api/turn/council' : '/council/registry') : 'н/д · HOLD';
    const bl = S.turn?.blind_first_wave ?? S.turn?.blind ?? S.reg?.blind_first_wave ?? null;
    $('#blind').innerHTML = `${icon('eye-off', 16)}<span><b>Слепая первая волна</b> — советники не видят ответов друг друга до сведения. ${bl === true ? U.badge('success', 'включена') : bl === false ? U.badge('warning', 'выключена') : U.badge('gray', 'статус н/д')}</span>`;
  }
  function renderRail() {
    const run = S.run || S.runEl?._run, st = S.turn?.stages ? arrOf(S.turn.stages) : [], waves = run ? Object.values(run.waves) : [];
    $('#rail').innerHTML = ST6.map(([id, nm]) => { const w = waves.filter((x) => String(x.stage || '').toUpperCase().startsWith(id)), t = st.find((x) => String(x.id ?? x.role ?? '').toUpperCase() === id);
      const k = w.length ? (w.every((x) => x.status === 'done') ? 'done' : 'run') : t ? (t.state === 'done' || t.status === 'done' ? 'done' : t.state === 'run' || t.status === 'run' ? 'run' : 'na') : 'na';
      const lbl = k === 'done' ? 'готово' : k === 'run' ? 'идёт' : 'н/д';   /* P3 DEF-026: кольцо прогресса стадии (честно: готово 100 · идёт 50 · н/д 0) */
      return `<li class="cn-st" data-k="${k}" aria-label="Стадия ${id} ${nm}: ${lbl}"><wa-progress-ring value="${k === 'done' ? 100 : k === 'run' ? 50 : 0}" label="Стадия ${id}: ${lbl}" class="cn-ring"><b>${id}</b></wa-progress-ring><span class="cn-stt"><b>${nm}</b><small>${lbl}</small></span></li>`; }).join('');
    renderSbs(run);
    const sm = run && M.summary(run), dis = sm?.open?.disputed || (Array.isArray(S.turn?.conflicts) ? S.turn.conflicts.map(String) : null), gaps = sm?.open?.gaps || [];
    $('#vrow').innerHTML = `<div class="${U.card} py-2.5!"><div class="font-mono text-[10.5px] uppercase tracking-widest text-fg-brand-subtle">Споры и конфликты · стадия V</div>${dis?.length ? `<ul class="mt-1.5 list-disc ps-4 text-sm text-body">${dis.map((x) => `<li>${esc(x)}</li>`).join('')}${gaps.map((x) => `<li class="text-body-subtle">пробел: ${esc(x)}</li>`).join('')}</ul>` : `<div class="mt-1 text-sm text-body-subtle">${dis ? 'споров нет' : 'н/д · HOLD: нет данных стадии V (нужен запуск или /api/turn/council)'}</div>`}</div>`;
  }
  async function probeTurn() { const r = await call('/api/turn/council', { timeout: 3000 }); S.turn = r.cls.status === 'LIVE' && r.data && typeof r.data === 'object' ? (r.data.data && typeof r.data.data === 'object' ? r.data.data : r.data) : null; renderRoster(); renderRail(); }

  /* ---------- состояние движка ---------- */
  async function probe() {
    const h = await E.health(); const st = $('#engState');
    S.online = h.cls.status === 'LIVE'; st.apply({ ...h.cls, status: S.online ? 'LIVE' : 'OFFLINE', source: (E.base() || location.origin) + '/council/health', reason: S.online ? `оркестратор: ${h.data?.orchestrator}; транспорт: ${h.data?.transport}; судья: ${h.data?.judge}` : (h.cls.reason || 'COUNCIL offline') });
    if (S.online) { const r = await E.registry(); S.reg = r.cls.status === 'LIVE' ? r.data : null; S.health = h.data; } else { S.reg = null; S.health = null; }
    probeTurn();
    $('#runNote').innerHTML = S.online ? '' : `<nox-state status="OFFLINE" reason="COUNCIL offline: ${esc(h.cls.reason)}" source="/council" compact></nox-state> COUNCIL offline — автономный режим: настройки и план работают, монитор: ${NA}.`;
    sync();
  }
  on($('#engRetry'), 'click', probe);
  const pi = setInterval(() => { if (!document.hidden && !S.run) probe(); }, 20000);

  /* ---------- запуск и монитор ---------- */
  const updateRun = () => { const lim = M.engineLimit(cfg(), S.reg?.panel_schema); $('#runBtn').disabled = !!S.run || !!lim; $('#stopBtn').disabled = !S.run; };
  const fmtSec = (s) => (s == null ? NA : s >= 60 ? `${Math.floor(s / 60)} мин ${Math.round(s % 60)} с` : `${s} с`);
  /* W1-10: модели рядом (колонки Flowbite card) + блок ВЕРДИКТА; данные — только из реальной сессии /council, иначе структура + HOLD */
  function renderSbs(run) {
    const by = new Map(); (run?.advisors || []).forEach((a) => by.set(a.model, a)); const cols = [...by.values()].slice(-4), sm = run && M.summary(run), f = run?.final;
    const col = (a, i) => `<div class="${U.card} min-w-0 flex flex-col gap-1.5"><div class="flex items-center gap-2"><b class="font-mono text-sm text-heading truncate">${a ? esc(a.model) : 'Модель ' + (i + 1)}</b>${a ? U.badge(a.text ? 'gray' : 'gray', a.status || 'идёт', 'ms-auto') : U.badge('gray', 'н/д', 'ms-auto')}</div><div class="max-h-40 overflow-auto text-sm ${a?.text ? 'text-body' : 'text-body-subtle'}">${a?.text ? esc(String(a.text).slice(0, 700)) : 'HOLD: ответ придёт с сервера /council — не имитируется'}</div></div>`;
    const rank = sm?.check?.ranking?.length ? ' · ' + sm.check.ranking.map((r) => `${esc(r.model)} ${Number(r.score).toFixed(2)}`).join(', ') : '';
    $('#sbs').innerHTML = run ? cardsHTML(U, run, sm) : '';   /* до запуска карточек моделей нет — без пустых заглушек */
  }
  function bubble(cls, html) { const d = document.createElement('div'); d.className = 'msg ' + cls + (cls === 'mon' ? ' ' + U.card : ''); d.innerHTML = html; $('#thread').append(d); $('#empty')?.remove(); $('#thread').scrollTop = 1e9; pop(d); return d; }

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
    if (run.final && !box.querySelector('nox-cascade') && box.querySelector('.fin')) { const c = document.createElement('nox-cascade'); const adv = run.advisors.filter((a) => a.text || a.status).map((a) => ({ role: a.model, tier: 'этап ' + a.wave, status: ST_RU[a.status] || a.status, ms: a.sec != null ? a.sec * 1000 : undefined, text: a.text ? String(a.text).slice(0, 600) : '' }));
      c.trace = { advisors: adv, conflicts: sm.open ? sm.open.disputed : undefined, source: 'COUNCIL: волны и ответы советников этой сессии (/council)' }; box.querySelector('.fin').append(c); }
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
    let q = 0; const flush = () => { q = 0; paint(box, run); renderPlan(); renderRail(); renderRoster(); };
    const onEvent = (ev, d) => { M.reduce(run, ev, d); document.dispatchEvent(new CustomEvent('nox:council-frame', { detail: { ev, d, run, box } })); if (!q) q = requestAnimationFrame(flush); };
    const res = await E.run({ task, config: rc, signal: S.runAC.signal, onEvent, onId: (id) => { LS.w('nox.consilium.last', { id, task, cfg: c, at: Date.now() }); LS.w('nox.consilium.history', [{ id, task, at: Date.now() }, ...LS.j('nox.consilium.history', []).filter((x) => x.id !== id)].slice(0, 30)); document.dispatchEvent(new CustomEvent('nox:council-history')); } });
    cancelAnimationFrame(q); paint(box, run); renderPlan(); document.dispatchEvent(new CustomEvent('nox:council-end', { detail: { run, task, cfg: c, box, res } }));
    if (!res.ok && !run.started) { box.querySelector('.runState').apply({ status: res.ended === 'offline' ? 'OFFLINE' : 'FAIL', reason: [404, 405, 501].includes(res.httpError) ? 'движок консилиума не подключён на этом сервере (код ' + res.httpError + ')' : res.error, source: '/council', ts: Date.now() }); S.online = res.ended !== 'offline' && S.online; if (res.ended === 'offline') { $('#engState').apply({ status: 'OFFLINE', reason: 'COUNCIL offline: ' + res.error, source: '/council', ts: Date.now() }); } box.querySelector('.mh').insertAdjacentHTML('afterend', `<p class="hold-note">${esc([404, 405, 501].includes(res.httpError) ? 'Движок консилиума не подключён на этом сервере (код ' + res.httpError + ')' : res.error || 'запуск не удался')}. ${res.ended === 'offline' ? 'Автономный режим: ' + NA + '.' : ''}</p>`); }
    /* совета ролей нет — не оставляем задачу без ответа: один каскад /api/turn, и это прямо подписано */
    if (!res.ok && !run.started && res.ended !== 'aborted') { const one = document.createElement('div'); one.className = 'nx-ans'; box.append(one); const note = document.createElement('p'); note.className = 'dim'; note.textContent = 'Совет ролей не запущен. Ниже — ответ одного каскада NOX, без консилиума.'; one.before(note); answer(one, task, { cid: 'consilium-one' }); }
    else if (!run.finished) box.querySelector('.runState').apply({ status: 'HOLD', reason: res.error || 'поток прервался; журнал на сервере ещё может быть доступен — «Восстановить»', source: '/council/' + run.id, ts: Date.now() });
    $('#runNote').textContent = run.finished ? 'готово' : ''; S.run = null; updateRun(); renderPlan();
  }
  on($('#runBtn'), 'click', start);
  on($('#roster'), 'change', (e) => { const c = e.target.closest('[data-rolepick]'); if (!c) return; const off = new Set(LS.j('nox.consilium.rolesOff', [])); c.checked ? off.delete(c.dataset.rolepick) : off.add(c.dataset.rolepick); LS.w('nox.consilium.rolesOff', [...off]); const n = ROLES.length - off.size; $('#runNote').textContent = `состав: ${n} из ${ROLES.length} ролей (локально; в движок не передаётся — HOLD)`; });
  on($('#disBtn'), 'click', () => { const run = S.run || S.runEl?._run, sm = run && M.summary(run), d = sm?.open ? [...sm.open.disputed.map((x) => '- спор: ' + x), ...sm.open.gaps.map((x) => '- пробел: ' + x)] : [];
    openDoc({ id: 'dispute-' + (run?.id || 'none'), title: 'Диспут', sub: run ? 'последний запуск' : 'н/д', text: d.length ? d.join('\n') : (run ? 'Спорных пунктов нет или осмысление NOX ещё не получено.' : 'Н/Д · запусков в этой сессии нет. Принудительный режим диспута запускает сервер — HOLD.') }); });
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
  { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('../d1.css', import.meta.url).href; document.head.append(l); sig.addEventListener?.('abort', () => l.remove()); import('../consilium/d1.js').then((m) => m.councilD1(root, sig)).catch((e) => console.warn('council d1', e)); }
  sync(); await probe(); restore();
  return () => { ac.abort(); clearInterval(pi); S.runAC?.abort(); miniClean?.(); };
}
