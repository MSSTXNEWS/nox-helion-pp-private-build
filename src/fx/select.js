/* NOX · меню выделенного текста: копировать, вслух, спросить NOX, перевести (встроенный Translator браузера, если он есть).
   Не показывается в полях ввода, редакторах и в чате (там своё меню). Ничего не отправляется: «Спросить» кладёт текст в черновик чата. */
const SKIP = 'input,textarea,select,[contenteditable],.ProseMirror,.cm-editor,nox-chat,nox-palette,nox-mini,dialog,wa-dialog,#noxFxSel';
let bar, out, text = '';
const hide = () => { if (bar) bar.hidden = true; speaking(false); };
const speaking = (on) => { if (!on && window.speechSynthesis && bar?.dataset.say) { speechSynthesis.cancel(); delete bar.dataset.say; } };
function build() {
  bar = document.createElement('div'); bar.id = 'noxFxSel'; bar.className = 'nox-fx-sel'; bar.setAttribute('role', 'toolbar'); bar.setAttribute('aria-label', 'Действия с выделенным'); bar.hidden = true;
  const items = [['copy', 'Копировать'], ['say', 'Вслух'], ['ask', 'Спросить NOX']];
  if ('Translator' in self) items.push(['tr', 'Перевести']);
  bar.innerHTML = items.map(([k, t]) => `<button type="button" data-k="${k}">${t}</button>`).join('') + '<p role="status" aria-live="polite" hidden></p>';
  out = bar.querySelector('p'); document.body.append(bar);
  bar.addEventListener('pointerdown', (e) => e.preventDefault()); /* выделение не сбрасывается */
  bar.addEventListener('click', async (e) => {
    const k = e.target.dataset?.k; if (!k) return;
    const note = (t) => { out.textContent = t; out.hidden = false; };
    if (k === 'copy') { try { await navigator.clipboard.writeText(text); note('Скопировано'); } catch { note('Браузер не дал доступ к буферу'); } }
    if (k === 'say') {
      if (!window.speechSynthesis) return note('Браузер не умеет читать вслух');
      if (bar.dataset.say) { speaking(false); return; }
      const u = new SpeechSynthesisUtterance(text); u.lang = /[а-яё]/i.test(text) ? 'ru-RU' : 'en-US'; u.onend = () => delete bar.dataset.say;
      speechSynthesis.cancel(); speechSynthesis.speak(u); bar.dataset.say = '1';
    }
    if (k === 'ask') { localStorage.setItem('nox.chat.draft', text); hide(); getSelection().removeAllRanges(); location.hash = '#/chat'; }
    if (k === 'tr') {
      const ru = /[а-яё]/i.test(text), pair = { sourceLanguage: ru ? 'ru' : 'en', targetLanguage: ru ? 'en' : 'ru' };
      try {
        if (await self.Translator.availability(pair) === 'unavailable') return note('Перевод этой пары в браузере недоступен');
        note('Перевожу…'); const t = await self.Translator.create(pair); note(await t.translate(text)); t.destroy?.();
      } catch { note('Встроенный перевод не сработал'); }
    }
  });
}
function show() {
  const s = getSelection(), t = s && !s.isCollapsed ? String(s).trim() : '';
  const el = s?.anchorNode && (s.anchorNode.nodeType === 1 ? s.anchorNode : s.anchorNode.parentElement);
  if (t.length < 3 || !el || el.closest(SKIP)) { if (bar && !bar.contains(document.activeElement)) hide(); return; }
  if (!bar) build();
  if (t !== text) { speaking(false); out.hidden = true; out.textContent = ''; }
  text = t.slice(0, 8000);
  const r = s.getRangeAt(0).getBoundingClientRect(); bar.hidden = false;
  const w = bar.offsetWidth, h = bar.offsetHeight;
  bar.style.left = Math.max(8, Math.min(innerWidth - w - 8, r.left + r.width / 2 - w / 2)) + 'px';
  bar.style.top = (r.top - h - 8 > 8 ? r.top - h - 8 : Math.min(innerHeight - h - 8, r.bottom + 8)) + 'px';
}
export function initSelection() {
  let t; document.addEventListener('selectionchange', () => { clearTimeout(t); t = setTimeout(show, 280); });
  addEventListener('hashchange', hide);
  addEventListener('keydown', (e) => { if (e.key === 'Escape') hide(); });
  addEventListener('scroll', () => { if (bar && !bar.hidden && !bar.dataset.say) bar.hidden = true; }, true);
}
