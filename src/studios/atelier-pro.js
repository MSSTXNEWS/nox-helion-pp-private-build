/* NOX · Ателье PRO: локальные проф-функции поверх kits/atelier.js (ТЗ §7). Работает без сервера.
   СЛОВАРЬ (6 групп, поиск, свои теги, куда: мастер/позитив/негатив) · ВАРИАНТЫ 2–3 (текстовые варианты промпта с seed) · ДО/ПОСЛЕ (слайдер) · МУДБОРД (Dexie, Blob, палитра) · СЛОИ промпта (вес, ±) · ИСТОРИЯ (закреп, UNDO) · МОДЕРАЦИЯ всегда.
   Генерация картинок = HOLD (ComfyUI/NOX_IMG); картинки не имитируются. «Без цензуры» не реализовано намеренно. */
import { pdb, uid, esc, LS, proCss, undo, copy, moderate, dl } from './pro-db.js';
const VOC2 = {
  'Стили': ['фотореализм', 'кинематографично', 'акварель', 'масло, мазки', 'гравюра', 'аниме', 'пиксель-арт', 'low-poly 3D', 'изометрия', 'ретро-постер', 'киберпанк', 'сюрреализм', 'минимализм', 'арт-деко'],
  'Материалы': ['стекло', 'полированная бронза', 'ржавый металл', 'бархат', 'шёлк', 'дерево, текстура', 'мрамор', 'бетон', 'бумага, оригами', 'керамика'],
  'Цвет': ['тёплая палитра', 'холодная палитра', 'монохром', 'контрастный дополнительный', 'пастель', 'неон', 'приглушённые тона', 'золото и чёрный'],
  'Настроение': ['таинственно', 'уютно', 'торжественно', 'тревожно', 'меланхолия', 'энергично', 'спокойно', 'эпично'],
  'Эпохи': ['античность', 'средневековье', 'барокко', 'викторианская эпоха', '1920-е', '1980-е', 'ретрофутуризм', 'далёкое будущее'],
  'Качество': ['высокая детализация', 'резкий фокус', '8k', 'чистая композиция', 'студийный свет', 'HDR', 'объёмный свет', 'естественные тона']
};
const NEGS = ['размытость', 'артефакты', 'лишние пальцы', 'водяной знак', 'текст на картинке', 'низкое качество', 'обрезанный кадр'];
const VAR_POOL = { l: ['золотой час', 'контровой свет', 'мягкий рассеянный свет', 'неон ночью', 'свет из окна', 'сумерки'], c: ['крупный план', 'общий план', 'вид сверху', 'правило третей', 'симметрия', 'низкий ракурс'], o: ['35 мм', '85 мм f/1.4', 'макро', 'широкоугольный', 'малая глубина резкости', 'плёнка 400'] };
const hash = (s) => { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; };
const pick = (a, n) => a[n % a.length];
async function paletteOf(blob) {
  const bm = await createImageBitmap(blob), cv = document.createElement('canvas'); cv.width = cv.height = 40; const g = cv.getContext('2d', { willReadFrequently: true }); g.drawImage(bm, 0, 0, 40, 40); bm.close?.();
  const d = g.getImageData(0, 0, 40, 40).data, m = new Map();
  for (let i = 0; i < d.length; i += 4) { if (d[i + 3] < 200) continue; const k = (d[i] >> 5) << 6 | (d[i + 1] >> 5) << 3 | d[i + 2] >> 5, o = m.get(k) || [0, 0, 0, 0]; o[0]++; o[1] += d[i]; o[2] += d[i + 1]; o[3] += d[i + 2]; m.set(k, o); }
  const all = [...m.values()].sort((a, b) => b[0] - a[0]).map(([n, r, gg, b]) => [r / n | 0, gg / n | 0, b / n | 0]), out = [];
  for (const c of all) { if (out.every((o) => Math.abs(o[0] - c[0]) + Math.abs(o[1] - c[1]) + Math.abs(o[2] - c[2]) > 90)) out.push(c); if (out.length === 5) break; }
  return out.map(([r, gg, b]) => '#' + [r, gg, b].map((x) => x.toString(16).padStart(2, '0')).join(''));
}
export async function atelierPro(b, sig) {
  await proCss(); const $ = (s) => b.querySelector(s), root = $('#atRoot'); if (!root) return;
  const ctr = root.querySelector('section'), aside = root.querySelector('aside'), F = { m: $('#atM'), p: $('#atP'), n: $('#atN'), k: $('#atK') };
  [$('#atVars'), ctr.querySelector(':scope > p'), $('#atH')?.parentElement].forEach((x) => x && (x.hidden = true));
  let layers = LS.g('nox.atelier.layers', [{ id: uid(), name: 'Субъект', t: '', w: 1, on: true, neg: false }, { id: uid(), name: 'Свет', t: '', w: 1, on: true, neg: false }, { id: uid(), name: 'Стиль', t: '', w: 1, on: true, neg: false }]);
  let hist = LS.g('nox.atelier.hist2', []), seed = LS.g('nox.atelier.seed', 1234), tab = 'var', target = 'p', cmp = LS.g('nox.atelier.cmp', { a: null, b: null, x: 50 }), moods = [], urls = new Map(), voc = LS.g('nox.atelier.myvoc', []);
  const sv = () => { LS.s('nox.atelier.layers', layers); LS.s('nox.atelier.hist2', hist); LS.s('nox.atelier.seed', seed); LS.s('nox.atelier.cmp', cmp); LS.s('nox.atelier.myvoc', voc); };
  const set = (el, v) => { el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); };
  const addTo = (el, w) => set(el, (el.value.trim() ? el.value.trim().replace(/,$/, '') + ', ' : '') + w);
  const lw = (l) => (+l.w === 1 ? l.t.trim() : `(${l.t.trim()}:${(+l.w).toFixed(1)})`);
  const asm = () => { const on = layers.filter((l) => l.on && l.t.trim()); return { m: F.m.value.trim(), p: [F.p.value.trim().replace(/,$/, ''), ...on.filter((l) => !l.neg).map(lw)].filter(Boolean).join(', '), n: [F.n.value.trim().replace(/,$/, ''), ...on.filter((l) => l.neg).map(lw)].filter(Boolean).join(', ') }; };
  const nVar = () => +(b.querySelector('[data-c][aria-pressed="true"]')?.dataset.c || 3);
  const mod = () => { const a = asm(); return moderate([a.m, a.p, a.n].join(' \n ')); };
  const mp = document.createElement('section'); mp.id = 'pxAt'; mp.className = 'px-pro px-root'; ctr.append(mp);
  mp.innerHTML = `<div class="px-tabs" role="tablist" aria-label="Инструменты Ателье">${[['var', 'Варианты'], ['cmp', 'ДО / ПОСЛЕ'], ['mood', 'Мудборд'], ['lay', 'Слои'], ['his', 'История']].map(([k, t]) => `<button type="button" role="tab" data-tab="${k}" aria-selected="${k === tab}">${t}</button>`).join('')}<span class="px-sp"></span><span id="pxMod" class="px-badge" role="status"></span></div><div id="pxBody" class="px-body"></div><p id="pxMsg" class="px-note" role="status"></p><p class="px-note">Генерация картинок — HOLD: ComfyUI (NOX_IMG) на сервере. Здесь работает всё локальное; картинки не имитируются.</p>`;
  const body = $('#pxBody'), msg = (t) => { $('#pxMsg').textContent = t; };
  const modUp = () => { const w = mod(), e = $('#pxMod'); e.textContent = w ? '⛔ модерация: ' + w : '✓ модерация: чисто'; e.dataset.bad = w ? '1' : ''; return w; };
  const guard = () => { const w = modUp(); if (w) msg('Заблокировано модерацией: ' + w + '. Модерация включена всегда.'); return !!w; };
  /* ---- вкладки ---- */
  const secVariants = () => { const a = asm(), n = nVar(), base = a.p || a.m; if (!base) return '<div class="p2-sk" aria-hidden="true">' + '<i></i>'.repeat(4) + '</div><p class="px-empty">Введите промпт справа (или кликните слова в словаре) — здесь появятся варианты. Сетка выше — пример раскладки, не результат.</p>';
    const vs = Array.from({ length: n }, (_, i) => { const h = hash(seed + ':' + i), add = i === 0 ? [] : [pick(VAR_POOL.l, h), pick(VAR_POOL.c, h >>> 3), ...(i === 2 ? [pick(VAR_POOL.o, h >>> 6)] : [])]; return { s: (seed * 7 + i * 1013) % 4294967, p: [a.p, ...add].filter(Boolean).join(', '), add }; });
    return `<div class="px-vh"><b>${n} варианта промпта</b><span class="px-note">seed ${seed}</span><wa-button size="s" appearance="outlined" data-act="shuffle">Перемешать</wa-button></div><div class="px-grid">${vs.map((v, i) => `<article class="px-card"><div class="px-vt"><b>Вариант ${i + 1}</b><span class="px-badge">seed ${v.s}</span></div><p class="px-pr">${esc((a.m ? a.m + '. ' : '') + v.p)}</p>${a.n ? `<p class="px-note">минус: ${esc(a.n)}</p>` : ''}<div class="px-ac"><wa-button size="s" appearance="outlined" data-vc="${i}">Копировать</wa-button><wa-button size="s" appearance="outlined" data-vp="${i}">В позитивный</wa-button><wa-button size="s" appearance="outlined" disabled title="HOLD: ComfyUI / NOX_IMG не подключён к этой оболочке">Картинка · HOLD</wa-button></div></article>`).join('')}</div>`.replace(/<\/article>/g, '</article>') + `<script type="application/json" id="pxVj">${JSON.stringify(vs).replace(/</g, '\\u003c')}</script>`; };
  const imgUrl = (m) => { if (!m) return ''; if (!urls.has(m.id)) urls.set(m.id, URL.createObjectURL(m.blob)); return urls.get(m.id); };
  const mById = (id) => moods.find((m) => m.id === id);
  const secCmp = () => { const A = mById(cmp.a), B = mById(cmp.b), opt = (cur) => `<option value="">— не выбрано —</option>` + moods.map((m) => `<option value="${m.id}" ${m.id === cur ? 'selected' : ''}>${esc(m.name)}</option>`).join('');
    return `<div class="px-row"><label>ДО <select id="pxA" class="px-in">${opt(cmp.a)}</select></label><label>ПОСЛЕ <select id="pxB" class="px-in">${opt(cmp.b)}</select></label><wa-button size="s" appearance="outlined" data-act="addfile">Загрузить в мудборд</wa-button></div>
      ${A && B ? `<div class="px-cmp" id="pxCmp" style="--x:${cmp.x}%"><img src="${imgUrl(B)}" alt="ПОСЛЕ: ${esc(B.name)}" draggable="false"><img class="px-top" src="${imgUrl(A)}" alt="ДО: ${esc(A.name)}" draggable="false"><i class="px-h" aria-hidden="true"></i><span class="px-l1">ДО</span><span class="px-l2">ПОСЛЕ</span></div><input id="pxX" type="range" min="0" max="100" value="${cmp.x}" class="px-rng" aria-label="Положение разделителя ДО/ПОСЛЕ">` : '<p class="px-empty">Выберите два изображения из мудборда (или загрузите) — появится слайдер сравнения.</p>'}`; };
  const secMood = () => `<div class="px-row"><wa-button size="s" variant="brand" data-act="addfile">+ Изображения</wa-button><span class="px-note">референсы хранятся только в этом браузере (IndexedDB) · можно перетащить файлы сюда</span></div>${moods.length ? `<div class="px-mg">${moods.map((m) => `<figure class="px-mi"><img src="${imgUrl(m)}" alt="${esc(m.name)}" loading="lazy"><figcaption><span title="${esc(m.name)}">${esc(m.name)}</span><span class="px-ac"><button type="button" data-mdo="${m.id}" title="Поставить в ДО">ДО</button><button type="button" data-mpo="${m.id}" title="Поставить в ПОСЛЕ">ПОСЛЕ</button><button type="button" data-mpal="${m.id}" title="Палитра в позитивный промпт">◐</button><button type="button" data-mrm="${m.id}" title="Удалить (можно отменить)" aria-label="Удалить">✕</button></span></figcaption>${m.pal ? `<div class="px-pal">${m.pal.map((c) => `<i style="background:${c}" title="${c}" data-hex="${c}"></i>`).join('')}</div>` : ''}</figure>`).join('')}</div>` : '<p class="px-empty">Мудборд пуст. Добавьте референсы — превью-сетка, палитра и ДО/ПОСЛЕ работают локально.</p>'}`;
  const secLayers = () => { const a = asm(); return `<div class="px-lays">${layers.map((l, i) => `<div class="px-lay" data-i="${i}" data-on="${l.on}"><input type="checkbox" ${l.on ? 'checked' : ''} data-lf="on" aria-label="Слой включён"><input class="px-in" value="${esc(l.name)}" data-lf="name" aria-label="Название слоя"><input class="px-in px-lt" value="${esc(l.t)}" data-lf="t" placeholder="текст слоя" aria-label="Текст слоя"><input type="range" min="0.5" max="1.5" step="0.1" value="${l.w}" data-lf="w" aria-label="Вес слоя" title="вес ${(+l.w).toFixed(1)}"><b class="px-w">${(+l.w).toFixed(1)}</b><label class="px-neg"><input type="checkbox" ${l.neg ? 'checked' : ''} data-lf="neg"> минус</label><button type="button" data-lu="${i}" aria-label="Выше">↑</button><button type="button" data-ld="${i}" aria-label="Ниже">↓</button><button type="button" data-lx="${i}" aria-label="Удалить слой">✕</button></div>`).join('')}</div>
    <div class="px-row"><wa-button size="s" appearance="outlined" data-act="laynew">+ Слой</wa-button><wa-button size="s" appearance="outlined" data-act="laysplit">Разобрать позитивный в слои</wa-button></div>
    <div class="px-out"><b>Итоговый промпт</b><p>${esc(a.m ? a.m + '. ' : '')}${esc(a.p) || '<span class="px-note">пусто</span>'}</p>${a.n ? `<p class="px-note">минус: ${esc(a.n)}</p>` : ''}<div class="px-ac"><wa-button size="s" appearance="outlined" data-act="lcopy">Копировать</wa-button><wa-button size="s" appearance="outlined" data-act="lapply">Слои → поля промпта</wa-button></div></div>`; };
  const secHist = () => { const L = [...hist].sort((x, y) => (y.pin | 0) - (x.pin | 0) || y.t - x.t); return `<div class="px-row"><wa-button size="s" variant="brand" data-act="hsave">Сохранить текущий промпт</wa-button><span class="px-note">${hist.length}/40 · хранится локально (localStorage)</span></div>${L.length ? `<div class="px-hl">${L.map((h) => `<div class="px-hi" data-id="${h.id}"><button type="button" class="px-hb" data-hr="${h.id}" title="Вернуть в поля"><b>${h.pin ? '★ ' : ''}${esc((h.m || h.p || '—').slice(0, 70))}</b><span class="px-note">${new Date(h.t).toLocaleString('ru', { dateStyle: 'short', timeStyle: 'short' })} · ${esc((h.p || '').slice(0, 60))}</span></button><button type="button" data-hp="${h.id}" aria-label="Закрепить">${h.pin ? '★' : '☆'}</button><button type="button" data-hx="${h.id}" aria-label="Удалить">✕</button></div>`).join('')}</div>` : '<p class="px-empty">История пуста. «Сохранить» запоминает 3 поля, слои и режим.</p>'}`; };
  const draw = () => { mp.querySelectorAll('[data-tab]').forEach((t) => t.setAttribute('aria-selected', String(t.dataset.tab === tab))); body.innerHTML = { var: secVariants, cmp: secCmp, mood: secMood, lay: secLayers, his: secHist }[tab](); modUp(); };
  const loadMoods = async () => { moods = await pdb.moods.orderBy('ts').reverse().toArray(); };
  /* ---- действия ---- */
  const input = document.createElement('input'); input.type = 'file'; input.accept = 'image/*'; input.multiple = true; input.hidden = true; mp.append(input);
  const addFiles = async (fs) => { let n = 0; for (const f of fs) { if (!/^image\//.test(f.type)) continue; const m = { id: uid(), name: f.name, ts: Date.now() + n++, blob: f, size: f.size }; try { m.pal = await paletteOf(f); } catch { /* */ } await pdb.moods.put(m); } await loadMoods(); if (!cmp.a && moods[1]) cmp.a = moods[1].id; if (!cmp.b && moods[0]) cmp.b = moods[0].id; sv(); draw(); msg(n ? `добавлено: ${n}` : 'нужны файлы-изображения'); };
  input.addEventListener('change', () => { addFiles([...input.files]); input.value = ''; }, { signal: sig });
  mp.addEventListener('dragover', (e) => { if (e.dataTransfer?.types?.includes('Files')) e.preventDefault(); }, { signal: sig });
  mp.addEventListener('drop', (e) => { if (e.dataTransfer?.files?.length) { e.preventDefault(); tab = tab === 'cmp' ? 'cmp' : 'mood'; addFiles([...e.dataTransfer.files]); } }, { signal: sig });
  const vj = () => { try { return JSON.parse($('#pxVj').textContent); } catch { return []; } };
  const setLayersFromPositive = () => { const parts = F.p.value.split(',').map((x) => x.trim()).filter(Boolean); if (!parts.length) return msg('позитивный пуст'); layers = parts.map((t) => ({ id: uid(), name: 'Слой', t, w: 1, on: true, neg: false })); set(F.p, ''); sv(); draw(); msg('позитивный разобран в ' + parts.length + ' слоёв'); };
  mp.addEventListener('click', async (e) => {
    const t = e.target.closest('button,wa-button,[data-tab],[data-hex]'); if (!t) return; const d = t.dataset;
    if (d.tab) { tab = d.tab; draw(); return; }
    if (d.hex) { addTo(F.p, d.hex); msg('цвет ' + d.hex + ' добавлен в позитивный'); return; }
    if (d.act === 'shuffle') { seed = (seed * 1103515245 + 12345) % 2147483647 % 4294967; sv(); draw(); }
    if (d.act === 'addfile') input.click();
    if (d.vc != null) { if (guard()) return; const v = vj()[+d.vc], a = asm(); msg((await copy((a.m ? a.m + '. ' : '') + v.p + (a.n ? '\n--no ' + a.n : '') + `\n--seed ${v.s}`)) ? 'скопировано' : 'не удалось скопировать'); }
    if (d.vp != null) { if (guard()) return; const v = vj()[+d.vp]; v.add.forEach((w) => addTo(F.p, w)); msg('варианты добавлены в позитивный'); draw(); }
    if (d.mdo) { cmp.a = d.mdo; sv(); tab = 'cmp'; draw(); } if (d.mpo) { cmp.b = d.mpo; sv(); tab = 'cmp'; draw(); }
    if (d.mpal) { const m = mById(d.mpal); if (m?.pal) { addTo(F.p, 'палитра ' + m.pal.slice(0, 4).join(' ')); msg('палитра добавлена в позитивный'); } }
    if (d.mrm) { const m = mById(d.mrm); await pdb.moods.delete(m.id); if (cmp.a === m.id) cmp.a = null; if (cmp.b === m.id) cmp.b = null; await loadMoods(); sv(); draw(); undo('Референс удалён', async () => { await pdb.moods.put(m); await loadMoods(); draw(); }); }
    if (d.act === 'laynew') { layers.push({ id: uid(), name: 'Слой', t: '', w: 1, on: true, neg: false }); sv(); draw(); }
    if (d.act === 'laysplit') setLayersFromPositive();
    if (d.lu != null && +d.lu > 0) { const i = +d.lu; [layers[i - 1], layers[i]] = [layers[i], layers[i - 1]]; sv(); draw(); }
    if (d.ld != null && +d.ld < layers.length - 1) { const i = +d.ld; [layers[i + 1], layers[i]] = [layers[i], layers[i + 1]]; sv(); draw(); }
    if (d.lx != null) { const [x] = layers.splice(+d.lx, 1); sv(); draw(); undo('Слой удалён', () => { layers.splice(+d.lx, 0, x); sv(); draw(); }); }
    if (d.act === 'lcopy') { if (guard()) return; const a = asm(); msg((await copy((a.m ? a.m + '. ' : '') + a.p + (a.n ? '\n--no ' + a.n : ''))) ? 'скопировано' : 'не удалось скопировать'); }
    if (d.act === 'lapply') { if (guard()) return; const a = asm(); set(F.p, a.p); set(F.n, a.n); layers = layers.map((l) => ({ ...l, on: false })); sv(); draw(); msg('слои записаны в поля; слои выключены, чтобы не дублироваться'); }
    if (d.act === 'hsave') { if (guard()) return; const a = { m: F.m.value, p: F.p.value, n: F.n.value }; if (!(a.m + a.p).trim() && !layers.some((l) => l.t.trim())) return msg('нечего сохранять'); hist.unshift({ id: uid(), t: Date.now(), ...a, k: +F.k.value, layers: JSON.parse(JSON.stringify(layers)) }); hist = hist.slice(0, 40); sv(); draw(); msg('сохранено в историю'); }
    if (d.hr) { const h = hist.find((x) => x.id === d.hr); set(F.m, h.m); set(F.p, h.p); set(F.n, h.n); if (h.k != null) set(F.k, h.k); if (h.layers) layers = JSON.parse(JSON.stringify(h.layers)); sv(); msg('промпт возвращён в поля'); }
    if (d.hp) { const h = hist.find((x) => x.id === d.hp); h.pin = !h.pin; sv(); draw(); }
    if (d.hx) { const i = hist.findIndex((x) => x.id === d.hx), [h] = hist.splice(i, 1); sv(); draw(); undo('Запись истории удалена', () => { hist.splice(i, 0, h); sv(); draw(); }); }
  }, { signal: sig });
  mp.addEventListener('input', (e) => { const el = e.target;
    if (el.id === 'pxX') { cmp.x = +el.value; $('#pxCmp')?.style.setProperty('--x', cmp.x + '%'); sv(); }
    if (el.id === 'pxA' || el.id === 'pxB') { cmp[el.id === 'pxA' ? 'a' : 'b'] = el.value || null; sv(); draw(); }
    const lf = el.dataset.lf; if (lf) { const l = layers[+el.closest('.px-lay').dataset.i]; l[lf] = el.type === 'checkbox' ? el.checked : lf === 'w' ? +el.value : el.value; sv(); if (lf === 'w') { const w = el.closest('.px-lay').querySelector('.px-w'); w.textContent = (+el.value).toFixed(1); } if (lf === 'on') el.closest('.px-lay').dataset.on = el.checked; const o = $('.px-out'); if (o) { const a = asm(); o.querySelector('p').textContent = (a.m ? a.m + '. ' : '') + a.p; } modUp(); }
  }, { signal: sig });
  mp.addEventListener('pointerdown', (e) => { const c = e.target.closest('#pxCmp'); if (!c) return; const mv = (ev) => { const r = c.getBoundingClientRect(); cmp.x = Math.max(0, Math.min(100, Math.round((ev.clientX - r.left) / r.width * 100))); c.style.setProperty('--x', cmp.x + '%'); const s = $('#pxX'); if (s) s.value = cmp.x; }; mv(e); c.setPointerCapture?.(e.pointerId); c.addEventListener('pointermove', mv); const up = () => { c.removeEventListener('pointermove', mv); sv(); }; c.addEventListener('pointerup', up, { once: true }); c.addEventListener('pointercancel', up, { once: true }); }, { signal: sig });
  /* ---- словарь PRO (в левой колонке) ---- */
  const vp = document.createElement('div'); vp.className = 'px-voc px-root'; aside.append(vp);
  const vocDraw = (q = '') => { const all = { ...VOC2, ...(voc.length ? { 'Мои теги': voc } : {}) }, ql = q.toLowerCase();
    vp.innerHTML = `<h3 class="px-h3">Словарь ещё</h3><div class="px-seg" role="group" aria-label="Куда вставлять">${[['m', 'мастер'], ['p', 'позитив'], ['n', 'негатив']].map(([k, t]) => `<button type="button" data-tg="${k}" aria-pressed="${target === k}">${t}</button>`).join('')}</div><input class="px-in" id="pxQ" type="search" placeholder="поиск по словарю" aria-label="Поиск по словарю" value="${esc(q)}">${Object.entries(all).map(([g, ws]) => { const f = ws.filter((w) => !ql || w.toLowerCase().includes(ql)); return f.length ? `<div class="px-vg"><b>${esc(g)}</b><div class="px-chips">${f.map((w) => `<button type="button" class="px-chip" data-pv="${esc(w)}">${esc(w)}</button>`).join('')}</div></div>` : ''; }).join('')}<div class="px-vg"><b>Частые негативы</b><div class="px-chips">${NEGS.map((w) => `<button type="button" class="px-chip" data-pn="${esc(w)}">${esc(w)}</button>`).join('')}</div></div><div class="px-row"><input class="px-in" id="pxMy" placeholder="свой тег" aria-label="Свой тег"><wa-button size="s" appearance="outlined" data-addmy>+</wa-button></div>`; };
  vocDraw();
  vp.addEventListener('click', (e) => { const x = e.target.closest('[data-tg],[data-pv],[data-pn],[data-addmy]'); if (!x) return;
    if (x.dataset.tg) { target = x.dataset.tg; vp.querySelectorAll('[data-tg]').forEach((y) => y.setAttribute('aria-pressed', String(y === x))); }
    if (x.dataset.pv) addTo(F[target], x.dataset.pv); if (x.dataset.pn) addTo(F.n, x.dataset.pn);
    if (x.matches('[data-addmy]')) { const v = $('#pxMy').value.trim(); if (v && !voc.includes(v)) { voc.push(v); sv(); vocDraw($('#pxQ').value); } } }, { signal: sig });
  vp.addEventListener('input', (e) => { if (e.target.id === 'pxQ') { const q = e.target.value; vocDraw(q); const n = $('#pxQ'); n.focus(); n.setSelectionRange(q.length, q.length); } }, { signal: sig });
  b.addEventListener('input', (e) => { if ([F.m, F.p, F.n].includes(e.target)) { modUp(); if (tab === 'var') { clearTimeout(draw.t); draw.t = setTimeout(draw, 250); } } }, { signal: sig });
  b.addEventListener('click', (e) => { if (e.target.closest('[data-c]')) setTimeout(() => tab === 'var' && draw(), 0); if (e.target.closest('#atGo') && mod()) { e.stopImmediatePropagation(); e.preventDefault(); guard(); } }, { signal: sig, capture: true });
  await loadMoods(); draw();
  sig.addEventListener('abort', () => { urls.forEach((u) => URL.revokeObjectURL(u)); urls.clear(); });
}
