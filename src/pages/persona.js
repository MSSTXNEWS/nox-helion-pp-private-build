import { applyCssVars } from '../lib/cssvars.js';
/* NOX · Persona Hub (T8, пакет 3.5.3, K1 — «вторичный Persona Hub, V2»): 5 профилей. Имена — из Атласа (inventory.json).
   ЧЕСТНО: паспорта и лица лежат на Диске в PERSONAS_LOCKED и в сборку не подключены → вместо портрета монограмма, поля черт/голоса/стиля — «н/д», ничего не выдумано.
   Элина Вейл — IDENTITY_CONFLICT_HOLD (по Атласу): карточка помечена, выбор заблокирован до снятия конфликта.
   Готовое: Web Awesome (wa-dialog, wa-badge-стиль через nox-state), параллакс — CSS 3D по указателю (отключается reduce-motion). Выбор «активной» персоны хранится локально и сервером НЕ применяется (HOLD). */
import { esc } from '../lib/db.js';
import { REDUCE } from '../lib/db.js';
import { inventory } from './atlas.js';
import { loadCss } from '../lib/css.js';
loadCss('./src/studios-h20.css');
loadCss('./src/studio-persona.css');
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
  on($('.ph-grid'), 'click', (e) => { const c = e.target.closest('.ph-card'); if (!c) return; cur = c.dataset.n; const hold = HOLD_ID[cur];
    $('#phD').label = cur; $('#phB').innerHTML = `<dl class="nx-il-display-grid nx-il-grid-template-columns-max-content-1fr nx-il-gap-6px-16px nx-il-margin-0">${[['Роль', 'н/д — паспорт не подключён'], ['Черты', 'н/д'], ['Голос', 'н/д'], ['Стиль и границы', 'н/д'], ['Лицо / портрет', 'только с Диска (PERSONAS_LOCKED); в сборке нет'], ['Статус идентичности', hold || 'нет отметок в Атласе']].map(([k, v]) => `<dt class="dim">${k}</dt><dd class="nx-il-margin-0">${esc(v)}</dd>`).join('')}</dl>`;
    $('#phSel').disabled = !!hold; $('#phD').open = true; });
  on($('.ph-grid'), 'keydown', (e) => { if ((e.key === 'Enter' || e.key === ' ') && e.target.classList.contains('ph-card')) { e.preventDefault(); e.target.click(); } });
  on($('#phSel'), 'click', () => { localStorage.setItem('nox.persona.active', cur); $('#phD').open = false; location.reload(); });
  on($('#phX'), 'click', () => { $('#phD').open = false; });
  if (!REDUCE()) el.querySelectorAll('.ph-card').forEach((c) => { on(c, 'pointermove', (e) => { const r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5; c.style.setProperty('--ry', (x * 12).toFixed(1) + 'deg'); c.style.setProperty('--rx', (-y * 12).toFixed(1) + 'deg'); }); on(c, 'pointerleave', () => { c.style.setProperty('--ry', '0deg'); c.style.setProperty('--rx', '0deg'); }); });
  return () => ac.abort();
}
