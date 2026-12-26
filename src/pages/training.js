/* Обучение (PG24): колоды и повторение на FSRS-6 (vendor/fsrs/ts-fsrs.mjs).
   Карточки — то же хранилище nx13 (kind 'card'), что и раздел «Карточки»: ничего не переносится и не удаляется.
   Нет карточек → «Колод нет». Ночной отчёт — только реальный ответ /api/nox/morning, иначе статус с причиной. */
import * as tb from '../kits/tb.js';
import { all, put, esc, dayKey } from '../nx13/kit.js';
import { call } from '../api.js';
import { createEmptyCard, fsrs, generatorParameters, Rating } from '../../vendor/fsrs/ts-fsrs.mjs';

const DEF = 'Общая';
const F = fsrs(generatorParameters({ enable_fuzz: true }));
const RATE = [[Rating.Again, 'Снова', '1'], [Rating.Hard, 'Трудно', '2'], [Rating.Good, 'Хорошо', '3'], [Rating.Easy, 'Легко', '4']];
const deckOf = (c) => (c.deck || DEF);
const isDue = (c, now) => !!c.fsrs && new Date(c.fsrs.due) <= now;
const isNew = (c) => !c.fsrs || c.fsrs.state === 0;
const fmt = (ms) => { const m = Math.round(ms / 6e4); return m < 1 ? 'меньше минуты' : m < 60 ? m + ' мин' : m < 1440 ? Math.round(m / 60) + ' ч' : Math.round(m / 1440) + ' дн'; };
const CSS = `.tr-q{font-size:1.35rem;line-height:1.4;min-height:5rem;margin:.5rem 0 1rem}
.tr-a{padding:.75rem 1rem;border-left:3px solid var(--tblr-primary,#c6833c);margin-bottom:1rem}
.tr-rate{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.tr-rate button,.tr-big,.tr-deck{min-height:44px}
.tr-rate button{min-height:56px;display:flex;flex-direction:column;align-items:center;justify-content:center}
.tr-deck{text-align:start;width:100%;display:flex;justify-content:space-between;align-items:center;gap:8px}
.tr-deck[aria-pressed="true"]{font-weight:600}
@media (max-width:760px){.tr-rate{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (prefers-reduced-motion:reduce){.tr-rate button,.tr-deck{transition:none!important}}
.tr-page :focus-visible{outline:3px solid #ff9e4d;outline-offset:2px}`;

function injectCss() {
  if (document.getElementById('tr-css')) return;
  const s = document.createElement('style'); s.id = 'tr-css'; s.textContent = CSS; document.head.append(s);
}

