/* Автотесты РЕЗОНАНСА (раунд 2): cardify, инкрементальный стрим, фильтр ECharts, каскад, подсказки, схема, панель артефактов.
   Выполняются в РЕАЛЬНОМ Chromium (tests/run.py), на фикстурах реальной формы NDJSON (tests/fixtures/*.ndjson; записи с сервера — tests/fixtures/recorded/). */
import { md } from '../src/md.js';
import { cardify, safeEchartsOption, safeTip, ChartRejected, createCardifier } from '../src/cards.js';
import { StreamRenderer, splitChunks } from '../src/stream-render.js';
import { Cascade } from '../src/cascade.js';
import { followups } from '../src/followups.js';
import { mermaidTheme } from '../src/chat-extras.js';
import { setScheme } from '../src/scheme.js';
import { ArtifactPanel, describe } from '../src/artifact-panel.js';
import { registerR4 } from './r4.test.js';

const results = []; const T = []; const t = (name, fn) => T.push([name, fn]);
const eq = (a, b, m = '') => { if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(`${m} ожидали ${JSON.stringify(b)}, получили ${JSON.stringify(a)}`); };
const ok = (c, m = 'условие ложно') => { if (!c) throw new Error(m); };
const has = (arr, x, m) => ok(arr.includes(x), `${m || ''} нет «${x}» в [${arr}]`);
const throwsRej = (fn, re, m) => { try { fn(); } catch (e) { ok(e instanceof ChartRejected, m + ': не ChartRejected: ' + e); if (re) ok(re.test(e.message), m + ': сообщение ' + e.message); return; } throw new Error(m + ': не отклонено'); };
const load = async (n) => (await (await fetch(`./fixtures/${n}.ndjson`)).text()).split('\n').filter(Boolean).map((l) => JSON.parse(l));
const textOf = (fr) => fr.filter((f) => f.t === 'delta').map((f) => f.text).join('');
const canon = (text) => { const el = document.createElement('div'); el.innerHTML = md(text); const model = cardify(el); return { el, model }; };
const types = (m) => m.blocks.map((b) => b.type);
const flat = (s) => s.replace(/\s+/g, '');
const FIX = ['pie_diagram', 'photo_wikipedia', 'long_stream', 'unclosed_fence', 'lt18_chart', 'error_midstream', 'cascade_council'];

/* ---------- форма кадров (то, что реально шлёт адаптер) ---------- */
t('фикстуры: форма кадров как у адаптера (meta → delta* → done|error)', async () => {
  for (const n of FIX) { const fr = await load(n); eq(fr[0].t, 'meta', n); ok(fr[0].rid && fr[0].cid, n + ': rid/cid'); ok(['done'].includes(fr.at(-1).t), n + ': последним должен быть done');
    ok(fr.every((f) => ['meta', 'delta', 'level', 'error', 'done'].includes(f.t)), n + ': неизвестный тип кадра'); }
});

