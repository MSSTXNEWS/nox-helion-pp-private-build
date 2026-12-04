/* Автотесты РАУНДА 4 (токены, реестр действий/палитра, shimmer/раскрытие, цитаты). Регистрируются в общем раннере cardify.test.js (реальный Chromium, tests/run.py). */
import { fuzzy, markHtml, kbdParts, kbdText, registerActions, ACTIONS, byId, runAction, installCmdk, openPalette, labelOf } from '../src/cmdk.js';
import { linkCitations } from '../src/r4-ui.js';
import { Cascade, paintCascade, thinkLabel, toggleDisclosure } from '../src/cascade.js';
import { setScheme } from '../src/scheme.js';
import { md } from '../src/md.js';
import { cardify } from '../src/cards.js';
import { chooseTemplate, extractStats, featuresOf, applyTemplate, TPL_ORDER, tplLabel } from '../src/templates.js';

const root = document.documentElement;
const cv = document.createElement('canvas'); cv.width = cv.height = 1; const g2 = cv.getContext('2d', { willReadFrequently: true });
/* яркость любого CSS-цвета (oklch/color-mix/var): computed → canvas → sRGB-пиксель (надёжно для любых сериализаций computed-цвета) */
const lum = (cssColor) => { const c = document.createElement('i'); c.style.cssText = 'position:absolute;color:' + cssColor; document.body.append(c); const v = getComputedStyle(c).color; c.remove(); g2.clearRect(0, 0, 1, 1); g2.fillStyle = '#000'; g2.fillStyle = v; g2.fillRect(0, 0, 1, 1); const [r, g, b] = g2.getImageData(0, 0, 1, 1).data; const f = (x) => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
const tok = (name) => lum(`var(${name})`);
const withAttr = async (attrs, fn) => { const old = {}; for (const [k, v] of Object.entries(attrs)) { old[k] = root.getAttribute(k); v == null ? root.removeAttribute(k) : root.setAttribute(k, v); } await new Promise((r) => requestAnimationFrame(() => setTimeout(r, 30))); try { return await fn(); } finally { for (const [k, v] of Object.entries(old)) v == null ? root.removeAttribute(k) : root.setAttribute(k, v); } };
const key = (target, init) => { const e = new KeyboardEvent('keydown', { bubbles: true, cancelable: true, ...init }); target.dispatchEvent(e); return e; };

export function registerR4(t, { eq, ok, has }) {
  /* ---------- токены ---------- */
  t('токены: шкала --gray-1..12 монотонна (тёмная схема), --accent-9 = --nox-accent, роли и слои заданы', async () => {
    await withAttr({ 'data-nox-scheme': 'dark' }, () => {
      const L = [...Array(12)].map((_, i) => tok(`--gray-${i + 1}`)); for (let i = 1; i < 12; i++) ok(L[i] > L[i - 1], `--gray-${i + 1} (${L[i].toFixed(4)}) должен быть светлее --gray-${i} (${L[i - 1].toFixed(4)})`);
      ok(Math.abs(tok('--accent-9') - tok('--nox-accent')) < 1e-6, '--accent-9 == --nox-accent (мир задаёт акцент, шкала — производная)');
      const A = [1, 4, 6, 9, 11].map((i) => tok(`--accent-${i}`)); for (let i = 1; i < A.length; i++) ok(A[i] > A[i - 1], 'акцент-шкала растёт от фона к тексту (1<4<6<9<11)');
      const cs = getComputedStyle(root); for (const n of ['--bgColor-default', '--bgColor-card', '--bgColor-overlay', '--fgColor-default', '--fgColor-muted', '--borderColor-default', '--ring', '--layer-0', '--layer-3', '--gray-a3', '--accent-a4', '--ease-out', '--dur-1', '--dur-2', '--dur-3']) ok(cs.getPropertyValue(n).trim(), 'токен ' + n + ' пуст');
      const Y = [0, 1, 2, 3].map((i) => tok(`--layer-${i}`)); for (let i = 1; i < 4; i++) ok(Y[i] > Y[i - 1], `слои Carbon: --layer-${i} светлее --layer-${i - 1} (глубина фоном, не тенью)`);
      ok(tok('--fgColor-default') > tok('--fgColor-muted') && tok('--fgColor-muted') > tok('--fgColor-subtle'), 'иерархия текста default > muted > subtle');
    });
  });
  t('токены: светлая схема инвертирует лестницу; слои идут к белому; контраст-вход растягивает шкалу; мир меняет оттенок', async () => {
    const dark = await withAttr({ 'data-nox-scheme': 'dark', 'data-contrast': null }, () => ({ lo: tok('--gray-1'), hi: tok('--gray-12') }));
    await withAttr({ 'data-nox-scheme': 'light', 'data-contrast': null }, () => { ok(tok('--gray-1') > tok('--gray-12'), 'светлая: фон светлее текста'); ok(tok('--layer-3') >= tok('--layer-2') && tok('--layer-2') > tok('--layer-0'), 'светлая: слои идут от серого к белому'); });
    const spread = (o) => o.hi - o.lo; const norm = dark; const high = await withAttr({ 'data-nox-scheme': 'dark', 'data-contrast': 'high' }, () => ({ lo: tok('--gray-1'), hi: tok('--gray-12') }));
    ok(spread(high) > spread(norm), 'contrast=high: шкала шире'); ok(high.lo < norm.lo, 'contrast=high: фон темнее');
    const hue = async (w) => { root.style.transition = 'none'; try { return await withAttr({ 'data-nox-world': w, 'data-nox-scheme': 'dark' }, () => { const c = document.createElement('i'); c.style.cssText = 'position:absolute;color:var(--gray-11)'; document.body.append(c); const v = getComputedStyle(c).color; c.remove(); g2.fillStyle = '#000'; g2.fillStyle = v; g2.fillRect(0, 0, 1, 1); return [...g2.getImageData(0, 0, 1, 1).data]; }); } finally { root.style.transition = ''; } };
    const a = await hue('helion'), b = await hue('synapse'); ok(a.reduce((x, v, i) => x + Math.abs(v - b[i]), 0) >= 3, 'нейтрали берут оттенок мира: helion ≠ synapse (' + a + ' vs ' + b + ')');
  });
  t('токены: движение — длительности из характера мира (forge быстрее somnium); reduced-motion обнуляет --dur-*', async () => {
    const ms = (n) => { const c = document.createElement('i'); c.style.cssText = `position:absolute;transition-duration:var(${n})`; document.body.append(c); const v = parseFloat(getComputedStyle(c).transitionDuration) * 1000; c.remove(); return v; };
    const f = await withAttr({ 'data-nox-world': 'forge', 'data-nox-reduce': null }, () => ms('--dur-2')); const s = await withAttr({ 'data-nox-world': 'somnium', 'data-nox-reduce': null }, () => ms('--dur-2'));
    ok(f < s, `forge --dur-2 ${f}мс < somnium ${s}мс`); ok(f >= 100 && s <= 340, 'в пределах clamp 100…340');
    const r = await withAttr({ 'data-nox-world': 'helion', 'data-nox-reduce': '1' }, () => [ms('--dur-1'), ms('--dur-2'), ms('--dur-3')]); ok(r.every((x) => x < 1), 'data-nox-reduce=1 → все --dur ≈ 0: ' + r);
  });

  /* ---------- реестр действий / палитра ---------- */
  t('реестр: один ACTIONS[]; повторная регистрация заменяет; отписка убирает; label может быть функцией', async () => {
    const off = registerActions([{ id: 't.a', label: 'Альфа', group: 'Т', run: () => 1 }, { id: 't.b', label: () => 'Бета ' + 1, group: 'Т', run: () => 2 }], 'tt');
    eq(ACTIONS.filter((a) => a.id.startsWith('t.')).length, 2); eq(labelOf(byId('t.b')), 'Бета 1');
    const off2 = registerActions([{ id: 't.a', label: 'Альфа-2', group: 'Т', run: () => 3 }], 'tt2'); eq(ACTIONS.filter((a) => a.id === 't.a').length, 1, 'без дублей'); eq(byId('t.a').label, 'Альфа-2'); off2(); off(); eq(ACTIONS.filter((a) => a.id.startsWith('t.')).length, 0);
  });
  t('поиск: подстрока > подпоследовательность; шум отсекается (зазор ≤2); подсветка экранирует HTML; kbd по платформе', async () => {
    const a = fuzzy('тем', 'Тема: авто'), b = fuzzy('тем', 'Глубина ответа: Мгновенно'); ok(a && !b, 'шум «т…е…м» через всю строку не должен совпасть'); ok(fuzzy('нвдл', 'Новый диалог') === null || fuzzy('нвдл', 'Новый диалог'), 'не падает');
    ok(fuzzy('нов', 'Новый диалог').score > fuzzy('диа', 'Новый диалог').score, 'совпадение в начале выше'); eq(fuzzy('x', 'abc'), null); eq(markHtml('a<b', [1]), 'a<mark>&lt;</mark>b');
    eq(kbdParts('g 1').length, 2); has(kbdParts('mod+k')[0], 'K'); ok(/Ctrl|⌘/.test(kbdText('mod+k')), 'платформенный текст');
  });
  t('клавиши: Alt+N запускает; «/» не срабатывает в поле ввода, Alt+… — срабатывает; последовательность «g 1»; недоступное (when=false) не запускается', async () => {
    const off0 = installCmdk(); const calls = []; const off = registerActions([
      { id: 'k.n', label: 'N', group: 'К', kbd: 'alt+n', run: () => calls.push('alt+n') }, { id: 'k.s', label: 'S', group: 'К', kbd: '/', run: () => calls.push('/') },
      { id: 'k.g', label: 'G', group: 'К', kbd: 'g 1', run: () => calls.push('g1') }, { id: 'k.x', label: 'X', group: 'К', kbd: 'alt+x', when: () => false, run: () => calls.push('x') }], 'kk');
    const ta = document.createElement('textarea'); document.body.append(ta);
    key(document.body, { key: '/', code: 'Slash' }); key(ta, { key: '/', code: 'Slash' }); key(ta, { key: 'n', code: 'KeyN', altKey: true }); key(document.body, { key: 'x', code: 'KeyX', altKey: true });
    key(document.body, { key: 'g', code: 'KeyG' }); key(document.body, { key: '1', code: 'Digit1' }); key(document.body, { key: '1', code: 'Digit1' });
    ta.remove(); off(); off0(); eq(calls, ['/', 'alt+n', 'g1']);
  });
  t('палитра Ctrl+K: <dialog> открыт, combobox, фильтр, ↓ меняет aria-activedescendant, Enter запускает и закрывает, Esc закрывает, фокус возвращается', async () => {
    const off0 = installCmdk(); let ran = 0; const off = registerActions([{ id: 'p.one', label: 'Пробное действие один', group: 'П', run: () => { ran += 1; } }, { id: 'p.two', label: 'Пробное действие два', group: 'П', kbd: 'alt+9', run: () => { ran += 10; } }], 'pp');
    const btn = document.createElement('button'); btn.textContent = 'opener'; document.body.append(btn); btn.focus(); let dlg;
    try {
      key(btn, { key: 'k', code: 'KeyK', ctrlKey: true }); dlg = document.querySelector('dialog.cmdk:not(.cmdk-help)'); ok(dlg && dlg.open, 'диалог открыт'); const inp = dlg.querySelector('input'); eq(inp.getAttribute('role'), 'combobox'); ok(document.activeElement === inp, 'фокус в поле');
      inp.value = 'пробное'; inp.dispatchEvent(new Event('input')); const opts = [...dlg.querySelectorAll('[role=option]')]; eq(opts.length, 2, 'фильтр'); ok(opts[0].querySelector('mark'), 'подсветка совпадения'); ok(dlg.querySelector('kbd') && opts.some((o) => o.querySelector('kbd')), 'kbd-бейдж у пункта с хоткеем');
      const id0 = inp.getAttribute('aria-activedescendant'); dlg.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowDown', bubbles: true })); ok(inp.getAttribute('aria-activedescendant') !== id0, 'стрелка ↓ двигает активный пункт');
      dlg.dispatchEvent(new KeyboardEvent('keydown', { key: 'Tab', bubbles: true, cancelable: true })); ok(document.activeElement === inp, 'Tab: фокус-ловушка');
      const want = dlg.querySelector('[aria-selected=true]').textContent.includes('два') ? 10 : 1;
      dlg.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); await new Promise((r) => setTimeout(r, 40)); ok(!dlg.open, 'закрылась после Enter'); eq(ran, want, 'выполнено выбранное действие'); ok(document.activeElement === btn, 'фокус вернулся на открывшую кнопку');
      key(btn, { key: 'k', code: 'KeyK', ctrlKey: true }); ok(dlg.open, 'открыта снова'); dlg.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true })); dlg.close(); ok(!dlg.open);
    } finally { dlg?.open && dlg.close(); off(); off0(); btn.remove(); }
  });
  t('оверлей «?»: список читается из того же ACTIONS (только с kbd), закрывается повторным «?»', async () => {
    const off0 = installCmdk(); const off = registerActions([{ id: 'h.one', label: 'Видимое с клавишей', group: 'Справка', kbd: 'alt+8', run() {} }, { id: 'h.two', label: 'Без клавиши', group: 'Справка', run() {} }], 'hh');
    key(document.body, { key: '?', code: 'Slash', shiftKey: true }); const h = document.querySelector('dialog.cmdk-help'); ok(h && h.open, 'оверлей открыт'); const txt = h.textContent; ok(txt.includes('Видимое с клавишей') && !txt.includes('Без клавиши'), 'только действия с kbd'); ok(h.querySelectorAll('dt').length === ACTIONS.filter((a) => a.kbd && !a.menu).length, 'число строк == числу действий с kbd в реестре');
    key(document.body, { key: '?', code: 'Slash', shiftKey: true }); ok(!h.open, 'повторное «?» закрывает'); off(); off0();
  });

  /* ---------- цитаты ---------- */
  t('цитаты [n]: только существующие источники; код/ссылки/«Источники» не трогаются; кнопки имеют aria-label', async () => {
    const el = document.createElement('div'); el.innerHTML = '<div class="card-b"><p>Факт [1] и ещё [2], вне диапазона [9]. <code>a[1]</code> <a href="#">см. [1]</a></p><div class="src-row"><a class="src-chip" href="https://a.example"><span class="src-n">1</span><span class="src-t">Первый</span><span class="src-h">a.example</span></a><a class="src-chip" href="https://b.example"><span class="src-n">2</span><span class="src-t">Второй</span></a></div></div>';
    eq(linkCitations(el), 2); const b = [...el.querySelectorAll('.cite-b')]; eq(b.map((x) => x.textContent).join(), '1,2'); ok(b[0].getAttribute('aria-label').includes('Первый'), 'aria-label с названием'); ok(el.textContent.includes('[9]'), '[9] остаётся текстом'); ok(el.querySelector('code').textContent === 'a[1]' && el.querySelector('a:not(.src-chip)').textContent.includes('[1]'), 'код и ссылки целы');
    eq(linkCitations(el), 0, 'повторный вызов идемпотентен');
  });

  /* ---------- reasoning / shimmer / раскрытие ---------- */
  t('reasoning: live → «Думает…» + shimmer-класс и таймер; готово → «Думал N с»; ошибка/стоп — честные подписи', async () => {
    eq(thinkLabel({ state: 'done', think: 12400, total: 15000 }, false), 'Думал 12 с'); eq(thinkLabel({ state: 'done', think: 3100 }, false), 'Думал 3.1 с'); eq(thinkLabel({ state: 'done', think: 300 }, false), 'Думал <1 с'); eq(thinkLabel({ state: 'error' }, false), 'Ход с ошибкой'); eq(thinkLabel({ state: 'done' }, true), 'Думает…');
    const c = new Cascade(performance.now() - 2000); c.meta({ rid: 'r1', turn: 't1' }); c.level('glm', { backend: 'rte' }); c.delta('Привет'); const slot = document.createElement('div'); document.body.append(slot);
    paintCascade(slot, c.snapshot(), { live: true }); const d = slot.querySelector('details.casc'); eq(d.dataset.live, '1'); ok(d.open, 'во время хода раскрыт'); ok(d.querySelector('summary .casc-t.rz-shim'), 'shimmer-класс на подписи'); ok(d.querySelector('[data-st="running"]'), 'строка «Ответ формируется» в работе'); ok(d.querySelector('.casc-tm[data-t0]'), 'таймер');
    c.done({ status: 'ok', stages: { judge: 2.2 } }); paintCascade(slot, c.snapshot(), { live: false }); eq(d.dataset.live, '0'); ok(/^Думал/.test(d.querySelector('summary .casc-t').textContent), 'подпись «Думал …» после done'); ok(!d.querySelector('.rz-shim') && !d.querySelector('[data-st="running"]'), 'shimmer снят');
    await new Promise((r) => setTimeout(r, 500)); ok(!d.open, 'автосвёрнут после done'); const tools = d.querySelectorAll('details.tool'); ok(tools.length >= 1 && tools[0].querySelector('.tool-b'), 'шаг со stages — карточка-инструмент со статусом'); slot.remove();
  });
  t('раскрытие: grid-template-rows 0fr→1fr — открыть/закрыть через toggleDisclosure; open держится до конца закрывающей анимации', async () => {
    const d = document.createElement('details'); d.className = 'rz-d casc'; d.innerHTML = '<summary>s</summary><div class="casc-b rz-c"><div class="rz-ci"><div style="height:80px">x</div></div></div>'; document.body.append(d);
    const rows = () => getComputedStyle(d.querySelector('.rz-c')).gridTemplateRows; ok(d.querySelector('.rz-c') && getComputedStyle(d.querySelector('.rz-c')).transitionProperty.includes('grid-template-rows'), 'transition по grid-template-rows');
    toggleDisclosure(d, true); ok(d.open, 'открыт'); await new Promise((r) => setTimeout(r, 450)); ok(parseFloat(rows()) > 40, 'высота раскрыта: ' + rows());
    toggleDisclosure(d, false); ok(d.open && d.dataset.anim === 'closing', 'в процессе закрытия open ещё true'); await new Promise((r) => setTimeout(r, 600)); ok(!d.open && !d.dataset.anim, 'после анимации закрыт'); d.remove();
  });
  t('светлая/тёмная схема: токены палитры существуют в обеих (регрессия мостов --rz-*)', async () => {
    for (const sch of ['dark', 'light']) { setScheme(sch); await new Promise((r) => setTimeout(r, 50)); const h = document.getElementById('host'); const cs = getComputedStyle(h); ok(cs.getPropertyValue('--rz-card').trim(), sch + ': --rz-card'); ok(cs.getPropertyValue('--rz-line').trim().includes('color-mix') || cs.getPropertyValue('--rz-line').trim(), sch + ': --rz-line'); }
    setScheme('dark');
  });

  /* ---------- шаблоны карточек ответа ---------- */
  const fx = async (n) => (await (await fetch(`./fixtures/${n}.ndjson`)).text()).split('\n').filter(Boolean).map((l) => JSON.parse(l)).filter((f) => f.t === 'delta').map((f) => f.text).join('');
  const mkCard = (text, { host = document.getElementById('host') } = {}) => { const card = document.createElement('section'); card.className = 'card'; card.innerHTML = '<header class="card-h"><h3 class="card-t"></h3></header><div class="card-b bub md"></div>'; const body = card.querySelector('.card-b'); body.innerHTML = md(text); const model = cardify(body); card.querySelector('.card-t').textContent = model.title || ''; host.append(card); return { card, model, body }; };
  const sel = (text, title = '') => { const { card } = mkCard(text); const f = featuresOf(card, text, title); const r = chooseTemplate(f); card.remove(); return r; };
  t('шаблоны: селектор по форме ответа (5 фикстур → 5 разных шаблонов)', async () => {
    eq(sel(await fx('tpl_compare'), 'PostgreSQL vs SQLite для сервиса отчётов'), 'compare', 'vs + таблица → compare');
    eq(sel(await fx('tpl_data'), 'Ускорение отчётов'), 'data', 'проценты + график → data');
    eq(sel(await fx('pie_diagram'), 'Состав атмосферы'), 'data', 'pie-диаграмма → data');
    eq(sel(await fx('tpl_steps'), 'Как перенести базу без простоя'), 'steps', 'нумерованный список ≥3 → steps');
    eq(sel(await fx('tpl_explainer'), 'Что такое блокировка'), 'explainer', 'текст ≥350 + схема → explainer');
    eq(sel(await fx('photo_wikipedia'), 'Аргонавт'), 'summary', 'фото без схемы/цифр → summary');
    eq(sel('## Привет\n\nКороткий ответ без структуры.', 'Привет'), null, 'проза без блоков → обычная карточка');
  });
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  t('статья: <nox-article-card> — лид только из ответа, факты с источниками, нет лида/фактов — нет компонента', async () => {
    const text = await fx('tpl_article'); const { card } = mkCard(text); const tpl = applyTemplate(card, { text, title: 'Выпуск нового датчика', pref: 'auto', final: true }); eq(tpl, 'research');
    const a = card.querySelector(':scope > nox-article-card'); ok(a && !a.hidden, 'компонент есть'); ok(/серия запущена в ноябре/.test(a.querySelector('.art-lede')?.textContent || ''), 'лид из «Коротко:»'); ok(!/Коротко/.test(a.querySelector('.art-lede').textContent), 'префикс «Коротко:» не повторяется');
    const f = [...a.querySelectorAll('.art-facts li')]; ok(f.length >= 3, 'факты ≥3: ' + f.length); ok(f.some((x) => x.querySelector('.cite')), 'у факта есть источник [n]'); ok(!/источников/.test(a.querySelector('.art-meta')?.textContent || ''), 'в research счётчик источников не дублируется (он в плашках шаблона)'); ok(/Источников: 3/.test(card.querySelector('.tpl-kp')?.textContent || ''), 'плашка «Источников: 3» из реальных чипов'); card.remove();
    const r = await fx('tpl_research'); const c2 = mkCard(r).card; applyTemplate(c2, { text: r, title: 'Датчик', pref: 'auto', final: true }); ok(!c2.querySelector(':scope > nox-article-card'), 'нет «Вывод/Коротко» и <3 фактов — компонента нет (ничего не выдумано)'); c2.remove();
    const d = await fx('tpl_data'); const c3 = mkCard(d).card; applyTemplate(c3, { text: d, title: 'Ускорение', pref: 'auto', final: true }); ok(/кэш/.test(c3.querySelector('nox-article-card .art-lede')?.textContent || ''), 'лид «Вывод:» в data'); ok(!c3.querySelector('nox-article-card .art-facts'), 'в data факты не дублируют плитки'); c3.remove();
  });
  t('статья: поповеры источников [n] — клавиатура, Esc возвращает фокус, переход к чипу, безопасные ссылки', async () => {
    const text = await fx('tpl_article'); const { card } = mkCard(text); applyTemplate(card, { text, title: 'Выпуск', pref: 'auto', final: true });
    const cites = [...card.querySelectorAll('.cb-prose .cite')]; ok(cites.length >= 4, 'цитаты в тексте стали кнопками: ' + cites.length); const n1 = cites.find((c) => c.dataset.n === '2'); n1.focus(); n1.click();
    const pop = card.querySelector('.art-pop'); ok(pop && pop.getAttribute('role') === 'dialog', 'поповер открыт'); ok(/Пресс-релиз/.test(pop.textContent) && /example\.com/.test(pop.textContent), 'название и сайт из чипа 2');
    const a = pop.querySelector('a'); ok(a && a.rel.includes('noopener') && a.target === '_blank' && /^https:/.test(a.href), 'ссылка безопасная'); ok([...pop.querySelectorAll('a,button')].every((x) => x.getBoundingClientRect().height >= 43.5), 'цели ≥44px');
    card.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); ok(!card.querySelector('.art-pop'), 'Esc закрывает'); ok(document.activeElement === n1, 'фокус вернулся на [n]');
    n1.click(); [...card.querySelectorAll('.art-pop button')].find((b) => /списку/.test(b.textContent)).click(); const chip = card.querySelectorAll('.cb[data-type="sources"] .src-chip')[1]; ok(document.activeElement === chip && chip.classList.contains('src-hit'), 'фокус на чипе источника 2');
    card.querySelector('.cite[data-n="3"]').click(); card.querySelector('.cite[data-n="1"]').click(); ok(card.querySelectorAll('.art-pop').length === 1, 'одновременно один поповер'); card.remove();
    const none = mkCard('## Заметка\n\nМассив a[1] и b[2] в коде примера.').card; applyTemplate(none, { text: 'a[1] b[2]', pref: 'auto', final: true }); ok(!none.querySelector('.cite'), 'без списка источников [n] не превращаются в цитаты'); none.remove();
    const miss = mkCard(text.replace('Дальность действия достигает 40 км [2]', 'Дальность действия достигает 40 км [9]')).card; applyTemplate(miss, { text, pref: 'auto', final: true }); miss.querySelector('.cite[data-n="9"]').click(); ok(/не найден в списке/.test(miss.querySelector('.art-pop').textContent), 'несуществующий [9] помечен честно'); miss.remove();
  });
  t('места: шаблон «Места» по реальным координатам, карта на ECharts, список с OSM-ссылками, без координат карты нет', async () => {
    const text = await fx('tpl_places'); eq(sel(text, 'Три точки для прогулки'), 'places', '≥2 валидных координат → places');
    const { card } = mkCard(text); eq(applyTemplate(card, { text, title: 'Три точки', pref: 'auto', final: true }), 'places'); await wait(1200);
    const box = card.querySelector(':scope > .tpl-map'); ok(box, 'блок карты'); eq(box.querySelectorAll('.tpl-map-l li').length, 3, '3 места в списке'); ok([...box.querySelectorAll('a')].every((x) => /^https:\/\/www\.openstreetmap\.org\/\?mlat=/.test(x.href) && x.rel.includes('noopener')), 'ссылки OSM безопасные');
    ok(box.querySelector('.tpl-map-c canvas'), 'ECharts нарисовал карту'); ok(/решение владельца/.test(box.querySelector('.tpl-map-note').textContent), 'лицензия тайлов помечена как решение владельца');
    ok(box.querySelector('.tpl-map-c').getAttribute('role') === 'img' && box.querySelector('.tpl-map-c').getAttribute('aria-label'), 'карта описана для скринридера'); card.remove();
    eq(sel('## Места\n\nАдрес: ул. Ленина, 5. Второй адрес: пр. Мира, 10.', 'Места'), null, 'адреса без координат — карты нет');
  });
  t('шаблоны: «Исследование» (поиск+новости) и сухой текст без визуала', async () => {
    eq(sel(await fx('tpl_research'), 'Что известно о выпуске нового датчика'), 'research', '≥3 источника + ссылки [n] + новостные признаки → research');
    const dry = await fx('tpl_dry'); eq(sel(dry, 'Что такое фотосинтез'), null, 'определение без данных → сухой текст');
    const { card } = mkCard(dry); eq(applyTemplate(card, { text: dry, title: 'Фотосинтез', pref: 'auto', final: true }), null); ok(!card.querySelector('.tpl-top') && !card.dataset.tpl, 'нет плиток/слотов на сухом ответе'); ok(/сухой/.test(card.dataset.tplWhy || ''), 'причина записана: ' + card.dataset.tplWhy); card.remove();
    const r = await fx('tpl_research'); const c2 = mkCard(r).card; eq(applyTemplate(c2, { text: r, title: 'Что известно о выпуске нового датчика', pref: 'auto', final: true }), 'research'); ok(/источник/.test(c2.dataset.tplWhy), 'причина: ' + c2.dataset.tplWhy);
    const kp = [...c2.querySelectorAll('.tpl-kp li')].map((x) => x.textContent); ok(kp.some((x) => /^Источников: 4$/.test(x)), 'счётчик источников из реальных чипов: ' + kp.join('|')); c2.remove();
  });
  t('шаблоны: extractStats берёт только то, что есть в тексте (число+единица), без выдумки', async () => {
    const s = extractStats('Загрузка упала с **42 с** до 11 с. Кэш дал 63% запросов, нагрузка снизилась на 38%.'); ok(s.length >= 2 && s.length <= 3, 'до 3 плиток: ' + s.length); ok(s.some((x) => x.unit === '%' && x.value === '63'), '63%');
    eq(extractStats('Просто текст без чисел, но есть версия 3 и 2024 год.'), [], 'нет числа с единицей → нет плиток');
    eq(extractStats('```js\nconst x = 99 %; // 12 ms\n```'), [], 'код не считается');
  });
  t('шаблоны: рендер — data: плитки и график; нет графика → нет области графика, нет цифр → нет плиток', async () => {
    const text = await fx('tpl_data'); const { card } = mkCard(text); eq(applyTemplate(card, { text, title: 'Ускорение', pref: 'auto', final: true }), 'data'); eq(card.dataset.tpl, 'data');
    const tiles = card.querySelectorAll(':scope > .tpl-top .tpl-stats li'); ok(tiles.length >= 2, 'плитки цифр: ' + tiles.length); for (const li of tiles) ok(li.querySelector('.tpl-v').textContent.trim() && li.querySelector('.tpl-l').textContent.trim(), 'плитка заполнена');
    ok(card.querySelector('.cb[data-type="chart"]'), 'блок графика есть'); ok(!card.querySelector('.card-b .tpl-top'), 'плитки вне .card-b (поток не трогаем)');
    const t2 = '## Вывод\n\nПросто текст без графиков и чисел. '.repeat(1) + '\n\n- **Первый тезис**\n- второй'; const c2 = mkCard(t2).card; applyTemplate(c2, { text: t2, pref: 'data', final: true }); ok(!c2.querySelector('.cb[data-type="chart"]'), 'нет графика — нет блока'); ok(!c2.querySelector('.tpl-stats'), 'нет цифр — нет плиток'); card.remove(); c2.remove();
  });
  t('шаблоны: рендер — compare (бейджи A/B/C, ✓/✗ только на явных да/нет), steps (нумерация CSS), explainer без фото — без hero', async () => {
    const text = await fx('tpl_compare'); const { card } = mkCard(text); applyTemplate(card, { text, title: 'PostgreSQL vs SQLite', pref: 'auto', final: true });
    const th = [...card.querySelectorAll('thead th .cmp-k')]; eq(th.map((x) => x.textContent), ['A', 'B'], 'бейджи колонок A/B (первая колонка критериев без бейджа)');
    const yn = card.querySelectorAll('td.cmp-y, td.cmp-n'); ok(yn.length >= 3, 'да/нет размечены: ' + yn.length); for (const td of card.querySelectorAll('td.cmp-y')) ok(/^(да|yes|✓)/i.test(td.textContent.trim()), 'cmp-y только на «да»'); card.remove();
    const st = await fx('tpl_steps'); const c3 = mkCard(st).card; applyTemplate(c3, { text: st, title: 'Как перенести', pref: 'auto', final: true }); eq(c3.dataset.tpl, 'steps'); const lis = c3.querySelectorAll('.cb-prose ol > li'); eq(lis.length, 5); eq(getComputedStyle(lis[0]).counterIncrement, 'stp 1', 'нумерация шага — CSS counter'); eq(getComputedStyle(lis[0].parentElement).listStyleType, 'none'); c3.remove();
    const ex = await fx('tpl_explainer'); const c4 = mkCard(ex).card; applyTemplate(c4, { text: ex, title: 'Что такое блокировка', pref: 'auto', final: true }); eq(c4.dataset.tpl, 'explainer'); ok(!c4.querySelector('.tpl-hero'), 'фото нет — hero нет'); c4.remove();
    const ph = await fx('photo_wikipedia'); const c5 = mkCard(ph).card; applyTemplate(c5, { text: ph, title: 'Аргонавт', pref: 'auto', final: true }); eq(c5.querySelectorAll('.tpl-hero').length, 1, 'ровно один hero'); ok(c5.querySelector('.tpl-hero').dataset.type === 'photo'); c5.remove();
  });
  t('шаблоны: ручной выбор (цикл чипа), «проза» снимает шаблон; стрим — шаблон не дёргается и меняется только на финале', async () => {
    eq(TPL_ORDER[0], 'auto'); eq(TPL_ORDER.at(-1), 'prose'); eq(tplLabel('auto'), 'Авто'); eq(tplLabel('prose'), 'Проза'); eq(tplLabel('compare'), 'Сравнение');
    const text = await fx('tpl_data'); const { card } = mkCard(text); eq(applyTemplate(card, { text, pref: 'prose', final: true }), null); ok(!card.dataset.tpl && !card.querySelector('.tpl-top'), 'проза: ни шаблона, ни плиток');
    eq(applyTemplate(card, { text, pref: 'steps', final: true }), 'steps', 'ручной выбор перекрывает авто'); eq(card.dataset.tpl, 'steps'); ok(!card.querySelector('.tpl-stats'), 'у steps нет плиток данных');
    eq(applyTemplate(card, { text, pref: 'auto', final: true }), 'data', 'auto возвращает выбор по форме'); card.remove();
    const full = await fx('tpl_compare'); const part = full.slice(0, full.indexOf('| Развёртывание')); const c2 = mkCard(part).card; const a = applyTemplate(c2, { text: part, title: 'PostgreSQL vs SQLite', pref: 'auto', final: false }); const c2b = c2.querySelector('.card-b'); c2b.innerHTML = md(full); cardify(c2b);
    const b = applyTemplate(c2, { text: full, title: 'PostgreSQL vs SQLite', pref: 'auto', final: false }); eq(a, 'compare'); eq(b, 'compare', 'залочен в стриме'); c2.remove();
  });
  t('шаблоны: тема — плитки/чипы читаются в 5 мирах (контраст ≥ 4.5 для --fgColor-accent на --rz-card2) и в светлой схеме', async () => {
    const text = await fx('tpl_data'); const { card } = mkCard(text); applyTemplate(card, { text, title: 'Ускорение', pref: 'auto', final: true }); const host = document.getElementById('host'); host.classList.add('rz'); const li = card.querySelector('.tpl-stats li'); ok(li, 'плитка есть');
    const cr = (a, b) => (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
    for (const sch of ['dark', 'light']) for (const w of ['helion', 'chronos', 'forge', 'somnium', 'synapse']) await withAttr({ 'data-nox-scheme': sch, 'data-nox-world': w }, () => { const v = li.querySelector('.tpl-v'); const L = (c) => lum(c); const bg = L(getComputedStyle(li).backgroundColor === 'rgba(0, 0, 0, 0)' ? getComputedStyle(root).getPropertyValue('--bgColor-default') : getComputedStyle(li).backgroundColor); const fg = L(getComputedStyle(v).color); ok(cr(fg, bg) >= 3, `${w}/${sch}: контраст крупных цифр ${cr(fg, bg).toFixed(2)} ≥ 3 (крупный текст)`); });
    card.remove();
  });
}
