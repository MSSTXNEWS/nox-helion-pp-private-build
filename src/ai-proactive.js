/* DSN-206 · Проактивный ум: NOX пишет первым. Инициатива ≠ полномочие: кнопки не выполняют действие,
   «принять» пишет запись в очередь владельца (DSN-216 / DSN-214) и ничего не запускает.
   Анти-спам (OM-023): не больше 1 инициативы в паузу, cooldown ≥ 45 мин; «отклонить» не возвращается. */
import { probe, payloadOf, captionOf, esc, safeHref, cache } from './ai-core.js';
import { enqueue } from './ai-offline.js';

export const COOLDOWN_MS = 45 * 60 * 1000;
export const DECISION = Object.freeze({ ACCEPT: 'accept', LATER: 'later', REJECT: 'reject' });

/**
 * Чистая логика выбора карточки.
 * items: [{ id, reason }]; decisions: { [id]: { decision, at } }; lastShownAt; shownToday; dailyBudget (null = н/д).
 * Возвращает { state: 'none'|'offer'|'cooldown'|'budget', item, nextAt, budgetLeft }.
 */
export function gateInitiatives({ items = [], decisions = {}, lastShownAt = 0, shownId = null, shownToday = 0, dailyBudget = null, now = Date.now(), cooldownMs = COOLDOWN_MS }) {
  const budgetLeft = dailyBudget == null ? null : Math.max(0, dailyBudget - shownToday);
  if (budgetLeft === 0) return { state: 'budget', item: null, nextAt: null, budgetLeft };
  const open = items.filter((it) => {
    const d = decisions[it.id];
    if (!d) return true;
    if (d.decision === DECISION.REJECT || d.decision === DECISION.ACCEPT) return false;
    return now - d.at >= cooldownMs;                            // «позже» — вернётся после cooldown
  });
  if (!open.length) return { state: 'none', item: null, nextAt: null, budgetLeft };
  const still = shownId && open.find((x) => x.id === shownId);
  if (still) return { state: 'offer', item: still, nextAt: null, budgetLeft };   // уже показанная и не решённая — не прячем
  if (lastShownAt && now - lastShownAt < cooldownMs) return { state: 'cooldown', item: null, nextAt: lastShownAt + cooldownMs, budgetLeft };
  return { state: 'offer', item: open[0], nextAt: null, budgetLeft };
}

/** Разбор ответа proposals: только пункты с id и причиной. */
export function parseProposals(res) {
  const p = payloadOf(res);
  const arr = Array.isArray(p) ? p : (Array.isArray(p?.items) ? p.items : []);
  const items = arr.filter((x) => x && typeof x.id === 'string' && typeof x.reason === 'string' && x.reason.trim());
  return { items, budget: Number.isInteger(p?.daily_budget) ? p.daily_budget : null, shownToday: Number.isInteger(p?.shown_today) ? p.shown_today : 0 };
}

/** Решение пользователя. Принятие пишет запись в очередь (нет эндпоинта — остаётся в очереди с HOLD). */
export function decide(id, decision, { now = Date.now() } = {}) {
  const all = cache.get('initiatives') ?? {};
  if (all[id]?.decision === DECISION.ACCEPT || all[id]?.decision === DECISION.REJECT) return { ok: false, reason: 'решение уже записано' };
  all[id] = { decision, at: now };
  cache.set('initiatives', all);
  if (decision === DECISION.ACCEPT) {
    const q = enqueue({ kind: 'initiative_accept', endpoint: null, body: { initiative: id }, now, key: 'init-' + id });
    return { ok: true, text: 'принято: запись в очередь владельца, действие не выполнено', queued: q.ok };
  }
  if (decision === DECISION.REJECT) return { ok: true, text: 'отклонено: больше не предлагается', queued: false };
  return { ok: true, text: 'отложено: вернётся не раньше чем через 45 мин', queued: false };
}

export function mountProactive(root, { now = () => Date.now() } = {}) {
  root.innerHTML = `
    <article class="ai-init" aria-labelledby="aiInitH">
      <h2 id="aiInitH" class="ai-init__h">Инициатива</h2>
      <div class="ai-init__body" role="status" aria-live="polite"></div>
      <p class="ai-init__budget"></p>
    </article>`;
  const body = root.querySelector('.ai-init__body'), budget = root.querySelector('.ai-init__budget');
  const st = (key, text) => { body.innerHTML = `<p class="ai-init__st" data-st="${esc(key)}">${esc(text)}</p>`; };

  const paint = (g, onDone) => {
    budget.textContent = g.budgetLeft == null ? 'бюджет на сутки: н/д (эндпоинт не отдал лимит)' : `осталось на сутки: ${g.budgetLeft}`;
    if (g.state === 'budget') return st('budget', 'бюджет инициатив на сутки исчерпан');
    if (g.state === 'none') return st('none', 'нет инициатив');
    if (g.state === 'cooldown') return st('cooldown', `следующая не раньше чем через ${Math.ceil((g.nextAt - now()) / 60000)} мин`);
    const it = g.item;
    body.innerHTML = `
      <p class="ai-init__why"><b>Почему я пишу:</b> ${esc(it.reason)}</p>
      ${safeHref(it.href) ? `<p><a href="${esc(it.href)}">открыть источник</a></p>` : ''}
      <div class="ai-init__acts" role="group" aria-label="решение по инициативе">
        <button type="button" class="ai-btn" data-d="accept">принять</button>
        <button type="button" class="ai-btn" data-d="later">позже</button>
        <button type="button" class="ai-btn ai-btn--quiet" data-d="reject">отклонить</button>
      </div>
      <p class="ai-init__note" role="status"></p>`;
    body.querySelector('.ai-init__acts').addEventListener('click', (e) => {
      const b = e.target.closest('button[data-d]'); if (!b) return;
      const r = decide(it.id, b.dataset.d, { now: now() });
      body.querySelector('.ai-init__note').textContent = r.ok ? r.text : r.reason;
      body.querySelectorAll('.ai-init__acts button').forEach((x) => { x.disabled = true; });
      onDone?.();
    }, { once: true });
  };
  const refresh = async () => {
    const res = await probe('proposals');
    if (res.cls.status !== 'LIVE') { st(res.cls.status.toLowerCase(), captionOf(res.cls)); budget.textContent = ''; return; }
    const { items, budget: lim, shownToday } = parseProposals(res);
    const decisions = cache.get('initiatives') ?? {};
    const shown = cache.get('shown') ?? null;                  // { id, at } — последняя показанная инициатива
    const g = gateInitiatives({ items, decisions, lastShownAt: shown?.at ?? 0, shownId: shown?.id ?? null, shownToday, dailyBudget: lim, now: now() });
    if (g.state === 'offer' && g.item.id !== shown?.id) cache.set('shown', { id: g.item.id, at: now() });
    paint(g, () => refresh().catch(() => {}));
  };
  const timer = setInterval(() => refresh().catch(() => {}), 30000);
  refresh().catch(() => {});
  return { destroy() { clearInterval(timer); } };
}

export const mount = (el) => mountProactive(el);
