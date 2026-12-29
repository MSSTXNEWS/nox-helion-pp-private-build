/* NOX · #/services «Сервисы Release 2» (DEF-113, §9.2.1, WEBC-003): 5 плиток FUTURE/HOLD с описанием и условием снятия. Результатов и данных не показываем — их нет. */
import { icon } from '../icons.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const S = [
  ['Genesis Discovery Lab', 'topology-star-ring-3', 'Лаборатория гипотез: генерация и отбор идей по заданной области.', 'модуль не построен; нужны серверный контракт и решение владельца'],
  ['Opportunity Invention Engine', 'sparkles', 'Поиск и сборка возможностей из ваших данных и целей.', 'нужен серверный движок и источники данных'],
  ['VUNEO', 'movie', 'Сервис Release 2 (описание — в каноне, реализации в сборке нет).', 'спецификация с Диска и решение владельца'],
  ['ИИ-юрист (BOE / EUR-Lex RAG)', 'scale', 'Ответы по нормам с цитатами только из загруженного корпуса.', 'корпус BOE/EUR-Lex не загружен — без него нормы не показываем'],
  ['Impact Factory', 'star', 'Фабрика проектов с измеримым эффектом и журналом результатов.', 'нужен серверный контракт и метрики эффекта']
];
const CAT = ['Лаборатории', 'Лаборатории', 'Медиа', 'Право', 'Проекты'], PIC = ['research', 'forge', 'video', 'legal', 'projects'];
const V = new URL('../../vendor/', import.meta.url).href;
export function mount(el) {
  const tile = ([t, ic, d, c], i) => `<article class="swiper-slide svc-c" data-cat="${CAT[i]}" style="background-image:linear-gradient(transparent 25%,rgba(16,8,3,.95)),url(${V}pics/${PIC[i]}.webp)"><div class="svc-h">${icon(ic, 18)}<b>${esc(t)}</b></div><p>${esc(d)}</p><small>Нет данных: ${esc(c)}</small></article>`;
  el.innerHTML = `<style>.svc-hero{display:grid;grid-template-columns:2fr 1fr;gap:6px}.svc-hero>div{min-height:240px;border-radius:8px;background-size:cover;background-position:center;display:flex;flex-direction:column;justify-content:flex-end;padding:16px;font:600 22px Georgia,serif}.svc-hero small{font:13px system-ui;opacity:.85}
  .svc-chips{display:flex;gap:6px;flex-wrap:wrap;margin:12px 0}.svc-chips button{padding:10px 18px;border-radius:6px;border:1px solid #5a3a22;background:#1d1411;color:#f3e9dc;cursor:pointer}.svc-chips [aria-pressed=true]{background:#a86d3c}
  .svc-sh{display:flex;justify-content:space-between;align-items:center;gap:10px}.svc-more{min-height:44px;padding:0 14px;background:none;border:0;color:#f3c77a;font:600 14px system-ui;cursor:pointer}.svc-more[hidden]{display:none}.svc .swiper.all .swiper-wrapper{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px;transform:none!important;height:auto}.svc .swiper.all .svc-c{width:auto!important;margin:0!important}
  .svc-c{width:250px!important;height:290px;border-radius:10px;background-size:cover;background-position:center;display:flex;flex-direction:column;justify-content:flex-end;padding:12px;box-sizing:border-box;transition:transform .2s}.svc-c:hover{transform:translateY(-6px)}.svc-c p{margin:6px 0;font-size:13px}.svc-c small{opacity:.75}
  @media(max-width:700px){.svc-hero{grid-template-columns:1fr}.svc-c{width:200px!important}}</style>
  <div class="page svc"><div class="page-h"><h1>Сервисы Release 2</h1><span class="dim mono">5 разделов · FUTURE / HOLD · без имитаций</span></div>
  <div class="svc-hero"><div style="background-image:linear-gradient(transparent 40%,rgba(16,8,3,.9)),url(${V}pics/spire.webp)">Genesis Discovery Lab<small>${esc(S[0][2])}</small></div><div style="background-image:linear-gradient(transparent 40%,rgba(16,8,3,.9)),url(${V}pics/throne.webp)">Impact Factory<small>${esc(S[4][2])}</small></div></div>
  <div class="svc-chips" role="group" aria-label="Категории">${['Все', ...new Set(CAT)].map((c, i) => `<button type="button" aria-pressed="${!i}" data-c="${c}">${c}</button>`).join('')}</div>
  <div class="svc-sh"><h2>Полка сервисов</h2><button type="button" class="svc-more" aria-expanded="false" hidden></button></div><div class="swiper"><div class="swiper-wrapper">${S.map(tile).join('')}</div></div></div>`;
  let sw; const more = el.querySelector('.svc-more'), box = () => el.querySelector('.swiper');
  /* ref10: «ещё N» у полки — сколько плиток не помещается; открывает полку сеткой */
  const count = () => { const b = box(); if (!b || b.classList.contains('all')) return; const edge = b.getBoundingClientRect().right + 1, n = [...b.querySelectorAll('.svc-c')].filter((c) => c.style.display !== 'none' && c.getBoundingClientRect().right > edge).length; more.hidden = !n; more.textContent = `ещё ${n} ›`; };
  more.onclick = () => { const open = box().classList.toggle('all'); more.setAttribute('aria-expanded', String(open)); if (open) more.textContent = 'свернуть'; else { sw?.update(); count(); } };
  const ro = new ResizeObserver(() => requestAnimationFrame(count));
  const start = () => { const b = el.querySelector('.swiper'); if (b) sw = new window.Swiper(b, { slidesPerView: 'auto', spaceBetween: 10, freeMode: true }); ro.observe(b); };
  if (window.Swiper) start(); else { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = V + 'swiper/swiper-bundle.min.css'; const j = document.createElement('script'); j.src = V + 'swiper/swiper-bundle.min.js'; j.onload = start; document.head.append(l, j); }
  el.querySelector('.svc-chips').onclick = (e) => { const b = e.target.closest('[data-c]'); if (!b) return; el.querySelectorAll('[data-c]').forEach((x) => x.setAttribute('aria-pressed', x === b)); el.querySelectorAll('.svc-c').forEach((x) => { x.style.display = b.dataset.c === 'Все' || x.dataset.cat === b.dataset.c ? '' : 'none'; }); sw?.update(); count(); };
  return () => ro.disconnect();
}
