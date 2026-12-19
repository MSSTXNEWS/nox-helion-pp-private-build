/* NOX · Persona: память (факты + заметки Markdown) и привязка голоса. Всё локально (localStorage), на сервер не уходит.
   Факты: {id,t,src,ts}; src — «владелец»|«импорт». Заметки редактирует Milkdown (vendor/milkdown, MIT; версия 7.25.0 — выбор канона за владельцем).
   Голос: список движков из GET /v7/voice/status; нет ответа → «нет данных», выбор не подделывается. */
import { esc, loadScript } from './lib/db.js';
import { call } from './api.js';
import { loadCss } from './lib/css.js';

export const MEM_KEY = 'nox.persona.memory.v1', NOTES_KEY = 'nox.persona.notes', VOICE_KEY = 'nox.persona.voice';
export const MAX_FACTS = 500, MAX_LEN = 500;
/* голос по умолчанию — решение владельца 19.12: Piper ru_RU-dmitri-medium (позже NOX меняет сам); других голосов веб не придумывает */
export const DEFAULT_VOICE = 'Piper ru_RU-dmitri-medium';
/** выбор из списка K1: сохранённый (если есть в списке) → движок, похожий на dmitri → '' (без выдумок) */
export function pickVoice(list, saved) { const L = Array.isArray(list) ? list : []; if (saved && L.includes(saved)) return saved; return L.find((x) => /dmitri/i.test(x)) || ''; }

/** нормализация списка фактов: строки/объекты → [{id,t,src,ts}], без пустых и дублей (по тексту, без регистра), не более MAX_FACTS */
export function normalizeFacts(list, src = 'импорт') {
  const seen = new Set(), out = [];
  for (const x of Array.isArray(list) ? list : []) {
    const t = String(typeof x === 'string' ? x : x?.t ?? x?.text ?? '').replace(/\s+/g, ' ').trim().slice(0, MAX_LEN);
    const k = t.toLowerCase(); if (!t || seen.has(k)) continue; seen.add(k);
    const ts = Number.isFinite(+x?.ts) && +x.ts > 0 ? +x.ts : 0;
    out.push({ id: String(x?.id || 'f' + out.length + '-' + k.length), t, src: x?.src === 'владелец' ? 'владелец' : src, ts });
    if (out.length >= MAX_FACTS) break;
  }
  return out;
}
/** слияние импорта в текущие факты: новые добавляются, существующие не затираются */
export function mergeFacts(cur, incoming) { return normalizeFacts([...cur, ...normalizeFacts(incoming)]); }
/** список движков из ответа /v7/voice/status (tts | tts_engines; строки или {name}) */
export function voiceEngines(d) { const t = d && (d.tts ?? d.tts_engines); return Array.isArray(t) ? t.map((x) => (typeof x === 'string' ? x : x?.name)).filter(Boolean) : []; }

const rd = (k, def) => { try { return JSON.parse(localStorage.getItem(k)) ?? def; } catch { return def; } };
const wr = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } };

