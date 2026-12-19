/* DSN-216 · OWNER_QUEUE (#/owner): очередь решений владельца. Интерфейс не выполняет действие сам — пишет решение в очередь.
   Источник списка: OWNER_QUEUE.md на K1; эндпоинта в каноне нет → HOLD. Оффлайн — список из кэша.
   Класс OWNER (канон F0-09: безопасность и модерация, деньги и ключи, лицензии, необратимое удаление, видимость репо, SSH, аренда, TRAIN_OK, деплой):
   закрывается только через диалог с подтверждением — одного клика недостаточно.
   Пункт без класса или без источника не показывается (учитывается в счётчике скрытых). Решение записывается один раз (ключ = id пункта). */
import { probe, payloadOf, captionOf, esc, safeHref, cache } from './ai-core.js';
import { enqueue } from './ai-offline.js';

export const CLASSES = Object.freeze(['OWNER', 'HOLD', 'AUTO']);
export const FILTERS = Object.freeze(['ALL', ...CLASSES]);

/** Разбор списка. Возвращает { items, hidden }. */
export function parseOwnerQueue(res) {
  const p = payloadOf(res);
  const arr = Array.isArray(p) ? p : (Array.isArray(p?.items) ? p.items : []);
  const items = [];
  let hidden = 0;
  for (const x of arr) {
    const src = safeHref(x?.source_url) || (typeof x?.source === 'string' && x.source.trim() ? x.source.trim() : null);
    if (!x || typeof x.id !== 'string' || !CLASSES.includes(x.cls) || !src || typeof x.title !== 'string' || !x.title.trim()) { hidden++; continue; }
    items.push({ id: x.id, cls: x.cls, title: x.title.trim(), why: typeof x.why === 'string' ? x.why.trim() : '', source: src, href: safeHref(x?.source_url) });
  }
  return { items, hidden };
}

/** Вид списка: состояние, пункты с отметкой «решение записано», счётчик «N ожидает». */
export function ownerView(res, decisions, filter = 'ALL') {
  let state = res.cls.status.toLowerCase(), parsed = null, note = '';
  if (res.cls.status === 'LIVE') { parsed = parseOwnerQueue(res); cache.set('owner', parsed); }
  else if (res.cls.status === 'OFFLINE' && cache.get('owner')) { parsed = cache.get('owner'); state = 'offline'; note = 'оффлайн — список из кэша'; }
  if (!parsed) return { state, text: captionOf(res.cls), items: [], waiting: 0, hidden: 0 };
  const all = parsed.items.map((it) => ({ ...it, decided: decisions[it.id]?.value && decisions[it.id].value !== 'later' ? decisions[it.id].value : null }));
  const shown = filter === 'ALL' ? all : all.filter((it) => it.cls === filter);
  const waiting = all.filter((it) => !it.decided).length;
  return { state, text: note, items: shown, waiting, hidden: parsed.hidden };
}

/** Решение пункта: один раз; класс OWNER требует подтверждения (confirmed === true). */
export function decideOwner(item, value, decisions, { confirmed = false, now = Date.now() } = {}) {
  if (decisions[item.id]?.value && decisions[item.id].value !== 'later') return { ok: false, reason: 'решение уже записано' };
  if (item.cls === 'OWNER' && confirmed !== true) return { ok: false, reason: 'пункт класса OWNER: нужно подтверждение в диалоге' };
  if (!['approve', 'reject', 'later'].includes(value)) return { ok: false, reason: 'неизвестное решение' };
  if (value === 'later') return { ok: true, reason: 'отложено: пункт остаётся в очереди' };   // «позже» не является решением
  decisions[item.id] = { value, at: now };
  cache.set('decisions', decisions);
  const q = enqueue({ kind: 'owner_decision', endpoint: null, body: { item: item.id, value }, now, key: 'owner-' + item.id });
  return { ok: true, reason: q.ok ? 'записано в очередь; действие не выполнено, на сервер не отправлено (эндпоинт не назван)' : q.reason };
}

const CLS_TEXT = Object.freeze({ OWNER: 'владелец (OWNER)', HOLD: 'ждёт внешнего шага (HOLD)', AUTO: 'авто (AUTO)' });