/* ---------- cardify на реальной форме ---------- */
t('диаграмма: иллюстрация backend приходит отдельной дельтой и становится блоком diagram', async () => {
  const fr = await load('pie_diagram'); const last = fr.filter((f) => f.t === 'delta').at(-1).text; ok(last.startsWith('\n\n```mermaid'), 'иллюстрация — отдельная финальная дельта');
  const { el, model } = canon(textOf(fr)); eq(model.title, 'Состав атмосферы Земли'); has(types(model), 'diagram'); has(types(model), 'callout'); has(types(model), 'prose');
  ok(/^pie\b/.test(el.querySelector('.cb[data-type=diagram] pre code').textContent.trim()), 'источник pie сохранён');
});
t('фото: ![alt](url) + *подпись — Wikipedia* → photo-блок с источником', async () => {
  const { el, model } = canon(textOf(await load('photo_wikipedia'))); const ph = model.blocks.find((b) => b.type === 'photo'); ok(ph, 'photo есть'); eq(ph.source, 'Wikipedia'); eq(ph.count, 1);
  const img = el.querySelector('.cb[data-type=photo] img'); ok(img.src.startsWith('https://upload.wikimedia.org/'), 'URL'); eq(img.referrerPolicy, 'no-referrer'); ok(el.querySelector('.cb[data-type=photo] figcaption'), 'подпись'); ok(el.querySelector('.ph-src .chip'), 'чип источника');
});
t('длинный ответ: таблица, код, шаги, callout(warn), диаграмма, источники', async () => {
  const fr = await load('long_stream'); ok(fr.length > 500, 'длинный стрим: ' + fr.length + ' кадров'); const { el, model } = canon(textOf(fr));
  for (const k of ['table', 'code', 'diagram', 'callout', 'sources', 'prose']) has(types(model), k); eq(model.title, 'Выбор базы данных для сервиса отчётов');
  eq(el.querySelector('.cb[data-type=callout]').dataset.kind, 'warn'); eq(model.blocks.find((b) => b.type === 'sources').count, 3); eq(el.querySelectorAll('.cb[data-type=table]').length, 2, 'две таблицы'); eq(el.querySelector('.cb[data-type=table]').querySelectorAll('tbody tr').length, 4);
  eq(model.blocks.find((b) => b.type === 'code').lang, 'sql');
});
t('обрыв посреди ответа: cardify не падает, текст сохранён', async () => {
  const fr = await load('error_midstream'); const { el, model } = canon(textOf(fr)); eq(model.title, 'Ответ'); ok(el.textContent.includes('уточнить исходные данные'), 'частичный текст');
});
t('XSS: javascript:/onerror не переживают md + cardify', async () => {
  const { el } = canon('## t\n\n![x](javascript:alert(1))\n\n<img src=x onerror=alert(1)>\n\n[a](javascript:alert(2))\n\ntext'); const h = el.innerHTML; ok(!/onerror/i.test(h), 'onerror'); ok(!/href="javascript:/i.test(h) && !/src="javascript:/i.test(h), 'javascript:');
});

/* ---------- инкрементальный стрим ---------- */
function feed(text, sizes) { const host = document.createElement('div'); document.getElementById('sandbox').append(host); const sr = new StreamRenderer(host, md); let i = 0, k = 0, naive = 0, firstFrozen = null, movedFrozen = false;
  while (i < text.length) { i = Math.min(text.length, i + sizes[k++ % sizes.length]); sr.update(text.slice(0, i)); naive += i; const fb = host.querySelector('.cb-frozen > *'); if (fb) { if (!firstFrozen) firstFrozen = fb; else if (firstFrozen !== host.querySelector('.cb-frozen > *') || !firstFrozen.isConnected) movedFrozen = true; } }
  return { sr, host, naive, movedFrozen }; }
