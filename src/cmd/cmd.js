/* Команды на любой странице (ТЗ раздел 4). Кнопка «⌘» вверху справа (не в нижней панели телефона),
   Ctrl+Shift+K и window.noxCmd.run(строка) — для палитры (Ctrl+K занят nox-palette; там префикс «>»).
   Ответы выводятся только через textContent. */
import { NODATA, abortAll, calc, weather, search, findPage, turn, addItem, getList } from './cmd-core.js';

const HELP = 'погода <город> · найти <запрос> · модели <запрос> · репо <запрос> · открыть <страница> · таймер <мин> · считай <пример> · заметка <текст> · задача <текст> · стоп · помощь · прочий текст — ответ сервера';

const css = `
#noxcmd-btn{position:fixed;top:calc(env(safe-area-inset-top,0px) + 8px);right:8px;z-index:9000;width:44px;height:44px;border-radius:12px;
 border:1px solid var(--nox-border,#5a3a22);background:var(--nox-surface-2,#1a120c);color:var(--nox-text,#f4e6d2);font:600 18px system-ui;cursor:pointer}
#noxcmd-btn:focus-visible,#noxcmd-panel button:focus-visible,#noxcmd-panel input:focus-visible{outline:2px solid var(--nox-accent,#e8a254);outline-offset:2px}
#noxcmd-panel{position:fixed;inset:auto 8px auto 8px;top:calc(env(safe-area-inset-top,0px) + 60px);z-index:9001;max-width:560px;margin:0 auto;display:none;
 flex-direction:column;gap:8px;padding:12px;border-radius:14px;border:1px solid var(--nox-border,#5a3a22);background:var(--nox-surface-1,#120c08);color:var(--nox-text,#f4e6d2);
 box-shadow:0 12px 40px #000a;font:14px system-ui}
#noxcmd-panel.on{display:flex}
#noxcmd-panel .row{display:flex;gap:6px}
#noxcmd-panel input{flex:1;min-width:0;min-height:44px;padding:8px 10px;border-radius:10px;border:1px solid var(--nox-border,#5a3a22);background:#0b0705;color:inherit;font:inherit}
#noxcmd-panel button{min-height:44px;min-width:44px;padding:0 12px;border-radius:10px;border:1px solid var(--nox-border,#5a3a22);background:var(--nox-surface-2,#1a120c);color:inherit;font:inherit;cursor:pointer}
#noxcmd-log{list-style:none;margin:0;padding:0;max-height:min(46vh,380px);overflow:auto;display:flex;flex-direction:column;gap:6px}
#noxcmd-log li{padding:6px 8px;border-radius:8px;background:#0b0705;white-space:pre-wrap;word-break:break-word;overflow-wrap:anywhere}
#noxcmd-log li.in{color:var(--nox-accent,#e8a254)}
#noxcmd-help{margin:0;font-size:12px;opacity:.75}
`;

const log = document.createElement('ol');
let panel, input, btn, timerLine = null, timers = new Set();

function say(text, cls = '') {
  const li = document.createElement('li');
  if (cls) li.className = cls;
  li.textContent = text; // только текст, без innerHTML
  log.prepend(li);
  while (log.children.length > 30) log.lastElementChild.remove();
  return li;
}

function stopAll() {
  abortAll();
  document.dispatchEvent(new CustomEvent('nox:stop'));
  for (const h of timers) clearTimeout(h);
  timers.clear();
  timerLine = null;
  say('СТОП: всё остановлено');
}

function startTimer(min) {
  if (!(min > 0 && min <= 600)) { say('Нужно число минут от 1 до 600'); return; }
  const end = Date.now() + min * 60000;
  const line = say('Таймер: ' + fmt(min * 60));
  const tick = () => {
    const s = Math.max(0, Math.round((end - Date.now()) / 1000));
    line.textContent = 'Таймер: ' + fmt(s);
    if (s === 0) { clearInterval(h); timers.delete(h); say('Таймер вышел'); }
  };
  const h = setInterval(tick, 1000);
  timers.add(h);
}
const fmt = s => String(s / 60 | 0).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0');

