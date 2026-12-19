import { applyCssVars } from '../lib/cssvars.js';
/* NOX · Код-студия (#/code): spec-driven / agentic engineering. Человек задаёт архитектуру (спек, ворота приёмки) и ревьюит; агенты реализуют.
   Готовое (npm → vendor/, без CDN): CodeMirror 6 + @codemirror/merge (редактор, подсветка, diff / единый diff с принять-отклонить по кускам; MIT, vendor/codemirror),
   Web Awesome 3 (кнопки, wa-copy-button), Motion 14 (появление узлов дорожек), JSZip 3 (пакет .zip), <nox-consent> (деплой — действие через согласие).
   V1: спек (редактируемый, ворота), тесты test-first с РЕАЛЬНЫМ прогоном в песочнице (iframe sandbox), эвристический критик, редактор+diff, пакет .zip, Caddy-сниппет.
   V2: отряд A/B/R как worktree-дорожки с перекрёстной проверкой, адверсарное LLM-ревью и агентская правка через /api/turn, каскад моделей по шагам, токены темы в контексте, vibe-ship через <nox-consent>.
   Живых данных нет → честное OFFLINE/HOLD/«Н/Д · журнал живого запуска недоступен»; ни одно число не выдумывается. Чистая логика — src/code/model.js. */
import { call, streamTurn } from '../api.js';
import { PLANNER_BASE, url as cfgUrl } from '../config.js';
import { icon } from '../icons.js';
import { esc, loadScript } from '../lib/db.js';
import { NoxConsent } from '../components/nox-consent.js';
import * as E from '../consilium/engine.js';
import * as M from '../code/model.js';
import { loadCss } from '../lib/css.js';
loadCss('./src/studio-layers.css');

const NA = 'Н/Д · журнал живого запуска недоступен';
const KEY = 'nox.code.v1';
const LSget = () => { try { return JSON.parse(localStorage.getItem(KEY) || 'null'); } catch { return null; } };
const REDUCE = () => matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.noxReduce === '1';
let motionP; const motion = () => (motionP ||= new Promise((ok) => { if (window.Motion) return ok(window.Motion); const s = document.createElement('script'); s.src = './vendor/motion/motion.js'; s.onload = () => ok(window.Motion); s.onerror = () => ok(null); document.head.append(s); }));
const pop = async (els) => { if (REDUCE() || !els.length) return; const m = await motion(); if (!m?.animate) return; els.forEach((el, k) => { try { const a = m.animate(el, { opacity: [0, 1], y: [8, 0] }, { type: 'spring', stiffness: 260, damping: 26, delay: k * 0.04 }); a?.finished?.then?.(() => { el.style.removeProperty('opacity'); el.style.removeProperty('transform'); }).catch?.(() => {}); } catch { /* без анимации */ } }); };
const TOKENS = ['--nox-accent', '--nox-accent-2', '--nox-bg', '--nox-surface', '--nox-text', '--nox-text-dim', '--nox-ok', '--nox-warn', '--nox-bad', '--nox-hold', '--nox-radius', '--nox-font-head', '--nox-font-mono'];
const SEV = { block: ['БЛОКЕР', 'bad'], warn: ['ДЫРА', 'warn'], info: ['заметка', 'dim'] };
const GATE = { green: ['✓ зелёные', 'ok'], red: ['✕ красные', 'bad'], stale: ['✓ устарели', 'warn'], na: ['Н/Д', 'na'], notest: ['нет теста', 'warn'], none: ['нет критерия', 'warn'] };
const STEPS = [['plan', 'Планировщик', 'исполнительный пакет :8777'], ['a', 'Исполнитель A', 'программист 1 · дешёвая хорошая модель'], ['b', 'Исполнитель B', 'программист 2 · дешёвая хорошая модель'], ['cross', 'Перекрёстная проверка', 'A↔B меняются и проверяют друг друга'], ['rev', 'Ревизор', 'интеграция, слияние дорожек'], ['crit', 'Адверсарный критик', 'другая модель, чем у исполнителей'], ['test', 'Тесты', 'детерминированный прогон, без модели'], ['ship', 'Vibe-ship', 'Caddy, без модели']];