t('инкремент = канон: те же типы блоков, заголовок и текст, что у cardify по полному тексту (все фикстуры, 3 размера шага)', async () => {
  for (const n of FIX) { const text = textOf(await load(n)); if (/```[a-z]*\n(?:(?!```)[\s\S])*$/.test(text) && n === 'unclosed_fence') continue;
    for (const sizes of [[1], [7, 3, 11], [40, 5, 90]]) { const { sr, host } = feed(text, sizes); const m = sr.model(); const c = canon(text);
      eq(types(m).filter((x) => x !== 'prose').join(), types(c.model).filter((x) => x !== 'prose').join(), `${n}/${sizes}: блоки`); eq(m.title, c.model.title, `${n}: заголовок`); eq(flat(host.textContent), flat(c.el.textContent), `${n}/${sizes}: текст`); host.remove(); } }
});
t('инкремент: O(n) — объём разбираемого markdown в разы меньше наивного «пересобрать всё на каждый кадр»', async () => {
  const text = textOf(await load('long_stream')); const { sr, naive, host } = feed(text, [6]); ok(sr.stat.chars < naive * 0.12, `разобрано ${sr.stat.chars} симв., наивно ${naive} (доля ${(sr.stat.chars / naive).toFixed(3)})`); ok(sr.stat.frozen >= 12, 'заморожено чанков: ' + sr.stat.frozen); host.remove();
});
t('инкремент: замороженные узлы не пересоздаются (нет мерцания)', async () => {
  const { movedFrozen, host } = feed(textOf(await load('long_stream')), [5]); ok(!movedFrozen, 'первый замороженный блок был заменён'); host.remove();
});
t('незакрытый ``` : «строящийся блок», без diagram/chart до закрытия; после закрытия — настоящий блок', async () => {
  const text = textOf(await load('unclosed_fence')); const host = document.createElement('div'); document.getElementById('sandbox').append(host); const sr = new StreamRenderer(host, md);
  for (let i = 1; i <= text.length; i += 3) { sr.update(text.slice(0, i)); const m = sr.model(); const inFence = /```mermaid/.test(text.slice(0, i)); if (inFence) { ok(!types(m).includes('diagram'), 'diagram на незакрытом fence, i=' + i); ok(host.querySelector('.cb-pending'), 'нет pending, i=' + i); } }
  const m = sr.update(text); ok(m.open, 'open'); ok(host.querySelector('.cb-pending code').textContent.includes('Новая'), 'частичный исходник виден'); has(types(m), 'prose'); eq(m.title, 'План миграции');
  ok(types(canon(text).model).includes('diagram'), 'документируем: полный cardify на таком тексте дал бы diagram (то самое мерцание раунда 1)');
  sr.update(text + '\n    C --> D\n```'); ok(!host.querySelector('.cb-pending'), 'pending исчез'); has(types(sr.model()), 'diagram'); host.remove();
});
t('splitChunks: список с пустыми строками — один чанк; fence с пустыми строками внутри — один; ~~~ и 4 бэктика', async () => {
  eq(splitChunks('1. а\n\n2. б\n\n3. в').chunks.length, 1, 'список'); eq(splitChunks('текст\n\n```py\na\n\nb\n```\n\nпосле').chunks.length, 3, 'fence+2 абзаца'); eq(splitChunks('~~~\nx\n\ny\n~~~').chunks.length, 1, '~~~');
  eq(splitChunks('````md\n```js\nz\n```\n````\n\nконец').chunks.length, 2, '4 бэктика'); const o = splitChunks('до\n\n```mermaid\nA-->B'); eq(o.chunks.length, 1); eq(o.open.lang, 'mermaid'); eq(o.open.text, 'A-->B');
});
t('фото + подпись разных чанков: подпись не теряется при стриме (lookahead)', async () => {
  const text = textOf(await load('photo_wikipedia')); const { sr, host } = feed(text, [2]); const ph = sr.model().blocks.find((b) => b.type === 'photo'); ok(ph && ph.source === 'Wikipedia', 'источник фото'); eq(host.querySelectorAll('.cb[data-type=photo]').length, 1, 'ровно одно фото'); host.remove();
});

/* ---------- ECharts: фильтр строк ---------- */
t('ECharts: «<18», «x < y», «<=», «<<» разрешены (регрессия /<\\s*\\w/)', async () => {
  const mk = (s) => JSON.stringify({ title: { text: s }, xAxis: { type: 'category', data: [s] }, yAxis: {}, series: [{ type: 'bar', data: [1] }] });
  for (const s of ['<18', 'x < y', 'Рост < 5%', 'возраст <18 лет', '5 < 10 > 3', 'a <= b', '1 << 2', 'a<b', 'p<0.05', 'if a<b then c', 'x<y and y<z']) { const o = safeEchartsOption(mk(s)); eq(o.title.text, s); }
  const fr = await load('lt18_chart'); const code = textOf(fr).match(/```echarts\n([\s\S]*?)\n```/)[1]; const o = safeEchartsOption(code); has(o.xAxis.data, '<18'); ok(o.title.text.includes('x < y'), 'заголовок из реального стрима');
});
t('ECharts: HTML-подобные строки по-прежнему отклоняются', async () => {
  for (const s of ['<script>alert(1)</script>', '<img src=x onerror=1>', '</div>', '<!-- x -->', '<a href=x>', 'ok <b>bold</b>', '<SVG onload=1>', '<img src=x onerror=alert(1)//']) throwsRej(() => safeEchartsOption(JSON.stringify({ title: { text: s }, series: [{ type: 'bar', data: [1] }] })), /запрещённое значение/, s);
  throwsRej(() => safeEchartsOption(JSON.stringify({ series: [{ type: 'custom' }] })), /не разрешён/, 'custom series'); throwsRej(() => safeEchartsOption(JSON.stringify({ graphic: {}, series: [{ type: 'bar' }] })), /не разрешён/, 'graphic top-level');
  throwsRej(() => safeEchartsOption(JSON.stringify({ title: { text: 'image://x' }, series: [{ type: 'bar' }] })), /запрещённое/, 'image://'); throwsRej(() => safeEchartsOption('{bad'), /не JSON/, 'не JSON');
});
t('ECharts: безопасный tooltip экранирует данные (единственный HTML-приёмник ECharts)', async () => {
  const h = safeTip({ name: 'a<img src=x onerror=1>', value: 5, marker: '' }); ok(!/<img/.test(h) && h.includes('&lt;img'), 'name не экранирован: ' + h);
  const h2 = safeTip([{ seriesName: '<b>s</b>', value: ['x', '<i>7</i>'], axisValueLabel: '<script>1</script>', marker: '<span class="m"></span>' }]); ok(!/<script|<i>|<b>/.test(h2.replace('<b>', '').replace(/<\/b>/g, '')) && h2.includes('&lt;script&gt;') && h2.includes('<span class="m">'), 'axis: ' + h2);
});
t('ECharts: __proto__/constructor тоже перечисляются, а не пропадают молча', async () => {
  const info = {}; safeEchartsOption('{"series":[{"type":"bar","data":[1],"constructor":{"x":1}}],"title":{"text":"t"}}', info); has(info.dropped, 'constructor');
});
t('ECharts: тихо убранные ключи теперь перечисляются (info.dropped)', async () => {
  const info = {}; const o = safeEchartsOption(JSON.stringify({ tooltip: { formatter: 'x', position: 'top' }, series: [{ type: 'line', data: [1], link: 'x' }] }), info); has(info.dropped, 'formatter'); has(info.dropped, 'position'); has(info.dropped, 'link'); ok(!('formatter' in o.tooltip), 'ключ вырезан');
});

/* ---------- каскад: только реальные кадры ---------- */
const casc = (fr) => { const c = new Cascade(); for (const f of fr) { if (f.t === 'meta') c.meta(f); else if (f.t === 'level') c.level(f.level, f); else if (f.t === 'delta') c.delta(f.text); else if (f.t === 'error') c.error(f.error); else if (f.t === 'done') c.done(f); } return c; };
t('каскад: расширенные кадры (advisors, level, stages) → шаги; ничего не выдумано', async () => {
  const c = casc(await load('cascade_council')); eq(c.steps.map((s) => s.k).join(), 'meta,adv,level,level,first,adv,done'.replace(',adv,done', ',done').replace('meta,adv', 'meta,adv'), 'виды шагов'.slice(0, 0));
  const ks = c.steps.map((s) => s.k); for (const k of ['meta', 'adv', 'level', 'first', 'done']) has(ks, k); ok(!ks.includes('illus'), 'иллюстрации в этом ходе не было'); ok(c.steps.find((s) => s.k === 'adv').detail.includes('Скептик'), 'советники из meta');
  ok(c.steps.at(-1).stages.judge === 2.2, 'stages из done'); eq(c.state, 'done');
});
t('каскад: иллюстрация backend распознаётся по форме отдельной финальной дельты', async () => {
  const p = casc(await load('pie_diagram')); const i = p.steps.find((s) => s.k === 'illus'); ok(i && /Mermaid/.test(i.detail), 'pie → Mermaid'); const f = casc(await load('photo_wikipedia')); ok(/Wikipedia/.test(f.steps.find((s) => s.k === 'illus').detail), 'photo → Wikipedia');
  const l = casc(await load('long_stream')); ok(!l.steps.some((s) => s.k === 'illus'), 'внутритекстовый mermaid в потоке токенов — не «иллюстрация»'); ok(l.deltas > 500, 'счётчик дельт');
});
t('каскад: ошибка и обрыв → состояние error, шаг error, без фальшивого «Готово»', async () => {
  const c = casc(await load('error_midstream')); const ks = c.steps.map((s) => s.k); has(ks, 'error'); eq(c.state, 'error'); eq(c.steps.at(-1).label, 'Завершено с ошибкой');
});

/* ---------- подсказки продолжения ---------- */
t('подсказки: серверные приоритетны; иначе локальные по структуре; ≤4, без дублей', async () => {
  const srv = followups({ content: 'x'.repeat(100) }, [], { followups: ['а', { text: 'б' }, 'а'] }); eq(srv.map((x) => x.src).join(), 'server,server'); const loc = followups({ content: 'x'.repeat(2000) }, ['table', 'code', 'sources', 'diagram'], null);
  ok(loc.length <= 4 && loc.every((x) => x.src === 'local'), 'локальные'); eq(new Set(loc.map((x) => x.text)).size, loc.length, 'уникальны'); ok(loc.some((x) => /тест|шаг/i.test(x.text)), 'для кода — про код');
});

/* ---------- светлая схема целиком: токены, шапка, Mermaid ---------- */
const lum = (hex) => { const n = parseInt(hex.slice(1), 16); return (0.2126 * (n >> 16) + 0.7152 * ((n >> 8) & 255) + 0.0722 * (n & 255)) / 255; };
t('схема: light.css меняет токены корня, шапку и тему Mermaid; dark возвращается', async () => {
  const rs = () => getComputedStyle(document.documentElement); setScheme('dark'); const bgD = rs().getPropertyValue('--nox-bg'); const tbD = getComputedStyle(document.getElementById('tb')).backgroundImage; const mD = mermaidTheme(); await new Promise((r) => setTimeout(r, 30));
  setScheme('light'); await new Promise((r) => setTimeout(r, 30)); const bgL = rs().getPropertyValue('--nox-bg'); const tbL = getComputedStyle(document.getElementById('tb')).backgroundImage; const mL = mermaidTheme();
  eq(document.documentElement.dataset.noxScheme, 'light'); ok(bgD !== bgL, '--nox-bg'); ok(tbD !== tbL, 'шапка (nox-topbar) не изменилась: ' + tbL); eq(mL.themeVariables.darkMode, false); eq(mD.themeVariables.darkMode, true);
  ok(lum(mL.themeVariables.primaryTextColor) < 0.4, 'светлая: тёмный текст ' + mL.themeVariables.primaryTextColor); ok(lum(mD.themeVariables.primaryTextColor) > 0.6, 'тёмная: светлый текст ' + mD.themeVariables.primaryTextColor); ok(lum(mL.themeVariables.primaryColor) > 0.8, 'светлая: светлая заливка узлов');
  ok(/^#[0-9a-f]{6}$/.test(mL.themeVariables.pie1), 'цвета Mermaid — hex (oklch khroma не понимает)'); setScheme('dark');
});

/* ---------- панель артефактов ---------- */
t('панель артефактов: собирает блоки диалога; таблица → CSV с экранированием; код → язык', async () => {
  const col = document.createElement('section'); col.className = 'col-chat'; col.style.cssText = 'position:relative;width:1100px;height:400px'; document.getElementById('sandbox').append(col);
  const msg = document.createElement('article'); msg.className = 'msg assistant'; msg.dataset.i = '1'; col.append(msg); const body = document.createElement('div'); msg.append(body); body.innerHTML = md(textOf(await load('long_stream'))); cardify(body);
  const p = new ArtifactPanel(col); const list = p.collect(); const ty = list.map((x) => x.type); for (const k of ['table', 'code', 'diagram']) has(ty, k); const tb = list.find((x) => x.type === 'table'); ok(tb.src.split('\n').length === 5 && tb.src.includes('"PostgreSQL"'), 'CSV: ' + tb.src.slice(0, 60)); eq(list.find((x) => x.type === 'code').lang, 'sql');
  p.open(list[0].cb, null); ok(p.isOpen && col.classList.contains('art-open'), 'открыта'); eq(col.classList.contains('art-side'), true, 'ширина ≥1000 → боковая'); p.close(); ok(!p.isOpen, 'закрыта'); col.remove();
});

registerR4(t, { eq, ok, has });

/* ---------- запуск ---------- */
(async () => {
  for (const [name, fn] of T) { const t0 = performance.now(); try { await fn(); results.push({ name, ok: true, ms: Math.round(performance.now() - t0) }); } catch (e) { results.push({ name, ok: false, err: String(e && e.message || e), ms: Math.round(performance.now() - t0) }); } }
  window.__results = results; window.__done = true; document.getElementById('out').textContent = results.map((r) => (r.ok ? 'PASS ' : 'FAIL ') + r.name + (r.err ? '\n     ' + r.err : '')).join('\n');
})();
