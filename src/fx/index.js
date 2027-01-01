/* NOX · общие инструменты (src/fx): подключаются одним тегом из index.html и не трогают страницы.
   Alt+I — инструменты файлов; перетащить PDF/картинку в свободное место; кнопки внизу палитры Ctrl+K. Тяжёлое грузится по требованию. */
import { initSelection } from './select.js';

const files = () => import('./files.js');
const hasFiles = (e) => [...(e.dataTransfer?.types || [])].includes('Files');
/* зоны страниц отменяют событие сами — тогда не вмешиваемся */
const ownInput = (e) => e.target.closest?.('input[type=file],textarea,[contenteditable],dialog,wa-dialog');
addEventListener('dragover', (e) => { if (!e.defaultPrevented && hasFiles(e) && !ownInput(e)) e.preventDefault(); });
addEventListener('drop', async (e) => {
  if (e.defaultPrevented || !hasFiles(e) || ownInput(e)) return;
  e.preventDefault();
  const list = [...e.dataTransfer.files];
  const m = await files(); if (list.some(m.accepts)) m.openFiles(list);
});
addEventListener('keydown', (e) => { if (e.altKey && !e.ctrlKey && !e.metaKey && e.code === 'KeyI') { e.preventDefault(); files().then((m) => m.openFiles()); } });

function paletteButtons() {
  const pal = document.querySelector('nox-palette'), foot = pal?.querySelector('.pal-foot');
  if (!foot || pal.querySelector('.fx-pal')) return;
  const row = document.createElement('div'); row.className = 'fx-pal';
  row.innerHTML = '<button type="button" data-fx="files">Файлы: PDF и картинки (Alt+I)</button><button type="button" data-fx="shot">Снимок раздела в PNG</button><span role="status"></span>';
  foot.before(row);
  row.addEventListener('click', async (e) => {
    const k = e.target.dataset?.fx; if (!k) return;
    const d = pal.querySelector('wa-dialog'), st = row.querySelector('span'); st.textContent = '';
    if (k === 'files') { d.open = false; (await files()).openFiles(); return; }
    d.open = false; await new Promise((ok) => setTimeout(ok, 350));
    try { await (await import('./shot.js')).shot(); } catch (err) { d.open = true; st.textContent = 'Не вышло: ' + err.message; }
  });
}
document.addEventListener('nox:palette', paletteButtons);
addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') paletteButtons(); });
customElements.whenDefined('nox-palette').then(paletteButtons);

const css = document.createElement('link'); css.rel = 'stylesheet'; css.href = new URL('./fx.css', import.meta.url).href; document.head.append(css);
initSelection();
