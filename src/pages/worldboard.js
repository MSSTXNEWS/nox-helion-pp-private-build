/* NOX · Доска мира (T4, I38): холст проекта — объекты и связи с ПОСТОЯННЫМИ id; группа сворачивается, и при раскрытии координаты, связи и выбранный объект восстанавливаются.
   Хранение: Dexie `wboards` (только этот браузер) — «LIVE локально». Серверного хранилища доски нет: проба GET /v7/state/world_board показывает HOLD/LIVE честно, подмены нет.
   Ничего не нарисовано заранее: доска создаётся пустой. Управление: мышь/палец — тащить; клавиатура — Tab к объекту, стрелки двигают (Shift ×4), Enter/F2 переименовать,
   L затем Enter/клик по другому объекту — связать, Delete — удалить (с отменой). Чистый JS, без внешних библиотек. */
import { db, uid, esc, toastUndo } from '../lib/db.js';
import { call } from '../api.js';

const KINDS = [['idea', 'идея'], ['task', 'задача'], ['doc', 'документ'], ['link', 'ссылка'], ['person', 'персона']];
const CW = 2400, CH = 1600, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const blank = () => ({ id: 'main', nodes: [], links: [], groups: [], sel: null, view: { x: 0, y: 0 } });
const str = (v, n = 200) => String(v ?? '').slice(0, n);

/** строгая проверка/нормализация доски (из IndexedDB или из импортируемого файла) */
export function normalize(o) {
  const B = blank(); if (!o || typeof o !== 'object') return B;
  const ids = new Set(), ok = (id) => typeof id === 'string' && id && id.length < 60;
  B.groups = (Array.isArray(o.groups) ? o.groups : []).filter((g) => ok(g?.id) && !ids.has(g.id) && ids.add(g.id)).map((g) => ({ id: g.id, title: str(g.title, 80) || 'Группа', collapsed: !!g.collapsed, x: clamp(+g.x || 0, 0, CW), y: clamp(+g.y || 0, 0, CH) }));
  const gid = new Set(B.groups.map((g) => g.id));
  B.nodes = (Array.isArray(o.nodes) ? o.nodes : []).filter((n) => ok(n?.id) && !ids.has(n.id) && ids.add(n.id)).map((n) => ({ id: n.id, title: str(n.title, 120) || 'Объект', kind: KINDS.some(([k]) => k === n.kind) ? n.kind : 'idea', x: clamp(+n.x || 0, 0, CW), y: clamp(+n.y || 0, 0, CH), g: gid.has(n.g) ? n.g : '' }));
  const nid = new Set(B.nodes.map((n) => n.id));
  B.links = (Array.isArray(o.links) ? o.links : []).filter((l) => ok(l?.id) && nid.has(l.a) && nid.has(l.b) && l.a !== l.b && !ids.has(l.id) && ids.add(l.id)).map((l) => ({ id: l.id, a: l.a, b: l.b }));
  const s = o.sel; B.sel = s && ['node', 'group', 'link'].includes(s.type) && ids.has(s.id) ? { type: s.type, id: s.id } : null;
  B.view = { x: Math.max(0, +o.view?.x || 0), y: Math.max(0, +o.view?.y || 0) }; return B;
}

