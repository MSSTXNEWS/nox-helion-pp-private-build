/* NOX · §13 роли ROLE-NEW-01…09. Локально — правила и расчёты (не ИИ, так и подписано); серверное исполнение роли — честный HOLD. */
import { ndb, esc, all, put, uid, head, holdBox, chip, crud, toast, copy, lsGet, lsSet, download, stat, dayKey } from './kit.js';
import { call } from '../api.js';
const FR = (r, body, hold) => `<div class="page nx">${head(r, chip('роль', ''))}${body}${holdBox(hold)}<p class="dim nx-src">Серверное исполнение роли: <nox-state src="/v7/health"></nox-state> — без подтверждённого эндпоинта роли кнопка «выполнить» не появляется, результатов ИИ здесь нет.</p></div>`;
const words = (t) => (String(t).toLowerCase().match(/[a-zа-яё0-9-]+/gi) || []);
const sentences = (t) => String(t).split(/(?<=[.!?…])\s+|\n+/).map((s) => s.trim()).filter(Boolean);
const syl = (w) => Math.max(1, (w.match(/[аеёиоуыэюяaeiouy]/gi) || []).length);

/* ---- ROLE-NEW-01 Стратег: SWOT + TOWS + три хода ---- */
export function strategist(el, r, ctx) {
  const S = lsGet('nx13.swot', { S: '', W: '', O: '', T: '', goal: '', moves: ['', '', ''] }), sv = () => lsSet('nx13.swot', S);
  const q = [['S', 'Сильные стороны'], ['W', 'Слабые стороны'], ['O', 'Возможности'], ['T', 'Угрозы']];
  el.innerHTML = FR(r, `<div class="nx-f"><label for="sg">Цель / ситуация</label><input id="sg" class="nx-in" value="${esc(S.goal)}"></div><div class="nx-swot">${q.map(([k, n]) => `<section class="panel"><h3>${n}</h3><textarea class="nx-in" rows="5" data-sw="${k}" aria-label="${n}" placeholder="по строке на пункт">${esc(S[k])}</textarea></section>`).join('')}</div>
    <section class="panel"><h3>Пересечения (TOWS)</h3><div id="tows"></div></section><section class="panel"><h3>Три хода</h3>${S.moves.map((m, i) => `<div class="nx-f"><label for="mv${i}">Ход ${i + 1}</label><input id="mv${i}" class="nx-in" data-mv="${i}" value="${esc(m)}"></div>`).join('')}</section><div class="nx-row"><button class="nx-b p" id="bf">Копировать бриф</button><button class="nx-b" id="bd">Скачать .md</button></div>`, 'серверное исполнение роли «Стратег» (C01/HF07) и ИИ-варианты ходов — не подключены');
  const L = (k) => String(S[k] || '').split('\n').map((x) => x.trim()).filter(Boolean);
  const tows = () => { const pairs = [['SO', 'S', 'O', 'Использовать силу ради возможности'], ['WO', 'W', 'O', 'Закрыть слабость, чтобы взять возможность'], ['ST', 'S', 'T', 'Силой нейтрализовать угрозу'], ['WT', 'W', 'T', 'Защита: слабость × угроза']]; el.querySelector('#tows').innerHTML = pairs.map(([n, a, b, d]) => `<p><b>${n}</b> · ${d}: ${L(a).length && L(b).length ? `${L(a).length}×${L(b).length} = ${L(a).length * L(b).length} сочетаний — выберите одно и запишите ход` : '<span class="dim">заполните обе клетки</span>'}</p>`).join(''); };
  const md = () => `# Стратегический бриф ${dayKey()}\n\n**Цель:** ${S.goal}\n\n${q.map(([k, n]) => `## ${n}\n${L(k).map((x) => '- ' + x).join('\n')}`).join('\n\n')}\n\n## Три хода\n${S.moves.map((m, i) => `${i + 1}. ${m}`).join('\n')}\n`;
  tows();
  ctx.on(el, 'input', (e) => { const t = e.target; if (t.dataset.sw) S[t.dataset.sw] = t.value; else if (t.dataset.mv != null) S.moves[+t.dataset.mv] = t.value; else if (t.id === 'sg') S.goal = t.value; else return; sv(); tows(); });
  ctx.on(el.querySelector('#bf'), 'click', async () => toast((await copy(md())) ? 'Бриф скопирован' : 'Не удалось'));
  ctx.on(el.querySelector('#bd'), 'click', () => download('strategy-brief.md', md(), 'text/markdown'));
}