export function mountPersonaMemory(host, { signal } = {}) {
  loadCss('./src/studio-layers.css');
  const sec = document.createElement('section'); sec.className = 'panel pm'; sec.setAttribute('aria-label', 'Память и голос персоны');
  sec.innerHTML = `<h2 class="nx-il-font-size-16px">Память персоны</h2>
  <p class="dim">Факты и заметки хранятся только в этом браузере. Экспорт и импорт — JSON.</p>
  <div class="ly-row"><input id="pmT" aria-label="Новый факт" maxlength="${MAX_LEN}" placeholder="Факт о владельце или персоне"><button type="button" class="ly-t" id="pmAdd">Добавить</button>
  <button type="button" class="ly-t" id="pmEx">Экспорт JSON</button><label class="ly-t">Импорт JSON<input id="pmIm" type="file" accept="application/json,.json" hidden></label></div>
  <ul class="pm-l" id="pmL" aria-label="Факты"></ul><p role="status" class="dim" id="pmM"></p>
  <h3 class="nx-il-font-size-14px">Заметки (Markdown)</h3><div id="pmN" class="pm-n"></div>
  <h3 class="nx-il-font-size-14px">Голос персоны</h3><div class="ly-row"><select id="pmV" aria-label="Голосовой движок"><option value="">нет данных</option></select><span class="dim" id="pmVs" role="status">проверяю /v7/voice/status…</span></div>`;
  host.append(sec);
  const $ = (s) => sec.querySelector(s), on = (n, e, f) => n.addEventListener(e, f, { signal }), msg = (t) => { $('#pmM').textContent = t; };
  let facts = normalizeFacts(rd(MEM_KEY, []), 'владелец');
  const save = () => { if (!wr(MEM_KEY, facts)) msg('Хранилище браузера недоступно'); };
  const draw = () => { $('#pmL').innerHTML = facts.length ? facts.map((f, i) => `<li class="ve-c" data-i="${i}"><span>${esc(f.t)}</span><span class="dim">${esc(f.src)}${f.ts ? ' · ' + new Date(f.ts).toLocaleDateString('ru-RU') : ''}</span><button type="button" data-a="rm" aria-label="Удалить факт">✕</button></li>`).join('') : '<li class="dim">Фактов пока нет</li>'; };
  on($('#pmAdd'), 'click', () => { const t = $('#pmT').value; const n = normalizeFacts([...facts, { t, src: 'владелец', ts: Date.now() }], 'владелец'); if (n.length === facts.length) return msg(t.trim() ? 'Такой факт уже есть' : 'Введите текст факта'); facts = n; $('#pmT').value = ''; save(); draw(); msg('Добавлено'); });
  on($('#pmL'), 'click', (e) => { const b = e.target.closest('[data-a="rm"]'); if (!b) return; facts.splice(+b.closest('[data-i]').dataset.i, 1); save(); draw(); });
  on($('#pmEx'), 'click', () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify({ spec: 'nox.persona.memory.v1', facts }, null, 2)], { type: 'application/json' })); a.download = 'nox-persona-memory.json'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); });
  on($('#pmIm'), 'change', async (e) => { const f = e.target.files[0]; if (!f) return; let j; try { j = JSON.parse(await f.text()); } catch { return msg('Не JSON'); } const list = Array.isArray(j) ? j : j?.facts; if (!Array.isArray(list)) return msg('Нет массива facts'); const n = mergeFacts(facts, list); msg('Добавлено из файла: ' + (n.length - facts.length)); facts = n; save(); draw(); e.target.value = ''; });
  draw();
  /* заметки: Milkdown лениво; не загрузился → обычное поле */
  let md = null, mdTimer = 0;
  (async () => {
    const host = $('#pmN'), init = String(rd(NOTES_KEY, '') || '');
    const put = (t) => { try { localStorage.setItem(NOTES_KEY, JSON.stringify(t)); } catch { msg('Хранилище браузера недоступно'); } };
    try {
      await loadScript('./vendor/milkdown/milkdown.lazy.js'); if (signal?.aborted) return;
      md = await window.NoxMilkdown.mount(host, { value: init, label: 'Заметки персоны (Markdown)', onChange: (t) => { clearTimeout(mdTimer); mdTimer = setTimeout(() => put(t), 400); } });
    } catch { host.innerHTML = '<textarea aria-label="Заметки персоны" rows="6"></textarea>'; const ta = host.firstChild; ta.value = init; ta.addEventListener('input', () => put(ta.value)); }
  })();
  /* голос */
  (async () => {
    const r = await call('/v7/voice/status', { timeout: 6000 }), sel = $('#pmV');
    if (r.cls?.status !== 'LIVE') { $('#pmVs').textContent = 'нет данных (' + (r.cls?.reason || r.cls?.status) + ')'; return; }
    const L = voiceEngines(r.data); if (!L.length) { $('#pmVs').textContent = 'сервер не вернул список движков'; return; }
    sel.innerHTML = '<option value="">не выбран</option>' + L.map((n) => `<option>${esc(n)}</option>`).join(''); const pick = pickVoice(L, rd(VOICE_KEY, '')); sel.value = pick;
    $('#pmVs').textContent = 'движков: ' + L.length + (pick && !rd(VOICE_KEY, '') ? ' · по умолчанию (решение владельца): ' + pick : !pick ? ' · «' + DEFAULT_VOICE + '» (по умолчанию) в ответе K1 не найден' : ''); on(sel, 'change', () => { wr(VOICE_KEY, sel.value); });
  })();
  return () => { clearTimeout(mdTimer); try { md?.destroy(); } catch { /* ok */ } sec.remove(); };
}