export async function mount(el) {
  const S = Object.assign(M.STARTER(), LSget() || {}); S.files.forEach((f) => { if (f.base == null || (f.base === '' && !f.text)) f.base = f.text; if (f.base === '' && S.spec.src === 'template') f.base = f.text; });
  S.checks ||= {}; S.cascade ||= {}; S.ship ||= { port: 4180, path: '/apps/code-studio', mode: 'static' }; S.prevSpec = null;
  el.innerHTML = `<div class="page cd"><div class="page-h"><h1>Код-студия</h1>
    <span class="cd-st"><span class="dim">Планировщик :8777</span><nox-state id="stPlan" compact></nox-state></span><span class="cd-st"><span class="dim">Каскад</span><nox-state id="stCouncil" compact></nox-state></span><span id="cdSave" class="dim mono" role="status"></span></div>
    <p class="dim cd-lead">Spec-driven: человек задаёт архитектуру и ворота приёмки, агенты реализуют, ревизор и критик проверяют, зелёные тесты открывают выкатку. Живых запусков агентов здесь нет: ${NA}.</p>
    <div class="cd-grid">
     <section class="panel cd-spec" aria-labelledby="hSpec"><h2 id="hSpec" class="cd-h">1 · Спек <span class="dim">исполнительный пакет</span></h2><div id="spec"></div></section>
     <section class="panel cd-squad" aria-labelledby="hSquad"><h2 id="hSquad" class="cd-h">2 · Отряд <span class="dim">2 программиста + ревизор</span></h2><div id="squad"></div></section>
     <section class="panel cd-ed" aria-labelledby="hEd"><h2 id="hEd" class="cd-h">6 · Редактор <span class="dim">CodeMirror 6</span></h2><button type="button" id="cdVim" class="ly-t" aria-pressed="false">Vim: выкл</button><div id="edBarC" class="cd-files" role="tablist" aria-label="Файлы"></div>
       <div class="cd-edtools"><div class="seg" role="group" aria-label="Вид"><wa-button size="s" data-view="code" appearance="filled">Код</wa-button><wa-button size="s" data-view="diff" appearance="outlined">Diff рядом</wa-button><wa-button size="s" data-view="uni" appearance="outlined">Diff единый</wa-button></div>
         <wa-button size="s" appearance="outlined" id="edBase" title="Считать текущий текст принятой базой для diff">Принять как базу</wa-button><wa-button size="s" appearance="outlined" id="edAgent" title="Агент реализует выбранный пункт спека; результат попадает в diff, а не молча в файл"><span slot="start">${icon('wand', 14)}</span>Правка агента</wa-button><wa-button size="s" appearance="plain" id="edDel"><span slot="start">${icon('x', 14)}</span>Файл</wa-button></div>
       <div id="cm" class="cd-cm" aria-label="Редактор кода"></div><div id="edNote" class="cd-note dim" role="status"></div></section>
     <section class="panel cd-tests" aria-labelledby="hTest"><h2 id="hTest" class="cd-h">4 · Тесты <span class="dim">test-first</span></h2><div id="tests"></div></section>
     <section class="panel cd-crit" aria-labelledby="hCrit"><h2 id="hCrit" class="cd-h">3 · Критик <span class="dim">адверсарное ревью</span></h2><div id="crit"></div></section>
     <section class="panel cd-casc" aria-labelledby="hCasc"><h2 id="hCasc" class="cd-h">7 · Каскад моделей <span class="dim">кто на каком шаге</span></h2><div id="casc"></div><h3 class="cd-h3">Токены темы <span class="dim" id="tokWorld"></span></h3><div id="tok"></div></section>
     <section class="panel cd-ship" aria-labelledby="hShip"><h2 id="hShip" class="cd-h">5 · Финал · vibe-ship</h2><div id="ship"></div></section>
    </div></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal });
  let CM, view = null, vmode = 'code', saveT = 0, refT = 0, runT = 0, runId = '', aiCtl = null, destroyed = false;
  const cur = () => S.files.find((f) => f.name === S.cur) || S.files[0];
  const stale = () => !!S.run && S.run.hash !== M.filesHash(S.files);
  const persist = () => { try { localStorage.setItem(KEY, JSON.stringify({ spec: S.spec, files: S.files, cur: S.cur, cascade: S.cascade, ship: S.ship, run: S.run, checks: S.checks })); $('#cdSave').textContent = 'сохранено локально ' + new Date().toLocaleTimeString('ru'); } catch { $('#cdSave').textContent = 'хранилище браузера недоступно'; } };
  const saveSoon = () => { clearTimeout(saveT); saveT = setTimeout(persist, 500); };
  const st = (n, status, reason, source) => { n.setAttribute('status', status); n.setAttribute('reason', reason); source && n.setAttribute('source', source); };
  const chip = (c, t) => `<span class="cd-chip" data-c="${c}">${t}</span>`;
  const findings = () => M.critique(S.files, S.spec);
  const gates = () => S.spec.items.map((i) => [i, M.gateStatus(i, S.run, stale())]);

  /* ================= ПЛАНИРОВЩИК :8777 + КАСКАД ================= */
  const plannerBase = () => { try { const q = new URLSearchParams(location.hash.split('?')[1] || '').get('planner'); if (q) localStorage.setItem('nox.planner.base', q); return (q || localStorage.getItem('nox.planner.base') || PLANNER_BASE).replace(/\/$/, ''); } catch { return PLANNER_BASE; } };
  let models = [];
  async function probe() {
    const base = plannerBase(); st($('#stPlan'), 'NA', 'проверяю…', base + '/plan');
    try { const r = await fetch(cfgUrl(base + '/plan'), { cache: 'no-store' }); const t = await r.text();
      if (r.status === 501 && /Unsupported method/i.test(t)) st($('#stPlan'), 'LIVE', 'планировщик отвечает (POST /plan)', base + '/plan');
      else st($('#stPlan'), 'HOLD', r.status === 404 ? 'маршрут ' + base + ' не проксирует :8777 (Caddy handle_path /planner/* → 127.0.0.1:8777)' : 'ответ не планировщика (HTTP ' + r.status + ')', base + '/plan');
    } catch { st($('#stPlan'), 'OFFLINE', 'планировщик :8777 недоступен из браузера', base + '/plan'); }
    const r = await E.registry(); st($('#stCouncil'), r.cls.status, r.cls.reason || 'реестр консилиума отвечает', '/council/registry');
    const d = r.cls.status === 'LIVE' ? r.data : null, arr = d && (d.models || d.registry?.models || d.advisors); models = Array.isArray(arr) ? arr.map((m) => (typeof m === 'string' ? m : m?.id || m?.name)).filter(Boolean).slice(0, 40) : [];
    if (destroyed) return; renderCasc();
  }
  async function expand() {
    const task = $('#spTask').value.trim(), out = $('#spMsg'); if (!task) { out.innerHTML = '<span class="hold-note">Сначала опишите задачу.</span>'; return; }
    out.innerHTML = '<span class="dim">планировщик думает… (до 3 мин)</span>'; $('#spPlan').disabled = true;
    const r = await call(plannerBase() + '/plan', { method: 'POST', body: { task }, timeout: 190000 }); $('#spPlan') && ($('#spPlan').disabled = false);
    if (destroyed) return; if (r.cls.status !== 'LIVE') { out.innerHTML = `<nox-state status="${r.cls.status}" reason="${esc(r.cls.reason)}" source="${esc(plannerBase())}/plan" compact></nox-state> Пакет не получен: ${esc(r.cls.reason)}. Спек не изменён — можно вести вручную.`; return; }
    const n = M.normPlan(r.data); if (n.error) { out.innerHTML = `<nox-state status="FAIL" reason="${esc(n.error)}" compact></nox-state> Планировщик вернул ошибку: ${esc(n.error)}. Спек не изменён.`; return; }
    S.prevSpec = S.spec; S.spec = n.spec; S.spec.task ||= task; persist(); renderSpec(); refreshAll(); $('#spMsg').innerHTML = `<span class="dim">Получено пунктов: ${n.spec.items.length}. </span><wa-button size="s" appearance="plain" id="spUndo">Вернуть прежний спек</wa-button>`;
  }

  /* ================= 1 · СПЕК ================= */
  function renderSpec() {
    const sp = S.spec, ids = sp.items.map((i) => i.id);
    $('#spec').innerHTML = `<div class="cd-src">${sp.src === 'planner' ? chip('ok', 'из планировщика' + (sp.model ? ' · ' + esc(sp.model) : '') + (sp.ts ? ' · ' + new Date(sp.ts * 1000).toLocaleString('ru', { dateStyle: 'short', timeStyle: 'short' }) : '')) : chip('hold', sp.src === 'template' ? 'шаблон-пример — замените' : 'ведётся вручную')}</div>
     <label class="cd-l" for="spTask">Задача</label><textarea id="spTask" class="cd-in" rows="3" placeholder="Что строим. Архитектурное решение — за человеком.">${esc(sp.task)}</textarea>
     <div class="seg"><wa-button id="spPlan" size="s" variant="brand"><span slot="start">${icon('route', 14)}</span>Развернуть в планировщике</wa-button><wa-button id="spCopy" size="s" appearance="outlined"><span slot="start">${icon('copy', 14)}</span>JSON</wa-button></div><div id="spMsg" class="cd-note" role="status"></div>
     <h3 class="cd-h3">Цели</h3><div id="spGoals">${sp.goals.map((g, k) => `<div class="cd-row"><input class="cd-in" data-g="${k}" value="${esc(g)}" aria-label="Цель ${k + 1}"><wa-button size="s" appearance="plain" data-gdel="${k}" aria-label="Убрать цель"><span>${icon('x', 14)}</span></wa-button></div>`).join('')}</div><wa-button size="s" appearance="outlined" id="spGoalAdd"><span slot="start">${icon('plus', 14)}</span>Цель</wa-button>
     <h3 class="cd-h3">Пункты · ворота приёмки <span class="dim">id-референсы (refs) = зависимости</span></h3>
     <div id="spItems">${sp.items.map((i) => `<div class="cd-it" data-id="${esc(i.id)}"><div class="cd-it-h"><b class="mono">${esc(i.id)}</b><span data-gate="${esc(i.id)}"></span>${i.prio ? chip('dim', esc(i.prio) + (i.size ? '/' + esc(i.size) : '')) : ''}<wa-button size="s" appearance="plain" data-idel="${esc(i.id)}" aria-label="Убрать пункт ${esc(i.id)}"><span>${icon('x', 14)}</span></wa-button></div>
       <input class="cd-in" data-f="title" value="${esc(i.title)}" aria-label="Название ${esc(i.id)}" placeholder="Что сделать">
       <label class="cd-l">Ворота: критерий приёмки <span class="dim">(тест с «${esc(i.id)}» в имени проверяет его)</span></label><textarea class="cd-in" data-f="accept" rows="2" aria-label="Критерий ${esc(i.id)}">${esc(i.accept)}</textarea>
       <div class="cd-row"><input class="cd-in mono" data-f="refs" value="${esc(i.refs.join(', '))}" placeholder="refs: EP-…" aria-label="Зависимости ${esc(i.id)}" ${i.refs.some((r) => !ids.includes(r)) ? 'aria-invalid="true"' : ''}>
        <div class="seg cd-lanes" role="group" aria-label="Дорожка ${esc(i.id)}">${['A', 'B', ''].map((l) => `<wa-button size="s" data-lane="${l}" appearance="${i.lane === l ? 'filled' : 'outlined'}" aria-pressed="${i.lane === l}">${l || '—'}</wa-button>`).join('')}</div></div>
       ${i.goal || i.component || i.v1 || i.v2 ? `<details class="cd-det"><summary>Из пакета</summary>${i.goal ? `<p><b>цель:</b> ${esc(i.goal)}</p>` : ''}${i.component ? `<p><b>готовое:</b> ${esc(i.component)}</p>` : ''}${i.v1 ? `<p><b>V1:</b> ${esc(i.v1)}</p>` : ''}${i.v2 ? `<p><b>V2:</b> ${esc(i.v2)}</p>` : ''}</details>` : ''}</div>`).join('') || '<p class="dim">Пунктов нет — добавьте или разверните задачу в планировщике.</p>'}</div>
     <wa-button size="s" appearance="outlined" id="spItemAdd"><span slot="start">${icon('plus', 14)}</span>Пункт</wa-button><div id="spIssues"></div>`;
    paintGates();
  }
  function paintGates() {
    gates().forEach(([i, g]) => { const n = el.querySelector(`[data-gate="${CSS.escape(i.id)}"]`); if (n) n.innerHTML = chip(GATE[g.st][1], GATE[g.st][0]).replace('<span', `<span title="${esc(g.why)}"`); });
    const iss = M.specIssues(S.spec), box = $('#spIssues'); if (box) box.innerHTML = iss.length ? `<ul class="cd-issues">${iss.map((s) => `<li>${chip('warn', 'спек')} <b class="mono">${esc(s.id)}</b> ${esc(s.t)}</li>`).join('')}</ul>` : '';
  }
  on($('#spec'), 'input', (e) => {
    const t = e.target, sp = S.spec;
    if (t.id === 'spTask') sp.task = t.value; else if (t.dataset.g != null) sp.goals[+t.dataset.g] = t.value;
    else if (t.dataset.f) { const it = sp.items.find((i) => i.id === t.closest('[data-id]').dataset.id); if (it) it[t.dataset.f] = t.dataset.f === 'refs' ? t.value.split(/[,\s]+/).filter(Boolean) : t.value; }
    sp.src = sp.src === 'planner' ? 'planner' : 'manual'; saveSoon(); refreshSoon();
  });
  on($('#spec'), 'click', (e) => {
    const b = e.target.closest('wa-button'), sp = S.spec; if (!b) return;
    if (b.id === 'spPlan') expand(); else if (b.id === 'spUndo' && S.prevSpec) { S.spec = S.prevSpec; S.prevSpec = null; persist(); renderSpec(); refreshAll(); }
    else if (b.id === 'spCopy') navigator.clipboard?.writeText(JSON.stringify(sp, null, 1)).then(() => { $('#spMsg').textContent = 'JSON спека скопирован'; }, () => { $('#spMsg').textContent = 'буфер недоступен'; });
    else if (b.id === 'spGoalAdd') { sp.goals.push(''); renderSpec(); $('#spGoals').lastElementChild?.querySelector('input')?.focus(); }
    else if (b.dataset.gdel != null) { sp.goals.splice(+b.dataset.gdel, 1); persist(); renderSpec(); }
    else if (b.id === 'spItemAdd') { sp.items.push({ id: M.nextId(sp.items), title: '', refs: [], goal: '', accept: '', lane: sp.items.length % 2 ? 'B' : 'A', prio: '', size: '', v1: '', v2: '', component: '' }); persist(); renderSpec(); refreshAll(); }
    else if (b.dataset.idel) { sp.items = sp.items.filter((i) => i.id !== b.dataset.idel); persist(); renderSpec(); refreshAll(); }
    else if (b.dataset.lane != null) { const it = sp.items.find((i) => i.id === b.closest('[data-id]').dataset.id); it.lane = b.dataset.lane; persist(); renderSpec(); renderSquad(); }
  });

  /* ================= 2 · ОТРЯД: дорожки как git worktree ================= */
  function renderSquad() {
    const G = Object.fromEntries(gates().map(([i, g]) => [i.id, g])), blk = findings().filter((f) => f.sev === 'block').length;
    const lane = (k, name, role) => { const its = S.spec.items.filter((i) => i.lane === k);
      return `<div class="cd-lane" data-l="${k}"><div class="cd-lane-h"><b>${k}</b><span>${name}</span><span class="dim mono">git worktree add ../wt-${k.toLowerCase()} -b code/${k.toLowerCase()}</span></div><div class="dim cd-lane-s">${role} · ${NA}</div>
        <div class="cd-rail">${its.map((i) => `<div class="cd-node" data-st="${G[i.id].st}"><span class="cd-dot" aria-hidden="true"></span><div><b class="mono">${esc(i.id)}</b> ${esc(i.title || '—')}<div class="cd-node-m">${chip(GATE[G[i.id].st][1], 'ворота: ' + GATE[G[i.id].st][0])}<wa-button size="s" appearance="${S.checks[i.id] ? 'filled' : 'outlined'}" data-chk="${esc(i.id)}" aria-pressed="${!!S.checks[i.id]}" title="Ручная отметка: пункт проверил исполнитель соседней дорожки">${S.checks[i.id] ? '✓ проверил ' + (k === 'A' ? 'B' : 'A') : 'проверено ' + (k === 'A' ? 'B' : 'A') + '?'}</wa-button></div></div></div>`).join('') || '<div class="dim cd-empty">пунктов на дорожке нет (назначьте в спеке)</div>'}</div></div>`; };
    const ready = S.spec.items.filter((i) => i.lane && G[i.id].st === 'green' && S.checks[i.id]), wait = S.spec.items.filter((i) => !ready.includes(i));
    $('#squad').innerHTML = `${lane('A', 'Программист 1', 'делает свои пункты в своём worktree')}<div class="cd-x" aria-label="Перекрёстная проверка">⇄ <span>обмен: A проверяет работу B, B проверяет работу A</span></div>${lane('B', 'Программист 2', 'делает свои пункты в своём worktree')}
     <div class="cd-lane cd-rev"><div class="cd-lane-h"><b>R</b><span>Ревизор</span><span class="dim mono">слияние code/a + code/b → main</span></div><div class="dim cd-lane-s">интегрирует только то, что прошло ворота и перекрёстную проверку</div>
      <div class="cd-merge"><p>${chip('ok', 'к слиянию: ' + ready.length)} ${ready.map((i) => `<b class="mono">${esc(i.id)}</b>`).join(' ') || '<span class="dim">нет</span>'}</p><p>${chip(wait.length ? 'warn' : 'ok', 'ждут: ' + wait.length)} ${wait.map((i) => `<b class="mono">${esc(i.id)}</b>`).join(' ') || ''}</p>${blk ? `<p>${chip('bad', 'критик: блокеров ' + blk)} слияние запрещено</p>` : ''}</div></div>
     <wa-copy-button value="git worktree add ../wt-a -b code/a &amp;&amp; git worktree add ../wt-b -b code/b" copy-label="Команды worktree" success-label="Скопировано" error-label="Не вышло"></wa-copy-button><span class="dim"> команды дорожек</span>`;
    pop([...el.querySelectorAll('.cd-node')]);
  }
  on($('#squad'), 'click', (e) => { const b = e.target.closest('[data-chk]'); if (!b) return; S.checks[b.dataset.chk] = !S.checks[b.dataset.chk]; persist(); renderSquad(); renderShip(); renderCasc(); });

  /* ================= 6 · РЕДАКТОР (CodeMirror 6) ================= */
  const langExt = (n) => { const l = M.LANG_OF(n); return l === 'js' ? CM.javascript() : l === 'ts' ? CM.javascript({ typescript: true }) : l === 'py' ? CM.python() : l === 'json' ? CM.json() : l === 'html' ? CM.html() : l === 'css' ? CM.css() : []; };
  const T = () => { const t = CM.tags; return CM.syntaxHighlighting(CM.HighlightStyle.define([{ tag: [t.keyword, t.controlKeyword, t.operatorKeyword, t.definitionKeyword, t.moduleKeyword], color: 'var(--nox-accent)' }, { tag: [t.string, t.special(t.string), t.regexp], color: 'var(--nox-ok)' }, { tag: [t.number, t.bool, t.null], color: 'var(--nox-warn)' }, { tag: [t.comment, t.lineComment, t.blockComment], color: 'var(--nox-text-dim)', fontStyle: 'italic' }, { tag: [t.function(t.variableName), t.function(t.propertyName), t.propertyName], color: 'var(--nox-accent-2)' }, { tag: [t.typeName, t.className, t.tagName], color: 'var(--nox-hold)' }, { tag: [t.attributeName, t.operator], color: 'var(--nox-text)' }, { tag: t.invalid, color: 'var(--nox-bad)' }])); };
  const theme = () => CM.EditorView.theme({ '&': { color: 'var(--nox-text)', backgroundColor: 'transparent', fontSize: '13px', height: '100%' }, '.cm-content': { fontFamily: 'var(--nox-font-mono)', caretColor: 'var(--nox-accent)' }, '.cm-gutters': { background: 'transparent', color: 'var(--nox-text-dim)', border: 'none' }, '.cm-activeLine,.cm-activeLineGutter': { background: 'var(--nox-accent-soft)' }, '.cm-cursor': { borderLeftColor: 'var(--nox-accent)' }, '&.cm-focused': { outline: '2px solid var(--nox-line-strong)' }, '.cm-selectionBackground,&.cm-focused .cm-selectionBackground': { background: 'var(--nox-accent-soft)' }, '.cm-scroller': { overflow: 'auto', fontFamily: 'var(--nox-font-mono)' } }, { dark: true });
  const PH = () => CM.EditorState.phrases.of({ Accept: 'Принять', Reject: 'Отклонить', 'Accept all': 'Принять всё', 'Reject all': 'Отклонить всё', 'Previous': 'Назад', 'Next': 'Далее', 'Go to line': 'К строке', 'Find': 'Найти', 'Replace': 'Заменить', 'next': 'далее', 'previous': 'назад', 'all': 'все', 'close': 'закрыть', 'replace all': 'заменить все', 'match case': 'с учётом регистра', 'by word': 'слово целиком', 'regexp': 'regexp', 'Folded lines': 'Свёрнутые строки', 'Unfolded lines': 'Развёрнутые строки', 'to': 'до', 'folded code': 'свёрнутый код', 'unfold': 'развернуть', 'Fold line': 'Свернуть', 'Unfold line': 'Развернуть' });
  let vimOn = false; try { vimOn = localStorage.getItem('nox.code.vim') === '1'; } catch { /* ok */ }
  const base = (f, ro) => [...(vimOn && !ro && CM.vim ? [CM.vim()] : []), CM.lineNumbers(), CM.highlightActiveLine(), CM.highlightActiveLineGutter(), CM.history(), CM.drawSelection(), CM.indentOnInput(), CM.bracketMatching(), CM.closeBrackets(), CM.highlightSelectionMatches(), ...(ro ? [] : [CM.autocompletion()]), CM.keymap.of([...(ro ? [] : CM.completionKeymap), ...CM.closeBracketsKeymap, ...CM.defaultKeymap, ...CM.searchKeymap, ...CM.historyKeymap, CM.indentWithTab]), theme(), T(), PH(), langExt(f.name), CM.EditorView.contentAttributes.of({ 'aria-label': 'Код ' + f.name }), ...(ro ? [CM.EditorState.readOnly.of(true), CM.EditorView.editable.of(false)] : [])];
  const onDoc = (f) => CM.EditorView.updateListener.of((u) => { if (u.docChanged) { f.text = u.state.doc.toString(); saveSoon(); refreshSoon(); } });
  function buildEditor() {
    const f = cur(); if (!f || !CM) return; view?.destroy(); const host = $('#cm'); host.innerHTML = '';
    if (vmode === 'diff') view = new CM.MergeView({ a: { doc: f.base ?? '', extensions: base(f, true) }, b: { doc: f.text, extensions: [...base(f), onDoc(f)] }, parent: host, highlightChanges: true, gutter: true, collapseUnchanged: { margin: 2, minSize: 4 } });
    else view = new CM.EditorView({ parent: host, state: CM.EditorState.create({ doc: f.text, extensions: [...base(f), onDoc(f), ...(vmode === 'uni' ? [CM.unifiedMergeView({ original: f.base ?? '', mergeControls: true, gutter: true })] : [])] }) });
    el.querySelectorAll('[data-view]').forEach((b) => { const a = b.dataset.view === vmode; b.setAttribute('appearance', a ? 'filled' : 'outlined'); b.setAttribute('aria-pressed', a); });
    const same = f.base === f.text; $('#edNote').textContent = vmode === 'code' ? `${f.name} · ${M.LANG_OF(f.name).toUpperCase()} · ${f.text.split('\n').length} строк` + (same ? '' : ' · есть расхождения с базой (см. Diff)') : same ? 'Расхождений с базой нет. Правки агента или ваши появятся здесь; в едином виде каждый кусок можно принять или отклонить.' : 'Слева/сверху — принятая база, справа/в тексте — текущий файл. Кнопки у кусков принимают или отклоняют правку.';
  }
  const setText = (t) => { const f = cur(); if (view?.b) view.b.dispatch({ changes: { from: 0, to: view.b.state.doc.length, insert: t } }); else if (view) view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: t } }); else f.text = t; };
  function renderFiles() {
    $('#edBarC').innerHTML = S.files.map((f) => `<button role="tab" class="cd-file" data-file="${esc(f.name)}" aria-selected="${f.name === S.cur}" ${M.IS_TEST(f.name) ? 'data-test' : ''}>${esc(f.name)}${f.text !== f.base ? '<i title="изменён относительно базы">●</i>' : ''}</button>`).join('') + `<span class="cd-newf"><input id="newF" class="cd-in mono" placeholder="файл.js" aria-label="Новый файл"><wa-button size="s" appearance="outlined" id="newFb" aria-label="Создать файл"><span>${icon('plus', 14)}</span></wa-button></span>`;
  }
  const paintVim = () => { const b = $('#cdVim'); b.setAttribute('aria-pressed', String(vimOn)); b.textContent = 'Vim: ' + (vimOn ? 'вкл' : 'выкл'); };
  paintVim(); on($('#cdVim'), 'click', () => { vimOn = !vimOn; try { localStorage.setItem('nox.code.vim', vimOn ? '1' : '0'); } catch { /* ok */ } paintVim(); buildEditor(); });
  on($('#edBarC'), 'click', (e) => { const b = e.target.closest('[data-file]'); if (b) { S.cur = b.dataset.file; persist(); renderFiles(); buildEditor(); } else if (e.target.closest('#newFb')) newFile(); });
  on($('#edBarC'), 'keydown', (e) => { if (e.key === 'Enter' && e.target.id === 'newF') newFile(); });
  function newFile() { const n = $('#newF').value.trim().replace(/[^\w.\-]+/g, '_'); if (!n || S.files.some((f) => f.name === n)) { $('#edNote').textContent = n ? 'такой файл уже есть' : 'введите имя файла'; return; } S.files.push({ name: n, text: '', base: '' }); S.cur = n; persist(); renderFiles(); buildEditor(); refreshAll(); }
  on(el, 'click', async (e) => {
    const v = e.target.closest('[data-view]'); if (v) { vmode = v.dataset.view; buildEditor(); return; }
    const b = e.target.closest('wa-button'); if (!b) return;
    if (b.id === 'edBase') { const f = cur(); f.base = f.text; persist(); renderFiles(); buildEditor(); }
    else if (b.id === 'edDel') { const f = cur(); if (!f) return; const copy = { ...f }, i = S.files.indexOf(f); const r = await NoxConsent.ask({ category: 'delete', title: 'Удалить файл', preview: `«${f.name}» будет удалён из студии (локально).`, execute: async () => { S.files.splice(i, 1); S.cur = S.files[0]?.name || ''; persist(); return { file: f.name }; }, undo: async () => { S.files.splice(i, 0, copy); S.cur = copy.name; persist(); renderFiles(); buildEditor(); refreshAll(); } }); if (r?.executed) { renderFiles(); buildEditor(); refreshAll(); } }
    else if (b.id === 'edAgent') agentEdit();
  });

  /* ---- агентская правка: результат НЕ молча в файл, а в diff (принять/отклонить) ---- */
  const tokens = () => { const cs = getComputedStyle(document.documentElement); return TOKENS.map((t) => [t, cs.getPropertyValue(t).trim() || 'н/д']); };
  async function agentEdit() {
    const f = cur(), it = S.spec.items.find((i) => i.lane && i.accept) || S.spec.items[0], note = $('#edNote'); if (!f || !it) { note.textContent = 'Нужен хотя бы один пункт спека.'; return; }
    if (M.IS_TEST(f.name)) { note.textContent = 'Выберите файл реализации, не файл тестов: тесты пишутся раньше и задают ворота.'; return; }
    aiCtl?.abort(); aiCtl = new AbortController(); note.textContent = `агент реализует ${it.id}… (через /api/turn)`; let acc = '';
    try { await streamTurn({ cid: 'code-' + it.id, message: M.agentPrompt({ spec: S.spec, item: it, file: f, tokens: tokens(), useTokens: true }), mode: 'auto', signal: aiCtl.signal, onDelta: (t) => { acc += t; } });
      const code = M.extractCode(acc); if (!code) { note.textContent = 'Агент ответил без блока кода — файл не изменён.'; return; }
      f.base = f.base || f.text; setText(code); vmode = 'uni'; renderFiles(); buildEditor(); note.textContent = `Правка агента по ${it.id} показана как diff: примите или отклоните куски. Тесты нужно перезапустить.`;
    } catch (er) { note.innerHTML = `<nox-state status="${[404, 405, 501, 503].includes(er.http) ? 'HOLD' : 'OFFLINE'}" reason="${esc(er.message)}" source="/api/turn" compact></nox-state> Агент недоступен: ${esc(er.message)}. Файл не изменён.`; }
  }

  /* ================= 4 · ТЕСТЫ: реальный прогон в песочнице ================= */
  function renderTests() {
    const tf = S.files.filter((f) => M.IS_TEST(f.name)), other = S.files.filter((f) => !M.IS_RUNNABLE(f.name)), r = S.run, sx = stale();
    const sum = r ? (() => { const ok = r.results.filter((x) => x.ok).length, bad = r.results.length - ok; return `${chip(bad ? 'bad' : r.results.length ? 'ok' : 'warn', bad ? '✕ красный' : r.results.length ? '✓ зелёный' : 'тестов нет')} <span class="mono">${ok} из ${r.results.length} прошло${r.errors?.length ? ' · ошибок загрузки: ' + r.errors.length : ''}</span> ${sx ? chip('warn', 'прогон устарел') : ''} <span class="dim mono">${new Date(r.ts).toLocaleTimeString('ru')}</span>`; })() : `${chip('na', 'Н/Д')} <span class="dim">тесты не запускались</span>`;
    $('#tests').innerHTML = `<div class="cd-row cd-wrap"><wa-button id="tRun" variant="brand" size="s"><span slot="start">${icon('player-play', 14)}</span>Запустить тесты</wa-button><span id="tSum" role="status">${sum}</span></div>
     ${r && r.results.length ? `<div class="cd-bar" aria-hidden="true">${r.results.map((x) => `<i data-ok="${x.ok}"></i>`).join('')}</div>` : ''}
     <div class="cd-tl" role="list">${r ? [...(r.errors || []).map((m) => `<div class="cd-t" data-ok="false" role="listitem"><b>✕</b><div><span>ошибка загрузки кода</span><div class="mono cd-err">${esc(m)}</div></div></div>`), ...r.results.map((x) => `<div class="cd-t" data-ok="${x.ok}" role="listitem"><b>${x.ok ? '✓' : '✕'}</b><div><span>${esc(x.name)}</span> <span class="dim mono">${x.ms} мс</span>${x.ok ? '' : `<div class="mono cd-err">${esc(x.err)}</div>`}</div></div>`)].join('') : ''}</div>
     <p class="dim cd-note">Песочница: iframe sandbox (скрипты без доступа к странице), JS-файлы; <code>*.test.js</code> — тесты (<code>describe/test/expect</code>), остальные .js — код. ${!tf.length ? '<b>Файлов тестов нет — ворота нечем закрыть.</b>' : ''} ${other.length ? 'Не-JS файлы (' + other.map((f) => esc(f.name)).join(', ') + ') здесь не запускаются: серверный раннер — HOLD.' : ''}</p>`;
  }
  function runTests() {
    clearTimeout(runT); const files = S.files, id = Math.random().toString(36).slice(2); runId = id; $('#tSum').innerHTML = '<span class="dim">выполняю…</span>';
    if (!files.some((f) => M.IS_TEST(f.name))) { S.run = { ts: Date.now(), hash: M.filesHash(files), results: [], errors: ['нет файлов *.test.js'] }; persist(); refreshAll(); return; }
    const fr = document.createElement('iframe'); fr.setAttribute('sandbox', 'allow-scripts'); fr.hidden = true; fr.title = 'песочница тестов'; fr.srcdoc = M.buildHarness(files, id);
    const done = (res) => { window.removeEventListener('message', h); clearTimeout(runT); fr.remove(); if (destroyed) return; S.run = { ts: Date.now(), hash: M.filesHash(files), results: res.results || [], errors: res.errors || [] }; persist(); refreshAll(); };
    const h = (e) => { if (e.source === fr.contentWindow && e.data?.nox === 'code-tests' && e.data.run === id) done(e.data); };
    window.addEventListener('message', h); runT = setTimeout(() => done({ results: [], errors: ['таймаут 8 с: тесты зависли (бесконечный цикл?)'] }), 8000); el.append(fr);
  }
  on($('#tests'), 'click', (e) => { if (e.target.closest('#tRun')) runTests(); });

  /* ================= 3 · КРИТИК ================= */
  let llm = { html: '', busy: false };
  function renderCrit() {
    const F = findings(), by = (s) => F.filter((f) => f.sev === s).length;
    $('#crit').innerHTML = `<div class="cd-row cd-wrap">${chip(by('block') ? 'bad' : 'ok', 'блокеров ' + by('block'))}${chip(by('warn') ? 'warn' : 'ok', 'дыр ' + by('warn'))}${chip('dim', 'заметок ' + by('info'))}<span class="dim mono">эвристики по тексту, не LLM</span></div>
     <div class="cd-fl" role="list">${F.map((f) => `<button class="cd-f" role="listitem" data-sev="${f.sev}" data-file="${esc(f.file)}" data-line="${f.line}"><b>${SEV[f.sev][0]}</b><span>${esc(f.t)}</span><span class="mono dim">${esc(f.file)}${f.line ? ':' + f.line : ''}</span>${f.src ? `<code>${esc(f.src)}</code>` : ''}</button>`).join('') || '<p class="dim">Эвристики ничего не нашли. Это не доказательство отсутствия багов — запросите ревью модели.</p>'}</div>
     <div class="seg"><wa-button id="crLlm" size="s" variant="brand" ${llm.busy ? 'disabled' : ''}><span slot="start">${icon('brain', 14)}</span>Ревью модели (адверсарное)</wa-button></div><div id="crOut" class="cd-llm" aria-live="polite">${llm.html}</div>`;
  }
  on($('#crit'), 'click', async (e) => {
    const f = e.target.closest('.cd-f');
    if (f) { if (S.files.some((x) => x.name === f.dataset.file)) { S.cur = f.dataset.file; vmode = 'code'; renderFiles(); buildEditor(); const ln = +f.dataset.line; if (ln && view && !view.b) { try { const p = view.state.doc.line(Math.min(ln, view.state.doc.lines)); view.dispatch({ selection: { anchor: p.from }, scrollIntoView: true }); view.focus(); } catch { /* строка вне документа */ } } } return; }
    if (!e.target.closest('#crLlm') || llm.busy) return; llm.busy = true; let acc = ''; const out = $('#crOut'); out.innerHTML = '<span class="dim">ревьюер читает код…</span>'; aiCtl?.abort(); aiCtl = new AbortController();
    try { await streamTurn({ cid: 'code-crit', message: M.criticPrompt({ spec: S.spec, files: S.files, tokens: tokens(), useTokens: true }), mode: 'auto', signal: aiCtl.signal, onDelta: (t) => { acc += t; out.textContent = acc; } }); llm.html = `<div class="dim mono">ревью модели (не проверено тестами — это мнение, а не факт)</div><pre class="cd-pre">${esc(acc)}</pre>`;
    } catch (er) { llm.html = `<nox-state status="${[404, 405, 501, 503].includes(er.http) ? 'HOLD' : 'OFFLINE'}" reason="${esc(er.message)}" source="/api/turn" compact></nox-state> Ревью модели недоступно: ${esc(er.message)}. Показаны только эвристики.`; }
    llm.busy = false; if (!destroyed) renderCrit();
  });

  /* ================= 7 · КАСКАД + ТОКЕНЫ ================= */
  function renderCasc() {
    const F = findings(), G = gates(), ready = S.spec.items.filter((i) => S.checks[i.id]).length, r = S.run;
    const stat = { plan: S.spec.src === 'planner' ? 'пакет получен' + (S.spec.model ? ' · модель из пакета: ' + S.spec.model : '') : 'пакета нет: спек ведётся вручную', a: NA, b: NA, cross: `отмечено вручную: ${ready} из ${S.spec.items.length}`, rev: NA, crit: `эвристик: блокеров ${F.filter((f) => f.sev === 'block').length}, дыр ${F.filter((f) => f.sev === 'warn').length}`, test: r ? `${r.results.filter((x) => x.ok).length} из ${r.results.length} прошло` : 'Н/Д · не запускались', ship: 'см. блок 5' };
    $('#casc').innerHTML = `<datalist id="mdl">${models.map((m) => `<option value="${esc(m)}">`).join('')}</datalist><ol class="cd-cas">${STEPS.map(([k, n, d], i) => `<li><span class="cd-n mono">${i + 1}</span><div class="cd-cas-b"><b>${n}</b> <span class="dim">${d}</span>${['test', 'ship'].includes(k) ? '<div class="dim mono">модель не нужна</div>' : `<input class="cd-in mono" list="mdl" data-m="${k}" value="${esc(S.cascade[k] || '')}" placeholder="модель не назначена" aria-label="Модель шага ${n}">`}<div class="dim cd-cas-s">${esc(stat[k])}</div></div></li>`).join('')}</ol>
     <p class="dim cd-note">Модель на шаге — ваша запись (хранится в браузере). Подсказки: ${models.length ? 'из реестра консилиума (' + models.length + ')' : 'реестр консилиума не отдал список моделей'}. Идея каскада: дешёвые хорошие модели исполняют, другая семья проверяет, детерминированные тесты решают.</p>`;
    const tk = tokens(), w = document.documentElement.dataset.noxWorld || document.documentElement.dataset.world || ''; $('#tokWorld').textContent = w ? '· мир ' + w : '';
    $('#tok').innerHTML = `<div class="cd-tok">${tk.map(([n, v]) => `<div class="cd-tk" title="${esc(v)}">${n.startsWith('--nox-font') || n === '--nox-radius' ? `<i class="cd-sw cd-sw-t" aria-hidden="true">Aa</i>` : `<i class="cd-sw nx-il-swatch-bg" data-cv-sw="var(${n})" aria-hidden="true"></i>`}<span class="mono">${esc(n.slice(6))}</span></div>`).join('')}</div><p class="dim cd-note">Токены читаются из текущей темы и попадают в промпты агента и критика; критик помечает цвета, заданные вручную, а редактор окрашен теми же токенами.</p><wa-copy-button value="${esc(':root{\n' + tk.map(([n, v]) => `  ${n}: ${v};`).join('\n') + '\n}')}" copy-label="Копировать токены (CSS)" success-label="Скопировано" error-label="Не вышло"></wa-copy-button><span class="dim"> токены как CSS</span>`; applyCssVars($('#tok'));
  }
  on($('#casc'), 'input', (e) => { const m = e.target.dataset.m; if (m) { S.cascade[m] = e.target.value; saveSoon(); } });

  /* ================= 5 · ФИНАЛ · VIBE-SHIP ================= */
  function pre() {
    const F = findings(), G = gates(), sx = stale(), items = S.spec.items;
    return [['Ворота приёмки заданы и зелёные', items.length > 0 && G.every(([, g]) => g.st === 'green'), items.length ? G.filter(([, g]) => g.st !== 'green').map(([i, g]) => i.id + ': ' + g.why).join('; ') || '' : 'пунктов спека нет'],
      ['Прогон тестов свежий', !!S.run && !sx && S.run.results.length > 0 && S.run.results.every((r) => r.ok), !S.run ? 'тесты не запускались' : sx ? 'код изменён после прогона' : S.run.results.some((r) => !r.ok) ? 'есть красные тесты' : ''],
      ['Перекрёстная проверка A↔B отмечена', items.length > 0 && items.every((i) => S.checks[i.id]), items.filter((i) => !S.checks[i.id]).map((i) => i.id).join(', ') + ' без отметки'],
      ['Критик: блокеров нет', !F.some((f) => f.sev === 'block'), F.filter((f) => f.sev === 'block').length + ' блокер(ов)'],
      ['Спек без дыр (refs, критерии)', M.specIssues(S.spec).length === 0, M.specIssues(S.spec).length + ' замечан.']];
  }
  function renderShip() {
    const P = pre(), ok = P.every((p) => p[1]), sh = S.ship, snip = M.caddySnippet(sh), slug = M.slugOf(sh.path), fail = P.filter((p) => !p[1]).length;
    $('#ship').innerHTML = `<ul class="cd-pre-l">${P.map((p) => `<li data-ok="${p[1]}"><b>${p[1] ? '✓' : '✕'}</b> ${p[0]}${p[1] ? '' : ` <span class="dim">— ${esc(p[2])}</span>`}</li>`).join('')}</ul>
     <div class="cd-cfg"><div class="seg" role="group" aria-label="Режим"><wa-button size="s" data-sm="static" appearance="${sh.mode === 'static' ? 'filled' : 'outlined'}" aria-pressed="${sh.mode === 'static'}">Статика (file_server)</wa-button><wa-button size="s" data-sm="proxy" appearance="${sh.mode === 'proxy' ? 'filled' : 'outlined'}" aria-pressed="${sh.mode === 'proxy'}">Сервис на порту</wa-button></div>
      <label class="cd-l" for="shPath">Путь на сайте</label><input id="shPath" class="cd-in mono" value="${esc(sh.path)}"><label class="cd-l" for="shPort" ${sh.mode === 'proxy' ? '' : 'hidden'}>Порт сервиса</label><input id="shPort" type="number" min="1" max="65535" class="cd-in mono" value="${+sh.port || ''}" ${sh.mode === 'proxy' ? '' : 'hidden'}></div>
     <pre class="cd-pre mono" aria-label="Фрагмент Caddyfile">${esc(snip)}</pre><div class="seg"><wa-copy-button value="${esc(snip)}" copy-label="Копировать фрагмент Caddyfile" success-label="Скопировано" error-label="Не вышло"></wa-copy-button><wa-button id="shPrev" size="s" appearance="outlined"><span slot="start">${icon('external-link', 14)}</span>Предпросмотр</wa-button><wa-button id="shZip" size="s" appearance="outlined"><span slot="start">${icon('download', 14)}</span>Пакет .zip</wa-button><wa-button id="shGo" size="s" variant="brand" ${ok ? '' : 'disabled'}><span slot="start">${icon('bolt', 14)}</span>Выкатить live</wa-button></div>
     <p class="cd-note ${ok ? '' : 'dim'}" id="shMsg" role="status">${ok ? `Все ворота пройдены — выкатка на ${esc(sh.path)} (${esc(slug)}) идёт через согласие.` : `Выкатка заблокирована: не пройдено ${fail} из ${P.length}. Файлы всё равно можно скачать.`} Контракт: <code>POST ${esc(plannerBase())}/ship</code>; в планировщике :8777 сегодня есть только <code>POST /plan</code>, поэтому ответ будет HOLD, пока приёмник не добавлен.</p><div id="shPrevBox"></div>`;
  }
  on($('#ship'), 'input', (e) => { if (e.target.id === 'shPath') S.ship.path = e.target.value; else if (e.target.id === 'shPort') S.ship.port = +e.target.value; else return; saveSoon(); clearTimeout(refT); refT = setTimeout(() => { const p = $('#ship pre'); if (p) p.textContent = M.caddySnippet(S.ship); }, 250); });
  on($('#ship'), 'click', async (e) => {
    const b = e.target.closest('wa-button'); if (!b) return;
    if (b.dataset.sm) { S.ship.mode = b.dataset.sm; persist(); renderShip(); }
    else if (b.id === 'shPrev') { const doc = M.previewDoc(S.files); $('#shPrevBox').innerHTML = doc ? `<iframe class="cd-prev" sandbox="allow-scripts" title="Предпросмотр" srcdoc="${esc(doc)}"></iframe>` : '<p class="hold-note">Для предпросмотра нужен .html файл (скрипты и стили подтянутся из файлов студии).</p>'; }
    else if (b.id === 'shZip') { try { await loadScript('./vendor/jszip/jszip.min.js'); const z = new window.JSZip(); S.files.forEach((f) => z.file(f.name, f.text)); z.file('SPEC.json', JSON.stringify(S.spec, null, 1)); z.file('Caddyfile.snippet', M.caddySnippet(S.ship) + '\n'); const blob = await z.generateAsync({ type: 'blob' }), a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = M.slugOf(S.ship.path) + '.zip'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 3000); $('#shMsg').textContent = 'Пакет собран: ' + S.files.length + ' файл(ов) + SPEC.json + Caddyfile.snippet.'; } catch (er) { $('#shMsg').textContent = 'zip не собран: ' + er.message; } }
    else if (b.id === 'shGo' && !b.hasAttribute('disabled')) {
      const body = { path: S.ship.path, mode: S.ship.mode, port: S.ship.mode === 'proxy' ? S.ship.port : undefined, caddy: M.caddySnippet(S.ship), spec: S.spec, files: S.files.map((f) => ({ name: f.name, text: f.text })), tests: S.run && { ts: S.run.ts, passed: S.run.results.filter((x) => x.ok).length, total: S.run.results.length } };
      const r = await NoxConsent.ask({ category: 'other', title: 'Выкатить live (vibe-ship)', preview: `Путь: ${S.ship.path}\nРежим: ${S.ship.mode === 'proxy' ? 'сервис на порту ' + S.ship.port : 'статика'}\nФайлов: ${S.files.length}\nЗелёные тесты: ${S.run.results.length}\n\nCaddy:\n${M.caddySnippet(S.ship)}\n\nЗапрос: POST ${plannerBase()}/ship`, execute: async () => { const x = await call(plannerBase() + '/ship', { method: 'POST', body, timeout: 30000 }); if (x.cls.status !== 'LIVE') throw new Error(x.cls.status + ': ' + x.cls.reason); return { status: x.cls.status, url: x.data?.url || null }; } });
      $('#shMsg').innerHTML = r?.executed ? `<nox-state status="LIVE" reason="выкатка принята приёмником" source="/ship" compact></nox-state> Выкачено${r.receipt?.url ? ': ' + esc(r.receipt.url) : ''}.` : r?.confirmed ? `<nox-state status="HOLD" reason="${esc(r.error || 'приёмник не ответил')}" source="/ship" compact></nox-state> Согласие дано, но приёмник выкатки не принял: ${esc(r.error || 'нет ответа')}. Ничего не выложено; скачайте пакет .zip.` : 'Выкатка отменена.';
    }
  });

  /* ================= общий цикл ================= */
  function refreshAll() { if (destroyed) return; paintGates(); renderSquad(); renderTests(); renderCrit(); renderShip(); renderCasc(); renderFiles(); }
  const refreshSoon = () => { clearTimeout(refT); refT = setTimeout(() => { if (destroyed) return; paintGates(); renderSquad(); renderCrit(); renderShip(); renderCasc(); renderTests(); renderFiles(); }, 450); };
  /* Терминал-панель (Cursor/Replit-класс): команда исполняется на K1 только через lane-путь и только после явного согласия (NoxConsent); эндпоинт POST /v7/code/exec — контракт docs/CODE_CONTRACT.md. Нет ответа → HOLD, вывод не выдумывается. */
  const term = document.createElement('section'); term.className = 'panel cd-term'; term.setAttribute('aria-labelledby', 'hTerm');
  term.innerHTML = '<h2 id="hTerm" class="cd-h">8 · Терминал <span class="dim">K1 lane, с подтверждением</span></h2><div class="ly-bar"><input id="tmCmd" class="cd-in" aria-label="Команда" placeholder="например: node --check app.js" maxlength="400" autocomplete="off"><button type="button" class="ly-t" id="tmRun">Выполнить на K1</button></div><pre id="tmOut" class="mono cd-note" role="log" aria-live="polite">Вывода нет.</pre>';
  el.querySelector('.cd-ed')?.after(term);
  on(term.querySelector('#tmRun'), 'click', async () => {
    const cmd = term.querySelector('#tmCmd').value.trim(), out = term.querySelector('#tmOut'); if (!cmd) { out.textContent = 'Введите команду.'; return; }
    let res = null;
    const r = await NoxConsent.ask({ category: 'other', title: 'Выполнить команду на K1', preview: 'Команда: ' + cmd + '\nПуть: lane K1 (POST /v7/code/exec). Исполняется на сервере, не в браузере.', execute: async () => { res = await call('/v7/code/exec', { method: 'POST', body: { cmd, cwd: 'workspace' }, timeout: 60000 }); if (res.cls.status !== 'LIVE') throw new Error(res.cls.reason || res.cls.status); return { ok: true }; } });
    if (!r?.executed) { out.textContent = res && res.cls.status !== 'LIVE' ? 'HOLD: исполнитель недоступен — ' + (res.cls.reason || res.cls.status) : 'Отменено.'; return; }
    const d = res.data || {}; out.textContent = 'rc=' + (d.rc ?? 'н/д') + '\n' + String(d.stdout ?? '').slice(0, 8000) + (d.stderr ? '\n[stderr]\n' + String(d.stderr).slice(0, 4000) : '');
  });
  renderSpec(); renderSquad(); renderTests(); renderCrit(); renderShip(); renderCasc(); renderFiles(); persist();
  try { CM = await import('../../vendor/codemirror/codemirror.js'); buildEditor(); } catch (er) { $('#cm').innerHTML = `<p class="hold-note"><nox-state status="FAIL" reason="${esc(er.message)}" compact></nox-state> Редактор не загрузился: ${esc(er.message)}</p>`; }
  probe();
  return () => { destroyed = true; ac.abort(); clearTimeout(saveT); clearTimeout(refT); clearTimeout(runT); aiCtl?.abort(); view?.destroy(); persist(); };
}
