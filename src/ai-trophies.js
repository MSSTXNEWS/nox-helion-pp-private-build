/* DSN-210 · Трофеи Хищника и утренний брифинг (#/trophies). Данные: trophies.jsonl — эндпоинта в каноне нет → HOLD.
   Каждый трофей: метка T1–T4, источник, дата, текст. Без метки или источника — не показывается.
   Брифинг: 1–3 лучших проверенных трофея (T1–T3) и вопрос дня. Текст трофеев — только textContent (без HTML). */
import { probe, payloadOf, captionOf, esc, safeHref, cache, mskTime } from './ai-core.js';

export const TIERS = Object.freeze(['T1', 'T2', 'T3', 'T4']);
export const BRIEF_TIERS = Object.freeze(['T1', 'T2', 'T3']);
export const BRIEF_MAX = 3;
export const STATUS_TEXT = Object.freeze({ verified: 'проверен T1–T3', rejected: 'отклонён фильтром', pending: 'на проверке' });

/** Разбор записей. Возвращает { items, dropped, hunt, question }. */
export function parseTrophies(res) {
  const p = payloadOf(res) || {};
  const arr = Array.isArray(p) ? p : (Array.isArray(p.items) ? p.items : []);
  const items = [];
  let dropped = 0;
  for (const t of arr) {
    const tierOk = t && TIERS.includes(t.tier);
    const src = safeHref(t?.source_url) || (typeof t?.source === 'string' && t.source.trim() ? t.source.trim() : null);
    if (!tierOk || !src || typeof t.text !== 'string' || !t.text.trim()) { dropped++; continue; }
    items.push({
      id: String(t.id ?? ''), tier: t.tier, text: t.text.trim(), source: src, href: safeHref(t?.source_url),
      date: typeof t.date === 'string' ? t.date : '', status: STATUS_TEXT[t.status] ? t.status : 'pending', score: Number.isFinite(t.score) ? t.score : 0,
    });
  }
  return { items, dropped, hunt: p.hunt === 'paused' ? 'paused' : 'active', question: typeof p.question === 'string' ? p.question.trim() : '' };
}

/** Брифинг: лучшие проверенные T1–T3, не больше BRIEF_MAX, по убыванию score. */
export const briefing = (items) => items.filter((t) => t.status === 'verified' && BRIEF_TIERS.includes(t.tier))
  .sort((a, b) => b.score - a.score).slice(0, BRIEF_MAX);

export function mountTrophies(root, { intervalMs = 60000 } = {}) {
  root.innerHTML = `
    <section class="ai-tro" aria-labelledby="aiTroH">
      <h2 id="aiTroH" class="ai-tro__h">Трофеи Хищника</h2>
      <p class="ai-tro__hunt" role="status" aria-live="polite"></p>
      <section class="ai-tro__brief" aria-labelledby="aiBriefH">
        <h3 id="aiBriefH" class="ai-tro__sub">Утренний брифинг</h3>
        <ol class="ai-tro__briefs"></ol>
        <p class="ai-tro__q"></p>
      </section>
      <h3 class="ai-tro__sub">Доска</h3>
      <ul class="ai-tro__board"></ul>
    </section>`;
  const hunt = root.querySelector('.ai-tro__hunt'), briefs = root.querySelector('.ai-tro__briefs'), q = root.querySelector('.ai-tro__q'), board = root.querySelector('.ai-tro__board');
  const paint = (view, text) => {
    if (!view) { hunt.textContent = text; briefs.innerHTML = ''; board.innerHTML = `<li data-st="hold">${esc(text)}</li>`; q.textContent = ''; return; }
    hunt.textContent = view.hunt === 'paused' ? 'охота на паузе' : 'охота идёт';
    const b = briefing(view.items);
    briefs.innerHTML = b.length ? b.map((t) => `<li><span class="ai-tro__tier">${esc(t.tier)}</span> ${esc(t.text)}</li>`).join('') : '<li>сегодня трофеев нет</li>';
    q.textContent = view.question ? 'Вопрос дня: ' + view.question : 'Вопрос дня: н/д';
    board.innerHTML = view.items.length ? view.items.map((t) => `<li data-st="${esc(t.status)}"><span class="ai-tro__tier">${esc(t.tier)}</span> ${esc(t.text)} <span class="ai-tro__meta">${esc(STATUS_TEXT[t.status])} · ${esc(t.date || 'дата н/д')} · ${t.href ? `<a href="${esc(t.href)}">источник</a>` : `источник: ${esc(t.source)}`}</span></li>`).join('')
      : `<li>${view.dropped ? 'записи без метки или источника скрыты: ' + view.dropped : 'трофеев нет'}</li>`;
  };
  const showCached = (c, note) => { paint(c); hunt.textContent += ' · ' + note + ' от ' + mskTime(c.at); };
  const refresh = async () => {
    const res = await probe('trophies');
    if (res.cls.status === 'LIVE') { const v = { ...parseTrophies(res), at: Date.now() }; cache.set('trophies', v); return paint(v); }
    const c = cache.get('trophies');
    if (c && res.cls.status === 'OFFLINE') return showCached(c, 'оффлайн: последний брифинг');
    return paint(null, captionOf(res.cls));
  };
  const timer = setInterval(() => refresh().catch(() => {}), intervalMs);
  const last = cache.get('trophies');
  if (last) showCached(last, 'кэш');
  refresh().catch(() => {});
  return { destroy() { clearInterval(timer); } };
}

export const mount = (el) => mountTrophies(el);
