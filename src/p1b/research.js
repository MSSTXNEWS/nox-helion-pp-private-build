/* W8-20: режим «Исследование» — клиентский каркас. Серверный поиск/чтение (SearXNG, fetch) = HOLD: ленты «читаю источник…» и отчёта нет, пока нет реальных кадров.
   РЕАЛЬНО локально: план исследования (чек-лист вопросов), подготовка ХОДА в чат (честно: обычный ход, не «исследование»), проверка опоры «0 фактов без [S#]/[W#]». */
import * as tb from '../kits/tb.js';
import { call } from '../api.js';
import { LSj, LSw, esc, toChat, undo10, dl } from './db.js';
const K = 'nox.research.plan';
const STARTQ = ['Что уже известно по теме?', 'Какие есть противоположные точки зрения?', 'Какие данные можно проверить?', 'Что останется неясным?'];
export const splitClaims = (t) => String(t || '').split(/(?<=[.!?…])\s+|\n+/).map((s) => s.trim()).filter((s) => s.length > 25);
export const hasRef = (s) => /\[(S|W)\d+\]/.test(s);
export async function mount(el) {
  const ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal });
  el.innerHTML = '<div class="page"><div class="cb"></div></div>'; const cb = el.querySelector('.cb'); await tb.ready(cb);
  const probe = await call('/v7/research/status', { timeout: 4000 }), live = probe.cls.status === 'LIVE';
  let P = LSj(K, { goal: '', qs: [] });
  const save = () => LSw(K, P);
  function draw(check = '') {
    cb.innerHTML = tb.header('Исследование', 'каркас · поиск и чтение источников — HOLD', `<nox-state status="${probe.cls.status}" reason="${esc(live ? 'эндпоинт отвечает' : 'поиск не подключён: ' + (probe.cls.reason || 'нет /v7/research'))}" source="/v7/research/status" compact></nox-state>`)
      + `<div class="page-body mt-0"><div class="container-xl"><div class="row row-cards"><div class="col-lg-7">${tb.card('План исследования', 'цель и вопросы — вы пишете сами, ничего не выдумывается', `<label class="form-label" for="rG">Цель</label><input class="form-control mb-3" id="rG" value="${esc(P.goal)}" placeholder="что нужно выяснить">
        ${P.qs.length ? `<wa-progress-bar value="${Math.round(P.qs.filter((q) => q.done).length / P.qs.length * 100)}" label="Вопросов закрыто: ${P.qs.filter((q) => q.done).length} из ${P.qs.length}" class="mb-2"></wa-progress-bar><p class="small text-secondary">Закрыто ${P.qs.filter((q) => q.done).length} из ${P.qs.length}</p>` : `<div class="p5-chips" role="group" aria-label="Шаблоны вопросов">${STARTQ.map((q, i) => `<button type="button" class="p5-chip" data-sq="${i}" aria-pressed="false">+ ${esc(q)}</button>`).join('')}</div><p class="small text-secondary">Подсказки-шаблоны: нажмите, чтобы добавить вопрос в план (правится потом).</p>`}
        <ul class="list-group mb-2">${P.qs.map((q, i) => `<li class="list-group-item d-flex gap-2 align-items-center"><input type="checkbox" class="form-check-input m-0" data-q="${i}" ${q.done ? 'checked' : ''} aria-label="Вопрос выполнен"><span class="flex-fill ${q.done ? 'text-decoration-line-through text-secondary' : ''}">${esc(q.t)}</span><button class="btn btn-sm btn-ghost-danger" data-rm="${i}" aria-label="Убрать вопрос">×</button></li>`).join('') || '<li class="list-group-item text-secondary">вопросов пока нет</li>'}</ul>
        <div class="input-group mb-3"><input class="form-control" id="rQ" placeholder="новый вопрос" aria-label="Новый вопрос"><button class="btn" id="rAdd">Добавить</button></div>
        <div class="btn-list"><button class="btn btn-primary" id="rChat" ${P.qs.length || P.goal ? '' : 'disabled'}>Подготовить ход в чат</button><button class="btn" id="rExp" ${P.qs.length ? '' : 'disabled'}>Экспорт плана .md</button><button class="btn" id="rRun" disabled title="${live ? '' : 'поиск не подключён'}">Запустить исследование</button></div>
        <p class="small text-secondary mt-2 mb-0">«Подготовить ход» кладёт план в ввод чата как ОБЫЧНЫЙ ход — это не исследование и не поиск. «Запустить» заблокировано: ${live ? 'контракт кадров research{step,source,status} ещё не согласован' : 'поиск не подключён'}.</p>`)}</div>
      <div class="col-lg-5">${tb.card('Лента чтения источников', 'только реальные кадры сервера', `<p class="text-secondary small mb-0" aria-live="polite">Кадров нет — лента пуста. Ни одного выдуманного источника: строки «читаю…» появятся, только когда сервер пришлёт кадры.</p>`)}<div class="mt-3">${tb.card('Итоговый отчёт', 'артефакт с источниками', '<p class="text-secondary small mb-0">Нет данных исследования — отчёт не собирается.</p>')}</div></div>
      <div class="col-12">${tb.card('Проверка опоры («0 фактов без опоры»)', 'локально: работает на любом вставленном тексте', `<label class="form-label" for="rT">Вставьте ответ или отчёт с маркерами [S1], [W2]…</label><textarea class="form-control mb-2" id="rT" rows="5"></textarea><button class="btn" id="rChk">Проверить опору</button><div id="rOut" class="mt-3" role="status" aria-live="polite">${check}</div>`)}</div></div></div></div>`;
  }
  on(cb, 'click', (e) => {
    const T = (s) => e.target.closest(s);
    if (T('[data-sq]')) { P.goal = cb.querySelector('#rG').value; P.qs.push({ t: STARTQ[+T('[data-sq]').dataset.sq], done: false }); save(); draw(); }
    else if (T('#rExp')) dl('nox-research-plan.md', `# ${P.goal || 'Исследование'}\n\n${P.qs.map((q) => `- [${q.done ? 'x' : ' '}] ${q.t}`).join('\n')}\n`, 'text/markdown');
    else if (T('#rAdd')) { const v = cb.querySelector('#rQ').value.trim(); P.goal = cb.querySelector('#rG').value; if (v) P.qs.push({ t: v, done: false }); save(); draw(); }
    else if (T('[data-rm]')) { const i = +T('[data-rm]').dataset.rm, q = P.qs[i]; P.qs.splice(i, 1); save(); draw(); undo10('Вопрос убран', () => { P.qs.splice(i, 0, q); save(); draw(); }); }
    else if (T('#rChat')) { P.goal = cb.querySelector('#rG').value; save(); toChat(`Составь ответ по плану. Цель: ${P.goal || '—'}\nВопросы:\n${P.qs.map((q, i) => `${i + 1}. ${q.t}`).join('\n')}\n\nУтверждения без источника помечай «нет опоры»; не выдумывай ссылки.`); }
    else if (T('#rChk')) {
      const txt = cb.querySelector('#rT').value, cl = splitClaims(txt), bad = cl.filter((c) => !hasRef(c));
      draw(cl.length ? `<wa-progress-bar value="${Math.round((cl.length - bad.length) / cl.length * 100)}" label="Опора: ${cl.length - bad.length} из ${cl.length}" class="mb-2"></wa-progress-bar><p><b>${cl.length - bad.length}</b> из ${cl.length} утверждений имеют маркер опоры; <b class="${bad.length ? 'text-danger' : 'text-success'}">${bad.length}</b> без опоры.</p>${bad.length ? `<ul class="list-group">${bad.map((c) => `<li class="list-group-item" style="border-left:3px solid var(--tblr-danger,#d63939)"><mark>${esc(c)}</mark> <span class="badge bg-danger-lt">нет опоры</span></li>`).join('')}</ul>` : ''}<p class="small text-secondary mt-2 mb-0">Проверяется только НАЛИЧИЕ маркера [S#]/[W#], не его истинность: источники сверяет сервер (HOLD).</p>` : '<span class="text-secondary">Нет утверждений для проверки.</span>');
      cb.querySelector('#rT').value = txt;
    }
  });
  on(cb, 'change', (e) => { if (e.target.dataset.q != null) { P.qs[+e.target.dataset.q].done = e.target.checked; save(); draw(); } if (e.target.id === 'rG') { P.goal = e.target.value; save(); } });
  on(cb, 'keydown', (e) => { if (e.target.id === 'rQ' && e.key === 'Enter') cb.querySelector('#rAdd').click(); });
  draw(); return () => ac.abort();
}