async function run(line) {
  const text = String(line || '').trim();
  if (!text) return;
  say('› ' + text, 'in');
  const m = text.match(/^(\S+)\s*([\s\S]*)$/);
  const cmd = m[1].toLowerCase(), arg = m[2].trim();
  try {
    switch (cmd) {
      case 'погода': say(await weather(arg || 'Севастополь')); break;
      case 'найти': say((await search('wiki', arg)).join('\n') || 'Ничего не найдено'); break;
      case 'модели': say((await search('models', arg)).join('\n') || 'Ничего не найдено'); break;
      case 'репо': say((await search('repos', arg)).join('\n') || 'Ничего не найдено'); break;
      case 'открыть': {
        if (!arg) { say('Укажите страницу, например: открыть чат'); break; }
        const p = await findPage(arg);
        if (!p) { say('Страница не найдена: ' + arg); break; }
        if (!p.open) { say(p.title + ': ' + NODATA + ' (адреса нет)'); break; }
        if (p.open.startsWith('#/')) { location.hash = p.open.slice(1); say('Открыто: ' + p.title); break; }
        const u = new URL(p.open, document.baseURI);
        if (u.origin !== location.origin) { say('Адрес вне этого сайта, не открываю'); break; }
        location.assign(u.href);
        break;
      }
      case 'таймер': startTimer(Number(arg)); break;
      case 'считай': say(arg ? arg + ' = ' + calc(arg).toLocaleString('ru') : 'Введите пример, например: считай (120+35)*4'); break;
      case 'заметка': if (!arg) { say('Введите текст заметки'); break; } addItem('notes', arg); say('Заметка сохранена (всего: ' + getList('notes').length + ')'); break;
      case 'задача': if (!arg) { say('Введите текст задачи'); break; } addItem('tasks', arg); say('Задача добавлена (всего: ' + getList('tasks').length + ')'); break;
      case 'стоп': stopAll(); break;
      case 'помощь': say(HELP); break;
      default: say(await turn(text));
    }
  } catch (err) {
    say('Ошибка: ' + (err.message || err.name));
  }
}

function open() { panel.classList.add('on'); btn.setAttribute('aria-expanded', 'true'); input.focus(); }
function close() { panel.classList.remove('on'); btn.setAttribute('aria-expanded', 'false'); btn.focus(); }
const toggle = () => (panel.classList.contains('on') ? close() : open());

function build() {
  const st = document.createElement('style');
  st.textContent = css;
  document.head.appendChild(st);

  btn = document.createElement('button');
  btn.id = 'noxcmd-btn';
  btn.type = 'button';
  btn.textContent = '⌘';
  btn.title = 'Команды (Ctrl+Shift+K)';
  btn.setAttribute('aria-label', 'Команды');
  btn.setAttribute('aria-controls', 'noxcmd-panel');
  btn.setAttribute('aria-expanded', 'false');
  btn.onclick = toggle;

  panel = document.createElement('section');
  panel.id = 'noxcmd-panel';
  panel.setAttribute('role', 'dialog');
  panel.setAttribute('aria-label', 'Команды');

  const row = document.createElement('div');
  row.className = 'row';
  input = document.createElement('input');
  input.type = 'text';
  input.autocomplete = 'off';
  input.placeholder = 'команда, например: погода Севастополь';
  input.setAttribute('aria-label', 'Команда');
  const go = document.createElement('button');
  go.type = 'button';
  go.textContent = '↵';
  go.setAttribute('aria-label', 'Выполнить');
  const stop = document.createElement('button');
  stop.type = 'button';
  stop.textContent = 'СТОП';
  stop.onclick = stopAll;
  row.append(input, go, stop);

  log.id = 'noxcmd-log';
  log.setAttribute('aria-live', 'polite');
  const help = document.createElement('p');
  help.id = 'noxcmd-help';
  help.textContent = HELP;

  input.onkeydown = e => {
    if (e.key === 'Enter') { const v = input.value; input.value = ''; run(v); }
    else if (e.key === 'Escape') close();
  };
  go.onclick = () => { const v = input.value; input.value = ''; run(v); };

  panel.append(row, log, help);
  document.body.append(btn, panel);
}

/* capture + stopImmediatePropagation: nox-palette слушает Ctrl+K без проверки Shift и иначе открылся бы тоже */
addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === 'k') { e.preventDefault(); e.stopImmediatePropagation(); toggle(); }
  else if ((e.ctrlKey || e.metaKey) && e.key === '.') { e.preventDefault(); stopAll(); }
}, true);

build();
window.noxCmd = { open, close, run, stop: stopAll };
