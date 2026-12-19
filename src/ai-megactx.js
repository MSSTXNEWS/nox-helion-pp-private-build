/* DSN-212 · Мегаконтекст (леджер Тело / Мысль / Критик) и память души (#/soul).
   Леджер: state/megactx/ledger.sqlite, API :8210 /view?role=body|mind|critic&budget=N. Путь через прокси в каноне не назван → HOLD.
   Душа (soul_memfs, git) — только чтение: эндпоинта чтения нет → HOLD. Правки SOUL в интерфейсе нет.
   Каждый факт — ссылка на ledger_seq. При owner_active — статус «чат первым». */
import { probe, payloadOf, captionOf, esc, safeHref } from './ai-core.js';

export const ROLES = Object.freeze([['body', 'Тело'], ['mind', 'Мысль'], ['critic', 'Критик']]);

/** Вид леджера из ответа /view-подобного источника: три роли, budget, ledger_seq, ссылки на факты. */
export function megactxView(res) {
  if (res.cls.status !== 'LIVE') return { state: res.cls.status.toLowerCase(), text: captionOf(res.cls), roles: [], seq: null, ownerActive: false };
  const d = payloadOf(res) || {};
  if (d.error === 'corrupt') return { state: 'error', text: 'повреждён ledger: ' + (d.reason || 'причина не передана'), roles: [], seq: null, ownerActive: false };
  const roles = ROLES.map(([key, label]) => {
    const r = d.roles?.[key] ?? {};
    const blocks = Number.isInteger(r.blocks) ? r.blocks : null;
    const budget = Number.isInteger(r.budget) ? r.budget : null;
    const facts = (Array.isArray(r.facts) ? r.facts : []).filter((f) => Number.isInteger(f?.seq) && f.seq >= 0)
      .map((f) => ({ seq: f.seq, label: typeof f.label === 'string' && f.label.trim() ? f.label.trim() : 'факт #' + f.seq }));
    return { key, label, blocks, budget, facts };
  });
  return { state: 'live', text: '', roles, seq: Number.isInteger(d.ledger_seq) ? d.ledger_seq : null, ownerActive: d.owner_active === true };
}

export function mountMegactx(root, { intervalMs = 15000 } = {}) {
  root.innerHTML = `
    <section class="ai-mega" aria-labelledby="aiMegaH">
      <h2 id="aiMegaH" class="ai-mega__h">Мегаконтекст</h2>
      <p class="ai-mega__state" role="status" aria-live="polite"></p>
      <div class="ai-mega__cols"></div>
      <p class="ai-mega__seq"></p>
      <h2 class="ai-mega__h2">Душа (только чтение)</h2>
      <p class="ai-mega__soul" role="status"></p>
    </section>`;
  const st = root.querySelector('.ai-mega__state'), cols = root.querySelector('.ai-mega__cols'), seqEl = root.querySelector('.ai-mega__seq'), soul = root.querySelector('.ai-mega__soul');
  const paint = (v) => {
    st.textContent = v.state === 'live' ? (v.ownerActive ? 'чат первым: цикл мегаконтекста приостановлен' : 'цикл идёт') : v.text;
    cols.innerHTML = v.roles.length ? v.roles.map((r) => `
      <section class="ai-mega__col" aria-label="${esc(r.label)}">
        <h3>${esc(r.label)}</h3>
        <p>блоков: ${r.blocks == null ? 'н/д' : esc(r.blocks)} · budget: ${r.budget == null ? 'н/д' : esc(r.budget)}</p>
        <ul>${r.facts.map((f) => `<li><a href="#/soul?seq=${esc(f.seq)}">${esc(f.label)}</a> <span class="ai-mega__ref">ledger_seq ${esc(f.seq)}</span></li>`).join('') || '<li>фактов нет</li>'}</ul>
      </section>`).join('') : '';
    seqEl.textContent = v.seq == null ? 'ledger_seq: н/д' : 'ledger_seq: ' + v.seq;
  };
  const refresh = async () => {
    paint(megactxView(await probe('megactxView')));
    const s = await probe('soulLog');
    soul.textContent = s.cls.status === 'LIVE' ? '' : captionOf(s.cls);
  };
  const timer = setInterval(() => refresh().catch(() => {}), intervalMs);
  refresh().catch(() => {});
  return { destroy() { clearInterval(timer); } };
}

/** Ссылка на факт: только безопасный относительный путь с целым seq (для проверки в тестах). */
export const factHref = (seq) => (Number.isInteger(seq) && seq >= 0 ? safeHref('/#/soul?seq=' + seq) : null);

export const mount = (el) => mountMegactx(el);