/* ---- ROLE-NEW-02 Критик-оппонент ---- */
const RULES = [
  [/\b(всегда|никогда|все|всё|никто|ничто|абсолютно|безусловно|очевидно|несомненно|любой|каждый)\b/gi, 'абсолютизм', 'Какие случаи — исключения? Достаточно ли одного контрпримера, чтобы утверждение рухнуло?'],
  [/\b(эксперты|учёные|исследования|статистика|все знают|известно, что|говорят)\b/gi, 'ссылка без источника', 'Кто именно, где опубликовано, можно ли проверить?'],
  [/\b(поэтому|следовательно|значит|в результате|из-за этого)\b/gi, 'причинность', 'Это причина или совпадение? Что ещё могло дать тот же результат?'],
  [/\b(либо|или)\b[^.]{0,60}\b(либо|или)\b/gi, 'ложная дилемма', 'Есть ли третий вариант, кроме двух названных?'],
  [/\b\d+([.,]\d+)?\s?(%|процент|раз|млн|млрд|тыс)/gi, 'число', 'Откуда цифра, на какой выборке, за какой период, с чем сравнивается?'],
  [/\b(лучший|самый|уникальный|революционный|идеальный)\b/gi, 'превосходная степень', 'По какому критерию и относительно кого?']
];
export function critic(el, r, ctx) {
  el.innerHTML = FR(r, `<div class="nx-f"><label for="ct">Текст или тезис для проверки</label><textarea id="ct" class="nx-in" rows="7" placeholder="Вставьте утверждение, письмо, план…">${esc(lsGet('nx13.critic', ''))}</textarea></div><div id="cr"></div>
    <section class="panel"><h3>Пре-мортем: «через год это провалилось — почему?»</h3>${[0, 1, 2].map((i) => `<div class="nx-f"><label for="pm${i}">Причина ${i + 1}</label><input id="pm${i}" class="nx-in" data-pm="${i}" value="${esc((lsGet('nx13.pm', ['', '', '']))[i])}"></div>`).join('')}</section>`, 'глубокая критика смысла (ИИ-оппонент) — серверное; здесь только правила по тексту, они не понимают смысл');
  const run = () => { const t = el.querySelector('#ct').value; lsSet('nx13.critic', t); const hits = []; let html = esc(t);
    RULES.forEach(([re, name, q]) => { const m = t.match(re) || []; if (m.length) hits.push([name, [...new Set(m.map((x) => x.toLowerCase()))].slice(0, 6), q]); });
    RULES.forEach(([re], i) => { html = html.replace(new RegExp(re.source, re.flags), (x) => `<mark class="nx-m${i}">${x}</mark>`); });
    el.querySelector('#cr').innerHTML = t.trim() ? `<section class="panel nx-md"><h3>Подсветка</h3><p style="white-space:pre-wrap">${html}</p></section>${hits.length ? `<section class="panel"><h3>Вопросы оппонента (${hits.length})</h3>${hits.map(([n, m, q]) => `<p><b>${n}</b> <span class="dim">${esc(m.join(', '))}</span><br>${q}</p>`).join('')}</section>` : '<p class="dim">Правила ничего не нашли — это не значит, что текст верен.</p>'}` : ''; };
  ctx.on(el.querySelector('#ct'), 'input', run); ctx.on(el, 'input', (e) => { if (e.target.dataset.pm != null) { const a = lsGet('nx13.pm', ['', '', '']); a[+e.target.dataset.pm] = e.target.value; lsSet('nx13.pm', a); } }); run();
}

