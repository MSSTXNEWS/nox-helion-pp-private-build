/* NOX mobile: студии Писатель, Фото, Видео, Музыка на ГОТОВЫХ движках (все разрешительные лицензии). Тонкие адаптеры, всё лениво с CDN. */
import { $, $$, esc, ic, uid, state, licBlock, sheet, closeSheet, toast, route, ACTS, header, tbl, md, share, download, pickFile } from './core.js';
import { ask, call, v7 } from './api.js';
import { lib } from './lib.js';
import { studioHead } from './studiokit.js';

export const STUDIOS = {};
route('studio', { render(v, rest) { const s = STUDIOS[rest[0]]; if (!s) { v.innerHTML = `<div class="pad" style="padding-top:40px">${state('NA', 'студия не найдена')}</div>`; return; } return s(v); } });
const shellHtml = studioHead;
const needLib = async (v, name, fn) => { try { return await lib(name); } catch (e) { const b = $('#libstate', v); if (b) b.innerHTML = state('OFFLINE', 'движок «' + name + '» не загрузился: ' + e.message); throw e; } };

/* ---- общий DOCX: PizZip (MIT) + минимальный OOXML. paras: [{t, b, h}] ---- */
const x = (s) => String(s).replace(/[<>&]/g, (c) => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;' }[c]));
export async function makeDocx(paras) {
  const PizZip = await lib('pizzip'); const z = new PizZip();
  z.file('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>');
  z.file('_rels/.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>');
  z.file('word/document.xml', docXml(paras)); return z;
}
export const docXml = (paras) => '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' + paras.map((p) => `<w:p><w:r><w:rPr>${p.b || p.h ? '<w:b/>' : ''}${p.h ? '<w:sz w:val="32"/>' : ''}</w:rPr><w:t xml:space="preserve">${x(p.t)}</w:t></w:r></w:p>`).join('') + '</w:body></w:document>';
export const docxBlob = (z) => z.generate({ type: 'blob', mimeType: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' });
export async function saveDocx(name, paras) { download(name, docxBlob(await makeDocx(paras))); }

/* =================== ПИСАТЕЛЬ · Tiptap (MIT) =================== */
STUDIOS.writer = async (v) => {
  v.innerHTML = shellHtml('Писатель', 'Tiptap · генерация через NOX', `<div class="stack"><div id="libstate"></div>
  <label class="f">О чём<input class="in" id="wt" placeholder="Например: пост о запуске приложения"></label>
  <div class="row2"><label class="f" style="flex:1">Тон<select class="in" id="wtone"><option>нейтральный</option><option>дружелюбный</option><option>деловой</option><option>строгий</option></select></label><label class="f" style="flex:1">Длина<span class="seg3" role="radiogroup" aria-label="Длина текста"><button type="button" role="radio" aria-checked="false" data-v="коротко (3-4 предл.)">Коротко</button><button type="button" role="radio" aria-checked="true" data-v="средне (2-3 абзаца)">Средне</button><button type="button" role="radio" aria-checked="false" data-v="длинно (5+ абзацев)">Длинно</button></span><input type="hidden" id="wlen" value="средне (2-3 абзаца)"></label></div>
  <div class="row2"><button class="btn p" id="wgo">${ic('spark')}Написать</button><button class="btn" id="wfix">${ic('pen')}Улучшить</button></div></div>
  <div class="ed"><div class="tools" id="wtools"></div><div id="wed"></div></div>
  <div class="stack" style="margin-top:12px"><div class="row2"><button class="btn" data-act="w-docx">${ic('doc')}DOCX</button><button class="btn" data-act="w-md">MD</button><button class="btn" data-act="w-share">${ic('up')}Поделиться</button><button class="btn" data-act="w-note">${ic('note')}В заметки</button></div><p class="note" style="padding:0">Текст создаёт ИИ: проверяйте факты. Проверка орфографии LanguageTool на сервере: HOLD (эндпоинта нет).</p></div>`);
  let ed; try {
    const m = await needLib(v, 'tiptap'); const E = m.Editor, SK = m.StarterKit || m.default;
    ed = new E({ element: $('#wed', v), extensions: [SK], content: '<p></p>', editorProps: { attributes: { 'aria-label': 'Редактор текста', role: 'textbox', 'aria-multiline': 'true' } } });
  } catch { $('#wed', v).innerHTML = `<textarea class="in" id="wfb" style="min-height:260px;border:0" aria-label="Текст"></textarea>`; }
  const getText = () => ed ? ed.getText({ blockSeparator: '\n\n' }) : $('#wfb', v).value;
  const setMd = async (t) => { if (ed) ed.commands.setContent(await md(t)); else $('#wfb', v).value = t; };
  const tools = [['B', 'Жирный', () => ed.chain().focus().toggleBold().run()], ['I', 'Курсив', () => ed.chain().focus().toggleItalic().run()], ['H2', 'Заголовок', () => ed.chain().focus().toggleHeading({ level: 2 }).run()], ['•', 'Список', () => ed.chain().focus().toggleBulletList().run()], ['1.', 'Нумерация', () => ed.chain().focus().toggleOrderedList().run()], ['“', 'Цитата', () => ed.chain().focus().toggleBlockquote().run()], ['↶', 'Отменить', () => ed.chain().focus().undo().run()], ['↷', 'Повторить', () => ed.chain().focus().redo().run()]];
  if (ed) { $('#wtools', v).innerHTML = tools.map(([t, l], i) => `<button type="button" data-i="${i}" aria-label="${l}">${t}</button>`).join(''); $('#wtools', v).addEventListener('click', (e) => { const b = e.target.closest('[data-i]'); if (b) tools[+b.dataset.i][2](); }); }
  const gen = async (prompt, replaceSel) => {
    const btn = $('#wgo', v); btn.disabled = true; let acc = '';
    try { const out = await ask(prompt, { mode: 'auto', onDelta: (t) => { acc = t; } }); if (replaceSel && ed) { const { from, to } = ed.state.selection; ed.chain().focus().insertContentAt({ from, to }, out.trim()).run(); } else await setMd(out); }
    catch (e) { toast('Нет ответа от NOX: ' + e.message); } finally { btn.disabled = false; }
  };
  v.querySelectorAll('.seg3 [role=radio]').forEach((b) => { b.onclick = () => { v.querySelectorAll('.seg3 [role=radio]').forEach((x) => x.setAttribute('aria-checked', String(x === b))); $('#wlen', v).value = b.dataset.v; }; });
  $('#wgo', v).onclick = () => { const t = $('#wt', v).value.trim(); if (!t) return toast('Укажите тему'); gen(`Напиши текст по-русски. Тема: ${t}. Тон: ${$('#wtone', v).value}. Длина: ${$('#wlen', v).value}. Используй markdown. Не выдумывай факты и цифры.`); };
  $('#wfix', v).onclick = () => { if (!ed) return toast('Выделение работает в редакторе'); const { from, to, empty } = ed.state.selection; if (empty) return toast('Сначала выделите фрагмент'); gen(`Улучши стиль и грамматику фрагмента, смысл не меняй. Верни только исправленный текст.\n\n${ed.state.doc.textBetween(from, to, '\n')}`, true); };
  ACTS['w-docx'] = async () => { try { await saveDocx('nox-text.docx', getText().split(/\n{1,2}/).filter(Boolean).map((t) => ({ t }))); } catch (e) { toast('DOCX: ' + e.message); } };
  ACTS['w-md'] = () => download('nox-text.md', new Blob([getText()], { type: 'text/markdown' }));
  ACTS['w-share'] = () => share(getText());
  ACTS['w-note'] = async () => { const text = getText().trim(); if (!text) return; const n = { id: uid(), text, ts: Date.now() }; await (await tbl('notes')).put(n); const r = await call('/api/notes', { method: 'POST', body: { text, id: n.id }, timeout: 4000 }); toast(r.cls.status === 'LIVE' ? 'Сохранено (устройство и сервер)' : 'Сохранено на устройстве · сервер: ' + r.cls.status); };
  return () => ed?.destroy();
};

/* =================== ФОТО · Cropper.js (MIT) + фильтры canvas + MODNet (Transformers.js, Apache-2.0) =================== */
STUDIOS.photo = async (v) => {
  v.innerHTML = shellHtml('Фото', 'Cropper.js · фон: MODNet локально', `<div class="stack"><div id="libstate"></div><button class="btn p" id="pp">${ic('cam')}Выбрать фото</button></div>
  <div class="canvas-wrap" id="pv"><span class="mut" style="padding:24px">Выберите фото. Оно не покидает устройство.</span></div>
  <div class="seg" id="ptabs" style="margin:12px 20px"><button class="on" data-t="crop">Обрезка</button><button data-t="flt">Фильтры</button><button data-t="txt">Текст</button><button data-t="bg">Фон</button></div><div class="stack" id="ppanel"></div>
  <div class="stack"><div class="row2"><button class="btn" id="psave">${ic('down')}Сохранить PNG</button><button class="btn" id="pshare">${ic('up')}Поделиться</button></div>
  <div class="card" style="padding:16px;display:grid;gap:8px"><b>Создать картинку (сервер)</b><input class="in" id="pgp" placeholder="Описание картинки" aria-label="Описание"><button class="btn" id="pgen">Создать</button><div id="pgs"></div></div>
  ${licBlock('ComfyUI / FLUX-граф', 'GPL/некоммерческие условия: на мобайле только вызов сервера /v7/image, сам движок не бандлится.')}</div>`);
  let work = null, cropper = null, rot = 0, tab = 'crop'; const adj = { b: 100, c: 100, s: 100, g: 0, sep: 0 }, txt = { t: '', size: 8, color: '#ffffff', pos: 'bottom' };
  const mount = async () => {
    const pv = $('#pv', v); if (!work) return; cropper?.destroy(); cropper = null;
    if (tab === 'crop') { const C = await needLib(v, 'cropper'); pv.innerHTML = `<img id="pimg" alt="Фото для обрезки" src="${work.toDataURL('image/png')}" style="max-width:100%">`; rot = 0; cropper = new C($('#pimg', v)); }
    else { const o = out(); o.style.maxWidth = '100%'; o.style.height = 'auto'; pv.replaceChildren(o); }
  };
  const out = () => { const c = document.createElement('canvas'); c.width = work.width; c.height = work.height; const g = c.getContext('2d'); g.filter = `brightness(${adj.b}%) contrast(${adj.c}%) saturate(${adj.s}%) grayscale(${adj.g}%) sepia(${adj.sep}%)`; g.drawImage(work, 0, 0); g.filter = 'none';
    if (txt.t) { const fs = Math.round(c.width * txt.size / 100); g.font = `700 ${fs}px Inter, sans-serif`; g.textAlign = 'center'; g.fillStyle = txt.color; g.strokeStyle = 'rgba(0,0,0,.6)'; g.lineWidth = fs / 8; const y = txt.pos === 'top' ? fs * 1.3 : txt.pos === 'mid' ? c.height / 2 : c.height - fs * .5; g.strokeText(txt.t, c.width / 2, y, c.width * .94); g.fillText(txt.t, c.width / 2, y, c.width * .94); } return c; };
  const panel = () => {
    const p = $('#ppanel', v);
    if (tab === 'crop') p.innerHTML = `<div class="row2"><button class="btn s" data-a="rl">${ic('refresh')}-90°</button><button class="btn s" data-a="rr">+90°</button><button class="btn s" data-a="fx">⇋</button><button class="btn s" data-a="r0">Свободно</button><button class="btn s" data-a="r1">1:1</button><button class="btn s" data-a="r45">4:5</button><button class="btn s" data-a="r169">16:9</button></div><button class="btn p" data-a="apply">${ic('check')}Применить обрезку</button>`;
    else if (tab === 'flt') p.innerHTML = [['b', 'Яркость', 40, 180], ['c', 'Контраст', 40, 180], ['s', 'Насыщенность', 0, 200], ['g', 'Ч/Б', 0, 100], ['sep', 'Сепия', 0, 100]].map(([k, l, a, b]) => `<label class="f">${l}<input type="range" data-k="${k}" min="${a}" max="${b}" value="${adj[k]}" aria-label="${l}"></label>`).join('');
    else if (tab === 'txt') p.innerHTML = `<label class="f">Подпись<input class="in" id="ptx" value="${esc(txt.t)}" placeholder="Текст на фото"></label><label class="f">Размер<input type="range" id="pts" min="3" max="16" value="${txt.size}" aria-label="Размер"></label><div class="row2"><input type="color" id="ptc" value="${txt.color}" aria-label="Цвет" style="width:56px;height:44px"><button class="chip" data-p="top">Сверху</button><button class="chip" data-p="mid">Центр</button><button class="chip" data-p="bottom">Снизу</button></div>`;
    else p.innerHTML = `<div class="card" style="padding:16px;display:grid;gap:8px"><b>Убрать фон (локально)</b><small class="mut">MODNet через Transformers.js: модель (~25 МБ) скачивается один раз, фото не уходит с устройства.</small><button class="btn p" id="pbg">Убрать фон</button><div class="prog"><i id="pbgp"></i></div><div id="pbgs"></div></div>`;
  };
  const setTab = async (t) => { if (tab === 'crop' && cropper && t !== 'crop') { /* обрезка применяется явно */ } tab = t; $$('#ptabs button', v).forEach((b) => b.classList.toggle('on', b.dataset.t === t)); panel(); await mount(); };
  $('#ptabs', v).addEventListener('click', (e) => { const b = e.target.closest('[data-t]'); if (b && work) setTab(b.dataset.t); });
  $('#pp', v).onclick = async () => { const f = await pickFile('image/*'); if (!f) return; const bmp = await createImageBitmap(f).catch(() => null); if (!bmp) return toast('Не удалось открыть изображение'); const k = Math.min(1, 2400 / Math.max(bmp.width, bmp.height)); work = document.createElement('canvas'); work.width = Math.round(bmp.width * k); work.height = Math.round(bmp.height * k); work.getContext('2d').drawImage(bmp, 0, 0, work.width, work.height); tab = 'crop'; await setTab('crop'); };
  $('#ppanel', v).addEventListener('click', async (e) => {
    const b = e.target.closest('[data-a],[data-p],#pbg'); if (!b) return;
    if (b.id === 'pbg') return removeBg();
    if (b.dataset.p) { txt.pos = b.dataset.p; return mount(); }
    const a = b.dataset.a; if (!cropper) return;
    const im = cropper.getCropperImage(), sel = cropper.getCropperSelection();
    if (a === 'rl') { rot -= 1; im.$rotate('-90deg'); } else if (a === 'rr') { rot += 1; im.$rotate('90deg'); } else if (a === 'fx') im.$scale(-1, 1);
    else if (a === 'r0') sel.aspectRatio = NaN; else if (a === 'r1') sel.aspectRatio = 1; else if (a === 'r45') sel.aspectRatio = 4 / 5; else if (a === 'r169') sel.aspectRatio = 16 / 9;
    else if (a === 'apply') { const base = Math.abs(rot) % 2 ? work.height : work.width, k = base / im.getBoundingClientRect().width, W = Math.min(4096, Math.round(sel.width * k)), H = Math.min(4096, Math.round(sel.height * k)); work = await sel.$toCanvas({ width: W, height: H }); toast('Обрезка применена'); await setTab('flt'); }
  });
  $('#ppanel', v).addEventListener('input', (e) => { const t = e.target; if (t.dataset.k) { adj[t.dataset.k] = +t.value; mount(); } else if (t.id === 'ptx') { txt.t = t.value; mount(); } else if (t.id === 'pts') { txt.size = +t.value; mount(); } else if (t.id === 'ptc') { txt.color = t.value; mount(); } });
  async function removeBg() {
    const st = $('#pbgs', v); st.innerHTML = state('NA', 'загружаю модель…', 'ЗАГРУЗКА');
    try {
      const T = await needLib(v, 'transformers'); const model = await T.AutoModel.from_pretrained('Xenova/modnet', { dtype: 'fp32' }); const proc = await T.AutoProcessor.from_pretrained('Xenova/modnet');
      const img = await T.RawImage.fromURL(work.toDataURL('image/png')); const { pixel_values } = await proc(img); const { output } = await model({ input: pixel_values });
      const mask = await T.RawImage.fromTensor(output[0].mul(255).to('uint8')).resize(img.width, img.height);
      const g = work.getContext('2d'), d = g.getImageData(0, 0, work.width, work.height); const m = mask.data; for (let i = 0; i < work.width * work.height; i++) d.data[i * 4 + 3] = m[i]; g.putImageData(d, 0, 0);
      st.innerHTML = state('LIVE', 'фон удалён'); await setTab('flt');
    } catch (e) { st.innerHTML = state('FAIL', 'не удалось: ' + e.message); }
  }
  const png = () => new Promise((r) => out().toBlob(r, 'image/png'));
  $('#psave', v).onclick = async () => { if (!work) return toast('Сначала выберите фото'); download('nox-photo.png', await png()); };
  $('#pshare', v).onclick = async () => { if (!work) return toast('Сначала выберите фото'); const f = new File([await png()], 'nox-photo.png', { type: 'image/png' }); try { if (navigator.canShare?.({ files: [f] })) await navigator.share({ files: [f] }); else download('nox-photo.png', f); } catch { /* отмена */ } };
  $('#pgen', v).onclick = async () => { const p = $('#pgp', v).value.trim(); if (!p) return; const s = $('#pgs', v); s.innerHTML = state('NA', 'запрос…', 'ЗАПРОС'); const r = await v7('/v7/image', { prompt: p, n: 3 });
    if (!r.ok) { s.innerHTML = state('HOLD', 'генерация изображений /v7/image не подключена на сервере (' + r.reason + ')'); return; }
    const imgs = r.data.images || (r.data.url ? [r.data.url] : []); s.innerHTML = imgs.length ? imgs.map((u) => `<img src="${esc(u.startsWith('http') || u.startsWith('data:') ? u : 'data:image/png;base64,' + u)}" alt="Вариант, создано ИИ" style="width:100%;border-radius:16px;margin-top:8px">`).join('') + '<small class="mut">Создано ИИ</small>' : state('NA', 'сервер не вернул картинок'); };
  panel();
  return () => cropper?.destroy();
};

/* =================== ВИДЕО · Mediabunny (MPL-2.0) на WebCodecs =================== */
STUDIOS.video = async (v) => {
  v.innerHTML = shellHtml('Видео', 'Mediabunny · обрезка и экспорт MP4', `<div class="stack"><div id="libstate"></div><button class="btn p" id="vp">${ic('film')}Выбрать видео</button></div><div class="canvas-wrap" id="vv"><span class="mut" style="padding:24px">Файл остаётся на устройстве.</span></div>
  <div class="stack" id="vctl" hidden style="margin-top:12px"><label class="f"><span>Начало: <b id="vs0">0.0</b> с</span><input type="range" id="vr0" min="0" max="100" step="0.1" value="0" aria-label="Начало"></label><label class="f"><span>Конец: <b id="vs1">0.0</b> с</span><input type="range" id="vr1" min="0" max="100" step="0.1" value="100" aria-label="Конец"></label>
  <label class="f" style="grid-auto-flow:column;justify-content:start;align-items:center;gap:12px"><input type="checkbox" id="vmute" style="width:44px;height:44px;margin:0"> Убрать звук</label><button class="btn p" id="vexp">${ic('down')}Экспорт MP4</button><div class="prog"><i id="vprog"></i></div><div id="vst"></div></div>
  <div class="stack"><p class="note" style="padding:0">Титры, музыка и склейка нескольких клипов: следующий этап (осталось). Аппаратное кодирование WebCodecs нужно браузеру (Chrome/Edge/Safari 17+).</p>${licBlock('ffmpeg.wasm (fallback)', 'LGPL/GPL-сборки: не бандлим без решения владельца.')}</div>`);
  let file = null, dur = 0, url = ''; const vid = () => $('video', v);
  $('#vp', v).onclick = async () => { const f = await pickFile('video/*'); if (!f) return; file = f; if (url) URL.revokeObjectURL(url); url = URL.createObjectURL(f); $('#vv', v).innerHTML = `<video controls playsinline preload="metadata" src="${url}" style="width:100%" aria-label="Предпросмотр"></video>`;
    vid().onloadedmetadata = () => { dur = vid().duration || 0; for (const i of [0, 1]) { const r = $('#vr' + i, v); r.max = dur; r.value = i ? dur : 0; } $('#vs0', v).textContent = '0.0'; $('#vs1', v).textContent = dur.toFixed(1); $('#vctl', v).hidden = false; }; vid().onerror = () => toast('Формат не поддерживается этим браузером'); };
  const sync = (e) => { let a = +$('#vr0', v).value, b = +$('#vr1', v).value; if (a >= b) { if (e.target.id === 'vr0') { a = Math.max(0, b - .1); $('#vr0', v).value = a; } else { b = Math.min(dur, a + .1); $('#vr1', v).value = b; } } $('#vs0', v).textContent = a.toFixed(1); $('#vs1', v).textContent = b.toFixed(1); if (e.target.id === 'vr0' && vid()) vid().currentTime = a; };
  $('#vr0', v).oninput = sync; $('#vr1', v).oninput = sync;
  $('#vexp', v).onclick = async () => {
    if (!file) return; const st = $('#vst', v), pg = $('#vprog', v); if (!('VideoEncoder' in window)) return void (st.innerHTML = state('HOLD', 'WebCodecs недоступен в этом браузере: экспорт невозможен (fallback ffmpeg.wasm не подключён)'));
    try {
      st.innerHTML = state('NA', 'готовлю…', 'ЭКСПОРТ'); const M = await needLib(v, 'mediabunny');
      const input = new M.Input({ source: new M.BlobSource(file), formats: M.ALL_FORMATS }); const output = new M.Output({ format: new M.Mp4OutputFormat(), target: new M.BufferTarget() });
      const conv = await M.Conversion.init({ input, output, trim: { start: +$('#vr0', v).value, end: +$('#vr1', v).value }, audio: { discard: $('#vmute', v).checked } });
      if (conv.isValid === false) throw new Error('конвертация невозможна для этого файла');
      conv.onProgress = (p) => { pg.style.width = Math.round(p * 100) + '%'; }; await conv.execute(); pg.style.width = '100%';
      download('nox-video.mp4', new Blob([output.target.buffer], { type: 'video/mp4' })); st.innerHTML = state('LIVE', 'MP4 готов и сохранён');
    } catch (e) { st.innerHTML = state('FAIL', 'экспорт не удался: ' + e.message); }
  };
  return () => { if (url) URL.revokeObjectURL(url); };
};

/* =================== МУЗЫКА · WaveSurfer (BSD-3) + Media Session =================== */
STUDIOS.music = async (v) => {
  v.innerHTML = shellHtml('Музыка', 'WaveSurfer · плеер и волна', `<div class="stack"><div id="libstate"></div><div class="row2"><button class="btn p" id="mp" style="flex:1 1 100%">${ic('plus')}Добавить треки</button><button class="btn s" id="mclr" style="flex:1 1 100%">Очистить</button></div></div>
  <div class="mx card" style="padding:16px"><b id="mtitle">Трек не выбран</b><div id="mwave" style="margin:8px 0;min-height:96px" aria-label="Волна"></div><div class="tr5"><button class="ib" id="mprev" aria-label="Назад 10 с">${ic('back')}</button><button class="btn p" id="mplay">${ic('play')}Играть</button><button class="ib" id="mnext" aria-label="Вперёд 10 с">${ic('next')}</button><button class="chip" id="mloop" aria-pressed="false">Петля</button><button class="chip" id="mspd">1×</button></div></div>
  <h2 class="sec">Плейлист</h2><div id="mlist"></div>
  <div class="stack" style="margin-top:12px"><div class="card" style="padding:16px;display:grid;gap:8px"><b>Сочинить (скоро)</b><input class="in" id="mpr" placeholder="Опишите музыку" aria-label="Описание музыки"><button class="btn" id="mgen">Сочинить</button><div id="mgs"></div><small class="mut">Результат помечается «создано ИИ». Движок: ACE-Step (Apache-2.0) на сервере, через /v7/music.</small></div>
  ${licBlock('MusicGen (Meta)', 'Веса под CC-BY-NC (некоммерческая лицензия): не подключаем без решения владельца.')}</div>`);
  const tracks = []; let ws = null, cur = -1, objUrls = [], speed = 1;
  const draw = () => { $('#mlist', v).innerHTML = tracks.length ? tracks.map((t, i) => `<button class="track" data-i="${i}" ${i === cur ? 'aria-current="true"' : ''}>${ic(i === cur ? 'pause' : 'play')}<span style="flex:1;min-width:0"><b style="display:block;font:600 15px/20px Inter;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(t.name)}</b><small class="mut">${(t.size / 1048576).toFixed(1)} МБ${t.ai ? ' · создано ИИ' : ''}</small></span></button>`).join('') : '<p class="note">Добавьте аудиофайлы с устройства. Они не загружаются на сервер.</p>'; };
  const load = async (i) => {
    cur = i; const t = tracks[i]; $('#mtitle', v).textContent = t.name; draw();
    try { const m = await needLib(v, 'wavesurfer'); const WS = m.default || m; ws?.destroy(); ws = WS.create({ container: $('#mwave', v), waveColor: '#ffb869', progressColor: '#c2570a', height: 96, barWidth: 3, barGap: 2, barRadius: 2, url: t.url, normalize: true, interact: true });
      ws.on('ready', () => { ws.setPlaybackRate(speed); ws.play(); }); ws.on('play', () => { $('#mplay', v).innerHTML = ic('pause') + 'Пауза'; }); ws.on('pause', () => { $('#mplay', v).innerHTML = ic('play') + 'Играть'; });
      ws.on('finish', () => { if ($('#mloop', v).getAttribute('aria-pressed') === 'true') { ws.play(); } else if (cur + 1 < tracks.length) load(cur + 1); });
      if ('mediaSession' in navigator) { navigator.mediaSession.metadata = new MediaMetadata({ title: t.name, artist: 'NOX' }); navigator.mediaSession.setActionHandler('play', () => ws.play()); navigator.mediaSession.setActionHandler('pause', () => ws.pause()); navigator.mediaSession.setActionHandler('nexttrack', () => cur + 1 < tracks.length && load(cur + 1)); navigator.mediaSession.setActionHandler('previoustrack', () => cur > 0 && load(cur - 1)); }
    } catch { $('#mwave', v).innerHTML = `<audio controls src="${t.url}" style="width:100%"></audio>`; }
  };
  $('#mp', v).onclick = async () => { const fs = await pickFile('audio/*', true); if (!fs?.length) return; fs.forEach((f) => { const url = URL.createObjectURL(f); objUrls.push(url); tracks.push({ name: f.name.replace(/\.[^.]+$/, ''), size: f.size, url }); }); draw(); if (cur < 0) load(0); };
  $('#mclr', v).onclick = () => { ws?.destroy(); ws = null; tracks.length = 0; cur = -1; $('#mtitle', v).textContent = 'Трек не выбран'; draw(); };
  $('#mlist', v).onclick = (e) => { const b = e.target.closest('[data-i]'); if (b) load(+b.dataset.i); };
  $('#mplay', v).onclick = () => { if (ws) ws.playPause(); else if (tracks.length) load(0); };
  $('#mprev', v).onclick = () => ws?.skip(-10); $('#mnext', v).onclick = () => ws?.skip(10);
  $('#mloop', v).onclick = (e) => { const b = e.currentTarget; b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') !== 'true'); b.classList.toggle('on'); };
  $('#mspd', v).onclick = (e) => { speed = { 1: 1.25, 1.25: 1.5, 1.5: .75, .75: 1 }[speed]; e.currentTarget.textContent = speed + '×'; ws?.setPlaybackRate(speed); };
  $('#mgen', v).onclick = async () => { const p = $('#mpr', v).value.trim(); if (!p) return; const s = $('#mgs', v); s.innerHTML = state('NA', 'запрос…', 'ЗАПРОС'); const r = await v7('/v7/music', { prompt: p });
    if (!r.ok) { s.innerHTML = state('HOLD', 'создание музыки /v7/music не подключено на сервере (' + r.reason + ')'); return; }
    const u = r.data.url; if (!u) { s.innerHTML = state('NA', 'сервер не вернул трек'); return; } tracks.push({ name: 'ИИ: ' + p.slice(0, 30), size: 0, url: u, ai: true }); draw(); s.innerHTML = state('LIVE', 'трек добавлен (создано ИИ)'); if (cur < 0) load(tracks.length - 1); };
  draw();
  return () => { ws?.destroy(); objUrls.forEach((u) => URL.revokeObjectURL(u)); };
};
