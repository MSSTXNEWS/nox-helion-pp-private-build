/* NOX WOW · «Резонанс»: один живой чат по центру, остальное - в выдвижных панелях и палитре Ctrl+K.
   Чат: старый протокол POST /api/chat (NDJSON) или шлюз GLM /glm/v1 (SSE). Голос: микрофон -> /stt/transcribe, ответ -> /tts/session (SSE/PCM).
   Библиотеки из /web/vendor: three+postprocessing (nox-wow-bg.js), motion, tsparticles, lottie-web, wavesurfer, driver.js, swiper, Shoelace, Tabler. Каждая подключается отдельно: сбой одной не ломает чат. */
import { councilLimits } from './nox-resonance.js';
import { PLANETS, byId } from './nox-wow-data.js';
import { NAV, MORE, SET, mountShell, startTiers, tiers } from './nox-shell.js';
mountShell(document.getElementById('app'), 'chat');
const V = './vendor/';
const $ = (s, r) => (r || document).querySelector(s), $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
const mem = {};
const ls = { get(k, d) { try { const v = localStorage.getItem(k); return v == null ? (k in mem ? mem[k] : d) : v; } catch (e) { return k in mem ? mem[k] : d; } }, set(k, v) { mem[k] = v; try { localStorage.setItem(k, v); } catch (e) { /* нет хранилища */ } } };
const jget = (k, d) => { try { const v = JSON.parse(ls.get(k, 'null')); return v == null ? d : v; } catch (e) { return d; } };
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const small = () => innerWidth <= 760;
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const uid = () => (crypto.randomUUID ? crypto.randomUUID() : 'r' + Date.now().toString(36) + Math.random().toString(36).slice(2, 8));
const pad = (n) => String(n).padStart(2, '0');
const hhmm = (t) => { const d = new Date(t || Date.now()); return pad(d.getHours()) + ':' + pad(d.getMinutes()); };
const loadScript = (src) => new Promise((res, rej) => { const s = document.createElement('script'); s.src = src; s.onload = res; s.onerror = () => rej(new Error('не загрузился ' + src)); document.head.appendChild(s); });
const lib = {}; /* состояние подключённых библиотек (для честной диагностики) */
const note = (t, bad) => { const h = $('#hint'); if (!h) return; h.textContent = t; h.style.color = bad ? '#ff9db8' : ''; clearTimeout(note._t); note._t = setTimeout(() => { h.textContent = HINT; h.style.color = ''; }, 7000); };
const HINT = 'ENTER — ОТПРАВИТЬ · SHIFT+ENTER — СТРОКА · CTRL+K — КОМАНДЫ';

