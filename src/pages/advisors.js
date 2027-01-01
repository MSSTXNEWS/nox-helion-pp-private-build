/* NOX · Помощник (советники): пять колонок по ТЗ (список | волны | лента | вопросы | реестр), центр по ref18 — нейрооблако.
   Готовое: Deep Chat (MIT) — лента; 3d-force-graph (MIT) — облако; augmented-ui. Протокол хода — /api/turn mode:'council'.
   Каталог советников — настоящий файл data/advisors_free.json (это конфигурация, не живой статус). */
import '../../vendor/deep-chat/deepChat.bundle.js';
import { call, streamTurn } from '../api.js';
import { why } from '../ai.js';
import { assets, glassify, orb, cloud } from '../consilium/cloud.js';

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const PIN = 'nox.advisor.pin';
const pin = { get() { try { return localStorage.getItem(PIN) || ''; } catch { return ''; } }, set(v) { try { v ? localStorage.setItem(PIN, v) : localStorage.removeItem(PIN); } catch { /* нет хранилища */ } } };
const COL = ['#e8a254', '#c9a57a', '#d9764a', '#f0c060', '#b2402c', '#a58f74'];
const ASK = ['Разбери моё решение: доводы за и против', 'Найди слабые места в плане', 'Сравни два варианта и выбери', 'Какие риски я не вижу?', 'Проверь факты в тексте', 'Предложи третий путь'];