/* ---- ROLE-NEW-03 Фактчекер ---- */
export function factcheck(el, r, ctx) {
  el.innerHTML = FR(r, `<div class="nx-f"><label for="fx">Текст</label><textarea id="fx" class="nx-in" rows="6"></textarea></div><div class="nx-row"><button class="nx-b p" id="fe">Выделить утверждения</button><button class="nx-b" id="fcsv">Экспорт .md</button></div><div id="fl"></div>`, 'автоматическая сверка с источниками — сервер (specialist factcheck, CAN-ROLE-029); статусы здесь ставите вы вручную');
  const ST = ['не проверено', 'подтверждено', 'опровергнуто', 'нужен источник']; let rows = lsGet('nx13.fact', []);
  const draw = () => { const c = ST.map((s) => rows.filter((x) => x.s === s).length); el.querySelector('#fl').innerHTML = rows.length ? `<div class="nx-stats">${ST.map((s, i) => stat(s, c[i])).join('')}</div>${rows.map((x, i) => `<article class="panel nx-item"><p>${esc(x.t)}</p><div class="nx-fg"><div class="nx-f"><label for="s${i}">Статус</label><select id="s${i}" class="nx-in" data-fs="${i}">${ST.map((s) => `<option ${s === x.s ? 'selected' : ''}>${s}</option>`).join('')}</select></div><div class="nx-f"><label for="u${i}">Источник (ссылка)</label><input id="u${i}" class="nx-in" data-fu="${i}" value="${esc(x.u || '')}" placeholder="https://…"></div></div></article>`).join('')}` : '<p class="dim">Нет утверждений. Вставьте текст и нажмите «Выделить».</p>'; };
  ctx.on(el.querySelector('#fe'), 'click', () => { const found = sentences(el.querySelector('#fx').value).filter((s) => /\d|«[^»]+»|"[^"]+"|\b[А-ЯЁA-Z][а-яёa-z]+\s+[А-ЯЁA-Z][а-яёa-z]+/.test(s) || /\b(в \d{4}|впервые|рекорд|первый|крупнейший)\b/i.test(s)); rows = found.map((t) => ({ t, s: ST[0], u: '' })); lsSet('nx13.fact', rows); draw(); if (!found.length) toast('Проверяемых утверждений не найдено'); });
  ctx.on(el, 'change', (e) => { const t = e.target; if (t.dataset.fs != null) rows[+t.dataset.fs].s = t.value; else if (t.dataset.fu != null) rows[+t.dataset.fu].u = t.value; else return; lsSet('nx13.fact', rows); draw(); });
  ctx.on(el.querySelector('#fcsv'), 'click', () => download('factcheck.md', rows.map((x) => `- [${x.s}] ${x.t}${x.u ? ' — ' + x.u : ''}`).join('\n') || 'пусто', 'text/markdown'));
  draw();
}

/* ---- ROLE-NEW-04 Редактор стиля ---- */
const BUREAU = ['является', 'осуществлять', 'осуществляется', 'данный', 'в целях', 'на основании', 'производить', 'в рамках', 'путём', 'ввиду того что', 'в связи с тем что', 'имеет место', 'оказывать влияние'];
const WATER = ['очень', 'вообще', 'просто', 'как бы', 'в принципе', 'на самом деле', 'довольно', 'достаточно', 'своего рода', 'так сказать', 'по сути', 'в целом'];
export function style(el, r, ctx) {
  el.innerHTML = FR(r, `<div class="nx-f"><label for="st">Текст</label><textarea id="st" class="nx-in" rows="9">${esc(lsGet('nx13.style', ''))}</textarea></div><div id="sr"></div>`, 'ИИ-переписывание в выбранном стиле — серверное; здесь измерения и подсветка по правилам');
  const run = () => { const t = el.querySelector('#st').value; lsSet('nx13.style', t); const W = words(t), S = sentences(t); if (!W.length) { el.querySelector('#sr').innerHTML = ''; return; }
    const asl = W.length / Math.max(1, S.length), asw = W.reduce((s, w) => s + syl(w), 0) / W.length, fl = 206.835 - 1.3 * asl - 60.1 * asw; const lvl = fl > 80 ? 'очень легко' : fl > 60 ? 'легко' : fl > 40 ? 'средне' : fl > 20 ? 'трудно' : 'очень трудно';
    const long = S.filter((s) => words(s).length > 25), low = t.toLowerCase(), find = (L) => L.map((x) => [x, (low.match(new RegExp(x.replace(/ /g, '\\s'), 'g')) || []).length]).filter((x) => x[1]);
    const freq = {}; W.filter((w) => w.length > 4).forEach((w) => { const k = w.slice(0, 5); (freq[k] ||= { n: 0, w }).n++; }); const rep = Object.values(freq).filter((x) => x.n >= 4).sort((a, b) => b.n - a.n).slice(0, 6);
    el.querySelector('#sr').innerHTML = `<div class="nx-stats">${stat('Слов', W.length)}${stat('Предложений', S.length)}${stat('Слов в предложении', asl.toFixed(1))}${stat('Читаемость (Оборнева)', fl.toFixed(0), lvl)}</div>
      ${long.length ? `<section class="panel"><h3>Длинные предложения (&gt;25 слов): ${long.length}</h3>${long.slice(0, 4).map((s) => `<p class="dim">${esc(s.slice(0, 200))}${s.length > 200 ? '…' : ''}</p>`).join('')}</section>` : ''}
      <section class="panel"><h3>Канцелярит и вода</h3><p>${[...find(BUREAU), ...find(WATER)].map(([w, n]) => chip(w + ' ×' + n, 'warn')).join(' ') || '<span class="dim">не найдено</span>'}</p></section>
      <section class="panel"><h3>Частые повторы</h3><p>${rep.map((x) => chip(x.w + ' ×' + x.n)).join(' ') || '<span class="dim">нет</span>'}</p></section>`; };
  ctx.on(el.querySelector('#st'), 'input', run); run();
}

/* ---- ROLE-NEW-05 Коуч: GROW ---- */
export function coach(el, r, ctx) {
  const STEPS = [['G', 'Цель (Goal)', ['Чего я хочу достичь?', 'Как пойму, что получилось?', 'К какому сроку?']], ['R', 'Реальность (Reality)', ['Что есть сейчас?', 'Что уже сделано?', 'Что мешает?']], ['O', 'Варианты (Options)', ['Какие есть пути (минимум 3)?', 'Что бы сделал на моём месте мудрый друг?', 'Какой путь самый лёгкий?']], ['W', 'План (Will)', ['Какой первый шаг в ближайшие 24 часа?', 'Что помешает и как обойду?', 'Кому расскажу об обязательстве?']]];
  let step = 0; const A = {};
  const draw = () => { const [k, n, qs] = STEPS[step]; el.querySelector('#gw').innerHTML = `<div class="nx-steps" role="tablist">${STEPS.map((s, i) => `<button class="nx-b ${i === step ? 'p' : ''}" data-st="${i}" role="tab" aria-selected="${i === step}">${s[0]}</button>`).join('')}</div><section class="panel"><h2>${n}</h2>${qs.map((q, i) => `<div class="nx-f"><label for="g${i}">${q}</label><textarea id="g${i}" class="nx-in" rows="2" data-q="${k}${i}">${esc(A[k + i] || '')}</textarea></div>`).join('')}<div class="nx-row"><button class="nx-b" data-st="${Math.max(0, step - 1)}">Назад</button>${step < 3 ? `<button class="nx-b p" data-st="${step + 1}">Далее</button>` : '<button class="nx-b p" id="gs">Сохранить сессию</button>'}</div></section>`; };
  el.innerHTML = FR(r, '<div id="gw"></div><h2 class="nx-h2">Сессии и недельный обзор</h2><div id="gl"></div><section class="panel"><h3>Недельный обзор</h3><div id="wr"></div></section>', 'диалоговый коуч-ИИ с вопросами по ситуации — серверное; вопросы GROW здесь фиксированные');
  draw();
  const list = async () => { const it = (await all('grow')).sort((a, b) => b.ts - a.ts); el.querySelector('#gl').innerHTML = it.map((s) => `<article class="panel nx-item"><b>${esc(s.date)}</b><p>${esc(s.A.G0 || '')}</p><p class="dim">Первый шаг: ${esc(s.A.W0 || '—')}</p><button class="nx-b d" data-gd="${s.id}">Удалить</button></article>`).join('') || '<p class="dim">Сессий пока нет.</p>'; };
  ctx.on(el, 'input', (e) => { if (e.target.dataset.q) A[e.target.dataset.q] = e.target.value; });
  ctx.on(el, 'click', async (e) => { const b = e.target.closest('[data-st]'); if (b) { step = +b.dataset.st; draw(); return; } if (e.target.closest('#gs')) { await put('grow', { date: dayKey(), A: { ...A } }); Object.keys(A).forEach((k) => delete A[k]); step = 0; draw(); list(); toast('Сессия сохранена'); } const d = e.target.closest('[data-gd]'); if (d) { await ndb.items.delete(d.dataset.gd); list(); } });
  const WR = lsGet('nx13.weekly', { e: 5, f: 5, p: 5, w: '' });
  el.querySelector('#wr').innerHTML = [['e', 'Энергия'], ['f', 'Фокус'], ['p', 'Прогресс']].map(([k, n]) => `<div class="nx-f"><label for="w${k}">${n}: <b id="wv${k}">${WR[k]}</b>/10</label><input id="w${k}" type="range" min="1" max="10" value="${WR[k]}" data-wr="${k}"></div>`).join('') + `<div class="nx-f"><label for="ww">Что сработало, что поменять</label><textarea id="ww" class="nx-in" rows="2" data-wr="w">${esc(WR.w)}</textarea></div>`;
  ctx.on(el.querySelector('#wr'), 'input', (e) => { const k = e.target.dataset.wr; if (!k) return; WR[k] = k === 'w' ? e.target.value : +e.target.value; if (k !== 'w') el.querySelector('#wv' + k).textContent = e.target.value; lsSet('nx13.weekly', WR); });
  list();
}

/* ---- ROLE-NEW-06 Переговорщик: ZOPA/BATNA ---- */
export function negotiator(el, r, ctx) {
  const S = lsGet('nx13.nego', { role: 'покупатель', my: 80, res: 100, th: 120, thres: 90 });
  el.innerHTML = FR(r, `<div class="nx-fg"><div class="nx-f"><label for="nr">Моя роль</label><select id="nr" class="nx-in" data-n="role">${['покупатель', 'продавец'].map((o) => `<option ${o === S.role ? 'selected' : ''}>${o}</option>`).join('')}</select></div>${[['my', 'Моя цель (желаемая цена)'], ['res', 'Мой предел (резервная, BATNA)'], ['th', 'Их цель (оценка)'], ['thres', 'Их предел (оценка)']].map(([k, l]) => `<div class="nx-f"><label for="n${k}">${l}</label><input id="n${k}" class="nx-in" type="number" inputmode="decimal" data-n="${k}" value="${S[k]}"></div>`).join('')}</div><div id="nz"></div>
    <section class="panel"><h3>Чек-лист подготовки</h3>${['Мой BATNA (что делаю, если не договоримся)', 'Интересы за позициями — мои и их', 'Что могу дать дёшево, а им ценно', 'Первое предложение и его обоснование', 'Условия, при которых ухожу'].map((t, i) => `<label class="nx-chk"><input type="checkbox" data-c="${i}" ${(lsGet('nx13.negoc', []))[i] ? 'checked' : ''}> ${t}</label>`).join('')}</section>`, 'симуляция оппонента на ИИ и разбор переписки — серверное; расчёт зоны ниже — чистая арифметика');
  const run = () => { const buy = S.role === 'покупатель', my = +S.my, res = +S.res, their = +S.thres; const lo = buy ? their : res, hi = buy ? res : their; const zopa = hi - lo;
    el.querySelector('#nz').innerHTML = [my, res, +S.th, their].some((x) => !isFinite(x)) ? '' : `<section class="panel"><h3>Зона возможного соглашения (ZOPA)</h3>${zopa >= 0 ? `<p><b>Есть:</b> от ${lo} до ${hi} (ширина ${zopa.toFixed(2)}).</p><p>Справедливая середина: <b>${((lo + hi) / 2).toFixed(2)}</b>. Якорь для первого предложения: <b>${(buy ? lo - zopa * .15 : hi + zopa * .15).toFixed(2)}</b> (чуть выгоднее вам, но объяснимо).</p><div class="nx-ladder">${[0, 1, 2, 3, 4].map((i) => { const v = buy ? my + ((res - my) * i) / 4 : my - ((my - res) * i) / 4; return `<div><span class="dim">шаг ${i + 1}</span><b>${v.toFixed(2)}</b></div>`; }).join('')}</div><p class="dim">Лестница уступок от цели к вашему пределу: уступайте всё меньшими шагами.</p>` : `<p><b>Зоны нет:</b> предел сторон не пересекается на ${Math.abs(zopa).toFixed(2)}. Нужны новые условия (срок, объём, гарантии) или сильный BATNA.</p>`}</section>`; };
  ctx.on(el, 'input', (e) => { const k = e.target.dataset.n; if (k) { S[k] = k === 'role' ? e.target.value : e.target.value; lsSet('nx13.nego', S); run(); } const c = e.target.dataset.c; if (c != null) { const a = lsGet('nx13.negoc', []); a[+c] = e.target.checked; lsSet('nx13.negoc', a); } });
  ctx.on(el, 'change', (e) => { if (e.target.dataset.n === 'role') { S.role = e.target.value; lsSet('nx13.nego', S); run(); } }); run();
}

/* ---- ROLE-NEW-07 Юрист-оппонент: карта аргументов ---- */
export function lawopp(el, r) {
  el.innerHTML = FR(r, `<p class="dim">Для дела: <a href="#/legal">Юр-студия</a>. Здесь — структура ваших тезисов против доводов оппонента. Норм права и судебной практики этот раздел не содержит и не подставляет.</p><div id="la"></div>`, 'нормы права и практика — RAG-корпус не подключён (⛔OWNER: корпус и проверка юристом); это не юридическая консультация');
  const sc = (x) => (x.str || 0) - (x.opp || 0);
  crud(el.querySelector('#la'), 'argmap', [{ k: 'claim', l: 'Моя позиция / тезис', t: 'text' }, { k: 'proof', l: 'Мои доказательства', t: 'area', rows: 2 }, { k: 'counter', l: 'Довод оппонента', t: 'area', rows: 2 }, { k: 'reply', l: 'Мой ответ на довод', t: 'area', rows: 2 }, { k: 'str', l: 'Сила моей позиции 1–5', t: 'sel', o: [1, 2, 3, 4, 5], d: 3 }, { k: 'opp', l: 'Сила довода оппонента 1–5', t: 'sel', o: [1, 2, 3, 4, 5], d: 3 }], { req: 'claim', formTitle: 'Тезис', sort: (a, b) => sc(a) - sc(b),
    row: (x) => `<div class="nx-row" style="align-items:center"><span class="nx-score ${sc(x) < 0 ? 'hi' : sc(x) === 0 ? 'mid' : 'lo'}">${sc(x) > 0 ? '+' : ''}${sc(x)}</span><h3 style="flex:1;min-width:140px">${esc(x.claim)}</h3></div><p><b>Доказательства:</b> ${esc(x.proof || '— нет, слабое место')}</p><p><b>Довод оппонента:</b> ${esc(x.counter || '—')}</p><p><b>Ответ:</b> ${esc(x.reply || '— нет ответа, слабое место')}</p>` });
}

/* ---- ROLE-NEW-08 Инспектор-часовой ---- */
export async function inspector(el, r, ctx) {
  let errs = 0; const onErr = () => errs++; addEventListener('error', onErr); addEventListener('unhandledrejection', onErr);
  el.innerHTML = FR(r, `<div class="nx-row"><label class="dim" for="iv">Период</label><select id="iv" class="nx-in" style="max-width:180px">${[[1, '1 мин'], [5, '5 мин'], [15, '15 мин'], [60, '60 мин (часовой)']].map(([v, n]) => `<option value="${v}" ${v === 5 ? 'selected' : ''}>${n}</option>`).join('')}</select><button class="nx-b p" id="ig">Запустить</button><button class="nx-b" id="in">Проверить сейчас</button><button class="nx-b d" id="ic">Очистить журнал</button></div><p class="dim" id="is">Остановлен. Проверки идут только пока вкладка открыта.</p><div class="nx-tw"><table class="nx-t"><thead><tr><th>Время</th><th>Проверка</th><th>Итог</th></tr></thead><tbody id="il"></tbody></table></div>`, 'проверка при закрытой вкладке (часовой «Inspector-guard», CAN-ROLE-030) — серверная служба; здесь только пока открыта вкладка');
  const row = async () => { const L = (await ndb.logs.where('kind').equals('insp').reverse().limit(60).toArray()); el.querySelector('#il').innerHTML = L.map((l) => `<tr><td>${new Date(l.ts).toLocaleTimeString('ru-RU')}</td><td>${esc(l.name)}</td><td>${l.ok ? chip(l.msg, 'ok') : chip(l.msg, 'warn')}</td></tr>`).join('') || '<tr><td colspan="3" class="dim">Журнал пуст</td></tr>'; };
  const check = async () => { const out = [];
    out.push(['сеть', navigator.onLine, navigator.onLine ? 'online' : 'offline']);
    try { const e = await navigator.storage?.estimate?.(); if (e) { const p = (e.usage / e.quota) * 100; out.push(['хранилище', p < 80, `${(e.usage / 1048576).toFixed(1)} МБ · ${p.toFixed(1)}%`]); } } catch { out.push(['хранилище', false, 'нет данных']); }
    try { await ndb.items.count(); out.push(['IndexedDB', true, 'открыта']); } catch (e) { out.push(['IndexedDB', false, String(e.message || e).slice(0, 60)]); }
    const sw = await navigator.serviceWorker?.getRegistration?.().catch(() => null); out.push(['service worker', !!sw, sw ? 'активен' : 'не зарегистрирован']);
    const h = await call('/v7/health', { timeout: 4000 }); out.push(['сервер /v7/health', h.cls.status === 'LIVE', h.cls.status + (h.cls.reason ? ': ' + h.cls.reason.slice(0, 50) : '')]);
    out.push(['ошибки JS с открытия', errs === 0, errs + ' шт.']);
    await ndb.logs.bulkAdd(out.map(([name, ok, msg]) => ({ kind: 'insp', ts: Date.now(), name, ok, msg }))); row(); };
  let tm = null; const st = el.querySelector('#is');
  ctx.on(el.querySelector('#in'), 'click', check);
  ctx.on(el.querySelector('#ig'), 'click', (e) => { if (tm) { clearInterval(tm); tm = null; e.target.textContent = 'Запустить'; st.textContent = 'Остановлен.'; return; } const m = +el.querySelector('#iv').value; check(); tm = setInterval(check, m * 60000); e.target.textContent = 'Остановить'; st.textContent = `Работает: каждые ${m} мин, пока вкладка открыта.`; });
  ctx.on(el.querySelector('#ic'), 'click', async () => { await ndb.logs.where('kind').equals('insp').delete(); row(); }); row();
  return () => { clearInterval(tm); removeEventListener('error', onErr); removeEventListener('unhandledrejection', onErr); };
}

/* ---- ROLE-NEW-09 Судья A/B (pairrank) ---- */
export function judge(el, r, ctx) {
  const S = lsGet('nx13.judge', { A: '', B: '', c: [['Точность', 4], ['Полнота', 3], ['Ясность', 3], ['Польза', 4]], sc: {} }), sv = () => lsSet('nx13.judge', S);
  const draw = () => { const tot = ['A', 'B'].map((x) => S.c.reduce((s, c, i) => s + (Number(S.sc[x + i]) || 0) * c[1], 0)), W = S.c.reduce((s, c) => s + c[1], 0) * 5 || 1;
    el.querySelector('#jt').innerHTML = `<div class="nx-ab">${['A', 'B'].map((x) => `<div class="nx-f"><label for="j${x}">Ответ ${x}</label><textarea id="j${x}" class="nx-in" rows="6" data-jx="${x}">${esc(S[x])}</textarea></div>`).join('')}</div>
    <div class="nx-tw"><table class="nx-t"><thead><tr><th>Критерий</th><th>Вес</th><th>A (1–5)</th><th>B (1–5)</th></tr></thead><tbody>${S.c.map((c, i) => `<tr><td>${esc(c[0])}</td><td><input class="nx-in" type="number" min="1" max="5" data-jw="${i}" value="${c[1]}"></td>${['A', 'B'].map((x) => `<td><input class="nx-in" type="number" min="1" max="5" data-js="${x}${i}" value="${S.sc[x + i] ?? ''}" aria-label="${x}: ${esc(c[0])}"></td>`).join('')}</tr>`).join('')}</tbody></table></div>
    <section class="panel"><h3>Вердикт</h3>${tot[0] + tot[1] === 0 ? '<p class="dim">Поставьте оценки.</p>' : `<div class="nx-kr"><span>A</span><span class="dim">${((tot[0] / W) * 100).toFixed(0)}%</span><div class="nx-bar"><i style="width:${(tot[0] / W) * 100}%"></i></div></div><div class="nx-kr"><span>B</span><span class="dim">${((tot[1] / W) * 100).toFixed(0)}%</span><div class="nx-bar"><i style="width:${(tot[1] / W) * 100}%"></i></div></div><p><b>${tot[0] === tot[1] ? 'Ничья' : 'Лучше ' + (tot[0] > tot[1] ? 'A' : 'B')}</b> (разница ${Math.abs(((tot[0] - tot[1]) / W) * 100).toFixed(0)} п.п.). Правило: автор ответа не должен судить его сам (MECH-176).</p>`}</section>`; };
  el.innerHTML = FR(r, '<div id="jt"></div>', 'независимый авто-судья JUDGE (CAN-ROLE-019, недоступен для самоизменения) — серверная служба; здесь рубрику заполняете вы'); draw();
  ctx.on(el, 'change', (e) => { const t = e.target; if (t.dataset.jx) S[t.dataset.jx] = t.value; else if (t.dataset.jw != null) S.c[+t.dataset.jw][1] = Math.max(1, Math.min(5, +t.value || 1)); else if (t.dataset.js) S.sc[t.dataset.js] = t.value === '' ? '' : Math.max(1, Math.min(5, +t.value)); else return; sv(); draw(); });
}