export async function mount(el) {
  const ac = new AbortController(), sig = ac.signal; let B = blank(), linkFrom = '', saveT = 0, raf = 0;
  el.innerHTML = `<div class="page wb"><div class="page-h"><h1>Доска мира</h1><nox-state id="wbL" status="LIVE" reason="доска хранится только в этом браузере (IndexedDB wboards)" source="Dexie" label="локально" compact></nox-state><nox-state id="wbS" status="NA" label="сервер" compact></nox-state></div>
    <div class="wow-bar" role="toolbar" aria-label="Инструменты доски" style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-bottom:8px">
      <input id="wbT" class="wow-in" placeholder="Новый объект…" aria-label="Название нового объекта" maxlength="120" style="min-width:180px"><select id="wbK" aria-label="Тип объекта" class="wow-in">${KINDS.map(([k, l]) => `<option value="${k}">${l}</option>`).join('')}</select>
      <wa-button id="wbAdd" size="s" variant="brand">+ Объект</wa-button><wa-button id="wbLink" size="s" appearance="outlined" disabled>Связать (L)</wa-button><wa-button id="wbGrp" size="s" appearance="outlined">+ Группа</wa-button>
      <label class="dim" style="font-size:12px">Группа выбранного: <select id="wbG" class="wow-in" disabled aria-label="Группа выбранного объекта"></select></label>
      <wa-button id="wbCol" size="s" appearance="outlined" disabled>Свернуть/раскрыть</wa-button><wa-button id="wbDel" size="s" appearance="plain" disabled>Удалить (Del)</wa-button>
      <span style="flex:1"></span><wa-button id="wbExp" size="s" appearance="plain">Экспорт JSON</wa-button><wa-button id="wbImp" size="s" appearance="plain">Импорт</wa-button><input id="wbF" type="file" accept="application/json,.json" hidden></div>
    <p id="wbMsg" class="mono dim" role="status" aria-live="polite" style="margin:0 0 6px;min-height:1.3em"></p>
    <div id="wbStage" class="wb-stage" tabindex="-1" role="region" aria-label="Холст доски: объекты и связи" style="position:relative;overflow:auto;height:calc(100% - 150px);min-height:340px;border:1px solid var(--nox-line);border-radius:var(--nox-radius);background:oklch(.14 .02 var(--h) / .6)">
      <div id="wbCv" style="position:relative;width:${CW}px;height:${CH}px"><svg id="wbSvg" width="${CW}" height="${CH}" style="position:absolute;inset:0" aria-hidden="false"></svg><div id="wbEmpty" class="dim" style="position:absolute;left:24px;top:20px;pointer-events:none">Доска пуста. Добавьте первый объект — заранее ничего не нарисовано. Двойной клик по холсту тоже создаёт объект.</div></div></div>
    <style>.wb .wow-in{width:auto;flex:none}.wb-n{position:absolute;max-width:220px;min-width:90px;padding:6px 10px;border:1px solid var(--nox-line);border-radius:10px;background:var(--nox-surface-2,#222);color:var(--nox-text);font:inherit;font-size:13px;cursor:grab;touch-action:none;user-select:none;box-sizing:border-box}
      .wb-n small{display:block;font-size:10px;letter-spacing:.06em;text-transform:uppercase;color:var(--nox-text-dim)}.wb-n[aria-selected="true"]{outline:2px solid var(--nox-accent);box-shadow:0 0 0 4px var(--nox-accent-soft)}.wb-n.lk{outline:2px dashed var(--nox-accent)}.wb-n:focus-visible{outline:2px solid var(--nox-accent);outline-offset:2px}
      .wb-n.g{border-style:dashed;font-weight:600;background:var(--nox-accent-soft)}.wb-n input{width:100%;font:inherit;color:inherit;background:transparent;border:0;border-bottom:1px solid var(--nox-accent);outline:0}</style></div>`;
  const $ = (s) => el.querySelector(s), cv = $('#wbCv'), svg = $('#wbSvg'), stage = $('#wbStage'), msg = (t) => { $('#wbMsg').textContent = t || ''; };

  /* ---- загрузка / сохранение ---- */
  try { const r = await db.wboards.get('main'); if (r?.data) B = normalize(r.data); } catch { msg('IndexedDB недоступна: доска не сохранится после закрытия'); $('#wbL').apply({ status: 'FAIL', reason: 'IndexedDB недоступна — изменения не сохраняются' }); }
  const persist = () => { clearTimeout(saveT); saveT = setTimeout(() => { B.view = { x: stage.scrollLeft, y: stage.scrollTop }; db.wboards.put({ id: 'main', updatedAt: Date.now(), data: B }).catch(() => $('#wbL').apply({ status: 'FAIL', reason: 'не удалось записать в IndexedDB' })); }, 250); };
  call('/v7/state/world_board').then((r) => { if (!sig.aborted) $('#wbS').apply(r.cls.status === 'LIVE' ? r.cls : { ...r.cls, reason: (r.cls.reason || 'нет данных') + ' · серверного хранилища доски нет: нужен GET/POST /v7/state/world_board' }); });

  /* ---- вспомогательное ---- */
  const nodeBy = (id) => B.nodes.find((n) => n.id === id), grpBy = (id) => B.groups.find((g) => g.id === id);
  const hidden = (n) => !!(n.g && grpBy(n.g)?.collapsed);
  const sel = (type, id) => { B.sel = id ? { type, id } : null; render(); persist(); };
  const isSel = (type, id) => B.sel?.type === type && B.sel.id === id;
  const place = (x, y) => ({ x: clamp(Math.round(x), 0, CW - 200), y: clamp(Math.round(y), 0, CH - 60) });

  /* ---- отрисовка ---- */
  function render() {
    for (const n of cv.querySelectorAll('.wb-n')) n.remove();
    const frag = document.createDocumentFragment();
    for (const g of B.groups) if (g.collapsed) {
      const d = nodeEl({ id: g.id, x: g.x, y: g.y, title: g.title, kind: '' }, 'group'); d.classList.add('g'); d.querySelector('small').textContent = `группа · ${B.nodes.filter((n) => n.g === g.id).length} скрыто · раскрыть: Enter`; frag.append(d);
    }
    for (const n of B.nodes) if (!hidden(n)) frag.append(nodeEl(n, 'node'));
    cv.append(frag); drawLinks(); $('#wbEmpty').hidden = !!(B.nodes.length || B.groups.length); syncBar();
  }
  function nodeEl(n, type) {
    const d = document.createElement('div'); d.className = 'wb-n'; d.dataset.id = n.id; d.dataset.type = type; d.tabIndex = 0; d.setAttribute('role', 'button'); d.style.left = n.x + 'px'; d.style.top = n.y + 'px';
    d.setAttribute('aria-selected', String(isSel(type, n.id)));
    const t = document.createElement('span'); t.className = 'wb-t'; t.textContent = n.title; const k = document.createElement('small'); k.textContent = type === 'group' ? '' : (KINDS.find(([x]) => x === n.kind)?.[1] || '') + (n.g ? ' · ' + (grpBy(n.g)?.title || '') : '');
    d.append(k, t); d.setAttribute('aria-label', `${type === 'group' ? 'Группа' : 'Объект'}: ${n.title}`); if (linkFrom && linkFrom !== n.id && type === 'node') d.classList.add('lk'); return d;
  }
  const center = (id) => { const n = nodeBy(id); let t = n; if (n && hidden(n)) t = grpBy(n.g); if (!t) return null; const e = cv.querySelector(`.wb-n[data-id="${t.id}"]`); return { x: t.x + (e?.offsetWidth || 120) / 2, y: t.y + (e?.offsetHeight || 40) / 2, key: t.id }; };
  function drawLinks() {
    svg.replaceChildren(); const NS = 'http://www.w3.org/2000/svg';
    for (const g of B.groups) if (!g.collapsed) { const m = B.nodes.filter((n) => n.g === g.id); if (!m.length) continue; const els = m.map((n) => [n, cv.querySelector(`.wb-n[data-id="${n.id}"]`)]).filter(([, e]) => e);
      const x1 = Math.min(...els.map(([n]) => n.x)) - 12, y1 = Math.min(...els.map(([n]) => n.y)) - 22, x2 = Math.max(...els.map(([n, e]) => n.x + e.offsetWidth)) + 12, y2 = Math.max(...els.map(([n, e]) => n.y + e.offsetHeight)) + 12;
      const r = document.createElementNS(NS, 'rect'); r.setAttribute('x', x1); r.setAttribute('y', y1); r.setAttribute('width', x2 - x1); r.setAttribute('height', y2 - y1); r.setAttribute('rx', 12); r.setAttribute('fill', 'none'); r.setAttribute('stroke', 'currentColor'); r.setAttribute('stroke-dasharray', '5 4'); r.setAttribute('opacity', '.35'); r.style.color = 'var(--nox-accent)'; svg.append(r);
      const t = document.createElementNS(NS, 'text'); t.setAttribute('x', x1 + 8); t.setAttribute('y', y1 + 14); t.setAttribute('font-size', '11'); t.setAttribute('fill', 'currentColor'); t.style.color = 'var(--nox-text-dim)'; t.style.cursor = 'pointer'; t.dataset.gt = g.id; t.textContent = '▾ ' + g.title + ' (свернуть)'; svg.append(t); }
    for (const l of B.links) { const a = center(l.a), b = center(l.b); if (!a || !b || a.key === b.key) continue; const on = isSel('link', l.id);
      const ln = document.createElementNS(NS, 'line'); for (const [k, v] of [['x1', a.x], ['y1', a.y], ['x2', b.x], ['y2', b.y]]) ln.setAttribute(k, v); ln.setAttribute('stroke', 'currentColor'); ln.setAttribute('stroke-width', on ? 3 : 1.5); ln.style.color = on ? 'var(--nox-accent)' : 'var(--nox-text-dim)'; ln.setAttribute('opacity', on ? 1 : .7); svg.append(ln);
      const hit = document.createElementNS(NS, 'line'); for (const [k, v] of [['x1', a.x], ['y1', a.y], ['x2', b.x], ['y2', b.y]]) hit.setAttribute(k, v); hit.setAttribute('stroke', 'transparent'); hit.setAttribute('stroke-width', 14); hit.style.cursor = 'pointer'; hit.dataset.lid = l.id; svg.append(hit); }
  }
  function syncBar() {
    const s = B.sel, isN = s?.type === 'node', isG = s?.type === 'group', n = isN ? nodeBy(s.id) : null;
    $('#wbLink').disabled = !isN; $('#wbCol').disabled = !(isG || n?.g); $('#wbDel').disabled = !s; const g = $('#wbG'); g.disabled = !isN;
    g.innerHTML = '<option value="">— без группы —</option>' + B.groups.map((x) => `<option value="${esc(x.id)}">${esc(x.title)}</option>`).join(''); g.value = n?.g || '';
  }

  /* ---- действия ---- */
  function addNode(title, kind, x, y) { const p = place(x ?? 40 + (B.nodes.length % 6) * 60, y ?? 60 + Math.floor(B.nodes.length / 6) * 90 + (B.nodes.length % 6) * 14); const n = { id: uid(), title: str(title, 120) || 'Объект', kind: kind || 'idea', ...p, g: '' }; B.nodes.push(n); sel('node', n.id); requestAnimationFrame(() => cv.querySelector(`.wb-n[data-id="${n.id}"]`)?.focus({ preventScroll: false })); msg('Объект добавлен: id ' + n.id.slice(0, 8)); }
  $('#wbAdd').onclick = () => { const t = $('#wbT').value.trim(); addNode(t, $('#wbK').value); $('#wbT').value = ''; };
  $('#wbT').addEventListener('keydown', (e) => { if (e.key === 'Enter') $('#wbAdd').click(); });
  $('#wbGrp').onclick = () => { const s = B.sel, n = s?.type === 'node' ? nodeBy(s.id) : null, g = { id: uid(), title: 'Группа ' + (B.groups.length + 1), collapsed: false, x: n ? n.x : 60, y: n ? n.y : 60 }; B.groups.push(g); if (n) n.g = g.id; sel('group', g.id); msg(n ? 'Группа создана, выбранный объект внутри. Переименовать: Enter' : 'Группа создана. Добавьте в неё объекты (поле «Группа выбранного»).'); };
  $('#wbG').onchange = (e) => { const n = B.sel?.type === 'node' ? nodeBy(B.sel.id) : null; if (n) { n.g = e.target.value; render(); persist(); } };
  const toggleGroup = (g) => { if (!g) return; if (!g.collapsed) { const m = B.nodes.filter((n) => n.g === g.id); if (m.length) { g.x = Math.min(...m.map((n) => n.x)); g.y = Math.min(...m.map((n) => n.y)); } } g.collapsed = !g.collapsed; if (g.collapsed && B.sel?.type === 'node') { const n = nodeBy(B.sel.id); if (n?.g === g.id) B.sel = { type: 'node', id: n.id }; } render(); persist(); msg(g.collapsed ? `Группа «${g.title}» свёрнута` : `Группа «${g.title}» раскрыта: координаты, связи и выбор восстановлены`); };
  $('#wbCol').onclick = () => { const s = B.sel; toggleGroup(s?.type === 'group' ? grpBy(s.id) : grpBy(nodeBy(s?.id)?.g)); };
  const startLink = () => { if (B.sel?.type !== 'node') return; linkFrom = B.sel.id; msg('Связь: выберите второй объект (клик или Enter). Esc — отмена'); render(); };
  $('#wbLink').onclick = startLink;
  function remove() {
    const s = B.sel; if (!s) return; let undo;
    if (s.type === 'link') { const i = B.links.findIndex((l) => l.id === s.id), [l] = B.links.splice(i, 1); undo = () => B.links.splice(i, 0, l); }
    else if (s.type === 'node') { const i = B.nodes.findIndex((n) => n.id === s.id), [n] = B.nodes.splice(i, 1), ls = B.links.filter((l) => l.a === n.id || l.b === n.id); B.links = B.links.filter((l) => !ls.includes(l)); undo = () => { B.nodes.splice(i, 0, n); B.links.push(...ls); }; }
    else { const i = B.groups.findIndex((g) => g.id === s.id), [g] = B.groups.splice(i, 1), ms = B.nodes.filter((n) => n.g === g.id); ms.forEach((n) => { n.g = ''; }); undo = () => { B.groups.splice(i, 0, g); ms.forEach((n) => { n.g = g.id; }); }; }
    B.sel = null; render(); persist(); toastUndo(s.type === 'group' ? 'Группа удалена (объекты остались).' : 'Удалено.', () => { undo(); render(); persist(); });
  }
  $('#wbDel').onclick = remove;
  function rename(id, type) {
    const d = cv.querySelector(`.wb-n[data-id="${id}"] .wb-t`), o = type === 'group' ? grpBy(id) : nodeBy(id); if (!d || !o) return; const i = document.createElement('input'); i.value = o.title; i.maxLength = 120; i.setAttribute('aria-label', 'Новое название'); d.replaceChildren(i); i.focus(); i.select();
    const done = (ok) => { if (ok && i.value.trim()) o.title = i.value.trim(); render(); persist(); cv.querySelector(`.wb-n[data-id="${id}"]`)?.focus(); }; i.addEventListener('keydown', (e) => { e.stopPropagation(); if (e.key === 'Enter') done(true); else if (e.key === 'Escape') done(false); }); i.addEventListener('blur', () => done(true), { once: true }); i.addEventListener('pointerdown', (e) => e.stopPropagation());
  }
  function connect(from, to) { if (from === to) return; if (B.links.some((l) => (l.a === from && l.b === to) || (l.a === to && l.b === from))) { msg('Такая связь уже есть'); } else { const l = { id: uid(), a: from, b: to }; B.links.push(l); msg('Связь создана: id ' + l.id.slice(0, 8)); } linkFrom = ''; render(); persist(); }

  /* ---- мышь / палец: выбор и перетаскивание ---- */
  let drag = null;
  cv.addEventListener('pointerdown', (e) => {
    const n = e.target.closest('.wb-n'); if (!n || e.target.tagName === 'INPUT') return; const id = n.dataset.id, type = n.dataset.type;
    if (linkFrom && type === 'node') { connect(linkFrom, id); return; }
    const o = type === 'group' ? grpBy(id) : nodeBy(id); if (!o) return; if (!isSel(type, id)) { B.sel = { type, id }; cv.querySelectorAll('.wb-n').forEach((x) => x.setAttribute('aria-selected', String(x === n))); syncBar(); }
    drag = { id, type, o, sx: e.clientX, sy: e.clientY, ox: o.x, oy: o.y, moved: false, el: n }; n.setPointerCapture(e.pointerId);
  }, { signal: sig });
  cv.addEventListener('pointermove', (e) => { if (!drag) return; const dx = e.clientX - drag.sx, dy = e.clientY - drag.sy; if (!drag.moved && Math.hypot(dx, dy) < 4) return; drag.moved = true; const p = place(drag.ox + dx, drag.oy + dy); drag.o.x = p.x; drag.o.y = p.y; drag.el.style.left = p.x + 'px'; drag.el.style.top = p.y + 'px'; if (!raf) raf = requestAnimationFrame(() => { raf = 0; drawLinks(); }); }, { signal: sig });
  const end = () => { if (!drag) return; const d = drag; drag = null; if (d.moved) { drawLinks(); persist(); } };
  cv.addEventListener('pointerup', end, { signal: sig }); cv.addEventListener('pointercancel', end, { signal: sig });
  svg.addEventListener('click', (e) => { const t = e.target.closest('[data-lid]'); if (t) { sel('link', t.dataset.lid); stage.focus(); return; } const gt = e.target.closest('[data-gt]'); if (gt) toggleGroup(grpBy(gt.dataset.gt)); });
  cv.addEventListener('click', (e) => { if (e.target === cv || e.target === svg) { if (linkFrom) { linkFrom = ''; msg('Связывание отменено'); render(); } else if (B.sel) sel('', null); } }, { signal: sig });
  cv.addEventListener('dblclick', (e) => { const n = e.target.closest('.wb-n'); if (n) { if (n.dataset.type === 'group') toggleGroup(grpBy(n.dataset.id)); else rename(n.dataset.id, 'node'); return; } if (e.target === cv || e.target === svg) { const r = cv.getBoundingClientRect(); addNode('', $('#wbK').value, e.clientX - r.left - 60, e.clientY - r.top - 20); } }, { signal: sig });

  /* ---- клавиатура ---- */
  el.addEventListener('keydown', (e) => {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT' || e.target.tagName === 'TEXTAREA' || e.ctrlKey || e.metaKey || e.altKey) return;
    const n = e.target.closest?.('.wb-n'); const s = B.sel;
    if (e.key === 'Escape' && linkFrom) { linkFrom = ''; msg('Связывание отменено'); render(); return; }
    if (n && linkFrom && n.dataset.type === 'node' && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); connect(linkFrom, n.dataset.id); return; }
    if (n && (e.key === 'Enter' || e.key === ' ' || e.key === 'F2')) { e.preventDefault(); const type = n.dataset.type; if (!isSel(type, n.dataset.id)) sel(type, n.dataset.id); if (e.key === 'F2' || e.key === 'Enter' && type !== 'group') { rename(n.dataset.id, type); } else if (type === 'group') toggleGroup(grpBy(n.dataset.id)); return; }
    if (n && e.key.startsWith('Arrow')) { e.preventDefault(); const o = n.dataset.type === 'group' ? grpBy(n.dataset.id) : nodeBy(n.dataset.id), st = e.shiftKey ? 32 : 8, p = place(o.x + (e.key === 'ArrowRight' ? st : e.key === 'ArrowLeft' ? -st : 0), o.y + (e.key === 'ArrowDown' ? st : e.key === 'ArrowUp' ? -st : 0)); o.x = p.x; o.y = p.y; n.style.left = p.x + 'px'; n.style.top = p.y + 'px'; drawLinks(); persist(); return; }
    if ((e.key === 'Delete' || e.key === 'Backspace') && s) { e.preventDefault(); remove(); return; }
    if ((e.key === 'l' || e.key === 'L' || e.key === 'д' || e.key === 'Д') && s?.type === 'node') { e.preventDefault(); startLink(); }
  }, { signal: sig });
  cv.addEventListener('focusin', (e) => { const n = e.target.closest?.('.wb-n'); if (n && !isSel(n.dataset.type, n.dataset.id) && !drag) { B.sel = { type: n.dataset.type, id: n.dataset.id }; cv.querySelectorAll('.wb-n').forEach((x) => x.setAttribute('aria-selected', String(x === n))); syncBar(); persist(); } }, { signal: sig });

  /* ---- экспорт / импорт ---- */
  $('#wbExp').onclick = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify({ nox_world_board: 1, ...B }, null, 1)], { type: 'application/json' })); a.download = 'nox-world-board.json'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); };
  $('#wbImp').onclick = () => $('#wbF').click();
  $('#wbF').addEventListener('change', async (e) => { const f = e.target.files[0]; if (!f) return; try { if (f.size > 2e6) throw new Error('файл больше 2 МБ'); const o = JSON.parse(await f.text()); if (!o?.nox_world_board) throw new Error('это не файл доски (нет nox_world_board)'); const prev = B; B = normalize(o); B.id = 'main'; render(); persist(); toastUndo(`Импортировано: объектов ${B.nodes.length}, связей ${B.links.length}.`, () => { B = prev; render(); persist(); }); } catch (er) { msg('Импорт отклонён: ' + er.message); } e.target.value = ''; }, { signal: sig });

  render(); stage.scrollLeft = B.view.x; stage.scrollTop = B.view.y; stage.addEventListener('scroll', () => persist(), { passive: true, signal: sig });
  return () => { ac.abort(); clearTimeout(saveT); cancelAnimationFrame(raf); B.view = { x: stage.scrollLeft, y: stage.scrollTop }; db.wboards.put({ id: 'main', updatedAt: Date.now(), data: B }).catch(() => {}); };
}
