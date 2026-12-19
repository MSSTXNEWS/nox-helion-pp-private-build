import { applyCssVars } from '../lib/cssvars.js';
/* NOX · Persona Hub (T8, пакет 3.5.3, K1 — «вторичный Persona Hub, V2»): 5 профилей. Имена — из Атласа (inventory.json).
   ЧЕСТНО: паспорта и лица лежат на Диске в PERSONAS_LOCKED и в сборку не подключены → вместо портрета монограмма, поля черт/голоса/стиля — «н/д», ничего не выдумано.
   Элина Вейл — IDENTITY_CONFLICT_HOLD (по Атласу): карточка помечена, выбор заблокирован до снятия конфликта.
   Готовое: Web Awesome (wa-dialog, wa-badge-стиль через nox-state), параллакс — CSS 3D по указателю (отключается reduce-motion). Выбор «активной» персоны хранится локально и сервером НЕ применяется (HOLD). */
import { esc } from '../lib/db.js';
import { REDUCE } from '../lib/db.js';
import { inventory } from './atlas.js';
import { validateCard, normalizeCard } from '../persona-card.js';
import { loadCss } from '../lib/css.js';
import { mountPersonaMemory } from '../persona-memory.js';
loadCss('./src/studios-h20.css');
loadCss('./src/studio-persona.css');
loadCss('./src/studio-layers.css');
const FALLBACK = ['Кайрен Восс', 'Адриан Мерроу', 'Леон Ардис', 'Элина Вейл', 'Кассиен Вейр'];
const HOLD_ID = { 'Элина Вейл': 'IDENTITY_CONFLICT_HOLD' };
export async function mount(el) {
  const inv = await inventory(), it = inv?.items?.find((i) => i.slug.startsWith('persona-hub')), m = it?.name?.match(/\(([^)]+)\)/);
  const names = m ? m[1].split(',').map((s) => s.trim()).filter(Boolean) : FALLBACK, active = localStorage.getItem('nox.persona.active') || '';
  el.innerHTML = `<div class="page ph nx-studio"><div class="page-h"><h1>Persona Hub</h1><nox-state status="HOLD" reason="паспорта и лица — на Диске (PERSONAS_LOCKED), в сборку не подключены; по K1 это V2" source="PERSONAS_LOCKED" compact></nox-state><span class="dim">5 профилей · имена из Атласа</span></div>
   <p class="hold-note">Здесь нет выдуманных черт, голосов и портретов. Карточка показывает только то, что известно из Атласа. Выбор «активной» персоны сохраняется в этом браузере и сервером не применяется.</p>
   <div class="ph-grid nx-il-margin-top-16px">${names.map((n, i) => { const hold = HOLD_ID[n]; return `<div class="ph-card" role="button" tabindex="0" data-n="${esc(n)}" data-cv-ph-h="${(i * 67 + 20) % 360}" aria-label="${esc(n)}${hold ? ' — ' + hold : ''}"><div class="ph-ph"><b aria-hidden="true">${esc(n[0])}</b><i></i></div>
     <div class="ph-b"><h2>${esc(n)}</h2><div class="nx-il-display-flex nx-il-gap-6px nx-il-flex-wrap-wrap"><nox-state status="${hold ? 'FAIL' : 'HOLD'}" reason="${hold ? hold + ': конфликт идентичности (по Атласу)' : 'паспорт на Диске не подключён'}" label="${hold || 'паспорт: н/д'}" source="PERSONAS_LOCKED" compact></nox-state>${active === n ? '<nox-state status="LIVE" reason="выбрана локально" label="активна (локально)" source="localStorage" compact></nox-state>' : ''}</div></div></div>`; }).join('')}</div>
   <wa-dialog id="phD" label="Профиль" light-dismiss><div id="phB"></div><div slot="footer" class="nx-il-display-flex nx-il-gap-8px"><wa-button id="phSel" variant="brand">Выбрать локально</wa-button><wa-button id="phX" appearance="outlined">Закрыть</wa-button></div></wa-dialog></div>`; applyCssVars(el);
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal }); let cur = '';
  /* Пользовательские карточки Character Card v3 (локально; паспорта PERSONAS_LOCKED не подключаются) */
  const CK = 'nox.persona.cards'; const ld = () => { try { return JSON.parse(localStorage.getItem(CK)) || []; } catch { return []; } };
  const sec = document.createElement('section'); sec.className = 'panel ph-cards'; sec.setAttribute('aria-label', 'Карточки персонажей v3');
  sec.innerHTML = '<h2 class="nx-il-font-size-16px">Карточки персонажей (Character Card v3)</h2><p class="dim">Импорт и экспорт JSON формата chara_card_v3. Хранится только в этом браузере.</p><input type="file" id="pcF" accept=".json,application/json" aria-label="Импорт карточки"><details class="pc-new"><summary>Новая карточка</summary><form id="pcN" class="pc-form"><label>Имя <input name="name" maxlength="80" required></label><label>Описание <textarea name="description" rows="2" maxlength="2000"></textarea></label><label>Характер <textarea name="personality" rows="2" maxlength="2000"></textarea></label><label>Стиль речи <input name="style" maxlength="200"></label><label>Первая реплика <textarea name="first_mes" rows="2" maxlength="2000"></textarea></label><label>Голос (имя из списка K1 «Голос», необязательно) <input name="voice" maxlength="80"></label><label>Память (по строке на факт) <textarea name="memory" rows="3" maxlength="4000"></textarea></label><button type="button" class="ly-t" id="pcSave">Сохранить карточку</button></form></details><p id="pcM" class="dim" role="status" aria-live="polite"></p><ul id="pcL" class="ve-cues"></ul>';
  el.querySelector('.ph-grid').after(sec);
  const draw = () => { const L = ld(); sec.querySelector('#pcL').innerHTML = L.length ? L.map((c, i) => `<li class="ve-c" data-i="${i}"><b>${esc(c.data.name)}</b><span class="dim">${esc((c.data.tags || []).join(', '))}</span><button type="button" data-a="ex">Экспорт</button><button type="button" data-a="rm" aria-label="Удалить">✕</button></li>`).join('') : '<li class="dim">Карточек нет</li>'; };
  const pm = (t) => { sec.querySelector('#pcM').textContent = t; };
  sec.querySelector('#pcF').addEventListener('change', async (e) => { const f = e.target.files[0]; if (!f) return; let j; try { j = JSON.parse(await f.text()); } catch { pm('Не JSON'); return; } const v = validateCard(j); if (!v.ok) { pm('Карточка отклонена: ' + v.err.join('; ')); return; } const L = ld(); L.push(normalizeCard(j)); try { localStorage.setItem(CK, JSON.stringify(L.slice(-50))); pm('Импортировано: ' + j.data.name); } catch { pm('Хранилище недоступно'); } draw(); }, { signal: ac.signal });
  sec.querySelector('#pcL').addEventListener('click', (e) => { const b = e.target.closest('[data-a]'), li = e.target.closest('[data-i]'); if (!b || !li) return; const L = ld(), i = +li.dataset.i; if (b.dataset.a === 'rm') { L.splice(i, 1); localStorage.setItem(CK, JSON.stringify(L)); draw(); } else { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(L[i], null, 2)], { type: 'application/json' })); a.download = (L[i].data.name.replace(/[^\p{L}\p{N}_-]+/gu, '_') || 'card') + '.json'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); } }, { signal: ac.signal });
  sec.querySelector('#pcSave').addEventListener('click', () => { const f = sec.querySelector('#pcN'), g = (n) => f.elements[n].value.trim(); if (!g('name')) { pm('Имя обязательно'); return; }
    const mem = g('memory').split('\n').map((x) => x.trim()).filter(Boolean).slice(0, 50);
    const card = normalizeCard({ spec: 'chara_card_v3', data: { name: g('name'), description: g('description'), personality: g('personality'), first_mes: g('first_mes'), extensions: { nox: { style: g('style'), voice: g('voice'), memory: mem } } } });
    const L = ld(); L.push(card); try { localStorage.setItem(CK, JSON.stringify(L.slice(-50))); pm('Сохранено: ' + card.data.name + ' (память — локально, на сервер не уходит)'); f.reset(); } catch { pm('Хранилище недоступно'); } draw(); }, { signal: ac.signal });
  draw();
  const unMem = mountPersonaMemory(sec.parentNode, { signal: ac.signal });
  on($('.ph-grid'), 'click', (e) => { const c = e.target.closest('.ph-card'); if (!c) return; cur = c.dataset.n; const hold = HOLD_ID[cur];
    $('#phD').label = cur; $('#phB').innerHTML = `<dl class="nx-il-display-grid nx-il-grid-template-columns-max-content-1fr nx-il-gap-6px-16px nx-il-margin-0">${[['Роль', 'н/д — паспорт не подключён'], ['Черты', 'н/д'], ['Голос', 'н/д'], ['Стиль и границы', 'н/д'], ['Лицо / портрет', 'только с Диска (PERSONAS_LOCKED); в сборке нет'], ['Статус идентичности', hold || 'нет отметок в Атласе']].map(([k, v]) => `<dt class="dim">${k}</dt><dd class="nx-il-margin-0">${esc(v)}</dd>`).join('')}</dl>`;
    $('#phSel').disabled = !!hold; $('#phD').open = true; });
  on($('.ph-grid'), 'keydown', (e) => { if ((e.key === 'Enter' || e.key === ' ') && e.target.classList.contains('ph-card')) { e.preventDefault(); e.target.click(); } });
  on($('#phSel'), 'click', () => { localStorage.setItem('nox.persona.active', cur); $('#phD').open = false; location.reload(); });
  on($('#phX'), 'click', () => { $('#phD').open = false; });
  if (!REDUCE()) el.querySelectorAll('.ph-card').forEach((c) => { on(c, 'pointermove', (e) => { const r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5; c.style.setProperty('--ry', (x * 12).toFixed(1) + 'deg'); c.style.setProperty('--rx', (-y * 12).toFixed(1) + 'deg'); }); on(c, 'pointerleave', () => { c.style.setProperty('--ry', '0deg'); c.style.setProperty('--rx', '0deg'); }); });
  return () => { ac.abort(); unMem(); };
}
