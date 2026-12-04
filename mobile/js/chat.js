/* NOX mobile: экран 2 · Чат (Резонанс). POST /api/turn NDJSON, STOP, история диалогов (Dexie), markdown (marked+DOMPurify), честные состояния. */
import { $, $$, esc, ic, uid, ago, state, sheet, closeSheet, toast, route, go, ACTS, tbl, md, share, header, LS } from './core.js';
import { streamTurn, stopTurn, call } from './api.js';
import { lib } from './lib.js';

const DEPTHS = [['fast', 'Мгновенно'], ['auto', 'Обдуманно'], ['deep', 'Глубоко'], ['council', 'Совет']];
const SUGS = ['Составь план на неделю', 'Объясни простыми словами', 'Улучши мой текст', 'Переведи на английский'];

route('chat', { full: true, async render(v, rest) {
  const T = await tbl('convs'); let conv = rest[0] ? await T.get(rest[0]) : null;
  if (!conv) { const all = (await T.toArray()).sort((a, b) => b.ts - a.ts); conv = all[0] && !rest[0] && Date.now() - all[0].ts < 36e5 ? all[0] : { id: uid(), title: 'Новый диалог', ts: Date.now(), msgs: [] }; }
  let depth = LS.get('nox.depth', 'auto'), busy = false, ctl = null, turnId = null;
  v.innerHTML = `<div class="chat"><div class="hd"><button class="ib" data-go="#/home" aria-label="На Пульт">${ic('back')}</button><div class="ht"><b id="ctitle">${esc(conv.title)}</b><small id="csub">NOX · ИИ, не человек</small></div><button class="ib" data-act="c-list" aria-label="Диалоги">${ic('clock')}</button><button class="ib" data-act="c-depth" aria-label="Глубина ответа">${ic('sliders')}</button></div>
  <div class="msgs" id="msgs" role="log" aria-live="polite" aria-label="Диалог"></div>
  <div class="sugs" id="sugs">${SUGS.map((s) => `<button class="chip" data-act="c-sug" data-t="${esc(s)}">${esc(s)}</button>`).join('')}</div>
  <form class="composer" id="cf"><textarea id="ci" rows="1" placeholder="Сообщение NOX…" aria-label="Сообщение" enterkeyhint="send"></textarea><button type="submit" class="btn p" id="csend" aria-label="Отправить">${ic('up')}</button></form></div>`;
  const msgs = $('#msgs', v), ci = $('#ci', v), send = $('#csend', v);
  const save = async () => { if (!conv.msgs.length) return; conv.ts = Date.now(); if (conv.title === 'Новый диалог') conv.title = (conv.msgs.find((m) => m.role === 'user')?.content || 'Диалог').slice(0, 48); $('#ctitle', v).textContent = conv.title; await T.put(JSON.parse(JSON.stringify(conv))); };
  const row = async (m, i) => {
    const el = document.createElement('article'); el.className = 'm ' + (m.role === 'user' ? 'u' : 'a'); el.dataset.i = i;
    const html = m.role === 'user' ? `<p>${esc(m.content).replace(/\n/g, '<br>')}</p>` : m.content ? await md(m.content) : '<p class="mut">…</p>';
    el.innerHTML = `<div class="who">${m.role === 'user' ? 'Вы' : 'NOX · ИИ'}</div><div class="body">${html}</div>${m.role !== 'user' && !m.pending ? `<div class="meta">${m.via ? `<span>${esc(m.via)}</span>` : ''}${m.state ? state(m.state.status, m.state.reason) : ''}<button class="btn s" data-act="c-copy" data-i="${i}" aria-label="Копировать">${ic('copy')}</button><button class="btn s" data-act="c-share" data-i="${i}" aria-label="Поделиться">${ic('up')}</button><button class="btn s" data-act="c-mem" data-i="${i}" aria-label="В память">${ic('users')}</button></div>` : ''}`;
    return el;
  };
  const draw = async () => { msgs.replaceChildren(); for (let i = 0; i < conv.msgs.length; i++) msgs.append(await row(conv.msgs[i], i)); if (!conv.msgs.length) msgs.innerHTML = `<div style="padding:32px 24px;text-align:center;display:grid;gap:8px;justify-items:center"><div class="orb-w">${(await import('./core.js')).orb(96, 'idle', 'sm')}</div><b style="font:700 20px/28px Inter">Спросите что угодно</b><p class="mut">Я ИИ, не человек. Ответы могут быть неточными; важное проверяйте.</p></div>`; $('#sugs', v).style.display = conv.msgs.length ? 'none' : 'flex'; msgs.scrollTop = msgs.scrollHeight; };
  const setBusy = (b) => { busy = b; send.innerHTML = ic(b ? 'stop' : 'up'); send.setAttribute('aria-label', b ? 'Остановить' : 'Отправить'); send.type = b ? 'button' : 'submit'; };
  send.addEventListener('click', () => { if (busy) { ctl?.abort(); stopTurn(conv.id, turnId); } });
  const auto = () => { ci.style.height = 'auto'; ci.style.height = Math.min(140, ci.scrollHeight) + 'px'; }; ci.addEventListener('input', auto);
  const submit = async (text) => {
    if (!text || busy) return; ci.value = ''; auto();
    conv.msgs.push({ role: 'user', content: text, ts: Date.now() }); const am = { role: 'assistant', content: '', pending: true, ts: Date.now() }; conv.msgs.push(am); await draw(); setBusy(true); ctl = new AbortController(); $('#csub', v).textContent = 'думаю…';
    const el = msgs.lastElementChild; let raf = 0; const paint = () => { if (raf) return; raf = setTimeout(async () => { raf = 0; const b = $('.body', el); b.innerHTML = await md(am.content); msgs.scrollTop = msgs.scrollHeight; }, 90); };
    try {
      const done = await streamTurn({ cid: conv.id, message: text, mode: depth, signal: ctl.signal, onMeta: (f) => { turnId = f.turn_id || f.rid || turnId; }, onLevel: (lv, f) => { am.via = 'уровень: ' + String(lv || f.level || '').toUpperCase(); }, onDelta: (t) => { am.content += t; paint(); } });
      am.turn_id = done.turn_id || turnId; if (done.status === 'cancelled' || done.status === 'stopped') { am.via = (am.via || '') + ' · остановлено'; if (!am.content) am.content = '_Ход остановлен до первого фрагмента._'; }
    } catch (e) {
      const aborted = e.name === 'AbortError'; am.content = e.partial || am.content;
      const net = !e.http && !aborted; am.state = { status: aborted ? 'NA' : net ? 'OFFLINE' : e.http === 503 || e.http === 404 ? 'HOLD' : 'FAIL', reason: aborted ? 'остановлено пользователем' : (net ? 'нет связи с сервером: ' : '') + e.message };
      if (!am.content) am.content = '_Ответа нет._ ' + am.state.reason;
    } finally { clearTimeout(raf); am.pending = false; setBusy(false); ctl = null; $('#csub', v).textContent = 'NOX · ИИ, не человек'; await save(); await draw(); }
  };
  $('#cf', v).addEventListener('submit', (e) => { e.preventDefault(); submit(ci.value.trim()); });
  ci.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && matchMedia('(hover:hover)').matches) { e.preventDefault(); submit(ci.value.trim()); } });
  ACTS['c-sug'] = (a) => { ci.value = a.dataset.t; ci.focus(); auto(); };
  ACTS['c-copy'] = async (a) => { try { await navigator.clipboard.writeText(conv.msgs[+a.dataset.i].content); toast('Скопировано'); } catch { toast('Не удалось скопировать'); } };
  ACTS['c-share'] = (a) => share(conv.msgs[+a.dataset.i].content);
  ACTS['c-mem'] = async (a) => { const t = conv.msgs[+a.dataset.i].content.slice(0, 280); sheet(`<h3>Запомнить?</h3><p class="mut">Сохраню только этот текст на устройстве, с источником «из чата».</p><textarea class="in" id="ft" aria-label="Факт">${esc(t)}</textarea><div class="row2" style="margin-top:12px"><button class="btn p" data-act="c-mem-ok">Запомнить</button><button class="btn" data-act="close">Отмена</button></div>`); };
  ACTS['c-mem-ok'] = async () => { const text = $('#ft').value.trim(); if (text) await (await tbl('facts')).put({ id: uid(), text, kind: 'ИЗ ЧАТА', src: 'из чата · ' + new Date().toLocaleDateString('ru-RU'), ts: Date.now() }); closeSheet(); toast('Сохранено локально'); };
  ACTS['c-depth'] = () => sheet(`<h3>Глубина ответа</h3>${DEPTHS.map(([k, t]) => `<button class="li" data-act="c-set-depth" data-k="${k}"><span style="flex:1"><b>${t}</b><small>${{ fast: 'быстрый тир', auto: 'роутер выбирает сам', deep: 'основная модель', council: 'консилиум советников (если сервер поддерживает)' }[k]}</small></span>${k === depth ? ic('check') : ''}</button>`).join('')}`);
  ACTS['c-set-depth'] = (a) => { depth = a.dataset.k; LS.set('nox.depth', depth); closeSheet(); toast('Глубина: ' + DEPTHS.find((d) => d[0] === depth)[1]); };
  ACTS['c-list'] = async () => { const all = (await T.toArray()).sort((a, b) => b.ts - a.ts); sheet(`<h3>Диалоги</h3><button class="btn p" style="width:100%;margin-bottom:8px" data-act="c-new">${ic('plus')}Новый диалог</button>${all.map((c) => `<div style="display:flex;align-items:center;gap:4px"><button class="li" data-go="#/chat/${c.id}" style="flex:1"><span style="flex:1;min-width:0"><b style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(c.title)}</b><small>${ago(c.ts)} · ${c.msgs.length} сообщ.</small></span></button><button class="ib" data-act="c-del" data-id="${c.id}" aria-label="Удалить диалог">${ic('trash')}</button></div>`).join('') || '<p class="mut">Пока нет диалогов</p>'}`); };
  ACTS['c-new'] = async () => { closeSheet(); location.hash = '#/chat/' + uid(); };
  ACTS['c-del'] = async (a) => { await T.delete(a.dataset.id); closeSheet(); toast('Диалог удалён'); if (a.dataset.id === conv.id) go('#/chat/' + uid()); };
  /* подтянуть серверную историю, если локально пусто (GET /api/conv/<id>) */
  if (!conv.msgs.length) { const r = await call('/api/conv/' + encodeURIComponent(conv.id), { timeout: 3000 }); const arr = r.data && (r.data.messages || r.data.msgs); if (Array.isArray(arr)) conv.msgs = arr.map((m) => ({ role: m.role === 'user' ? 'user' : 'assistant', content: m.content || m.text || '', ts: m.ts || Date.now() })); }
  await draw(); lib('marked').catch(() => {}); lib('dompurify').catch(() => {});
  return () => { ctl?.abort(); };
} });
