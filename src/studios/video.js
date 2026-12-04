/* NOX · Студия видео. Mediabunny 1.66 (MPL-2.0) поверх WebCodecs: обрезка и сжатие в MP4 прямо в браузере; кадр в PNG — нативно.
   Честно: без WebCodecs (VideoEncoder/VideoDecoder) перекодирование недоступно — показываем причину, превью/кадр работают. */
import { dl, stateHtml, fmtBytes, safeName, fmtTime } from './common.js';

export async function mount(el) {
  const wc = typeof VideoEncoder !== 'undefined' && typeof VideoDecoder !== 'undefined';
  el.innerHTML = `<div class="st-h"><h2>Видео</h2>${stateHtml(wc ? 'LIVE' : 'HOLD', wc ? 'WebCodecs доступен; кодирование локально' : 'в этом браузере нет WebCodecs: перекодирование недоступно', 'Mediabunny 1.66')}<span class="sp"></span><span class="st-msg" id="vdM" role="status"></span></div>
  <div class="st-grid two"><section class="st-col"><div class="st-drop" id="vdDrop"><span>Файл видео (MP4/WebM/MOV — что умеет браузер), до 1.5 ГБ</span><span class="file-pick"><input id="vdFile" type="file" accept="video/*" class="sr-only"><label class="st-btn pri" for="vdFile" style="margin:0">Выбрать видео</label></span></div>
   <div class="st-stage" id="vdStage" hidden><video id="vdV" controls playsinline aria-label="Предпросмотр видео"></video></div>
   <div class="panel st-col" id="vdTr" hidden><h3 style="margin:0;font-size:16px">Обрезка</h3><div class="st-bar"><label for="vdIn">Начало, с</label><input id="vdIn" type="number" min="0" step="0.1" value="0" style="width:110px"><label for="vdOut">Конец, с</label><input id="vdOut" type="number" min="0" step="0.1" value="0" style="width:110px"><button class="st-btn" id="vdSetIn" type="button">Начало = сейчас</button><button class="st-btn" id="vdSetOut" type="button">Конец = сейчас</button></div><p class="st-note" id="vdLen"></p></div></section>
   <aside class="st-col"><section class="panel st-col"><h3 style="margin:0;font-size:16px">Экспорт</h3><div class="st-field"><label for="vdH">Высота кадра</label><select id="vdH"><option value="0">как в исходнике</option><option value="1080">1080p</option><option value="720">720p</option><option value="480">480p</option><option value="360">360p</option></select></div><button class="st-btn pri" id="vdGo" type="button" disabled>Обрезать/сжать в MP4</button><progress class="st-prog" id="vdP" max="100" value="0" hidden aria-label="Прогресс кодирования"></progress><button class="st-btn" id="vdCancel" type="button" hidden>Остановить</button><button class="st-btn" id="vdFrame" type="button" disabled>Кадр → PNG</button><p class="st-note">Режим «как в исходнике» всё равно перекодирует (H.264/AAC при поддержке). Исходный файл не меняется.</p></section></aside></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal }), msg = (t) => ($('#vdM').textContent = t);
  let file = null, url = null, conv = null;
  const v = $('#vdV');
  async function load(f) { if (!f || !f.type.startsWith('video/')) return msg('это не видео'); if (f.size > 1.5 * 1073741824) return msg('больше 1.5 ГБ — отклонено'); if (url) URL.revokeObjectURL(url); file = f; url = URL.createObjectURL(f); v.src = url; $('#vdStage').hidden = false; $('#vdTr').hidden = false;
    await new Promise((ok) => { v.onloadedmetadata = ok; v.onerror = ok; }); if (!isFinite(v.duration)) { msg('браузер не читает этот файл (кодек?)'); return; } $('#vdIn').value = 0; $('#vdOut').value = v.duration.toFixed(1); $('#vdOut').max = $('#vdIn').max = v.duration; len(); $('#vdFrame').disabled = false; $('#vdGo').disabled = !wc; msg(`${f.name} · ${fmtBytes(f.size)} · ${v.videoWidth}×${v.videoHeight} · ${fmtTime(v.duration)}`); }
  const len = () => { const a = +$('#vdIn').value, b = +$('#vdOut').value; $('#vdLen').textContent = b > a ? `фрагмент: ${(b - a).toFixed(1)} с` : 'конец должен быть позже начала'; };
  on($('#vdFile'), 'change', (e) => { load(e.target.files[0]); e.target.value = ''; }); on($('#vdDrop'), 'dragover', (e) => e.preventDefault()); on($('#vdDrop'), 'drop', (e) => { e.preventDefault(); load(e.dataTransfer.files[0]); });
  on($('#vdIn'), 'input', len); on($('#vdOut'), 'input', len);
  on($('#vdSetIn'), 'click', () => { $('#vdIn').value = v.currentTime.toFixed(1); len(); }); on($('#vdSetOut'), 'click', () => { $('#vdOut').value = v.currentTime.toFixed(1); len(); });
  on($('#vdFrame'), 'click', () => { const c = document.createElement('canvas'); c.width = v.videoWidth; c.height = v.videoHeight; c.getContext('2d').drawImage(v, 0, 0); c.toBlob((b) => b ? (dl(safeName(file.name.replace(/\.[^.]+$/, '')) + `_${v.currentTime.toFixed(1)}s.png`, b), msg('кадр сохранён')) : msg('FAIL: кадр не снят (защищённое видео?)')); });
  on($('#vdCancel'), 'click', () => conv?.cancel?.());
  on($('#vdGo'), 'click', async () => {
    const a = +$('#vdIn').value, b = +$('#vdOut').value; if (!(b > a)) return msg('конец должен быть позже начала'); const H = +$('#vdH').value;
    $('#vdGo').disabled = true; $('#vdP').hidden = $('#vdCancel').hidden = false; $('#vdP').value = 0; msg('кодирование…');
    try {
      const M = await import('../../vendor/mediabunny/mediabunny.min.mjs');
      const input = new M.Input({ source: new M.BlobSource(file), formats: M.ALL_FORMATS }), output = new M.Output({ format: new M.Mp4OutputFormat(), target: new M.BufferTarget() });
      conv = await M.Conversion.init({ input, output, trim: { start: a, end: b }, ...(H ? { video: { height: H } } : {}) });
      if (!conv.isValid) throw new Error('конфигурация недопустима: ' + (conv.discardedTracks || []).map((t) => t.reason).join(', '));
      conv.onProgress = (p) => { $('#vdP').value = Math.round(p * 100); }; await conv.execute();
      const blob = new Blob([output.target.buffer], { type: 'video/mp4' }); dl(safeName(file.name.replace(/\.[^.]+$/, '')) + '_cut.mp4', blob); msg(`готово: ${fmtBytes(blob.size)} (было ${fmtBytes(file.size)})`);
    } catch (er) { msg('FAIL: ' + (er.message || er) + (/cancel/i.test(String(er)) ? '' : ' — исходник не затронут')); }
    finally { conv = null; $('#vdGo').disabled = !wc; $('#vdP').hidden = $('#vdCancel').hidden = true; }
  });
  return () => { ac.abort(); conv?.cancel?.(); v.removeAttribute('src'); if (url) URL.revokeObjectURL(url); };
}