export async function advisors(el, sig) {
  assets(); el.style.height = '100%';
  el.innerHTML = `<div class="adv5" data-noart><section aria-label="Советники"><h2 class="c5-h">Советники</h2><div id="a5List" role="group" aria-label="Закрепить советника"></div></section>
    <section aria-label="Волны"><h2 class="c5-h">Волны</h2><div id="a5Waves"></div></section>
    <section class="a5-mid" aria-label="Чат с советниками"><h2 class="c5-h">Помощник · совет</h2><div class="c5-cloud" role="img" aria-label="Связи советников по волнам"></div></section>
    <section aria-label="Вопросы"><h2 class="c5-h">Вопросы совету</h2><div id="a5Ask">${ASK.map((t) => `<button type="button" class="c5-btn">${t}</button>`).join('')}</div></section>
    <section aria-label="Реестр"><h2 class="c5-h">Карточка советника</h2><div id="a5Card"></div><h2 class="c5-h">Живой реестр</h2><div id="a5Reg" class="a5-card" role="status">проверяю…</div></section></div>`;
  const $ = (s) => el.querySelector(s); glassify(el.querySelectorAll('.adv5>section'));

  /* лента — готовый Deep Chat, здесь только адаптер к /api/turn */
  const dc = document.createElement('deep-chat');
  dc.style.cssText = 'display:block;border:0;background:transparent;color:#f1e4d0';
  const bubble = { borderRadius: '10px', background: 'rgba(14,10,8,.55)', color: '#f1e4d0', border: '1px solid rgba(255,226,180,.25)' };
  dc.messageStyles = { default: { shared: { bubble }, user: { bubble: { background: 'rgba(232,150,70,.36)' } } } };
  dc.avatars = { ai: { src: orb() }, user: { src: orb('#b2402c') } };
  dc.textInput = { placeholder: { text: 'Вопрос совету…' }, styles: { container: { background: 'rgba(14,10,8,.5)', border: '1px solid rgba(255,226,180,.45)', color: '#f1e4d0', width: 'calc(100% - 56px)', marginRight: '40px' }, text: { color: '#f1e4d0' } } };
  dc.errorMessages = { displayServiceErrorMessages: true };
  const cid = 'advisors-' + Math.random().toString(36).slice(2, 10);
  dc.connect = { stream: true, handler: async (body, signals) => {
    const text = String(body?.messages?.at(-1)?.text || '').trim(); signals.onOpen(); if (!text) return signals.onClose();
    const ac = new AbortController(); signals.stopClicked.listener = () => ac.abort(); sig.addEventListener('abort', () => ac.abort(), { once: true });
    let got = false;
    try { await streamTurn({ cid, message: text, mode: 'council', signal: ac.signal, onDelta: (t) => { got = true; signals.onResponse({ text: t }); } }); if (!got) signals.onResponse({ text: 'Ответа нет.' }); }
    catch (e) { signals.onResponse({ text: (got ? '\n\n' : '') + (e.name === 'AbortError' ? 'Остановлено.' : 'Ошибка: ' + why(e)) }); }
    signals.onClose();
  } };
  $('.a5-mid').append(dc);
  $('#a5Ask').addEventListener('click', (e) => { const b = e.target.closest('button'), i = dc.shadowRoot?.querySelector('#text-input'); if (!b || !i) return; i.classList.remove('text-input-placeholder'); i.textContent = b.textContent; i.dispatchEvent(new InputEvent('input', { bubbles: true })); i.focus(); }, { signal: sig });

  const r = await call('./data/advisors_free.json'); if (sig.aborted) return;
  const list = r.data?.providers || [];
  const max = Math.max(1, ...list.map((p) => +p.rpm || 0)), maxD = Math.max(1, ...list.map((p) => +p.daily || 0));
  const name = (p) => `Советник ${p.prio}`;
  const card = (p) => { $('#a5Card').innerHTML = p ? `<div class="a5-card"><b>${name(p)} · волна ${esc(p.prio)}</b>роль: ${esc(p.role)}<br>в минуту: ${esc(p.rpm)}<div class="a5-bar"><i style="--v:${p.rpm / max * 100}%"></i></div>в сутки: ${esc(p.daily)}<div class="a5-bar"><i style="--v:${p.daily / maxD * 100}%"></i></div>обучается на данных: ${p.trains_on_data ? 'да, только публичное' : 'нет'}<br>${pin.get() === String(p.id ?? p.prio) ? 'закреплён в этом браузере' : 'выбор по волнам'}</div>` : '<div class="a5-card">Нет данных</div>'; };
  const draw = () => {
    $('#a5List').innerHTML = list.map((p, i) => `<button type="button" class="c5-btn" data-i="${i}" aria-pressed="${pin.get() === String(p.id ?? p.prio)}"><img class="c5-orb" alt="" src="${orb(COL[i % COL.length])}"><span>${name(p)}<small>${esc(p.role)}</small></span></button>`).join('') || `<div class="a5-card">Нет данных</div>`;
  };
  $('#a5List').addEventListener('click', (e) => { const b = e.target.closest('[data-i]'); if (!b) return; const p = list[+b.dataset.i], v = String(p.id ?? p.prio); pin.set(pin.get() === v ? '' : v); draw(); card(p); }, { signal: sig });
  $('#a5Waves').innerHTML = list.map((p) => `<div class="a5-card"><b>Волна ${esc(p.prio)}</b>${esc(p.role)} · ${esc(p.rpm)} в мин<div class="a5-bar"><i style="--v:${p.rpm / max * 100}%"></i></div></div>`).join('') || '<div class="a5-card">Нет данных</div>';
  draw(); card(list[0]);

  /* облако: ядро → советники → роли */
  const roles = [...new Set(list.map((p) => p.role))];
  const nodes = [{ id: 'nox', name: 'NOX', color: '#fff0d6', val: 8 }, ...roles.map((x) => ({ id: 'r' + x, name: 'роль: ' + x, color: '#b2402c', val: 3 })), ...list.map((p, i) => ({ id: 'a' + i, name: name(p), color: COL[i % COL.length], val: 4 }))];
  const links = [...roles.map((x) => ({ source: 'nox', target: 'r' + x })), ...list.map((p, i) => ({ source: 'r' + p.role, target: 'a' + i })), ...list.slice(1).map((p, i) => ({ source: 'a' + i, target: 'a' + (i + 1) }))];
  cloud($('.c5-cloud'), { nodes, links }, sig);

  const g = await call('/council/registry', { timeout: 4000 }); if (sig.aborted) return;
  const d = g.data?.data ?? g.data, arr = g.cls.status === 'LIVE' ? (Array.isArray(d) ? d : d?.roles || d?.advisors) : null;
  $('#a5Reg').innerHTML = Array.isArray(arr) && arr.length ? arr.map((x) => `<div>${esc(x.role || x.name || x.id)} — ${esc(x.status || x.state || 'нет данных')}</div>`).join('') : 'Нет данных: реестр движка не отвечает. Слева — файл настроек, это не живой статус.';
}
