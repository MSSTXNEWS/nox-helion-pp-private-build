/* NOX · «Личность и память» - поведение НОКС в интерфейсе (Лист 1: личность, память M0-M7, состояния, инициатива, выбор специалистов).
   ЧЕСТНОСТЬ (канон): NOX - ИИ-система. Здесь «функциональные состояния» и настройки стиля, а не чувства и не сознание. Достоверность фактов - не ползунок.
   Правило данных: только реальные ответы эндпоинтов либо честное Н/Д / HOLD. Образцы оформления помечены «ОБРАЗЕЦ». Настройки хранятся локально (localStorage nox.life.*)
   и сервером пока НЕ применяются - об этом сказано на странице. Удаление памяти - только через очередь с отменой (Undo), без немедленного стирания. */
import { call } from '../api.js';
import { esc, toastUndo } from '../lib/db.js';
const LS = { g(k, d) { try { const v = localStorage.getItem('nox.life.' + k); return v == null ? d : JSON.parse(v); } catch { return d; } }, s(k, v) { try { localStorage.setItem('nox.life.' + k, JSON.stringify(v)); } catch { /* нет хранилища */ } } };
const TABS = [['persona', 'Личность и тон'], ['memory', 'Память'], ['states', 'Состояния'], ['initiative', 'Инициатива'], ['pros', 'Специалисты']];
const TONE = [['direct', 'Прямота', 'говорит по делу, без смягчений'], ['humor', 'Юмор', 'уместные шутки; 0 = только по делу'], ['warm', 'Теплота', 'внимание к общей истории и делу'], ['brief', 'Лаконичность', 'короче или подробнее'], ['init', 'Инициатива', 'как часто предлагает следующий шаг']];
const LEVELS = ['M0', 'M1', 'M2', 'M3', 'M4', 'M5', 'M6', 'M7'];
const HONEST = 'NOX - ИИ-система. Ниже функциональные состояния и настройки стиля работы, а не чувства и не сознание. Достоверность фактов - не ползунок: её нельзя «смягчить» или «усилить».';
const lvlOf = (it) => { const v = String(it?.level ?? it?.lvl ?? it?.tier ?? '').toUpperCase(); const m = v.match(/M?([0-7])/); return m ? 'M' + m[1] : ''; };
export async function mount(el) {
  const ac = new AbortController(), sig = ac.signal; let tab = LS.g('tab', 'persona'); let mem = null;
  const st = { tone: LS.g('tone', { direct: 50, humor: 30, warm: 50, brief: 50, init: 30 }), master: LS.g('master', true), inten: LS.g('inten', 'soft'), nostore: LS.g('nostore', false), proact: LS.g('proact', 'rare'), quiet: LS.g('quiet', true), queue: LS.g('queue', []) };
  const save = () => { for (const k of Object.keys(st)) LS.s(k, st[k]); LS.s('tab', tab); };
  el.innerHTML = `<div class="page life"><div class="page-h"><h1>Личность и память НОКС</h1></div>
    <p class="lf-honest" role="note"><b>Честно.</b> ${esc(HONEST)}</p>
    <div class="lf-tabs" role="tablist" aria-label="Разделы">${TABS.map(([id, t]) => `<button type="button" role="tab" class="lf-tab" id="lt-${id}" data-t="${id}" aria-controls="lp" aria-selected="${id === tab}">${t}</button>`).join('')}</div>
    <div class="lf-body" id="lp" role="tabpanel" tabindex="-1"></div></div>`;
  const body = el.querySelector('#lp'), local = '<p class="lf-local">Настройка сохраняется в этом браузере. Мозг её пока не получает: применится, когда подключён канал настроек.</p>';
  const views = {
    persona: () => `<section class="lf-card"><h2>Стиль общения</h2><p class="lf-sub">Как НОКС говорит. Это стиль подачи, а не «характер»: факты и источники остаются теми же.</p>
      ${TONE.map(([k, t, h]) => `<div class="lf-row"><label for="tn-${k}"><b>${t}</b><small>${h}</small></label><input type="range" id="tn-${k}" data-k="${k}" min="0" max="100" step="10" value="${st.tone[k]}" style="--p:${st.tone[k]}%" aria-valuetext="${st.tone[k]} из 100"><output for="tn-${k}">${st.tone[k]}</output></div>`).join('')}
      <div class="lf-btns"><button type="button" class="btn btn-secondary" id="tnReset">Сбросить к мягким</button></div>${local}</section>
      <section class="lf-card"><h2>Как это звучит</h2><p class="lf-sub">ОБРАЗЕЦ оформления: реальные реплики появятся из ответов мозга.</p><blockquote class="lf-sample" id="tnSample"></blockquote></section>`,
    memory: () => `<section class="lf-card"><h2>Уровни памяти M0-M7</h2><p class="lf-sub">Сколько записей на каждом уровне. Число показано только если сервер вернул уровень записи, иначе Н/Д.</p><div class="lf-lv" id="lv">${LEVELS.map((l) => `<div class="lf-l" data-l="${l}"><b>${l}</b><span>Н/Д</span></div>`).join('')}</div>
      <label class="lf-sw"><input type="checkbox" id="nostore" ${st.nostore ? 'checked' : ''}><span><b>Не хранить новое</b><small>НОКС не запоминает этот разговор. Уже сохранённое не удаляется.</small></span></label></section>
      <section class="lf-card"><h2>Что НОКС помнит</h2><div id="mem"><p class="lf-sub">Запрос…</p></div></section>
      <section class="lf-card"><h2>Очередь правок</h2><p class="lf-sub">Подтверждения, исправления и «забыть» ждут здесь. Любую можно отменить до отправки.</p><div id="q"></div></section>`,
    states: () => `<section class="lf-card"><h2>Функциональные состояния</h2><p class="lf-sub">Цвет и пульс интерфейса отражают реальные сигналы: тон диалога и статус служб. Это «настроение системы», а не заявление о чувствах.</p>
      <label class="lf-sw"><input type="checkbox" id="master" ${st.master ? 'checked' : ''}><span><b>Показывать состояния</b><small>Мастер-переключатель. Выключено: интерфейс полноценен без них.</small></span></label>
      <fieldset class="lf-seg" ${st.master ? '' : 'disabled'}><legend>Интенсивность</legend>${[['off', 'Без анимации'], ['soft', 'Мягко'], ['mid', 'Средне']].map(([v, t]) => `<label><input type="radio" name="inten" value="${v}" ${st.inten === v ? 'checked' : ''}><span>${t}</span></label>`).join('')}</fieldset></section>
      <section class="lf-card"><h2>Сейчас</h2><div class="lf-chips" id="mood"><span class="lf-chip na">Состояние: Н/Д</span></div><p class="lf-sub" id="moodSrc">Источник: /v7/state/mood_ui</p></section>`,
    initiative: () => `<section class="lf-card"><h2>Подсказки НОКС</h2><p class="lf-sub">НОКС может предложить следующий шаг. Такие реплики всегда помечены «подсказка», не прерывают работу и не отправляют ничего сами.</p>
      <fieldset class="lf-seg"><legend>Частота</legend>${[['off', 'Выкл.'], ['rare', 'Редко'], ['norm', 'Обычно']].map(([v, t]) => `<label><input type="radio" name="proact" value="${v}" ${st.proact === v ? 'checked' : ''}><span>${t}</span></label>`).join('')}</fieldset>
      <label class="lf-sw"><input type="checkbox" id="quiet" ${st.quiet ? 'checked' : ''}><span><b>Тихие часы</b><small>Ночью подсказки копятся, а не показываются.</small></span></label>${local}</section>
      <section class="lf-card"><h2>Как выглядит подсказка</h2><aside class="lf-tip" aria-label="Образец подсказки"><span class="lf-badge">подсказка</span><p>ОБРАЗЕЦ: «Заметки по проекту не обновлялись неделю. Открыть их?»</p><div class="lf-btns"><button type="button" class="btn btn-secondary" disabled>Открыть</button><button type="button" class="btn btn-ghost" disabled>Не сейчас</button></div></aside></section>`,
    pros: () => `<section class="lf-card"><h2>Кого и почему выбрал НОКС</h2><p class="lf-sub">Для каждого ответа можно увидеть роль, модель и причину выбора. Журнал заполняется только реальными решениями мозга.</p><div id="route"><p class="lf-sub">Запрос…</p></div></section>
      <section class="lf-card"><h2>Как читать запись</h2><div class="lf-route" aria-label="Образец записи"><span class="lf-badge sample">образец</span><dl><dt>Роль</dt><dd>Критик</dd><dt>Модель</dt><dd>n/d</dd><dt>Почему</dt><dd>Нужна независимая проверка выводов</dd><dt>Итог</dt><dd>ответ принят / доработан</dd></dl></div></section>`
  };
  const memItems = () => { const d = mem?.data; const a = Array.isArray(d) ? d : Array.isArray(d?.data) ? d.data : Array.isArray(d?.items) ? d.items : Array.isArray(d?.facts) ? d.facts : null; return a; };
  const renderMem = () => {
    const box = body.querySelector('#mem'); if (!box) return; const cls = mem?.cls, items = memItems();
    if (!cls || cls.status !== 'LIVE' || !items) { box.innerHTML = `<p class="lf-hold">${esc(cls?.status || 'Н/Д')}: ${esc(cls?.reason || 'память не отвечает')}. Записи не придуманы.</p>`; return; }
    const counts = {}; items.forEach((i) => { const l = lvlOf(i); if (l) counts[l] = (counts[l] || 0) + 1; });
    body.querySelectorAll('.lf-l').forEach((n) => { const c = counts[n.dataset.l]; n.querySelector('span').textContent = c != null ? String(c) : (items.some(lvlOf) ? '0' : 'Н/Д'); });
    box.innerHTML = items.length ? `<ul class="lf-mem">${items.slice(0, 40).map((it, i) => { const t = it.text || it.fact || it.content || JSON.stringify(it).slice(0, 160); return `<li data-i="${i}"><div class="lf-mt"><span class="lf-badge">${esc(lvlOf(it) || 'М?')}</span><p>${esc(String(t).slice(0, 300))}</p></div><small>источник: ${esc(it.source || 'Н/Д')} · уверенность: ${esc(it.confidence ?? 'Н/Д')} · дата: ${esc(it.date || it.ts || 'Н/Д')}</small><div class="lf-btns"><button type="button" class="btn btn-secondary" data-a="ok">Верно</button><button type="button" class="btn btn-secondary" data-a="fix">Исправить</button><button type="button" class="btn btn-ghost" data-a="del">Забыть</button></div></li>`; }).join('')}</ul>` : '<p class="lf-sub">Память пока пуста.</p>';
  };
  const renderQ = () => { const q = body.querySelector('#q'); if (!q) return; q.innerHTML = st.queue.length ? `<ul class="lf-mem">${st.queue.map((x, i) => `<li><div class="lf-mt"><span class="lf-badge">${x.a === 'del' ? 'забыть' : x.a === 'ok' ? 'верно' : 'правка'}</span><p>${esc(x.t)}</p></div><div class="lf-btns"><button type="button" class="btn btn-ghost" data-u="${i}">Отменить</button></div></li>`).join('')}</ul><p class="lf-local">Очередь пока локальная: отправка в память включится вместе с каналом /memory.</p>` : '<p class="lf-sub">Очередь пуста.</p>'; };
  const sample = () => { const s = body.querySelector('#tnSample'); if (!s) return; const t = st.tone; s.textContent = (t.direct > 60 ? 'Коротко: ' : 'Давайте посмотрим: ') + (t.brief > 60 ? 'есть два варианта.' : 'есть два варианта, и у каждого свои плюсы и риски.') + (t.humor >= 50 ? ' Пока без драмы, обещаю.' : '') + (t.warm >= 60 ? ' Помню, что для вас важна скорость.' : ''); };
  const route = async () => { const b = body.querySelector('#route'); if (!b) return; const r = await call('/v7/state/eval_top'); if (sig.aborted || !body.contains(b)) return; const d = r.data?.data ?? r.data; b.innerHTML = r.cls.status === 'LIVE' && d ? `<pre class="lf-pre">${esc(JSON.stringify(d, null, 1).slice(0, 1400))}</pre>` : `<p class="lf-hold">${esc(r.cls.status)}: ${esc(r.cls.reason || 'нет журнала решений')}. Решений для показа нет.</p>`; };
  const mood = async () => { const c = body.querySelector('#mood'); if (!c) return; const r = await call('/v7/state/mood_ui'); if (sig.aborted || !body.contains(c)) return; const d = r.data?.data ?? r.data; c.innerHTML = r.cls.status === 'LIVE' && d && typeof d === 'object' ? Object.entries(d).filter(([k]) => k !== 'status').slice(0, 8).map(([k, v]) => `<span class="lf-chip">${esc(k)}: <b>${esc(typeof v === 'object' ? JSON.stringify(v).slice(0, 40) : v)}</b></span>`).join('') || '<span class="lf-chip na">Состояние: Н/Д</span>' : `<span class="lf-chip na">${esc(r.cls.status)}: нет данных</span>`; };
  const show = (id) => { tab = id; save(); el.querySelectorAll('.lf-tab').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.t === id))); body.setAttribute('aria-labelledby', 'lt-' + id); body.innerHTML = views[id](); if (id === 'persona') sample(); if (id === 'memory') { if (mem) renderMem(); renderQ(); } if (id === 'states') mood(); if (id === 'pros') route(); };
  el.querySelector('.lf-tabs').addEventListener('click', (e) => { const b = e.target.closest('.lf-tab'); if (b) show(b.dataset.t); });
  el.querySelector('.lf-tabs').addEventListener('keydown', (e) => { if (!['ArrowRight', 'ArrowLeft'].includes(e.key)) return; const ids = TABS.map((t) => t[0]), i = ids.indexOf(tab), n = ids[(i + (e.key === 'ArrowRight' ? 1 : ids.length - 1)) % ids.length]; show(n); el.querySelector('#lt-' + n).focus(); });
  body.addEventListener('input', (e) => { const r = e.target.closest('input[type=range]'); if (!r) return; st.tone[r.dataset.k] = +r.value; r.nextElementSibling.textContent = r.value; r.style.setProperty('--p', r.value + '%'); r.setAttribute('aria-valuetext', r.value + ' из 100'); save(); sample(); });
  body.addEventListener('change', (e) => { const t = e.target; if (t.id === 'nostore') st.nostore = t.checked; else if (t.id === 'master') { st.master = t.checked; body.querySelector('.lf-seg')?.toggleAttribute('disabled', !t.checked); document.documentElement.dataset.noxLife = t.checked ? st.inten : 'off'; } else if (t.name === 'inten') { st.inten = t.value; document.documentElement.dataset.noxLife = st.master ? t.value : 'off'; } else if (t.name === 'proact') st.proact = t.value; else if (t.id === 'quiet') st.quiet = t.checked; save(); });
  body.addEventListener('click', (e) => {
    if (e.target.closest('#tnReset')) { st.tone = { direct: 50, humor: 30, warm: 50, brief: 50, init: 30 }; save(); show('persona'); return; }
    const u = e.target.closest('[data-u]'); if (u) { st.queue.splice(+u.dataset.u, 1); save(); renderQ(); return; }
    const a = e.target.closest('[data-a]'); if (!a) return; const li = a.closest('li'), items = memItems() || [], it = items[+li.dataset.i] || {}, t = String(it.text || it.fact || it.content || '').slice(0, 120), act = a.dataset.a;
    const item = { a: act, t, ts: Date.now() }; st.queue.push(item); save(); renderQ();
    if (act === 'del') toastUndo('Запись поставлена в очередь на забывание.', () => { const i = st.queue.indexOf(item); if (i >= 0) st.queue.splice(i, 1); save(); renderQ(); });
  });
  show(tab);
  call('/memory/api', { method: 'POST', body: { op: 'list' } }).then((r) => { if (sig.aborted) return; mem = { cls: r.cls, data: r.data }; renderMem(); });
  return () => ac.abort();
}
