/* NOX · озвучка текста — ЛОКАЛЬНО через браузерный speechSynthesis (голоса ОС, на сервер ничего не уходит). Нет голосов/API → честное «н/д» с причиной. */
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export function mountTts(host, sig) {
  const S = window.speechSynthesis;
  if (!S || typeof SpeechSynthesisUtterance === 'undefined') { host.innerHTML = '<p class="px-note">н/д · этот браузер не поддерживает speechSynthesis.</p>'; return; }
  host.innerHTML = '<b>Озвучка текста (TTS)</b><textarea class="px-in" rows="2" aria-label="Текст для озвучки" placeholder="Введите текст…" style="width:100%"></textarea><div class="px-row" style="gap:8px;flex-wrap:wrap;margin-top:6px"><select class="px-in" aria-label="Голос"></select><label class="px-note">Скорость <input type="range" min=".6" max="1.6" step=".1" value="1" aria-label="Скорость речи"></label><wa-button size="s" variant="brand" data-go>Озвучить</wa-button><wa-button size="s" appearance="outlined" data-stop>Стоп</wa-button></div><p class="px-note" role="status"></p>';
  const $ = (s) => host.querySelector(s), sel = $('select'), msg = $('p'); let vs = [];
  const fill = () => { vs = S.getVoices().sort((a, b) => (/^ru/i.test(b.lang) - /^ru/i.test(a.lang)) || a.name.localeCompare(b.name)); sel.innerHTML = vs.map((v, i) => `<option value="${i}">${esc(v.name)} · ${esc(v.lang)}</option>`).join('');
    msg.textContent = vs.length ? (vs.some((v) => /^ru/i.test(v.lang)) ? 'Работает локально, без сервера.' : 'Русских голосов в системе нет — будет читать другим голосом (установите русский голос в ОС).') : 'н/д · система не отдала ни одного голоса (установите голос в ОС).'; $('[data-go]').toggleAttribute('disabled', !vs.length); };
  fill(); S.addEventListener('voiceschanged', fill, { signal: sig });
  $('[data-go]').addEventListener('click', () => { const t = $('textarea').value.trim(); if (!t) { msg.textContent = 'Введите текст.'; return; } S.cancel(); const u = new SpeechSynthesisUtterance(t); u.voice = vs[+sel.value] || null; u.lang = u.voice?.lang || 'ru-RU'; u.rate = +$('input').value; u.onend = () => { msg.textContent = 'Готово.'; }; u.onerror = (e) => { msg.textContent = 'Ошибка озвучки: ' + (e.error || 'неизвестно'); }; msg.textContent = 'Читаю…'; S.speak(u); }, { signal: sig });
  $('[data-stop]').addEventListener('click', () => { S.cancel(); msg.textContent = 'Остановлено.'; }, { signal: sig });
  sig.addEventListener('abort', () => S.cancel());
}
