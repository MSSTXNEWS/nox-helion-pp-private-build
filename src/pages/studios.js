/* NOX · СТУДИИ (хаб): 7 студий, у каждой своя структура и свои движки. Страница = { mount(el, ctx) -> cleanup }.
   Прямые ссылки: #/studio-writer … #/studio-translator. Студии грузятся лениво, по одной. */
import { ENGINES, enginesHtml } from '../studios/common.js';
import { icon } from '../icons.js';
import { mountStudioChat } from '../studios/studio-chat.js';

export const STUDIOS = [
  { id: 'writer', label: 'Писатель', sub: 'Tiptap · бриф · структура', icon: 'edit', load: () => import('../studios/writer.js') },
  { id: 'designer', label: 'Дизайнер', sub: 'Fabric · слои · экспорт', icon: 'palette', load: () => import('../studios/designer.js') },
  { id: 'legal', label: 'Юрист', sub: 'поиск по источникам · .docx', icon: 'scale', load: () => import('../studios/legal.js') },
  { id: 'photo', label: 'Фото', sub: 'Cropper · свет · экспорт', icon: 'sparkles', load: () => import('../studios/photo.js') },
  { id: 'video', label: 'Видео', sub: 'WebCodecs · обрезка · сжатие', icon: 'movie', load: () => import('../studios/video.js') },
  { id: 'music', label: 'Музыка', sub: 'WaveSurfer · вырезка · WAV', icon: 'music', load: () => import('../studios/music.js') },
  { id: 'translator', label: 'Переводчик', sub: 'PDF.js · OCR · абзацы', icon: 'notes', load: () => import('../studios/translator.js') }
];

export async function mount(el, ctx = {}) {
  if (!document.querySelector('link[data-studios-css]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('../studios/studios.css', import.meta.url).href; l.dataset.studiosCss = '1'; document.head.append(l); }
  const want = (ctx.route?.studio) || new URLSearchParams(location.hash.split('?')[1] || '').get('s');
  let cur = STUDIOS.find((s) => s.id === want) || STUDIOS[0], cleanup = null, seq = 0;
  el.innerHTML = `<div class="page st"><div class="page-h"><h1>Студии</h1><nox-state status="LIVE" reason="работа в браузере: файлы не уходят на сервер; ИИ-части — только через НОКС и честно OFFLINE без него" source="студии v1" compact></nox-state></div>
  <div class="sx"><div class="sx-rail" role="tablist" aria-label="Студии" aria-orientation="vertical">${STUDIOS.map((s) => `<button class="sx-tab" role="tab" id="sxt-${s.id}" data-id="${s.id}" aria-controls="sxp" aria-selected="false" tabindex="-1">${icon(s.icon, 20)}<span>${s.label}<small>${s.sub}</small></span></button>`).join('')}</div>
  <section id="sxp" role="tabpanel" aria-live="polite" tabindex="-1"></section></div></div>`;
  const rail = el.querySelector('.sx-rail'), panel = el.querySelector('#sxp'), ac = new AbortController();
  async function open(id, focus) {
    const s = STUDIOS.find((x) => x.id === id) || STUDIOS[0]; cur = s; const my = ++seq;
    rail.querySelectorAll('.sx-tab').forEach((b) => { const on = b.dataset.id === s.id; b.setAttribute('aria-selected', String(on)); b.tabIndex = on ? 0 : -1; });
    panel.setAttribute('aria-labelledby', 'sxt-' + s.id); try { cleanup?.(); } catch { /* уже закрыто */ } cleanup = null;
    panel.innerHTML = `<div class="st-msg" role="status">загрузка студии «${s.label}»…</div>`;
    history.replaceState(null, '', '#/studio-' + s.id); document.title = `Студия: ${s.label} · NOX HELION`;
    try {
      const mod = await s.load(); if (my !== seq) return;
      panel.innerHTML = `<div class="st-body"></div><div class="st-chat-host"></div>${enginesHtml(s.id)}`;
      const body = panel.querySelector('.st-body'); const c1 = (await mod.mount(body, { engines: ENGINES[s.id] })) || null;
      const c2 = await mountStudioChat(panel.querySelector('.st-chat-host'), s.id, mod.chatHooks?.(body) || {}); cleanup = () => { c1?.(); c2?.(); };
    } catch (e) { if (my === seq) panel.innerHTML = `<div class="st-hold"><b>FAIL: студия «${s.label}» не загрузилась</b>${String(e.message || e).replace(/[<>&]/g, '')}<p class="st-note">Остальные студии работают. Причина показана как есть, без подмены.</p></div>`; }
    if (focus) rail.querySelector(`[data-id="${s.id}"]`)?.focus();
  }
  rail.addEventListener('click', (e) => { const b = e.target.closest('.sx-tab'); if (b) open(b.dataset.id); }, { signal: ac.signal });
  rail.addEventListener('keydown', (e) => {
    const k = e.key; if (!['ArrowDown', 'ArrowUp', 'ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(k)) return; e.preventDefault();
    const i = STUDIOS.findIndex((s) => s.id === cur.id), n = STUDIOS.length; const j = k === 'Home' ? 0 : k === 'End' ? n - 1 : (i + (k === 'ArrowDown' || k === 'ArrowRight' ? 1 : -1) + n) % n; open(STUDIOS[j].id, true);
  }, { signal: ac.signal });
  /* заливка трека range (--rv) + значение справа: чисто представление */
  const paintRange = (r) => { const mn = +r.min || 0, mx = +r.max || 100; r.style.setProperty('--rv', ((+r.value - mn) / ((mx - mn) || 1) * 100) + '%'); };
  const rootEl = typeof view !== 'undefined' && view?.querySelectorAll ? view : document;
  document.addEventListener('input', (e) => { if (e.target?.matches?.('.st input[type=range]')) paintRange(e.target); }, { signal: ac.signal });
  const WHY = 'Недоступно, пока не выбран файл или не введён текст';
  const explain = () => document.querySelectorAll('.st .st-bar').forEach((bar) => { const dis = bar.querySelector('.st-btn:disabled'); let why = bar.querySelector(':scope > .st-why'); if (dis && !why) { why = document.createElement('span'); why.className = 'st-why'; why.setAttribute('role', 'note'); why.textContent = WHY; bar.append(why); dis.title ||= WHY; } else if (!dis && why) why.remove(); });
  const mo = new MutationObserver(() => { explain(); rootEl.querySelectorAll?.('.st input[type=range]:not([data-rv])').forEach((r) => { r.dataset.rv = '1'; paintRange(r); }); });
  mo.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['disabled'] });
  await open(cur.id);
  return () => { ac.abort(); mo.disconnect(); seq++; try { cleanup?.(); } catch { /* ok */ } };
}