export function mountOwner(root, { intervalMs = 20000 } = {}) {
  root.innerHTML = `
    <section class="ai-own" aria-labelledby="aiOwnH">
      <h2 id="aiOwnH" class="ai-own__h">Очередь решений владельца</h2>
      <p class="ai-own__count" role="status" aria-live="polite"></p>
      <p class="ai-own__state" role="status" aria-live="polite"></p>
      <div class="ai-own__filters" role="group" aria-label="фильтр по классу"></div>
      <ul class="ai-own__list"></ul>
      <dialog class="ai-own__dlg" aria-labelledby="aiOwnDlgH">
        <form method="dialog" class="ai-own__dlgform">
          <h3 id="aiOwnDlgH">Подтвердите решение</h3>
          <p class="ai-own__dlgtext"></p>
          <label><input type="checkbox" name="ack" required> Я понимаю: решение записывается, а действие выполнит владелец отдельным шагом</label>
          <div class="ai-own__dlgacts">
            <button type="button" class="ai-btn ai-btn--quiet" data-act="cancel">отмена</button>
            <button type="button" class="ai-btn" data-act="confirm">записать решение</button>
          </div>
        </form>
      </dialog>
    </section>`;
  const count = root.querySelector('.ai-own__count'), st = root.querySelector('.ai-own__state'), fWrap = root.querySelector('.ai-own__filters'),
    list = root.querySelector('.ai-own__list'), dlg = root.querySelector('.ai-own__dlg'), dlgText = root.querySelector('.ai-own__dlgtext'),
    ack = dlg.querySelector('input[name=ack]');
  let filter = 'ALL', pending = null, last = null;
  fWrap.innerHTML = FILTERS.map((f) => `<button type="button" class="ai-btn ai-btn--chip" data-f="${f}" aria-pressed="${f === filter}">${f === 'ALL' ? 'все' : esc(f)}</button>`).join('');
  const LABEL = { OWNER: 'OWNER', HOLD: 'HOLD', AUTO: 'AUTO' };

  const paint = () => {
    if (!last) return;
    const decisions = cache.get('decisions') ?? {};
    const v = ownerView(last, decisions, filter);
    count.textContent = v.waiting ? `${v.waiting} ожидает` : '0 ожидает';
    st.textContent = v.text;
    fWrap.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.f === filter)));
    list.innerHTML = v.items.length ? v.items.map((it) => `
      <li class="ai-own__item" data-cls="${esc(it.cls)}" data-id="${esc(it.id)}">
        <p class="ai-own__cls"><span class="ai-badge">${esc(LABEL[it.cls])}</span> ${esc(CLS_TEXT[it.cls])}</p>
        <h3 class="ai-own__title">${esc(it.title)}</h3>
        ${it.why ? `<p class="ai-own__why"><b>Почему:</b> ${esc(it.why)}</p>` : ''}
        <p class="ai-own__src">источник: ${it.href ? `<a href="${esc(it.href)}">открыть</a>` : esc(it.source)}</p>
        ${it.decided ? `<p class="ai-own__done" role="status">решение записано: ${esc(it.decided)} (ровно один раз)</p>`
          : `<div class="ai-own__acts" role="group" aria-label="решение">
               <button type="button" class="ai-btn" data-v="approve">принять</button>
               <button type="button" class="ai-btn" data-v="reject">отклонить</button>
               <button type="button" class="ai-btn ai-btn--quiet" data-v="later">позже</button>
             </div>`}
      </li>`).join('')
      : `<li class="ai-own__empty">${v.waiting === 0 && !v.hidden ? '0 ожидает' : '0 ожидает в этом классе'}${v.hidden ? ' · скрыто без класса или источника: ' + v.hidden : ''}</li>`;
  };
  const apply = (item, value, confirmed) => {
    const r = decideOwner(item, value, cache.get('decisions') ?? {}, { confirmed });
    st.textContent = r.reason; paint();
  };

  fWrap.addEventListener('click', (e) => { const b = e.target.closest('button[data-f]'); if (!b) return; filter = b.dataset.f; paint(); });
  list.addEventListener('click', (e) => {
    const b = e.target.closest('button[data-v]'); if (!b) return;
    const li = b.closest('.ai-own__item'), item = (last && parseOwnerQueue(last).items.find((x) => x.id === li.dataset.id)) || null;
    if (!item) return;
    if (item.cls === 'OWNER') { pending = { item, value: b.dataset.v }; dlgText.textContent = `«${item.title}» — ${b.textContent}. Действие выполнит владелец отдельным шагом.`; ack.checked = false; dlg.showModal(); return; }
    apply(item, b.dataset.v, false);
  });
  dlg.querySelector('[data-act=cancel]').addEventListener('click', () => { pending = null; dlg.close(); });
  dlg.querySelector('[data-act=confirm]').addEventListener('click', () => {
    if (!pending || !ack.checked) { st.textContent = 'отметьте подтверждение, чтобы записать решение'; return; }
    const p = pending; pending = null; dlg.close(); apply(p.item, p.value, true);
  });
  const refresh = async () => { last = await probe('ownerQueue'); paint(); };
  const timer = setInterval(() => refresh().catch(() => {}), intervalMs);
  refresh().catch(() => {});
  return { destroy() { clearInterval(timer); } };
}

export const mount = (el) => mountOwner(el);
