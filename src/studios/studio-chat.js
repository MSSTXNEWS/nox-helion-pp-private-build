/* NOX · СТУДИЙНЫЙ ЧАТ (DES-STUDIO-CHAT-000). Структура: ЭТАПЫ студии · лента чата · быстрые действия · карточки-результаты (контракт id/type/title/payload/refs/status/version).
   Честно: ответ только от НОКС (иначе HOLD/OFFLINE и ничего не сохраняется); карточка не выдумывается — её создаёт человек из ответа или студия из реальных данных (выписка из корпуса). */
import { sdb, esc, askBrain, stateHtml, uid } from './common.js';
import { DEFS, validateCard } from './registry.js';

export async function mountStudioChat(host, id, hooks = {}) {
  const def = DEFS[id]; if (!def) return () => {};
  const stage0 = def.stages[0]; let stage = stage0, busy = null;
  host.innerHTML = `<section class="st-chat panel" aria-labelledby="sc-h-${id}"><div class="st-h"><h3 id="sc-h-${id}" style="margin:0;font-size:17px">Чат студии «${esc(def.title)}»</h3><span id="scS-${id}">${stateHtml('HOLD', 'роли каскада пока локальные (domain_registry на сервере не подключён)', 'studio-chat')}</span></div>
  <nav aria-label="Этапы студии"><ol class="st-stages">${def.stages.map((s, i) => `<li><button class="st-btn" type="button" data-st="${esc(s)}" aria-current="${i === 0 ? 'step' : 'false'}">${i + 1}. ${esc(s)}</button></li>`).join('')}</ol></nav>
  <div class="st-chat-grid"><div class="st-col"><div class="st-log" role="log" aria-live="polite" aria-label="Сообщения" data-empty="${esc(({ writer: 'Спросите НОКС про сюжет, структуру или стиль текста.', designer: 'Опишите макет: назначение, формат, цвета. НОКС предложит композицию.', legal: 'Задайте вопрос по вашим источникам. НОКС ответит только с цитатами.', photo: 'Опишите, что поправить в кадре: свет, цвет, кадрирование.', video: 'Расскажите про ролик: сценарий, монтаж, длительность.', music: 'Опишите настроение и жанр, НОКС поможет с аранжировкой.', translator: 'Вставьте фрагмент или задайте вопрос о терминах и стиле перевода.' })[id] || 'Задайте вопрос НОКС.')}"></div><div class="st-bar quick" role="group" aria-label="Быстрые действия">${def.quick.map((q) => `<button class="st-btn" type="button" data-q="${esc(q)}">${esc(q)}</button>`).join('')}</div>
   <form class="st-bar"><label class="sr-only" for="scI-${id}">Сообщение</label><textarea id="scI-${id}" rows="2" maxlength="4000" placeholder="Задача для студии…" style="flex:1;min-width:200px"></textarea><button class="st-btn pri" type="submit">Отправить</button><button class="st-btn" type="button" data-stop hidden>Стоп</button></form></div>
   <div class="st-col"><h4 style="margin:0;font-size:14px">Карточки <span class="dim" data-cnt></span></h4><ul class="st-list st-cards" aria-label="Карточки студии"></ul></div></div></section>`;
  const $ = (s) => host.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal }), log = $('.st-log'), cardsEl = $('.st-cards');
  const setState = (st, r) => { $(`#scS-${id}`).innerHTML = stateHtml(st, r, '/api/turn'); };
  const addMsg = async (role, text, extra = {}) => { const m = { id: uid(), studio: id, role, text, stage, ts: Date.now(), ...extra }; await sdb.chat.put(m); paintMsg(m); return m; };
  function paintMsg(m) {
    const d = document.createElement('div'); d.className = 'st-msg-b'; d.dataset.role = m.role; d.dataset.id = m.id;
    d.innerHTML = `<div class="dim mono">${m.role === 'user' ? 'Вы' : m.role === 'nox' ? 'НОКС' : 'Система'} · ${esc(m.stage || '')}</div><div class="st-msg-t">${esc(m.text)}</div>${m.role === 'nox' && !m.local ? `<div class="st-bar"><label class="sr-only" for="sct-${m.id}">Тип карточки</label><select id="sct-${m.id}">${def.cards.filter((c) => !c.onlyFromCorpus).map((c) => `<option value="${c.type}">${esc(c.title)}</option>`).join('')}</select><button class="st-btn" type="button" data-save="${m.id}">В карточку</button></div>` : ''}`;
    log.append(d); log.scrollTop = log.scrollHeight;
  }
  const mkCard = async (c) => { const errs = validateCard(def, c); if (errs.length) { hooks.onError?.(errs); return null; } await sdb.cards.put(c); await paintCards(); return c; };
  async function paintCards() {
    const L = (await sdb.cards.where('studio').equals(id).toArray()).sort((a, b) => b.ts - a.ts); $('[data-cnt]').textContent = `· ${L.length}`;
    cardsEl.innerHTML = L.length ? L.map((c) => { const errs = validateCard(def, c); const t = def.cards.find((x) => x.type === c.type); if (errs.length) return `<li class="st-sug"><b>Карточка невалидна, не показана</b><div class="st-note">${esc(errs.join('; '))}</div><button class="st-btn" data-del="${c.id}" type="button">Удалить</button></li>`;
      return `<li class="st-sug" data-status="${c.status}"><div class="st-bar"><b style="flex:1">${esc(t.title)} · v${c.version}</b><span class="st-pill" data-st="${c.status === 'accepted' ? 'LIVE' : c.status === 'rejected' ? 'FAIL' : 'HOLD'}">${c.status === 'accepted' ? 'принята' : c.status === 'rejected' ? 'отклонена' : 'черновик'}</span></div><div class="dim mono">этап: ${esc(c.stage)}${c.refs.length ? ' · ' + esc(c.refs.join(', ')) : ''}</div><label class="sr-only" for="cp-${c.id}">Текст карточки</label><textarea id="cp-${c.id}" data-edit="${c.id}" rows="3" style="width:100%">${esc(c.payload.text)}</textarea>
      <div class="st-sug-act"><button class="st-btn" type="button" data-open="${c.id}">Применить в студии</button><button class="st-btn" type="button" data-ok="${c.id}">Принять</button><button class="st-btn" type="button" data-no="${c.id}">Отклонить</button><button class="st-btn" type="button" data-del="${c.id}" aria-label="Удалить карточку ${esc(t.title)}">Удалить</button></div></li>`; }).join('') : '<li class="st-note">Карточек пока нет. Сохраняйте ответы НОКС как карточки или создавайте их из данных студии.</li>';
  }
  on(host, 'click', async (e) => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.st) { stage = b.dataset.st; host.querySelectorAll('.st-stages [data-st]').forEach((x) => x.setAttribute('aria-current', x === b ? 'step' : 'false')); return; }
    if (b.dataset.q) { $('textarea').value = b.dataset.q; $('textarea').focus(); return; }
    if (b.dataset.save) { const m = await sdb.chat.get(b.dataset.save), type = host.querySelector(`#sct-${m.id}`).value; const c = await mkCard({ id: uid(), studio: id, type, title: (def.cards.find((x) => x.type === type)).title, payload: { text: m.text }, refs: [`сообщение ${new Date(m.ts).toLocaleTimeString('ru')}`], status: 'draft', version: 1, stage: m.stage, ts: Date.now() }); if (c) b.textContent = 'Сохранено ✓'; return; }
    const cid = b.dataset.open || b.dataset.ok || b.dataset.no || b.dataset.del; if (!cid) return; const c = await sdb.cards.get(cid); if (!c) return;
    if (b.dataset.del) { await sdb.cards.delete(cid); return paintCards(); }
    if (b.dataset.ok) c.status = 'accepted'; if (b.dataset.no) c.status = 'rejected'; if (b.dataset.open) { const r = hooks.onApply ? await hooks.onApply(c) : 'У этой студии нет автоприменения: карточка остаётся рабочей заметкой.'; b.closest('.st-sug').querySelector('.st-note')?.remove(); b.closest('.st-sug').insertAdjacentHTML('beforeend', `<p class="st-note" role="status">${esc(r || 'применено')}</p>`); return; }
    c.version += 1; c.ts = Date.now(); await sdb.cards.put(c); paintCards();
  });
  on(host, 'change', async (e) => { const t = e.target.closest('[data-edit]'); if (!t) return; const c = await sdb.cards.get(t.dataset.edit); if (!c || c.payload.text === t.value) return; c.payload.text = t.value; c.version += 1; c.ts = Date.now(); if (!validateCard(def, c).length) { await sdb.cards.put(c); paintCards(); } else { t.setAttribute('aria-invalid', 'true'); } });
  document.addEventListener('studio-chat-addcard', async (e) => { const d = e.detail; if (d.studio !== id) return; await mkCard({ id: uid(), studio: id, status: 'draft', version: 1, stage, ts: Date.now(), refs: [], ...d }); }, { signal: ac.signal });
  on($('[data-stop]'), 'click', () => busy?.abort());
  on($('form'), 'submit', async (e) => {
    e.preventDefault(); if (busy) return; const ta = $('textarea'), text = ta.value.trim(); if (!text) return; ta.value = ''; await addMsg('user', text);
    let ctx = ''; if (hooks.beforeAsk) { const r = await hooks.beforeAsk(text); if (r?.reply) { await addMsg('sys', r.reply, { local: true }); setState('LIVE', 'гард корпуса сработал локально: модель не вызывалась'); return; } ctx = r?.context || ''; }
    const own = hooks.context?.() || '';
    busy = new AbortController(); $('[data-stop]').hidden = false; const tmp = document.createElement('div'); tmp.className = 'st-msg-b'; tmp.dataset.role = 'nox'; tmp.innerHTML = '<div class="dim mono">НОКС · …</div><div class="st-msg-t"></div>'; log.append(tmp);
    const r = await askBrain({ cid: 'sc-' + id, signal: busy.signal, prompt: `${def.role}\nЭтап: ${stage}.${own ? `\nКонтекст студии:\n${own}` : ''}${ctx ? `\nФрагменты источников (единственное допустимое основание):\n${ctx}` : ''}\n\nЗапрос: ${text}`, onDelta: (t) => { tmp.querySelector('.st-msg-t').textContent = t; log.scrollTop = log.scrollHeight; } });
    tmp.remove(); busy = null; $('[data-stop]').hidden = true;
    if (!r.ok) { setState(r.state === 'ABORT' ? 'NA' : r.state, r.reason); await addMsg('sys', r.state === 'ABORT' ? 'Остановлено.' : `НОКС недоступен (${r.state}): ${r.reason}. Ничего не придумано и не сохранено.`, { local: true }); return; }
    setState('LIVE', 'ответ получен от НОКС'); await addMsg('nox', r.text);
  });
  for (const m of (await sdb.chat.where('studio').equals(id).toArray()).sort((a, b) => a.ts - b.ts).slice(-40)) paintMsg(m);
  await paintCards();
  return () => { ac.abort(); busy?.abort(); };
}