export async function mount(el, sig, ctx) {
  const cb = el.querySelector('.cb');
  await tb.ready(cb);
  injectCss();
  let items = [], sel = null, shown = false;

  cb.parentElement?.classList.add('tr-page');
  cb.innerHTML = tb.header(ctx?.route?.title || 'Обучение', 'колоды · повторение по FSRS-6', '<span class="badge bg-success-lt">локально · этот браузер</span>') + `<div class="page-body mt-0"><div class="container-xl"><div class="row row-cards">
    <div class="col-lg-3">${tb.card('Колоды', 'выберите колоду', '<div id="tDecks"></div>')}</div>
    <div class="col-lg-6">${tb.card('Повторение', 'Space или Enter — показать ответ; клавиши 1–4 — оценка', '<div id="tRev" aria-live="polite"></div>')}</div>
    <div class="col-lg-3">${tb.card('Прогресс', 'по выбранной колоде', '<div id="tStat"></div>')}</div>
    <div class="col-12">${tb.card('Добавить карточку', 'новая колода создаётся автоматически по имени', `<form id="tForm" class="row g-2 align-items-end">
      <div class="col-md-3"><label class="form-label" for="tDeck">Колода</label><input class="form-control" id="tDeck" list="tDeckList" placeholder="${DEF}" autocomplete="off"><datalist id="tDeckList"></datalist></div>
      <div class="col-md-4"><label class="form-label" for="tFront">Вопрос</label><input class="form-control" id="tFront" required></div>
      <div class="col-md-3"><label class="form-label" for="tBack">Ответ</label><input class="form-control" id="tBack" required></div>
      <div class="col-md-2"><button class="btn btn-primary w-100 tr-big" type="submit">Добавить</button></div>
      <div class="col-12 small text-secondary" id="tMsg" role="status"></div></form>`)}</div>
    <div class="col-12">${tb.card('Итоги ночи', '/api/nox/morning — только реальный ответ сервера', '<div id="tNight" class="small"><span class="text-secondary">запрос…</span></div>')}</div>
  </div></div></div>`;

  const q = (s) => cb.querySelector(s);
  const scoped = () => (sel ? items.filter((c) => deckOf(c) === sel) : items);

  function draw() {
    const now = new Date();
    const decks = new Map();
    for (const c of items) { const d = deckOf(c), o = decks.get(d) || { total: 0, due: 0 }; o.total++; if (isDue(c, now)) o.due++; decks.set(d, o); }
    const allDue = items.filter((c) => isDue(c, now)).length;
    q('#tDecks').innerHTML = items.length
      ? `<button type="button" class="btn tr-deck" data-deck="" aria-pressed="${sel === null}">Все колоды <span class="badge bg-primary-lt">${allDue}/${items.length}</span></button>` +
        [...decks.entries()].sort((a, b) => a[0].localeCompare(b[0], 'ru')).map(([n, o]) => `<button type="button" class="btn tr-deck mt-2" data-deck="${esc(n)}" aria-pressed="${sel === n}">${esc(n)} <span class="badge bg-secondary-lt">${o.due}/${o.total}</span></button>`).join('')
      : tb.empty('Колод нет', 'Добавьте первую карточку ниже: колода появится здесь, а повтор начнётся по FSRS-6.');
    q('#tDeckList').innerHTML = [...decks.keys()].map((n) => `<option value="${esc(n)}">`).join('');

    const pool = scoped();
    const queue = pool.filter((c) => isDue(c, now)).sort((a, b) => new Date(a.fsrs.due) - new Date(b.fsrs.due));
    const rev = q('#tRev');
    if (!items.length) rev.innerHTML = tb.empty('Колод нет', 'Карточек пока нет — добавьте в форме ниже.');
    else if (!pool.length) rev.innerHTML = tb.empty('В колоде пусто', 'Выберите другую колоду или добавьте карточку.');
    else if (!queue.length) {
      const nx = pool.map((c) => new Date(c.fsrs.due)).sort((a, b) => a - b)[0];
      rev.innerHTML = `<h2 class="h3">Всё повторено</h2><p class="text-secondary">Следующая карточка: ${nx.toLocaleString('ru-RU')}</p>`;
    } else {
      const c = queue[0];
      if (!shown) rev.innerHTML = `<div class="tr-q">${esc(c.front)}</div><button type="button" class="btn btn-primary tr-big" id="tShow">Показать ответ</button>`;
      else {
        const rec = F.repeat(c.fsrs, now);
        rev.innerHTML = `<div class="tr-q">${esc(c.front)}</div><div class="tr-a">${esc(c.back)}</div><div class="tr-rate" role="group" aria-label="Оценка ответа">${RATE.map(([g, n, k]) => `<button type="button" class="btn" data-g="${g}" aria-keyshortcuts="${k}">${n}<small class="text-secondary">${k} · через ${fmt(rec[g].card.due - now)}</small></button>`).join('')}</div>`;
      }
    }

    const today = dayKey(now);
    const reviewedToday = pool.filter((c) => c.fsrs && c.fsrs.last_review && dayKey(new Date(c.fsrs.last_review)) === today).length;
    q('#tStat').innerHTML = tb.dgrid([
      ['к повтору сейчас', String(queue.length)], ['новых', String(pool.filter(isNew).length)],
      ['всего карточек', String(pool.length)], ['повторено сегодня', String(reviewedToday)],
    ]);
  }

  async function load() { items = await all('card'); draw(); }

  cb.addEventListener('click', async (e) => {
    const deck = e.target.closest('[data-deck]');
    if (deck) { sel = deck.dataset.deck || null; shown = false; draw(); return; }
    if (e.target.closest('#tShow')) { shown = true; draw(); return; }
    const g = e.target.closest('[data-g]');
    if (g) {
      const now = new Date(), c = scoped().filter((x) => isDue(x, now)).sort((a, b) => new Date(a.fsrs.due) - new Date(b.fsrs.due))[0];
      if (!c) return;
      c.fsrs = F.repeat(c.fsrs, now)[Number(g.dataset.g)].card;
      await put('card', c); shown = false; await load();
    }
  }, { signal: sig });

  cb.querySelector('#tForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const front = q('#tFront').value.trim(), back = q('#tBack').value.trim(), deck = q('#tDeck').value.trim() || DEF;
    if (!front || !back) { q('#tMsg').textContent = 'Нужны и вопрос, и ответ.'; return; }
    await put('card', { front, back, deck, fsrs: createEmptyCard(new Date()) });
    q('#tFront').value = ''; q('#tBack').value = ''; q('#tMsg').textContent = `Добавлено в колоду «${deck}».`;
    sel = deck; shown = false; await load(); q('#tFront').focus();
  }, { signal: sig });

  document.addEventListener('keydown', (e) => {
    if (e.target.closest?.('input,textarea,select,[contenteditable]')) return;
    if (e.target.closest?.('button,a')) return;
    const now = new Date(), queue = scoped().filter((c) => isDue(c, now));
    if (!shown && queue.length && (e.key === ' ' || e.key === 'Enter')) { e.preventDefault(); shown = true; draw(); }
    else if (shown && queue.length && ['1', '2', '3', '4'].includes(e.key)) { cb.querySelector(`[data-g="${e.key}"]`)?.click(); }
  }, { signal: sig });

  // Ночной отчёт: показываем только реальный ответ; иначе статус и причину, без имитации
  call('/api/nox/morning').then((r) => {
    const n = cb.querySelector('#tNight'); if (!n) return;
    const s = r.cls.status;
    n.innerHTML = `${tb.badge(s)} <span class="text-secondary">${esc(s === 'LIVE' ? 'ответ получен' : r.cls.reason || 'нет данных')}</span>`;
  });

  await load();
}