/* ---------- настройки ---------- */
const DEF = { mode: 'auto', proto: 'classic', enter: 'enter', speak: 'on', lang: 'auto', auto: 'off', dens: 'cozy', space: 'on', dust: 'on', motion: 'always', barge: 'off' };
const cfg = Object.assign({}, DEF, jget('nox.wow.cfg', {}));
const saveCfg = () => ls.set('nox.wow.cfg', JSON.stringify(cfg));
document.body.classList.add('boot');
if (cfg.dens === 'tight') document.body.classList.add('tight');
if (/Chrome\//.test(navigator.userAgent) && window.CSS && CSS.supports && CSS.supports('backdrop-filter', 'url(#nox-lens) blur(2px)')) document.documentElement.classList.add('lens');

/* ---------- диалоги ---------- */
let threads = jget('nox.wow.threads', []).filter((t) => t && Array.isArray(t.msgs));
let cur = null;
const saveThreads = () => { try { ls.set('nox.wow.threads', JSON.stringify(threads.slice(0, 40).map((t) => Object.assign({}, t, { msgs: t.msgs.slice(-80) })))); } catch (e) { /* квота */ } ls.set('nox.wow.cur', cur ? cur.id : ''); };
function newThread() { cur = { id: uid(), title: 'Новый диалог', ts: Date.now(), msgs: [] }; threads.unshift(cur); saveThreads(); renderAll(); }
function openThread(id) { const t = threads.find((x) => x.id === id); if (!t) return; cur = t; ls.set('nox.wow.cur', id); renderAll(); }
const empty = (t) => !t.msgs.length;
/* ветвление: копия диалога до сообщения n становится новым диалогом (keepCur: текущий остаётся активным, а копия кладётся в историю) */
function forkThread(n, pre, keepCur) {
  const copy = { id: uid(), title: (pre + cur.title).slice(0, 60), ts: Date.now(), msgs: JSON.parse(JSON.stringify(cur.msgs.slice(0, n))), parent: cur.id };
  if (keepCur) { threads.splice(threads.indexOf(cur) + 1, 0, copy); saveThreads(); renderThreads(); return; }
  threads.unshift(copy); cur = copy; ls.set('nox.wow.cur', cur.id); saveThreads(); renderAll();
}
/* черновики: текст в поле ввода хранится отдельно для каждого диалога и переживает перезагрузку */
const draftKey = () => 'nox.wow.draft.' + (cur ? cur.id : '0');
let draftT = 0; function saveDraft() { clearTimeout(draftT); draftT = setTimeout(() => { try { const v = $('#input').value; if (v.trim()) ls.set(draftKey(), v); else localStorage.removeItem(draftKey()); } catch (e) { /* без хранилища */ } }, 250); }
function loadDraft() { const v = ls.get(draftKey(), ''); input.value = v; autosize(); const h = $('#draftHint'); if (h) h.hidden = !v; }

/* ---------- разметка сообщений ---------- */
function inline(s) {
  s = esc(s);
  s = s.replace(/`([^`\n]+)`/g, '<code>$1</code>').replace(/\*\*([^*\n]+)\*\*/g, '<b>$1</b>');
  return s.replace(/(https?:\/\/[^\s<)]+)/g, '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>');
}
/* богатые ответы: marked (Markdown) + DOMPurify (очистка) + KaTeX (формулы) + Mermaid (диаграммы); подключаются лениво из vendor/nox-lib, без них работает простой разбор */
const rich = { ok: false, math: false, mm: null };
const mathCache = new Map();
function ksub(tex, disp) { const k = (disp ? 'D' : 'I') + tex; if (!mathCache.has(k)) { let h; try { h = window.katex.renderToString(tex, { displayMode: disp, throwOnError: false, output: 'htmlAndMathml' }); } catch (e) { h = '<code>' + esc(tex) + '</code>'; } mathCache.set(k, h); } return mathCache.get(k); }
function richRender(text) {
  const maths = []; const ph = (tex, disp) => { maths.push([tex, disp]); return 'NOXMATH' + (maths.length - 1) + 'X'; };
  let t = String(text);
  if (rich.math) t = t.split(/(```[\s\S]*?(?:```|$)|`[^`\n]*`)/).map((seg, i) => (i % 2 ? seg : seg.replace(/\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\]/g, (m, a, b) => ph(a || b, true)).replace(/\\\(([\s\S]+?)\\\)/g, (m, a) => ph(a, false)).replace(/(^|[^\\$\w])\$(\S(?:[^$\n]*?\S)?)\$(?![\d\w])/g, (m, pre, a) => pre + ph(a, false)))).join('');
  const rd = new window.marked.Renderer();
  rd.code = (code, lang) => { const l = String(lang || '').split(/\s/)[0].replace(/[^\w+-]/g, ''); if (l === 'mermaid') return '<div class="mmd"><pre><code>' + esc(code) + '</code></pre></div>'; return '<pre><button type="button" class="copy" data-copy>КОПИЯ</button><code' + (l ? ' class="language-' + l + '"' : '') + '>' + esc(String(code).replace(/\n$/, '')) + '</code></pre>'; };
  let h = window.marked.parse(t, { renderer: rd, gfm: true, breaks: true, async: false });
  h = h.replace(/NOXMATH(\d+)X/g, (m, i) => (maths[+i] ? ksub(maths[+i][0], maths[+i][1]) : m));
  return window.DOMPurify.sanitize(h, { ADD_ATTR: ['target', 'data-code', 'data-copy'] });
}
async function mermaidPass(root) {
  const nodes = $$('.mmd:not([data-done])', root); if (!nodes.length) return;
  try {
    if (!window.mermaid) await loadScript(V + 'nox-lib/mermaid/mermaid.min.js');
    if (!rich.mm) { window.mermaid.initialize({ startOnLoad: false, theme: 'dark', securityLevel: 'strict', fontFamily: 'Inter, sans-serif' }); rich.mm = 1; }
    for (const n of nodes) { n.dataset.done = '1'; const id = 'mm' + uid().replace(/\W/g, ''); try { const r = await window.mermaid.render(id, (n.querySelector('code') || n).textContent); n.innerHTML = r.svg; n.classList.add('ok'); } catch (e) { n.insertAdjacentHTML('beforeend', '<div class="meta mono">ДИАГРАММА НЕ РАЗОБРАНА: ' + esc(String(e.message || e).split('\n')[0].slice(0, 120)) + '</div>'); const bad = document.getElementById('d' + id); bad && bad.remove(); } }
  } catch (e) { nodes.forEach((n) => { n.dataset.done = '1'; n.insertAdjacentHTML('beforeend', '<div class="meta mono">MERMAID НЕ ЗАГРУЗИЛСЯ: ' + esc(e.message || e) + '</div>'); }); }
}
async function loadRich() {
  try { await loadScript(V + 'nox-lib/marked/marked.min.js'); await loadScript(V + 'nox-lib/dompurify/purify.min.js'); rich.ok = !!(window.marked && window.DOMPurify); lib.marked = rich.ok; if (rich.ok) window.DOMPurify.addHook('afterSanitizeAttributes', (n) => { if (n.tagName === 'A') { n.setAttribute('target', '_blank'); n.setAttribute('rel', 'noopener noreferrer'); } }); } catch (e) { lib.marked = 'ERR ' + (e.message || e); }
  try { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = V + 'nox-lib/katex/katex.min.css'; document.head.appendChild(l); await loadScript(V + 'nox-lib/katex/katex.min.js'); rich.math = !!window.katex; lib.katex = rich.math; } catch (e) { lib.katex = 'ERR ' + (e.message || e); }
  if (rich.ok && !busy && cur) renderAll();
}
function render(text) {
  if (rich.ok) { try { return richRender(text); } catch (e) { /* простой разбор ниже */ } }
  const parts = String(text).split(/```/); let out = '';
  parts.forEach((p, i) => {
    if (i % 2) { const nl = p.indexOf('\n'); const code = nl >= 0 ? p.slice(nl + 1) : p; out += '<pre><button type="button" class="copy" data-copy>КОПИЯ</button><code>' + esc(code.replace(/\n$/, '')) + '</code></pre>'; return; }
    p.split(/\n{2,}/).forEach((b) => {
      b = b.replace(/^\n+|\n+$/g, ''); if (!b.trim()) return; const L = b.split('\n');
      if (L.every((l) => /^\s*[-*•]\s+/.test(l))) out += '<ul>' + L.map((l) => '<li>' + inline(l.replace(/^\s*[-*•]\s+/, '')) + '</li>').join('') + '</ul>';
      else if (L.every((l) => /^\s*\d+[.)]\s+/.test(l))) out += '<ol>' + L.map((l) => '<li>' + inline(l.replace(/^\s*\d+[.)]\s+/, '')) + '</li>').join('') + '</ol>';
      else if (/^#{1,4}\s/.test(b)) out += '<p><b>' + inline(b.replace(/^#{1,4}\s+/, '')) + '</b></p>';
      else out += '<p>' + inline(b) + '</p>';
    });
  });
  return out;
}
function splitThink(raw) {
  let ans = raw, i = raw.indexOf('<think>');
  if (i >= 0) { const j = raw.indexOf('</think>', i); ans = j < 0 ? raw.slice(0, i) : raw.slice(0, i) + raw.slice(j + 8); } else { const e = raw.indexOf('</think>'); if (e >= 0) ans = raw.slice(e + 8); }
  return ans.replace(/^\s+/, '');
}

/* ---------- DOM чата ---------- */
const feed = $('#feed'), msgsEl = $('#msgs'), stage = $('#stage'), input = $('#input');
let lottieOk = false;
function lot(container, name, loop) { if (!window.lottie) return null; try { return window.lottie.loadAnimation({ container, renderer: 'svg', loop, autoplay: true, path: './wow/' + name + '.json', rendererSettings: { preserveAspectRatio: 'xMidYMid meet' } }); } catch (e) { return null; } }
function iconBtn(name, label, act) { return '<button type="button" data-act="' + act + '" aria-label="' + label + '" title="' + label + '"><sl-icon library="tabler" name="' + name + '"></sl-icon></button>'; }
function mkMsg(m, idx) {
  const d = document.createElement('div'); d.className = 'm ' + (m.role === 'user' ? 'u' : 'a'); d.dataset.i = idx;
  const lab = m.role === 'user' ? 'ВЫ' : 'NOX';
  d.innerHTML = '<div class="lab mono"><i></i><span>' + lab + '</span><span>' + hhmm(m.ts) + '</span></div><div class="bubble"><div class="txt"></div></div>';
  setTxt(d, m.content, false);
  if (m.role !== 'user') { d.appendChild(actsEl()); if (m.via) showVia(d, m); } else d.appendChild(userActs());
  return d;
}
function actsEl() { const a = document.createElement('div'); a.className = 'acts'; a.innerHTML = '<span class="seg">' + iconBtn('copy', 'Копировать ответ', 'copy') + iconBtn('refresh', 'Ответить заново', 'regen') + iconBtn('volume', 'Озвучить', 'say') + iconBtn('quote', 'Цитировать в ответ', 'quote') + iconBtn('git-branch', 'Новая ветка отсюда', 'fork') + '</span>'; return a; }
function userActs() { const a = document.createElement('div'); a.className = 'acts'; a.innerHTML = '<span class="seg">' + iconBtn('copy', 'Копировать', 'copy') + iconBtn('pencil', 'Править и отправить заново (прежняя версия сохранится веткой)', 'edit') + iconBtn('git-branch', 'Новая ветка отсюда', 'fork') + '</span>'; return a; }
function setTxt(d, text, streaming) { const t = $('.txt', d); t.innerHTML = render(text); t.classList.toggle('caret', !!streaming); if (!streaming && rich.ok && t.querySelector('.mmd')) mermaidPass(t); }
function nearBottom() { return feed.scrollHeight - feed.scrollTop - feed.clientHeight < 140; }
function toBottom(force) { if (force || nearBottom()) feed.scrollTop = feed.scrollHeight; }
function renderAll() {
  msgsEl.innerHTML = ''; cur.msgs.forEach((m, i) => msgsEl.appendChild(mkMsg(m, i)));
  stage.classList.toggle('has-msgs', cur.msgs.length > 0); document.title = 'NOX HELION · РЕЗОНАНС'; toBottom(true); renderThreads(); if (typeof loadDraft === 'function' && !busy) loadDraft();
}
function renderThreads() {
  const ul = $('#threadList'); if (!ul) return;
  ul.innerHTML = threads.filter((t) => !empty(t) || t === cur).map((t) => '<li class="' + (t === cur ? 'on' : '') + '" data-id="' + t.id + '"><button type="button" class="t" data-open>' + esc(t.title) + '<small>' + new Date(t.ts).toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }) + ' · ' + t.msgs.length + ' СООБЩ.</small></button><button type="button" class="x" data-del aria-label="Удалить диалог"><sl-icon library="tabler" name="trash"></sl-icon></button></li>').join('');
}

/* ---------- отправка и потоки ---------- */
let busy = null; /* {ctrl, rid, proto} */
const metrics = { ttft: null, rate: null };
function setBusy(on) { $('#btnSend').hidden = on; $('#btnStop').hidden = !on; $('#composer').classList.toggle('busy', on); }
function histFor(upto) { return cur.msgs.slice(0, upto).filter((m) => m.content && !m.err).slice(-40).map((m) => ({ role: m.role, content: m.content })); }
async function send(text, opts) {
  opts = opts || {}; text = String(text || '').trim(); if (!text || busy) return;
  if (attach && !opts.regen) { text += '\n\nФайл ' + attach.name + ':\n```\n' + attach.text + '\n```'; attach = null; showSplit(false); }
  speaker.prime(); try { tourDrv && tourDrv.destroy(); } catch (e) { /* тур уже закрыт */ }
  if (!opts.regen) { cur.msgs.push({ role: 'user', content: text, ts: Date.now() }); if (cur.msgs.length === 1) cur.title = text.replace(/\s+/g, ' ').slice(0, 44); }
  const um = msgsEl.lastElementChild; stage.classList.add('has-msgs');
  if (!opts.regen) msgsEl.appendChild(mkMsg(cur.msgs[cur.msgs.length - 1], cur.msgs.length - 1));
  const am = { role: 'assistant', content: '', ts: Date.now() }; const idx = cur.msgs.length; cur.msgs.push(am);
  const el = mkMsg(am, idx); $('.acts', el) && ($('.acts', el).hidden = true); msgsEl.appendChild(el);
  const th = document.createElement('div'); th.className = 'think mono'; th.innerHTML = '<span class="lt"></span><span>ОЖИДАНИЕ ОТВЕТА</span>'; $('.txt', el).appendChild(th); const anim = lot($('.lt', th), 'lottie-orbit', true);
  toBottom(true); saveThreads(); renderThreads(); input.value = ''; autosize(); try { localStorage.removeItem(draftKey()); } catch (e) { /* без хранилища */ }
  const proto = cfg.proto, rid = uid(), ctrl = new AbortController(); busy = { ctrl, rid, proto }; setBusy(true);
  const t0 = performance.now(); let tFirst = 0, chunks = 0, raw = '', raf = 0, stopped = false, failed = null;
  const history = histFor(idx), mode = ['auto', 'fast', 'deep'].includes(cfg.mode) ? cfg.mode : 'auto'; let via = null;
  const say = cfg.speak === 'on' ? speaker.start() : null;
  let spoken = 0;
  const paint = (fin) => { raf = 0; const vis = splitThink(raw); am.content = vis; setTxt(el, vis || (fin ? '' : ''), !fin); if (!vis && !fin) $('.txt', el).appendChild(th); toBottom(false); };
  const onDelta = (s) => {
    if (!s) return; if (!tFirst) { tFirst = performance.now(); anim && anim.destroy(); th.remove(); }
    chunks++; raw += s; if (!raf) raf = requestAnimationFrame(() => paint(false));
    if (say) { const vis = splitThink(raw); const add = vis.slice(spoken); const cut = Math.max(add.lastIndexOf('. '), add.lastIndexOf('! '), add.lastIndexOf('? '), add.lastIndexOf('\n'), add.lastIndexOf(', ')); if (cut >= 24 || add.length > 140) { const k = cut >= 24 ? cut + 1 : add.length; speaker.push(add.slice(0, k)); spoken += k; } }
  };
  try {
    if (proto === 'glm') via = await streamGlm(history, ctrl, onDelta, (h) => { busy.glmRid = h; }, mode);
    else via = await streamClassic(history, ctrl, rid, onDelta, mode);
  } catch (e) { via = (e && e.via) || via; if (ctrl.signal.aborted) stopped = true; else failed = e; }
  if (raf) cancelAnimationFrame(raf);
  const tEnd = performance.now(); anim && anim.destroy(); th.remove();
  const vis = splitThink(raw); am.content = vis;
  if (failed) { am.err = String(failed.message || failed); setTxt(el, vis, false); $('.bubble', el).classList.add('err'); const e = document.createElement('div'); e.className = 'meta mono'; e.textContent = 'ОШИБКА: ' + am.err; $('.bubble', el).appendChild(e); }
  else { setTxt(el, vis + (stopped ? '' : ''), false); if (stopped) { const e = document.createElement('div'); e.className = 'meta mono'; e.textContent = 'ОСТАНОВЛЕНО' + (vis ? ' · ЧАСТИЧНЫЙ ОТВЕТ' : ''); $('.bubble', el).appendChild(e); } else if (!vis) { setTxt(el, '(пустой ответ)', false); } }
  if (!failed && !stopped && vis) { const mk = document.createElement('span'); mk.className = 'okmark'; $('.lab', el).appendChild(mk); lot(mk, 'lottie-ok', false); }
  am.via = tierLabel(via, mode); am.mode = mode; showVia(el, am); lastVia = am.via;
  if ($('.acts', el)) $('.acts', el).hidden = false;
  if (say) { speaker.push(vis.slice(spoken), true); }
  if (!failed && !stopped && vis) { try { document.dispatchEvent(new CustomEvent('nox:reply-done', { detail: { text: vis.slice(0, 140) } })); } catch (e) { /* без уведомления */ } }
  if (tFirst) { metrics.ttft = tFirst - t0; metrics.rate = chunks / Math.max(.2, (tEnd - tFirst) / 1000); updateEdges(); }
  busy = null; setBusy(false); saveThreads(); renderThreads(); toBottom(false);
}
/* честная подпись уровня: берётся из ответа шлюза (nox.stages в последнем кадре, nox_stage у кусков текста), а не из состояния шапки */
let lastVia = '';
const newVia = () => ({ seen: new Set(), stages: null, info: null, local: false, hdrMode: '' });
function viaNox(nx, n) { if (n.mode || n.tier) nx.info = Object.assign(nx.info || {}, { mode: n.mode, tier: n.tier, effort: n.effort }); if (n.stages) nx.stages = n.stages; if (n.skipped_model || n.source === 'session_summary') nx.local = true; if (n.fast === 'skipped') nx.fastSkipped = true; if (n.actual_s != null) nx.actual = n.actual_s; }
const MODE_RU = { auto: 'АВТО', fast: 'БЫСТРО', deep: 'ГЛУБОКО' };
function tierLabel(nx, mode) {
  const m = 'РЕЖИМ ' + (MODE_RU[mode] || 'АВТО');
  if (!nx) return 'УРОВЕНЬ НЕ ПЕРЕДАН · ' + m;
  if (nx.local) return 'БЕЗ МОДЕЛИ: ИЗ ПАМЯТИ СЕССИИ · ' + m;
  const ok = nx.stages ? Object.keys(nx.stages).filter((k) => nx.stages[k] && nx.stages[k].status === 'ok') : Array.from(nx.seen);
  const f = ok.includes('fast'), d = ok.includes('deep'), t = nx.actual != null ? ' · ' + nx.actual + ' С' : '';
  if (f && d) return 'ОТВЕТИЛИ: БЫСТРЫЙ УРОВЕНЬ, ЗАТЕМ GLM · ' + m + t;
  if (d) return 'ОТВЕТИЛ: GLM (ГЛУБОКИЙ УРОВЕНЬ)' + (nx.fastSkipped ? ' · БЫСТРЫЙ НЕДОСТУПЕН' : '') + ' · ' + m + t;
  if (f) return 'ОТВЕТИЛ: БЫСТРЫЙ УРОВЕНЬ (НЕ GLM) · ' + m + t;
  return 'УРОВЕНЬ НЕ ПЕРЕДАН · ' + m;
}
function showVia(el, m) { if (!m.via || !el) return; let v = $('.via', el); if (!v) { v = document.createElement('div'); v.className = 'via mono'; $('.bubble', el).appendChild(v); } v.textContent = m.via; v.classList.toggle('glm', /GLM/.test(m.via) && !/НЕ GLM/.test(m.via)); v.classList.toggle('fast', /БЫСТРЫЙ УРОВЕНЬ \(НЕ GLM\)/.test(m.via)); }
async function streamClassic(history, ctrl, rid, onDelta, mode) {
  const nx = newVia();
  const r = await fetch('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: ctrl.signal, body: JSON.stringify({ model: 'nox-helion:latest', messages: history, stream: true, request_id: rid, options: { num_predict: 2048 }, nox_mode: mode, nox_council: councilLimits() }) });
  if (!r.ok) { let m = 'HTTP ' + r.status; try { const j = await r.json(); m = j.error || j.reason || m; } catch (e) { /* не JSON */ } throw new Error(m); }
  const rd = r.body.getReader(), dec = new TextDecoder(); let buf = '', done = false;
  for (;;) {
    const { value, done: d } = await rd.read(); if (d) break; buf += dec.decode(value, { stream: true });
    let k; while ((k = buf.indexOf('\n')) >= 0) {
      const line = buf.slice(0, k).trim(); buf = buf.slice(k + 1); if (!line) continue; let o; try { o = JSON.parse(line); } catch (e) { continue; }
      if (o.error) { const er = new Error(o.error); er.via = nx; throw er; } if (o.nox) viaNox(nx, o.nox); if (o.nox_stage && o.message && o.message.content) nx.seen.add(o.nox_stage); if (o.message && o.message.content) onDelta(o.message.content); if (o.done) done = true;
    }
  }
  if (!done) { const er = new Error('поток оборвался до завершения'); er.via = nx; throw er; }
  return nx;
}
async function streamGlm(history, ctrl, onDelta, onRid, mode) {
  const nx = newVia();
  const r = await fetch('/glm/v1/chat/completions', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-NOX-Mode': mode }, signal: ctrl.signal, body: JSON.stringify({ messages: history, stream: true, nox_mode: mode, nox_council: councilLimits() }) });
  onRid && onRid(r.headers.get('X-NOX-Request-Id')); nx.hdrMode = r.headers.get('X-NOX-Mode') || '';
  if (!r.ok) { let m = 'HTTP ' + r.status; try { const j = await r.json(); m = (j.error && (j.error.message || j.error)) || m; } catch (e) { /* не JSON */ } throw new Error(m); }
  const rd = r.body.getReader(), dec = new TextDecoder(); let buf = '', done = false;
  for (;;) {
    const { value, done: d } = await rd.read(); if (d) break; buf += dec.decode(value, { stream: true });
    let k; while ((k = buf.indexOf('\n')) >= 0) {
      const line = buf.slice(0, k).trim(); buf = buf.slice(k + 1); if (!line.startsWith('data:')) continue; const p = line.slice(5).trim(); if (p === '[DONE]') { done = true; continue; }
      let j; try { j = JSON.parse(p); } catch (e) { continue; } if (j.error) { const er = new Error(j.error.message || String(j.error)); er.via = nx; throw er; } if (j.nox) viaNox(nx, j.nox); const c = (j.choices || [{}])[0] || {}; if (c.delta && c.delta.nox_stage && c.delta.content) nx.seen.add(c.delta.nox_stage); if (c.delta && c.delta.content) onDelta(c.delta.content); if (c.finish_reason) done = true;
    }
  }
  if (!done) { const er = new Error('поток оборвался до завершения'); er.via = nx; throw er; }
  return nx;
}
function stopChat() {
  if (!busy) return; const b = busy; speaker.stop();
  try { if (b.proto === 'classic') fetch('/api/chat/stop', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ request_id: b.rid }) }).catch(() => {}); else if (b.glmRid) fetch('/glm/v1/stop', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ request_id: b.glmRid }) }).catch(() => {}); } catch (e) { /* stop best effort */ }
  b.ctrl.abort();
}

/* ---------- озвучка (TTS 8094 через /tts/*) ---------- */
const speaker = (() => {
  let all = '', got = 0, fb = 0, ac = null, sess = null, next = 0, srcs = new Set(), pend = '', chain = Promise.resolve(), ctrl = null, on = false, rate = 24000;
  function prime() { try { if (!ac) ac = new (window.AudioContext || window.webkitAudioContext)(); if (ac.state === 'suspended') ac.resume(); } catch (e) { ac = null; } }
  function b64pcm(b64) { const bin = atob(b64), n = bin.length >> 1, f = new Float32Array(n); for (let i = 0; i < n; i++) { let v = bin.charCodeAt(2 * i) | (bin.charCodeAt(2 * i + 1) << 8); if (v & 0x8000) v -= 0x10000; f[i] = v / 32768; } return f; }
  function play(f, sr) { got++; if (!ac) return; const b = ac.createBuffer(1, f.length, sr), s = ac.createBufferSource(); b.copyToChannel(f, 0); s.buffer = b; s.connect(ac.destination); const t = Math.max(ac.currentTime + .03, next); s.start(t); next = t + b.duration; srcs.add(s); s.onended = () => { srcs.delete(s); if (!srcs.size && !on) setVoiceState(''); }; setVoiceState('ГОВОРИТ'); }
  async function readAudio(id, c) {
    try {
      const r = await fetch('/tts/session/' + id + '/audio?format=sse', { signal: c.signal }); if (!r.ok) throw new Error('TTS HTTP ' + r.status);
      const rd = r.body.getReader(), dec = new TextDecoder(); let buf = '';
      for (;;) { const { value, done } = await rd.read(); if (done) break; buf += dec.decode(value, { stream: true }); let k; while ((k = buf.indexOf('\n\n')) >= 0) { const blk = buf.slice(0, k); buf = buf.slice(k + 2); const ln = blk.split('\n').find((l) => l.startsWith('data:')); if (!ln) continue; let e; try { e = JSON.parse(ln.slice(5)); } catch (x) { continue; } if (e.type === 'audio' && e.pcm_b64) play(b64pcm(e.pcm_b64), e.sample_rate || rate); else if (e.type === 'error') note('TTS: ' + (e.error || e.message || 'ошибка синтеза'), true); else if (e.type === 'end' || e.type === 'cancelled') return; } }
    } catch (e) { if (!c.signal.aborted) note('TTS НЕДОСТУПЕН: ' + (e.message || e), true); }
  }
  function start() {
    prime(); stop(true); setTimeout(bargeOn, 0); all = ''; got = 0; clearTimeout(fb); on = true; ctrl = new AbortController(); pend = ''; next = 0; const c = ctrl, lang = cfg.lang === 'auto' ? 'auto' : cfg.lang;
    sess = (async () => { const r = await fetch('/tts/session', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ lang }), signal: c.signal }); if (!r.ok) { let m = 'HTTP ' + r.status; try { m = (await r.json()).error || m; } catch (e) { /* не JSON */ } throw new Error(m); } const j = await r.json(); rate = j.out_rate || 24000; readAudio(j.id, c); return j.id; })();
    sess.catch((e) => { if (!c.signal.aborted) note('TTS НЕДОСТУПЕН: ' + (e.message || e), true); on = false; });
    return true;
  }
  function push(text, final) { if (!sess || !on) return; const c = ctrl; all += (text || ''); if (final) { const t = all, g0 = got; clearTimeout(fb); fb = setTimeout(() => { if (got === 0 && t.trim() && window.speechSynthesis) { note('СЕРВЕРНЫЙ ГОЛОС МОЛЧИТ — ГОВОРИТ БРАУЗЕР', true); try { const u = new SpeechSynthesisUtterance(t); u.lang = 'ru-RU'; speechSynthesis.cancel(); speechSynthesis.speak(u); } catch (e) {} } }, 6000); } chain = chain.then(async () => { try { const id = await sess; if (c.signal.aborted) return; await fetch('/tts/session/' + id + '/text', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: text || '', final: !!final }), signal: c.signal }); } catch (e) { /* сессия отменена или сервис недоступен */ } }); if (final) on = false; }
  function stop(silent) { bargeOff(); clearTimeout(fb); try { window.speechSynthesis && speechSynthesis.cancel(); } catch (e) {} const c = ctrl, s = sess; on = false; if (c) c.abort(); ctrl = null; sess = null; chain = Promise.resolve(); if (s) s.then((id) => fetch('/tts/session/' + id + '/stop', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }).catch(() => {})).catch(() => {}); srcs.forEach((x) => { try { x.stop(); } catch (e) { /* уже остановлен */ } }); srcs.clear(); next = 0; if (!silent) setVoiceState(''); }
  return { prime, start, push, stop, get active() { return on || srcs.size > 0; } };
})();
/* barge-in: пока NOX говорит и включено «Перебить голосом», микрофон слушает громкость; устойчивая речь (около 0,5 с) останавливает озвучку и начинает запись */
const barge = { st: null, ac: null, tm: 0, hits: 0 };
async function bargeOn() {
  if (cfg.barge !== 'on' || barge.st || mic.rec || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return;
  try {
    const st = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: false } });
    if (!speaker.active) { st.getTracks().forEach((t) => t.stop()); return; }
    barge.st = st; barge.ac = new (window.AudioContext || window.webkitAudioContext)(); const an = barge.ac.createAnalyser(); an.fftSize = 1024; barge.ac.createMediaStreamSource(st).connect(an); const buf = new Float32Array(an.fftSize); barge.hits = 0;
    barge.tm = setInterval(() => { an.getFloatTimeDomainData(buf); let sum = 0; for (let i = 0; i < buf.length; i++) sum += buf[i] * buf[i]; const rms = Math.sqrt(sum / buf.length); barge.last = rms; barge.hits = rms > (cfg.bargeLevel || 0.035) ? barge.hits + 2 : Math.max(0, barge.hits - 1); if (barge.hits >= 6) { bargeOff(); speaker.stop(); note('ОЗВУЧКА ПЕРЕБИТА ГОЛОСОМ: ГОВОРИТЕ'); micStart(); } if (!speaker.active && !busy) bargeOff(); }, 80);
  } catch (e) { note('ПЕРЕБИВАНИЕ ГОЛОСОМ: НЕТ ДОСТУПА К МИКРОФОНУ (' + (e.name || e) + ')', true); }
}
function bargeOff() { clearInterval(barge.tm); barge.tm = 0; try { barge.st && barge.st.getTracks().forEach((t) => t.stop()); } catch (e) { /* уже закрыт */ } try { barge.ac && barge.ac.close(); } catch (e) { /* уже закрыт */ } barge.st = barge.ac = null; barge.hits = 0; }
let voiceState = '';
function setVoiceState(s) { voiceState = s; updateEdges(); }

/* ---------- микрофон -> STT ---------- */
const mic = { rec: null, ws: null, mr: null, stream: null, t0: 0, tmr: 0, cancelled: false };
async function health(path) { try { const r = await fetch(path, { cache: 'no-store' }); if (!r.ok) return { ok: false, why: 'HTTP ' + r.status }; return { ok: true, j: await r.json() }; } catch (e) { return { ok: false, why: String(e.message || e) }; } }
async function micStart() {
  if (mic.rec) return; speaker.stop();
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) { note('МИКРОФОН НЕДОСТУПЕН: нужен HTTPS или localhost', true); return; }
  const h = await health('/stt/health');
  if (!h.ok) { note('STT НЕДОСТУПЕН (' + h.why + '): голосовой сервис 8093 не отвечает', true); return; }
  if (h.j && h.j.ready === false) { note('STT НЕ ГОТОВ: ' + (h.j.ready_note || 'нет модели'), true); return; }
  mic.cancelled = false; $('#wavebox').hidden = false; $('#composer').classList.add('rec'); mic.rec = true; mic.t0 = Date.now();
  mic.tmr = setInterval(() => { const s = Math.floor((Date.now() - mic.t0) / 1000); $('#recTime').textContent = pad(Math.floor(s / 60)) + ':' + pad(s % 60); }, 250);
  try {
    const WS = (await import(V + 'wavesurfer.js/dist/wavesurfer.esm.js')).default, Rec = (await import(V + 'wavesurfer.js/dist/plugins/record.esm.js')).default;
    $('#wave').innerHTML = ''; const ws = WS.create({ container: '#wave', waveColor: 'rgba(127,245,239,.8)', progressColor: 'rgba(127,245,239,.8)', height: 44, barWidth: 2, barGap: 3, barRadius: 0, interact: false, cursorWidth: 0 });
    const rec = ws.registerPlugin(Rec.create({ scrollingWaveform: true, scrollingWaveformWindow: 8, renderRecordedAudio: false, mimeType: 'audio/webm;codecs=opus', audioBitsPerSecond: 64000 }));
    rec.on('record-end', (blob) => { micCleanup(); if (!mic.cancelled) micSend(blob); });
    mic.ws = ws; mic.wsrec = rec; lib.wavesurfer = true; await rec.startRecording();
  } catch (e) {
    if (!mic.rec) return;
    try { /* запасной путь без волны: чистый MediaRecorder */ mic.wsrec = null; const st = await navigator.mediaDevices.getUserMedia({ audio: true }); mic.stream = st; const mt = MediaRecorder.isTypeSupported('audio/webm;codecs=opus') ? 'audio/webm;codecs=opus' : ''; const mr = new MediaRecorder(st, mt ? { mimeType: mt } : {}); const parts = []; mr.ondataavailable = (ev) => ev.data.size && parts.push(ev.data); mr.onstop = () => { micCleanup(); if (!mic.cancelled) micSend(new Blob(parts, { type: mr.mimeType || 'audio/webm' })); }; mr.start(250); mic.mr = mr; lib.wavesurfer = 'fallback:' + (e.message || e); }
    catch (e2) { micCleanup(); note('МИКРОФОН: ' + (e2.name === 'NotAllowedError' ? 'доступ запрещён' : (e2.message || e2)), true); }
  }
}
function micStop(cancel) { if (!mic.rec) return; mic.cancelled = !!cancel; try { if (mic.wsrec) { mic.wsrec.stopRecording(); } else if (mic.mr && mic.mr.state !== 'inactive') mic.mr.stop(); else micCleanup(); } catch (e) { micCleanup(); } }
function micCleanup() { clearInterval(mic.tmr); mic.rec = null; $('#wavebox').hidden = true; $('#composer').classList.remove('rec'); try { mic.wsrec && mic.wsrec.stopMic && mic.wsrec.stopMic(); } catch (e) { /* уже закрыт */ } try { mic.ws && mic.ws.destroy(); } catch (e) { /* уже закрыт */ } mic.ws = mic.wsrec = mic.mr = null; if (mic.stream) { mic.stream.getTracks().forEach((t) => t.stop()); mic.stream = null; } $('#recTime').textContent = '00:00'; }
async function micSend(blob) {
  if (!blob || blob.size < 800) { note('ЗАПИСЬ СЛИШКОМ КОРОТКАЯ', true); return; }
  note('РАСПОЗНАЮ… ' + Math.round(blob.size / 1024) + ' КБ'); $('#btnMic').disabled = true;
  try {
    const q = '?words=0' + (cfg.lang !== 'auto' ? '&language=' + cfg.lang : '');
    const r = await fetch('/stt/transcribe' + q, { method: 'POST', headers: { 'Content-Type': blob.type || 'audio/webm' }, body: blob });
    const j = await r.json().catch(() => ({})); if (!r.ok) throw new Error(j.error || 'HTTP ' + r.status);
    const text = (j.text || '').trim(); if (!text) { note('РЕЧЬ НЕ РАСПОЗНАНА', true); return; }
    input.value = (input.value ? input.value + ' ' : '') + text; autosize(); note('РАСПОЗНАНО · ' + (j.language || '').toUpperCase());
    if (cfg.auto === 'on') send(input.value); else input.focus();
  } catch (e) { note('STT ОШИБКА: ' + (e.message || e), true); } finally { $('#btnMic').disabled = false; }
}

/* ---------- ввод ---------- */
function autosize() { input.style.height = 'auto'; input.style.height = Math.min(200, input.scrollHeight) + 'px'; }
input.addEventListener('input', () => { autosize(); saveDraft(); });
addEventListener('pagehide', () => { try { const v = input.value; if (v.trim()) ls.set(draftKey(), v); } catch (e) { /* без хранилища */ } });
input.addEventListener('keydown', (e) => { if (e.key !== 'Enter' || e.isComposing) return; const ctrlK = e.ctrlKey || e.metaKey; if (cfg.enter === 'enter' ? !e.shiftKey : ctrlK) { e.preventDefault(); send(input.value); } });
$('#form').addEventListener('submit', (e) => { e.preventDefault(); send(input.value); });
$('#btnStop').addEventListener('click', stopChat);
$('#btnMic').addEventListener('click', () => (mic.rec ? micStop(false) : micStart()));
$('#recDone').addEventListener('click', () => micStop(false)); $('#recCancel').addEventListener('click', () => micStop(true));
$('#btnAttach').addEventListener('click', () => $('#file').click());
let attach = null;
function showSplit(on) { document.body.classList.toggle('splitopen', !!on); $('#split').hidden = !on; }
function setAttach(f) { attach = f; if (!f) { showSplit(false); return; } $('#splitName').textContent = f.name + ' · ' + f.text.length + ' симв.'; $('#splitBody').textContent = f.text; showSplit(true); note('ФАЙЛ ОТКРЫТ СПРАВА: ' + f.name + '. ОН УЙДЁТ В СЛЕДУЮЩЕЕ СООБЩЕНИЕ'); }
$('#splitClose').addEventListener('click', () => setAttach(null));
$('#splitQuote').addEventListener('click', () => { const sel = String(window.getSelection() || '').trim() || (attach ? attach.text.slice(0, 600) : ''); if (!sel) return; input.value += (input.value ? '\n\n' : '') + sel.split('\n').map((l) => '> ' + l).join('\n') + '\n'; autosize(); saveDraft(); input.focus(); });
$('#file').addEventListener('change', async (e) => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; if (f.size > 200 * 1024) { note('ФАЙЛ БОЛЬШЕ 200 КБ', true); return; } setAttach({ name: f.name, text: await f.text() }); input.focus(); });
function setSpeak(on) { cfg.speak = on ? 'on' : 'off'; saveCfg(); $('#btnSpeak').setAttribute('aria-pressed', String(on)); if (!on) speaker.stop(); syncOpts(); if (on) { speaker.prime(); note('ОЗВУЧКА ОТВЕТОВ ВКЛ'); } }
$('#btnSpeak').addEventListener('click', () => setSpeak(cfg.speak !== 'on'));
$('#suggest').addEventListener('click', (e) => { const b = e.target.closest('button[data-q]'); if (b) send(b.dataset.q); });
msgsEl.addEventListener('click', async (e) => {
  const cp = e.target.closest('[data-copy]'); if (cp) { try { await navigator.clipboard.writeText($('code', cp.parentElement).textContent); cp.textContent = 'СКОПИРОВАНО'; setTimeout(() => (cp.textContent = 'КОПИЯ'), 1400); } catch (x) { cp.textContent = 'НЕТ ДОСТУПА'; } return; }
  const b = e.target.closest('[data-act]'); if (!b) return; const m = b.closest('.m'), i = +m.dataset.i, msg = cur.msgs[i];
  if (b.dataset.act === 'copy') { try { await navigator.clipboard.writeText(msg.content); note('СКОПИРОВАНО'); } catch (x) { note('БУФЕР ОБМЕНА НЕДОСТУПЕН', true); } }
  else if (b.dataset.act === 'say') { if (speaker.active) { speaker.stop(); return; } speaker.start(); speaker.push(msg.content, true); }
  else if (b.dataset.act === 'quote') { const q = String(msg.content || '').split('\n').slice(0, 12).map((l) => '> ' + l).join('\n'); input.value = q + '\n\n' + input.value; autosize(); input.focus(); note('ЦИТАТА ДОБАВЛЕНА В ПОЛЕ ВВОДА'); saveDraft(); }
  else if (b.dataset.act === 'fork') { if (busy) return; forkThread(i + 1, 'Ветка: '); note('ВЕТКА СОЗДАНА: ПРЕЖНИЙ ДИАЛОГ СОХРАНЁН В ИСТОРИИ'); }
  else if (b.dataset.act === 'edit') { if (busy || msg.role !== 'user') return; const txt = msg.content; forkThread(cur.msgs.length, 'Версия до правки: ', true); cur.msgs = cur.msgs.slice(0, i); saveThreads(); renderAll(); input.value = txt; autosize(); input.focus(); saveDraft(); note('ТЕКСТ ВЕРНУЛСЯ В ПОЛЕ: ПРАВЬТЕ И ОТПРАВЛЯЙТЕ; ПРЕЖНЯЯ ВЕРСИЯ В ИСТОРИИ'); }
  else if (b.dataset.act === 'regen' && !busy && i === cur.msgs.length - 1) { cur.msgs.pop(); m.remove(); send('(повтор)', { regen: true }); }
});

/* ---------- статусы, часы, края ---------- */
function tick() { const d = new Date(); $('#clock').textContent = pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds()); }
let stt = null, tts = null;
const gw = { get ok() { return tiers.gw; }, get model() { return tiers.deep.ok ? tiers.deep.id : ''; } };
async function pollVoice() { const a = await health('/stt/health'), b = await health('/tts/health'); stt = a.ok ? { ready: a.j.ready !== false, note: a.j.ready_note, model: (a.j.model && (a.j.model.name || a.j.model.model)) || '' } : { ready: false, note: a.why, down: true }; tts = b.ok ? { ready: b.j.ready !== false, note: b.j.ready_note, backends: ((b.j.backends || []).filter((x) => x.available).map((x) => x.name)).join('+') } : { ready: false, note: b.why, down: true }; updateEdges(); }
/* датчики сервера: /api/pc-metrics раз в 3 с (реальные цифры; нет источника - «—» и причина во всплывающей подсказке) */
async function pollPc() {
  if (document.hidden) return; const h = await health('/api/pc-metrics'), set = (id, t, why) => { const n = $(id); if (n) { n.textContent = t; n.title = why || ''; } };
  if (!h.ok) { ['#eGpu', '#eVram', '#eCpu', '#eRam'].forEach((i) => set(i, i.slice(2).toUpperCase() + ' —', h.why)); return; }
  const d = h.j, g = d.gpu || {}, G = (m) => (m / 1024).toFixed(1);
  set('#eGpu', 'GPU ' + (g.error ? '—' : Math.round(g.util_percent) + '%' + (g.temp_c != null ? ' ' + Math.round(g.temp_c) + '°' : '')), g.error || g.name);
  set('#eVram', 'VRAM ' + (g.error ? '—' : G(g.vram_used_mib) + '/' + G(g.vram_total_mib) + ' ГБ'), g.error || '');
  set('#eCpu', 'ЦП ' + (d.cpu && !d.cpu.error ? Math.round(d.cpu.percent) + '%' : '—') + (d.cpu_temp && d.cpu_temp.celsius != null ? ' ' + Math.round(d.cpu_temp.celsius) + '°' : ''), (d.cpu && d.cpu.error) || '');
  set('#eRam', 'ОЗУ ' + (d.ram && !d.ram.error ? (d.ram.used_bytes / 1073741824).toFixed(1) + '/' + (d.ram.total_bytes / 1073741824).toFixed(1) + ' ГБ' : '—'), (d.ram && d.ram.error) || '');
}
function updateEdges() {
  $('#eModel').textContent = 'УРОВНИ ' + (tiers.gw == null ? '…' : 'Б ' + (tiers.fast.ok ? '●' : '○') + ' · GLM ' + (tiers.deep.ok ? '●' : '○')); $('#eLast').textContent = 'ОТВЕТ ' + (!lastVia ? '—' : /ИЗ ПАМЯТИ/.test(lastVia) ? 'БЕЗ МОДЕЛИ' : /БЫСТРЫЙ УРОВЕНЬ, ЗАТЕМ/.test(lastVia) ? 'Б → GLM' : /GLM/.test(lastVia) && !/НЕ GLM/.test(lastVia) ? 'GLM' : /БЫСТРЫЙ/.test(lastVia) ? 'БЫСТРЫЙ' : '—'); $('#eProto').textContent = 'ПРОТОКОЛ ' + (cfg.proto === 'glm' ? 'GLM /v1' : 'API /chat');
  $('#eTtft').textContent = 'ТТФТ ' + (metrics.ttft == null ? '—' : (metrics.ttft / 1000).toFixed(2) + ' С'); $('#eRate').textContent = 'ЧАНК/С ' + (metrics.rate == null ? '—' : metrics.rate.toFixed(1));
  $('#eVoice').textContent = voiceState ? 'ГОЛОС · ' + voiceState : 'ГОЛОС STT ' + (stt == null ? '…' : stt.ready ? '●' : '○') + ' TTS ' + (tts == null ? '…' : tts.ready ? '●' : '○');
  const vs = $('#voiceStat'); if (vs) vs.textContent = 'STT ' + (stt == null ? 'ПРОВЕРКА' : stt.ready ? 'ГОТОВ' + (stt.model ? ' · ' + stt.model : '') : (stt.down ? 'НЕ ЗАПУЩЕН' : 'НЕ ГОТОВ')) + ' · TTS ' + (tts == null ? 'ПРОВЕРКА' : tts.ready ? 'ГОТОВ' + (tts.backends ? ' · ' + tts.backends : '') : (tts.down ? 'НЕ ЗАПУЩЕН' : 'НЕ ГОТОВ'));
}

/* ---------- режим ответа: Авто · Быстро · Глубоко (шлюзу: заголовок X-NOX-Mode и поле nox_mode) ---------- */
function syncModes() { $$('#modes button').forEach((b) => { const on = b.dataset.m === cfg.mode; b.setAttribute('aria-checked', String(on)); b.classList.toggle('on', on); }); }
function setMode(m) {
  if (!['auto', 'fast', 'deep'].includes(m)) m = 'auto'; cfg.mode = m; saveCfg(); syncModes();
  const hint = { auto: 'АВТО: шлюз сам выбирает быстрый или глубокий уровень', fast: 'БЫСТРО: отвечает быстрый уровень, без GLM', deep: 'ГЛУБОКО: быстрый такт, затем GLM-5.3' }[m];
  note('РЕЖИМ ' + MODE_RU[m] + ' · ' + hint.split(': ')[1] + (m === 'deep' && tiers.gw && !tiers.deep.ok ? ' · GLM СЕЙЧАС НЕ ЗАГРУЖЕН' : ''), m === 'deep' && tiers.gw && !tiers.deep.ok);
}
$('#modes').addEventListener('click', (e) => { const b = e.target.closest('button[data-m]'); if (b) setMode(b.dataset.m); });
syncModes();
/* ---------- настройки / панели ---------- */
const open = (el) => (el.show ? el.show() : el.setAttribute('open', '')), close = (el) => (el.hide ? el.hide() : el.removeAttribute('open'));
function syncOpts() { $$('.opt').forEach((g) => { const v = cfg[g.dataset.opt]; $$('button', g).forEach((b) => b.setAttribute('aria-checked', String(b.dataset.v === v))); }); $('#btnSpeak').setAttribute('aria-pressed', String(cfg.speak === 'on')); }
let space = null;
function applyOpt(k) {
  saveCfg(); syncOpts();
  if (k === 'dens') document.body.classList.toggle('tight', cfg.dens === 'tight');
  if (k === 'space') { if (space) space.setLevel(cfg.space); }
  if (k === 'barge') { if (cfg.barge === 'on') note('ПЕРЕБИВАНИЕ ГОЛОСОМ ВКЛ: ЛУЧШЕ В НАУШНИКАХ, ИНАЧЕ МИКРОФОН СЛЫШИТ САМОГО NOX'); else bargeOff(); }
  if (k === 'motion') { ls.set('nox.wow.motion', cfg.motion); note('АНИМАЦИЯ ФОНА: ' + (cfg.motion === 'system' ? 'КАК В СИСТЕМЕ — ПРИМЕНИТСЯ ПОСЛЕ ПЕРЕЗАГРУЗКИ' : 'ВСЕГДА')); }
  if (k === 'dust') dust();
  if (k === 'speak' && cfg.speak === 'off') speaker.stop(); if (k === 'speak' && cfg.speak === 'on') speaker.prime();
  if (k === 'proto') updateEdges();
}
$$('.opt').forEach((g) => g.addEventListener('click', (e) => { const b = e.target.closest('button[data-v]'); if (!b) return; cfg[g.dataset.opt] = b.dataset.v; applyOpt(g.dataset.opt); }));
let MF = null; const PLX = {}; async function buildPlanets() {
  try { const r = await fetch(V + 'nox-planets/manifest.json', { cache: 'no-store' }); if (r.ok) MF = new Set((await r.json()).files || []); } catch (e) { /* без манифеста - только градиенты */ }
  const box = $('#planets'); box.innerHTML = ''; const cur = ls.get('nox:planet', 'earth');
  PLANETS.forEach((p) => { const b = document.createElement('button'); b.type = 'button'; b.setAttribute('role', 'radio'); b.dataset.id = p.id; b.setAttribute('aria-checked', String(p.id === cur)); const pr = p.proc || { base: [.1, .12, .2], hi: [.3, .35, .5] }, c1 = pr.hi.map((x) => Math.round(x * 255)).join(','), c2 = pr.base.map((x) => Math.round(x * 255)).join(','); const has = p.tex && MF && p.tex.find((n) => MF.has(n)), tex = has ? 'url(' + V + 'nox-planets/' + has + '),' : ''; b.innerHTML = '<i class="pb" style="background-image:' + tex + 'radial-gradient(circle at 35% 30%,rgb(' + c1 + '),rgb(' + c2 + '))"></i><span>' + p.name + '</span>'; box.appendChild(b); PLX[p.id] = b; });
  $('#planetNote').textContent = byId(cur).note ? '' : '';
}
function pickPlanet(id) { $$('#planets button').forEach((b) => b.setAttribute('aria-checked', String(b.dataset.id === id))); if (space) space.setPlanet(id); else if (window.NOXPlanet) window.NOXPlanet.set(id); else ls.set('nox:planet', id); const st = space && space.state.texStatus[id]; $('#planetNote').textContent = id === 'none' ? '' : (st ? (st.startsWith('photo') ? 'ТЕКСТУРА: ' + st.replace('photo:', '') + ' · Solar System Scope, CC BY 4.0' : 'ТЕКСТУРА НЕ НАЙДЕНА НА СЕРВЕРЕ — ПРОЦЕДУРНАЯ ЗАПАСНАЯ') : ''); }
$('#planets').addEventListener('click', (e) => { const b = e.target.closest('button[data-id]'); if (!b) return; pickPlanet(b.dataset.id); setTimeout(() => { const st = space && space.state.texStatus[b.dataset.id]; if (st) $('#planetNote').textContent = st.startsWith('photo') ? 'ТЕКСТУРА: ' + st.replace('photo:', '') + ' · SOLAR SYSTEM SCOPE, CC BY 4.0' : 'ТЕКСТУРА НЕ НАЙДЕНА — ПРОЦЕДУРНАЯ ЗАПАСНАЯ'; }, 900); });
$('#btnSettings').addEventListener('click', () => { open($('#drSettings')); pollVoice(); });
$('#btnThreads').addEventListener('click', () => { renderThreads(); open($('#drThreads')); });
$('#thNew').addEventListener('click', () => { if (!empty(cur)) newThread(); close($('#drThreads')); input.focus(); });
$('#threadList').addEventListener('click', (e) => { const li = e.target.closest('li'); if (!li) return; if (e.target.closest('[data-del]')) { threads = threads.filter((t) => t.id !== li.dataset.id); if (cur.id === li.dataset.id) { if (!threads.length) newThread(); else cur = threads[0]; } saveThreads(); renderAll(); return; } if (e.target.closest('[data-open]')) { openThread(li.dataset.id); close($('#drThreads')); } });
$('#btnClassic').addEventListener('click', () => { location.href = 'classic/chat.html'; });
$('#btnTour').addEventListener('click', () => { close($('#drSettings')); setTimeout(() => tour(true), 450); });

/* ---------- палитра Ctrl+K ---------- */
const PAGES = NAV.concat(MORE, [SET]).filter((n) => n[0] !== 'chat').map((n) => [n[1], n[2]]);
function commands() {
  const c = [
    { g: 'Чат', t: 'Новый диалог', run: () => { if (!empty(cur)) newThread(); input.focus(); } },
    { g: 'Чат', t: 'История диалогов', run: () => { renderThreads(); open($('#drThreads')); } },
    { g: 'Чат', t: 'Остановить ответ', run: stopChat },
    { g: 'Чат', t: 'Протокол: шлюз GLM-5.3 /glm/v1', run: () => { cfg.proto = 'glm'; applyOpt('proto'); } },
    { g: 'Чат', t: 'Протокол: классический /api/chat', run: () => { cfg.proto = 'classic'; applyOpt('proto'); } },
    { g: 'Голос', t: 'Записать голосом (микрофон)', run: () => (mic.rec ? micStop(false) : micStart()) },
    { g: 'Голос', t: 'Озвучка ответов: включить / выключить', run: () => setSpeak(cfg.speak !== 'on') },
    { g: 'Голос', t: 'Остановить озвучку', run: () => speaker.stop() },
    { g: 'Вид', t: 'Открыть настройки', run: () => { open($('#drSettings')); pollVoice(); } },
    { g: 'Вид', t: 'Космос: эко / мягко / ярко', run: () => { const o = ['eco', 'on', 'high']; cfg.space = o[(o.indexOf(cfg.space) + 1) % 3]; applyOpt('space'); note('КОСМОС: ' + { eco: 'ЭКО', on: 'МЯГКО', high: 'ЯРКО' }[cfg.space]); } },
    { g: 'Чат', t: 'Режим ответа: авто / быстро / глубоко', run: () => { const o = ['auto', 'fast', 'deep']; setMode(o[(o.indexOf(cfg.mode) + 1) % 3]); } },
    { g: 'Вид', t: 'Тур по интерфейсу', run: () => setTimeout(() => tour(true), 300) },
    { g: 'Панели', t: 'Классический чат: промпты, прогресс задач, режим судей, пять миров', run: () => { location.href = 'classic/chat.html'; } },
    { g: 'NOX SPACE', t: 'Погода, валюта, новости, кинотеатр, книги, браузер', run: () => universe() }
  ];
  PLANETS.forEach((p) => c.push({ g: 'Планета', t: p.name, run: () => pickPlanet(p.id) }));
  PAGES.forEach((p) => c.push({ g: 'Страницы', t: p[0], run: () => { location.href = p[1]; } }));
  return c;
}
let palSel = 0, palItems = [];
function palRender() { const q = $('#palInput').value.trim().toLowerCase(), toks = q.split(/\s+/).filter(Boolean); palItems = commands().filter((c) => toks.every((t) => (c.g + ' ' + c.t).toLowerCase().includes(t))); palSel = Math.min(palSel, Math.max(0, palItems.length - 1)); $('#palList').innerHTML = palItems.length ? palItems.map((c, i) => '<li role="option" data-i="' + i + '" aria-selected="' + (i === palSel) + '"><span class="g">' + esc(c.g) + '</span><span>' + esc(c.t) + '</span></li>').join('') : '<li class="g" style="cursor:default">НИЧЕГО НЕ НАЙДЕНО</li>'; const s = $('#palList [aria-selected=true]'); s && s.scrollIntoView({ block: 'nearest' }); }
function palOpen() { const d = $('#dlPalette'); $('#palInput').value = ''; palSel = 0; palRender(); open(d); setTimeout(() => $('#palInput').focus(), 120); }
function palRun(i) { const c = palItems[i]; if (!c) return; close($('#dlPalette')); setTimeout(() => c.run(), 60); }
$('#palInput').addEventListener('input', () => { palSel = 0; palRender(); });
$('#palInput').addEventListener('keydown', (e) => { if (e.key === 'ArrowDown') { e.preventDefault(); palSel = Math.min(palItems.length - 1, palSel + 1); palRender(); } else if (e.key === 'ArrowUp') { e.preventDefault(); palSel = Math.max(0, palSel - 1); palRender(); } else if (e.key === 'Enter') { e.preventDefault(); palRun(palSel); } });
$('#palList').addEventListener('click', (e) => { const li = e.target.closest('li[data-i]'); if (li) palRun(+li.dataset.i); });
$('#btnPalette').addEventListener('click', palOpen);
addEventListener('keydown', (e) => {
  if ($('#resPanel').open) return;
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); palOpen(); return; }
  if (e.key === 'Escape' && busy && !$('#dlPalette').open && !$('#drSettings').open) { stopChat(); }
  if (e.key === '/' && document.activeElement === document.body) { e.preventDefault(); input.focus(); }
});

/* ---------- NOX SPACE (готовый модуль Диска V19: погода, валюта, новости, кинотеатр, книги, браузер) ---------- */
async function universe() {
  try {
    if (!window.NOX_UNIVERSE_V19) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = './nox-universe-v19.css'; document.head.appendChild(l); await loadScript('./nox-universe-v19.js'); await new Promise((r) => setTimeout(r, 80)); }
    window.NOX_UNIVERSE_V19 ? window.NOX_UNIVERSE_V19.open('Погода') : note('NOX SPACE НЕ ЗАГРУЗИЛСЯ', true);
  } catch (e) { note('NOX SPACE: ' + (e.message || e), true); }
}

/* ---------- тур driver.js ---------- */
let tourDrv = null;
async function tour(force) {
  if (!force && (ls.get('nox.wow.tour', '') === '1' || (cur && cur.msgs.length) || busy)) return; /* авто-тур только в пустом диалоге, один раз */
  try {
    const { driver } = await import(V + 'driver.js/dist/driver.js.mjs');
    const steps = [
      { element: '#composer', popover: { title: 'Чат', description: 'Пишите сюда. Enter отправляет, Shift+Enter — новая строка. STOP останавливает ответ.' } },
      { element: '#btnMic', popover: { title: 'Голос', description: 'Запись с микрофона уходит в распознавание (STT), текст появляется в поле. Озвучка ответа включается кнопкой рядом.' } },
      { element: small() ? '#btnPalette' : '#btnPalette', popover: { title: 'Команды Ctrl+K', description: 'Все остальное спрятано здесь: страницы, планеты, протокол, классический чат со всеми панелями.' } },
      { element: '#btnSettings', popover: { title: 'Настройки', description: 'Планета за интерфейсом, яркость космоса, голос, протокол чата, плотность.' } }
    ];
    const d = driver({ showProgress: true, allowClose: true, popoverClass: 'nox-tour', nextBtnText: 'Далее', prevBtnText: 'Назад', doneBtnText: 'Готово', progressText: '{{current}} / {{total}}', steps, onDestroyed: () => { tourDrv = null; ls.set('nox.wow.tour', '1'); } });
    ls.set('nox.wow.tour', '1'); tourDrv = d; lib.driver = true; d.drive();
  } catch (e) { lib.driver = 'ERR ' + (e.message || e); }
}

/* ---------- частицы-пыль (tsparticles) ---------- */
let dustC = null;
async function dust() {
  if (dustC) { try { dustC.destroy(); } catch (e) { /* уже убрана */ } dustC = null; $('#dust').innerHTML = ''; }
  if (cfg.dust !== 'on' || reduce) return;
  try {
    if (!window.tsParticles) await loadScript(V + 'tsparticles/tsparticles.bundle.min.js');
    dustC = await window.tsParticles.load({ id: 'dust', options: { fullScreen: { enable: false }, background: { color: 'transparent' }, fpsLimit: 30, detectRetina: false, particles: { number: { value: small() ? 16 : 38 }, color: { value: ['#9ff7f2', '#ffffff', '#ffd9a0'] }, opacity: { value: { min: .06, max: .4 }, animation: { enable: true, speed: .35, sync: false } }, size: { value: { min: .5, max: 1.5 } }, move: { enable: true, speed: .14, direction: 'none', random: true, straight: false, outModes: { default: 'out' } }, shape: { type: 'circle' } }, interactivity: { events: { onHover: { enable: false }, onClick: { enable: false } } } } });
    lib.tsparticles = true;
  } catch (e) { lib.tsparticles = 'ERR ' + (e.message || e); }
}

/* ---------- старт ---------- */
async function boot() {
  const id = ls.get('nox.wow.cur', ''); cur = threads.find((t) => t.id === id) || threads.find((t) => !empty(t)) || null; if (!cur) newThread(); else renderAll();
  syncOpts(); buildPlanets(); tick(); setInterval(tick, 1000); autosize(); updateEdges();
  /* оболочка Shoelace (стеклянные drawer/dialog/tooltip) + иконки Tabler */
  try {
    const [bp, il] = await Promise.all([import(V + 'shoelace/cdn/utilities/base-path.js'), import(V + 'shoelace/cdn/utilities/icon-library.js')]);
    bp.setBasePath(new URL(V + 'shoelace/cdn', location.href).href); il.registerIconLibrary('tabler', { resolver: (n) => new URL(V + 'tabler-icons/icons/outline/' + n + '.svg', location.href).href });
    await import(V + 'shoelace/cdn/shoelace-autoloader.js'); lib.shoelace = true;
  } catch (e) { lib.shoelace = 'ERR ' + (e.message || e); }
  document.body.classList.remove('boot');
  /* motion: плавное «киношное» появление */
  try { await loadScript(V + 'motion/dist/motion.js'); const A = window.Motion && window.Motion.animate; lib.motion = !!A; if (A && !reduce) { A($$('.bar, .hero > *, .dock'), { opacity: [0, 1], filter: ['blur(8px)', 'blur(0px)'], transform: ['translateY(10px)', 'translateY(0px)'] }, { duration: .9, delay: window.Motion.stagger ? window.Motion.stagger(.08) : 0, ease: [.22, .8, .2, 1] }); } } catch (e) { lib.motion = 'ERR ' + (e.message || e); }
  loadScript(V + 'lottie-web/build/player/lottie.min.js').then(() => { lib.lottie = true; }).catch((e) => { lib.lottie = 'ERR ' + e.message; });
  /* космос: один WebGL-контекст three; запасной путь - прежние nox-v14-real / nox-v14-planet */
  import('./nox-wow-bg.js').then((m) => m.startSpace({ canvas: $('#space') })).then((s) => { space = s; s.setLevel(cfg.space); lib.three = 'ok'; window.__noxSpace = s; })
    .catch(async (e) => { lib.three = 'FALLBACK ' + (e.message || e); $('#space').remove(); document.body.classList.add('bgfallback'); try { await loadScript('./nox-v14-real.js'); await loadScript('./nox-v14-planet.js'); } catch (x) { /* без фона */ } });
  dust();
  /* нижнее меню-ползунок на телефоне */
  if (small()) import(V + 'swiper/swiper-bundle.min.mjs').then((m) => { const S = m.default || m.Swiper; const s = new S('.mnav .swiper', { slidesPerView: 'auto', freeMode: true, spaceBetween: 0, resistanceRatio: .6, centeredSlides: true, centeredSlidesBounds: true, initialSlide: 0 }); s.slideTo(0, 0); lib.swiper = true; }).catch((e) => { lib.swiper = 'ERR ' + e.message; });
  pollPc(); setInterval(pollPc, 3000); startTiers(); document.addEventListener('nox:tiers', updateEdges); loadRich(); pollVoice(); setInterval(pollVoice, 60000);
  setTimeout(() => tour(false), 1600);
  window.__noxWow = { commands, setMode, forkThread, barge, get attach() { return attach; }, cfg, lib, get cur() { return cur; }, send, speaker, mic };
  input.focus({ preventScroll: true });
}
boot();
