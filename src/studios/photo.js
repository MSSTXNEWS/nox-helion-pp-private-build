/* NOX · Студия фото. Cropper.js 2.3 (MIT): кадрирование, пропорции, поворот; свет/цвет — CSS-фильтры канвы (ctx.filter, Chromium/Firefox; в Safari — честное предупреждение).
   Удаление фона (MODNet) — HOLD: нет вшитых весов и рантайма, решение владельца. Файлы не уходят на сервер. */
import { esc, dl, stateHtml, fmtBytes, safeName, ENGINES } from './common.js';

let CropperP; const getCropper = () => (CropperP ||= import('../../vendor/cropperjs/cropper.esm.min.js').then((m) => m.default || m.Cropper));
const RATIOS = [['free', 'Свободно', NaN], ['1', '1:1', 1], ['4/3', '4:3', 4 / 3], ['3/4', '3:4', 3 / 4], ['16/9', '16:9', 16 / 9], ['9/16', '9:16', 9 / 16]];
export async function mount(el) {
  const Cropper = await getCropper(); const ctxF = 'filter' in CanvasRenderingContext2D.prototype;
  el.innerHTML = `<div class="st-h"><h2>Фото</h2>${stateHtml('LIVE', 'обработка в браузере, файл не уходит', 'Cropper.js 2.3')}<span class="sp"></span><span class="st-msg" id="phM" role="status"></span></div>
  <div class="st-grid two"><section class="st-col" aria-label="Холст фото"><div class="st-drop" id="phDrop"><span>Перетащите фото сюда или выберите файл (PNG/JPEG/WebP, до 40 МБ)</span><span class="file-pick"><input id="phFile" type="file" accept="image/png,image/jpeg,image/webp" class="sr-only"><label class="st-btn pri" for="phFile" style="margin:0">Выбрать фото</label></span></div>
   <div class="st-stage" id="phStage" hidden><img id="phImg" alt="Редактируемое фото"></div></section>
   <aside class="st-col"><section class="panel st-col" aria-labelledby="phH1"><h3 id="phH1" style="margin:0;font-size:16px">Кадр</h3><div class="st-bar" id="phR" role="group" aria-label="Пропорции">${RATIOS.map(([k, l], i) => `<button class="st-btn" type="button" data-r="${k}" aria-pressed="${i === 0}">${l}</button>`).join('')}</div><div class="st-bar"><button class="st-btn" id="phRotL" type="button">↺ 90°</button><button class="st-btn" id="phRotR" type="button">↻ 90°</button><button class="st-btn" id="phRes" type="button">Сброс кадра</button></div></section>
    <section class="panel st-col" aria-labelledby="phH2"><h3 id="phH2" style="margin:0;font-size:16px">Свет и цвет</h3>${ctxF ? '' : '<p class="st-note">Этот браузер не поддерживает ctx.filter: свет/цвет в экспорте недоступны (кадрирование работает).</p>'}${[['br', 'Яркость', 50, 150, 100], ['co', 'Контраст', 50, 150, 100], ['sa', 'Насыщенность', 0, 200, 100], ['bl', 'Размытие, px×0.1', 0, 50, 0]].map(([k, l, a, b, v]) => `<div class="st-field"><label for="ph_${k}">${l}</label><input id="ph_${k}" data-f="${k}" type="range" min="${a}" max="${b}" value="${v}" ${ctxF ? '' : 'disabled'}></div>`).join('')}<button class="st-btn" id="phFr" type="button">Сброс света</button></section>
    <section class="panel st-col" aria-labelledby="phH3"><h3 id="phH3" style="margin:0;font-size:16px">Экспорт</h3><div class="st-field"><label for="phFmt">Формат</label><select id="phFmt"><option value="image/png">PNG</option><option value="image/jpeg">JPEG</option><option value="image/webp">WebP</option></select></div><div class="st-field"><label for="phQ">Качество (JPEG/WebP), %</label><input id="phQ" type="range" min="40" max="100" value="90"></div><div class="st-field"><label for="phW">Макс. ширина, px (0 = как есть)</label><input id="phW" type="number" min="0" max="8000" value="0"></div><button class="st-btn pri" id="phExp" type="button" disabled>Сохранить</button></section>
    <section class="st-hold"><b>Удалить фон — HOLD</b>${esc(ENGINES.photo[1].decision)}<br><button class="st-btn" type="button" disabled aria-disabled="true" style="margin-top:8px">Удалить фон (MODNet)</button></section></aside></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal }), msg = (t) => ($('#phM').textContent = t);
  let cr = null, name = 'photo', url = null; const F = { br: 100, co: 100, sa: 100, bl: 0 };
  const sel = () => cr?.getCropperSelection();
  const flt = () => `brightness(${F.br}%) contrast(${F.co}%) saturate(${F.sa}%) blur(${F.bl / 10}px)`;
  const preview = () => { const im = $('#phStage').querySelector('cropper-image'); if (im) im.style.filter = flt(); };
  async function load(f) {
    if (!f || !/^image\/(png|jpeg|webp)$/.test(f.type)) return msg('формат не поддержан (PNG/JPEG/WebP)'); if (f.size > 40 * 1048576) return msg('файл больше 40 МБ — отклонён');
    cr?.destroy(); if (url) URL.revokeObjectURL(url); url = URL.createObjectURL(f); name = safeName(f.name.replace(/\.[^.]+$/, ''), 'photo');
    $('#phStage').hidden = false; $('#phStage').innerHTML = `<img id="phImg" alt="Редактируемое фото" src="${url}">`; await new Promise((ok) => { const i = $('#phImg'); i.onload = ok; i.onerror = ok; });
    cr = new Cropper($('#phImg')); cr.getCropperCanvas().style.minHeight = '340px'; $('#phExp').disabled = false; msg(`${f.name} · ${fmtBytes(f.size)}`); preview();
  }
  on($('#phFile'), 'change', (e) => { load(e.target.files[0]); e.target.value = ''; });
  on($('#phDrop'), 'dragover', (e) => e.preventDefault()); on($('#phDrop'), 'drop', (e) => { e.preventDefault(); load(e.dataTransfer.files[0]); });
  on($('#phR'), 'click', (e) => { const b = e.target.closest('[data-r]'); if (!b || !cr) return; el.querySelectorAll('#phR [data-r]').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); const r = RATIOS.find((x) => x[0] === b.dataset.r)[2]; const s = sel(); s.aspectRatio = r; s.$reset?.(); });
  on($('#phRotL'), 'click', () => cr?.getCropperImage().$rotate('-90deg')); on($('#phRotR'), 'click', () => cr?.getCropperImage().$rotate('90deg')); on($('#phRes'), 'click', () => { sel()?.$reset(); cr?.getCropperImage().$resetTransform?.(); });
  on(el, 'input', (e) => { const k = e.target.dataset?.f; if (k) { F[k] = +e.target.value; preview(); } });
  on($('#phFr'), 'click', () => { Object.assign(F, { br: 100, co: 100, sa: 100, bl: 0 }); el.querySelectorAll('[data-f]').forEach((i) => (i.value = F[i.dataset.f])); preview(); });
  on($('#phExp'), 'click', async () => { try {
    const mw = +$('#phW').value || 0; const raw = await sel().$toCanvas(); let w = raw.width, h = raw.height; if (mw && w > mw) { h = Math.round(h * mw / w); w = mw; }
    const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); if ('filter' in x) x.filter = flt(); x.drawImage(raw, 0, 0, w, h);
    const t = $('#phFmt').value, q = +$('#phQ').value / 100; const blob = await new Promise((ok) => c.toBlob(ok, t, t === 'image/png' ? undefined : q)); if (!blob) throw new Error('браузер не умеет ' + t);
    dl(`${name}.${t.split('/')[1].replace('jpeg', 'jpg')}`, blob); msg(`сохранено ${w}×${h}, ${fmtBytes(blob.size)}`); } catch (er) { msg('FAIL экспорт: ' + er.message); } });
  return () => { ac.abort(); cr?.destroy(); if (url) URL.revokeObjectURL(url); };
}
