// r31_3 · телефон: стартовые карточки пустого чата и стили каталога студий (iframe того же сайта)
const phone = matchMedia('(max-width: 759px)');
const CSS = new URL('./r31_3.css', import.meta.url).href;
const PICS = new URL('../../vendor/pics/t/', import.meta.url).href;

/* iframe «Студии»: тот же origin, подаём свой лист (load не всплывает — ловим на захвате) */
function dress(f) {
  try {
    const d = f.contentDocument;
    if (!d?.body?.classList.contains('nx-p-catalog') || d.getElementById('r31-3')) return;
    const l = d.createElement('link'); l.id = 'r31-3'; l.rel = 'stylesheet'; l.href = CSS; d.head.append(l);
  } catch { /* чужой origin */ }
}
document.addEventListener('load', (e) => { if (e.target.tagName === 'IFRAME') dress(e.target); }, true);
document.querySelectorAll('#view iframe').forEach(dress);

/* чат: карточки видны только пока диалог пуст; нажатие вписывает начало запроса в поле, отправляет человек сам */
const START = [
  ['План дня', 'дела, порядок, время', 'Составь план дня: ', 'home'],
  ['Разобрать текст', 'суть и выводы', 'Разбери этот текст и выдели главное: ', 'docs'],
  ['Идея проекта', 'шаги и риски', 'Помоги продумать проект: ', 'projects'],
  ['Проверить решение', 'доводы за и против', 'Проверь моё решение, доводы за и против: ', 'consilium']
];
function fill(chat, text) {
  const box = chat.querySelector('deep-chat')?.shadowRoot?.querySelector('#text-input');
  if (!box) return;
  box.focus(); box.textContent = ''; box.classList.remove('text-input-placeholder');
  if (!document.execCommand('insertText', false, text)) { box.textContent = text; box.dispatchEvent(new InputEvent('input', { bubbles: true })); }
}
function cards() {
  const chat = document.querySelector('#view nox-chat'), mid = chat?.querySelector('.ch-mid');
  if (!mid) return;
  const old = mid.querySelector('.nx-start');
  const typed = chat.querySelector('deep-chat')?.shadowRoot?.querySelector('#text-input:not(.text-input-placeholder)')?.textContent.trim();
  const show = phone.matches && !chat.msgs?.length && !chat.busy && !typed && !document.documentElement.dataset.kb;
  if (!show) { old?.remove(); return; }
  if (old) return;
  const g = document.createElement('div'); g.className = 'nx-start'; g.setAttribute('aria-label', 'С чего начать');
  for (const [title, sub, text, pic] of START) {
    const b = document.createElement('button'); b.type = 'button';
    b.style.background = `linear-gradient(170deg,rgba(217,119,44,.22),rgba(14,10,8,.9)),url("${PICS}${pic}.webp") center/cover`;
    b.append(title); const s = document.createElement('small'); s.textContent = sub; b.append(s);
    b.addEventListener('click', () => { fill(chat, text); g.remove(); });
    g.append(b);
  }
  mid.append(g);
}
setInterval(() => { if (!document.hidden && location.hash.startsWith('#/chat')) cards(); }, 500);
