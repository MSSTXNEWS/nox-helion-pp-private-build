/* РЕЗОНАНС · redesign preview — mock-данные, без бэкенда. Использует ТЕ ЖЕ src/cards.js и те же CSS (chat.css + cards.css), что и боевая сборка.
   Сборка в один файл: node tools/build-preview.mjs  → preview/rezonans_redesign.html. Mermaid/hljs/KaTeX здесь заменены мини-рендерами (только для превью). */
import { marked } from '../vendor/marked.esm.js';
import DOMPurify from '../vendor/purify.es.mjs';
import { icon } from '../src/icons.js';
import { cardify, enhanceCards } from '../src/cards.js';

marked.setOptions({ gfm: true, breaks: true });
DOMPurify.addHook('afterSanitizeAttributes', (n) => { if (n.tagName === 'A') { n.setAttribute('target', '_blank'); n.setAttribute('rel', 'noopener noreferrer'); } });
const md = (t) => DOMPurify.sanitize(marked.parse(t || ''), { USE_PROFILES: { html: true } });
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const $ = (s, r = document) => r.querySelector(s);

/* ---- мини-рендеры для превью (в боевой сборке: mermaid / hljs из vendor/) ---- */
function miniMermaid(src) {
  const edges = [...src.matchAll(/(\w+)(?:\[([^\]]+)\])?\s*-->\s*(\w+)(?:\[([^\]]+)\])?/g)]; const lab = {}, kids = {}, indeg = {};
  edges.forEach(([, a, la, b, lb]) => { if (la) lab[a] = la; if (lb) lab[b] = lb; (kids[a] ||= []).push(b); indeg[b] = (indeg[b] || 0) + 1; indeg[a] ||= 0; });
  const lvl = {}; const roots = Object.keys(indeg).filter((k) => !indeg[k]); const q = roots.map((r) => (lvl[r] = 0, r));
  while (q.length) { const a = q.shift(); (kids[a] || []).forEach((b) => { if (lvl[b] === undefined) { lvl[b] = lvl[a] + 1; q.push(b); } }); }
  const rows = []; Object.keys(lvl).forEach((k) => (rows[lvl[k]] ||= []).push(k)); const W = 560, H = rows.length * 62 + 10, pos = {};
  rows.forEach((r, y) => r.forEach((k, i) => { pos[k] = [(W / (r.length + 1)) * (i + 1), y * 62 + 30]; }));
  const lines = edges.map(([, a, , b]) => `<path d="M${pos[a][0]} ${pos[a][1] + 16}C${pos[a][0]} ${pos[a][1] + 36},${pos[b][0]} ${pos[b][1] - 36},${pos[b][0]} ${pos[b][1] - 17}" fill="none" stroke="currentColor" stroke-opacity=".45" marker-end="url(#ar)"/>`).join('');
  const nodes = Object.keys(pos).map((k) => { const [x, y] = pos[k], t = esc(lab[k] || k), w = Math.max(90, t.length * 7.4 + 24); return `<g><rect x="${x - w / 2}" y="${y - 16}" width="${w}" height="32" rx="9" fill="var(--rz-card)" stroke="var(--nox-accent)" stroke-opacity=".7"/><text x="${x}" y="${y + 4}" text-anchor="middle" font-size="13" fill="currentColor">${t}</text></g>`; }).join('');
  return `<svg viewBox="0 0 ${W} ${H}" style="max-height:300px;width:100%"><defs><marker id="ar" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z" fill="currentColor" fill-opacity=".6"/></marker></defs>${lines}${nodes}</svg>`;
}
const hl = (t) => esc(t).replace(/\b(def|return|print|for|in|if|else|import|from|fn|let|mut|pub|use)\b/g, '<span style="color:var(--nox-accent-2)">$1</span>').replace(/(#[^\n]*)/g, '<span style="opacity:.55">$1</span>').replace(/\b(\d+)\b/g, '<span style="color:var(--rz-c3)">$1</span>');
function enhance(root) {
  root.querySelectorAll('pre > code.language-mermaid').forEach((c) => { const pre = c.parentElement, f = document.createElement('figure'); f.className = 'mermaid-host'; f.innerHTML = `<div class="mm-svg" role="img" aria-label="Диаграмма">${miniMermaid(c.textContent)}</div><figcaption class="mm-cap"><span class="dim">диаграмма (превью-рендер; в боевой сборке — Mermaid)</span></figcaption>`; pre.replaceWith(f); });
  root.querySelectorAll('pre > code:not(.language-echarts):not(.language-chart)').forEach((c) => { const pre = c.parentElement; if (pre.closest('.code-box')) return; const l = (c.className.match(/language-(\w+)/) || [])[1] || 'код'; const box = document.createElement('div'); box.className = 'code-box'; box.innerHTML = `<div class="code-h"><span class="code-l mono">${esc(l)}</span><span class="code-a"><button type="button" class="cb-btn" data-a="copy">Копировать</button></span></div>`; c.innerHTML = hl(c.textContent); pre.replaceWith(box); box.append(pre); box.querySelector('[data-a=copy]').onclick = (e) => { navigator.clipboard?.writeText(c.textContent); e.target.textContent = 'Скопировано'; setTimeout(() => (e.target.textContent = 'Копировать'), 1400); }; });
  root.querySelectorAll('table').forEach((tb) => { if (tb.closest('.tbl-box')) return; const b = document.createElement('div'); b.className = 'tbl-box'; tb.replaceWith(b); b.innerHTML = '<div class="tbl-w"></div>'; b.firstChild.append(tb); });
}

/* ---- мок-ответы: то, что бэкенд реально шлёт (markdown + auto-иллюстрации) ---- */
const SUNSET = 'data:image/svg+xml;utf8,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 300"><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b2a6b"/><stop offset=".55" stop-color="#e4572e"/><stop offset="1" stop-color="#ffb347"/></linearGradient></defs><rect width="640" height="300" fill="url(#g)"/><circle cx="330" cy="210" r="54" fill="#ffe29a"/><rect y="215" width="640" height="85" fill="#10203f" opacity=".85"/><path d="M0 232Q80 222 160 232T320 232T480 232T640 232V300H0Z" fill="#183059"/></svg>');
const A = {
  sky: `## Почему небо голубое\n\nНебо кажется голубым из-за **рэлеевского рассеяния**: короткие волны (синий) рассеиваются на молекулах воздуха сильнее длинных (красный). Интенсивность рассеяния ~ 1/λ⁴.\n\n### Ключевые факты\n\n1. Солнечный свет содержит все цвета спектра.\n2. Азот и кислород рассеивают синий свет в ~5,5 раз сильнее красного.\n3. На закате путь света длиннее — синий «вычитается», остаётся красный.\n\n| Цвет | Длина волны, нм | Относительное рассеяние |\n|---|---|---|\n| Фиолетовый | 400 | 1.00 |\n| Синий | 450 | 0.64 |\n| Красный | 700 | 0.10 |\n\n> [!NOTE]\n> Фиолетовый рассеивается ещё сильнее, но его меньше в спектре Солнца, и он сильнее поглощается атмосферой.\n\n\`\`\`mermaid\ngraph TD\nA[Солнечный свет] --> B[Атмосфера]\nB --> C[Рассеяние синего]\nB --> D[Прохождение красного]\nC --> E[Голубое небо]\n\`\`\`\n\n![Закат над морем](${SUNSET})\n\n*Закат над морем — Wikipedia*\n\n## Источники\n\n- [Рэлеевское рассеяние — Wikipedia](https://ru.wikipedia.org/wiki/Рэлеевское_рассеяние)\n- [Цвет неба — NASA](https://science.nasa.gov/)\n`,
  cmp: `## Python или Rust\n\nКоротко: **Python** — скорость разработки, **Rust** — скорость исполнения и безопасность памяти.\n\n| Критерий | Python | Rust |\n|---|---|---|\n| Скорость выполнения | средняя | очень высокая |\n| Порог входа | низкий | высокий |\n| Безопасность памяти | GC | на этапе компиляции |\n| Экосистема ML | лучшая | растёт |\n\n\`\`\`rust\nfn fib(n: u64) -> u64 {\n    if n < 2 { return n; }\n    fib(n - 1) + fib(n - 2)\n}\n\`\`\`\n\n> [!TIP]\n> Прототип — на Python, горячие места — в Rust через PyO3.\n`,
  chart: `## Рост вклада при 12% годовых\n\nСложный процент заметно обгоняет простой уже на 5-м году.\n\n\`\`\`echarts\n{"title":{"text":"Вклад, тыс. ₽"},"legend":{},"xAxis":{"type":"category","data":["1","2","3","4","5","6","7","8","9","10"]},"yAxis":{"type":"value"},"series":[{"name":"Сложный %","type":"line","smooth":true,"data":[112,125,140,157,176,197,221,248,277,311]},{"name":"Простой %","type":"bar","data":[112,124,136,148,160,172,184,196,208,220]}]}\n\`\`\`\n\nИтог за 10 лет: **311 тыс. ₽** против 220 тыс. ₽ при простом проценте.\n\n## Источники\n\n- [Сложный процент — Wikipedia](https://ru.wikipedia.org/wiki/Сложный_процент)\n`,
  code: `## Числа Фибоначчи\n\nИтеративная версия — O(n) по времени и O(1) по памяти.\n\n\`\`\`python\ndef fib(n: int) -> int:\n    a, b = 0, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a\n\nprint(fib(10))  # 55\n\`\`\`\n\n1. Начинаем с пары (0, 1).\n2. На каждом шаге сдвигаем пару вправо.\n3. После n шагов \`a\` хранит F(n).\n`,
  plain: `Привет! Я NOX. Спросите что-нибудь — ответ придёт карточкой: **текст**, схема, таблица, код или график, смотря по смыслу вопроса.`
};
const SUG = [['sparkles', 'Объясни со схемой', 'Почему небо голубое?', 'sky'], ['layout-kanban', 'Сравни в таблице', 'Сравни Python и Rust', 'cmp'], ['terminal', 'Код с разбором', 'Напиши функцию Фибоначчи', 'code'], ['chart-line', 'Данные и график', 'Покажи рост вклада 12% годовых', 'chart']];
const HIST = [];
for (let i = 0; i < 14; i++) { HIST.push({ role: 'user', content: ['Что такое энтропия?', 'Объясни CAP-теорему', 'Как работает TLS?', 'Чем отличается RAM от ROM?', 'Что такое p-value?', 'Как устроен git?', 'Зачем нужен DNS?'][i % 7] }); HIST.push({ role: 'assistant', content: `## ${['Энтропия', 'CAP-теорема', 'TLS', 'RAM и ROM', 'p-value', 'Git', 'DNS'][i % 7]}\n\nКраткое объяснение: **ключевая идея** в одном абзаце, затем детали.\n\n- первый важный пункт\n- второй важный пункт\n- третий пункт с \`кодом\`\n\nИ ещё абзац для объёма: при необходимости углубляемся в детали и примеры.`, via: 'УРОВЕНЬ: NOX · ОБДУМАННО' }); }

/* ---- UI ---- */
const root = $('nox-chat'); root.dataset.density = 'compact'; root.dataset.scheme = 'dark'; root.classList.add('wide');
root.innerHTML = `
<section class="col col-chat" aria-label="Чат">
  <header class="chat-h"><div class="chat-t"><b>Резонанс · превью дизайна</b><span class="mono dim">mock</span></div>
    <div class="chat-st"><span class="chip" style="color:var(--nox-ok)">LIVE · mock</span>
    <button type="button" class="hd-btn" id="hdDens" title="Плотность текста" aria-label="Плотность"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 6h16M4 10h16M4 14h16M4 18h16"/></svg></button>
    <button type="button" class="hd-btn" id="hdScheme" title="Тема" aria-label="Тема">${icon('sun', 17)}</button></div></header>
  <div id="feed" class="feed" role="log" aria-live="polite" tabindex="-1"></div>
  <button type="button" class="jump" id="jump" hidden><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M6 13l6 6 6-6"/></svg><span>К последнему</span></button>
  <div class="composer"><div class="dock">
    <div class="depth"><div class="depth-l" id="depthL" style="--i:1">${['Мгновенно', 'Обдуманно', 'Глубоко', 'Совет'].map((d, i) => `<button type="button" class="dl" data-i="${i}" aria-pressed="${i === 1}">${d}</button>`).join('')}</div><div class="depth-note" id="depthNote">роутер выбирает сам</div></div>
    <div class="inwrap"><textarea id="inp" rows="1" placeholder="Сообщение…" aria-label="Сообщение"></textarea><button id="send" type="button" class="pv-send" aria-label="Отправить">${icon('send', 18)}</button></div></div>
    <div class="in-foot"><span id="inHint">Enter — отправить · Shift+Enter — перенос</span></div></div>
</section>`;
const feed = $('#feed'), inp = $('#inp'), jump = $('#jump'), send = $('#send'); let busy = false, stick = true, unseen = false, cur = null, timer = 0;
const near = () => feed.scrollHeight - feed.scrollTop - feed.clientHeight < 90;
const sync = () => { jump.hidden = near(); jump.classList.toggle('new', !near() && unseen); jump.style.setProperty('--rz-jump', $('.composer').offsetHeight + 10 + 'px'); };
let last = 0; feed.addEventListener('scroll', () => { const t = feed.scrollTop, up = t < last - 2; last = t; if (up) stick = near(); else if (near()) { stick = true; unseen = false; } sync(); }, { passive: true });
feed.addEventListener('wheel', (e) => { if (e.deltaY < 0) stick = false; }, { passive: true });
jump.onclick = () => { stick = true; unseen = false; feed.scrollTo({ top: feed.scrollHeight, behavior: 'smooth' }); };
new ResizeObserver(() => { if (stick) feed.scrollTop = feed.scrollHeight; sync(); }).observe(feed);
const follow = () => { if (stick) feed.scrollTop = feed.scrollHeight; else if (busy) { unseen = true; sync(); } };
const ro2 = new ResizeObserver(() => { if (stick) feed.scrollTop = feed.scrollHeight; });

function fill(el, m, streaming) {
  const card = $('.card', el), body = $('.card-b', el);
  if (streaming && !m.content) { body.innerHTML = '<div class="sk"><i></i><i></i><i></i></div><div class="live-ind"><span class="dim">думает…</span></div>'; card.dataset.bare = '1'; return; }
  body.innerHTML = md(m.content); const model = cardify(body); const t = $('.card-t', card); t.hidden = !model.title; t.textContent = model.title; card.dataset.bare = model.title ? '0' : '1';
  const N = { diagram: 'схема', chart: 'график', photo: 'фото', code: 'код', table: 'таблица', callout: 'заметка', sources: 'источники' };
  $('.card-chips', card).innerHTML = [...new Set(model.blocks.map((b) => b.type).filter((x) => x !== 'prose'))].map((k) => `<span class="chip">${N[k] || k}</span>`).join('');
  if (streaming) body.insertAdjacentHTML('beforeend', '<div class="live-ind"><span class="caret"></span></div>'); else { enhance(body); enhanceCards(body); }
}
function msgEl(m, i) {
  const el = document.createElement('article'); el.className = 'msg ' + m.role; el.dataset.i = i;
  if (m.role === 'user') { el.innerHTML = `<div class="bub">${esc(m.content)}</div>`; return el; }
  el.innerHTML = `<div class="rz-av" aria-hidden="true"></div><div class="rz-main"><section class="card" data-state="${m.pending ? 'streaming' : 'done'}"><header class="card-h"><span class="card-k">NOX</span><h3 class="card-t" hidden></h3><span class="card-chips"></span></header><div class="card-b bub md"></div></section><div class="meta"><span class="via mono">${esc(m.via || '')}</span></div></div>`;
  if (m.pending) el.classList.add('crown'); fill(el, m, !!m.pending); return el;
}
function empty() { const e = document.createElement('div'); e.className = 'empty'; e.innerHTML = `<div class="hero-orb"></div><h2 class="hero-t">Чем займёмся?</h2><p class="hero-s">Ответ придёт карточкой: текст, схема, таблица, код, график, фото.</p><div class="sug">${SUG.map((x, k) => `<button type="button" data-k="${k}"><b>${icon(x[0], 15)}${x[1]}</b><span>${x[2]}</span></button>`).join('')}</div>`; e.querySelector('.sug').onclick = (ev) => { const b = ev.target.closest('button'); if (b) { inp.value = SUG[+b.dataset.k][2]; inp.focus(); } }; return e; }
const msgs = [];
function renderAll() { feed.replaceChildren(); if (!msgs.length) feed.append(empty()); else msgs.forEach((m, i) => feed.append(msgEl(m, i))); feed.scrollTop = feed.scrollHeight; sync(); }
function pick(q) { const s = SUG.find((x) => x[2] === q.trim()); if (s) return A[s[3]]; if (/небо|свет|закат/i.test(q)) return A.sky; if (/python|rust|сравни/i.test(q)) return A.cmp; if (/график|вклад|процент/i.test(q)) return A.chart; if (/код|функци|фибоначчи/i.test(q)) return A.code; return A.plain; }
function go() {
  const q = inp.value.trim(); if (busy) { clearInterval(timer); finish(); return; } if (!q) return; inp.value = ''; autosize(); const full = pick(q);
  msgs.push({ role: 'user', content: q }); const am = { role: 'assistant', content: '', pending: true, via: '' }; msgs.push(am); renderAll(); stick = true; feed.scrollTop = feed.scrollHeight; setBusy(true);
  cur = feed.lastElementChild; ro2.disconnect(); ro2.observe(cur); let p = 0;
  setTimeout(() => { timer = setInterval(() => { p += 7 + Math.floor(Math.random() * 9); am.content = full.slice(0, p); fill(cur, am, true); follow(); if (p >= full.length) { clearInterval(timer); finish(); } }, 28); }, 500);
  function finish() { clearInterval(timer); am.pending = false; am.content = am.content.length < full.length && !busy ? am.content : full; if (am.content.length < full.length) am.via = 'ОСТАНОВЛЕНО'; else am.via = 'УРОВЕНЬ: NOX · ' + ['МГНОВЕННО', 'ОБДУМАННО', 'ГЛУБОКО', 'СОВЕТ'][depth]; const n = msgEl(am, msgs.indexOf(am)); cur.replaceWith(n); cur = n; ro2.disconnect(); ro2.observe(n); setBusy(false); follow(); setTimeout(follow, 500); }
}
function setBusy(b) { busy = b; root.classList.toggle('busy', b); send.innerHTML = icon(b ? 'player-stop' : 'send', 18); send.setAttribute('aria-label', b ? 'Остановить' : 'Отправить'); }
function autosize() { inp.style.height = 'auto'; inp.style.height = Math.min(200, inp.scrollHeight) + 'px'; }
inp.addEventListener('input', autosize); inp.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); go(); } }); send.onclick = go;
let depth = 1; const NOTES = ['быстрый тир, ответ сразу', 'роутер выбирает сам', 'основная модель, без спешки', 'консилиум советников'];
$('#depthL').onclick = (e) => { const b = e.target.closest('.dl'); if (!b) return; depth = +b.dataset.i; $('#depthL').style.setProperty('--i', depth); $('#depthL').querySelectorAll('.dl').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); $('#depthNote').textContent = NOTES[depth]; };
$('#hdDens').onclick = () => { root.dataset.density = root.dataset.density === 'compact' ? 'cozy' : 'compact'; };
$('#hdScheme').onclick = () => { root.dataset.scheme = root.dataset.scheme === 'dark' ? 'light' : 'dark'; document.documentElement.dataset.pvScheme = root.dataset.scheme; };
HIST.forEach((m) => msgs.push(m)); renderAll();
if (location.hash === '#empty') { msgs.length = 0; renderAll(); }
window.__pv = { go, msgs };
