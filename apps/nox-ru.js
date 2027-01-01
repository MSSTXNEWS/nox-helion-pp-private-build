/* NOX: русские подписи поверх готовых редакторов. Меняются только точные совпадения видимого текста, код движков не трогаем. */
const D = { 'File': 'Файл', 'Edit': 'Правка', 'Piano Roll': 'Ноты', 'Arrange': 'Дорожки', 'Tempo': 'Темп', 'Vertical View': 'Вертикально', 'Community': 'Сообщество', 'Settings': 'Настройки', 'Help': 'Помощь', 'Velocity': 'Сила', 'Pitch Bend': 'Высота', 'Volume': 'Громкость', 'Panpot': 'Панорама', 'Expression': 'Экспрессия', 'Hold Pedal': 'Педаль', 'Modulation': 'Модуляция', 'Lyrics': 'Слова', 'Initializing...': 'Загрузка…', 'Initializing…': 'Загрузка…', 'Track 1': 'Дорожка 1', 'Acoustic Grand Piano': 'Рояль',
  'Search tools, fridge, sink...': 'Поиск инструментов и предметов…', 'Search tools, fridge, sink…': 'Поиск инструментов и предметов…', 'Placing on': 'Размещаем на', 'Ground floor': 'Первый этаж', 'Rooms': 'Комнаты', 'walls · floor · ceiling': 'стены · пол · потолок', 'Rectangle': 'Прямоугольник', 'Polygon': 'Многоугольник', 'Walls': 'Стены', 'Scene': 'Сцена', 'Build': 'Строить', 'Paint': 'Краска', 'Items': 'Предметы', 'Plugins': 'Модули', 'Pick a shape to start. Every room brings its own walls, floor and ceiling.': 'Выберите форму. У каждой комнаты свои стены, пол и потолок.' };
const tr = (s) => { const k = s.trim(); return Object.hasOwn(D, k) ? s.replace(k, D[k]) : s; };
function walk(n) {
  if (n.nodeType === 3) { const v = tr(n.nodeValue); if (v !== n.nodeValue) n.nodeValue = v; return; }
  if (n.nodeType !== 1 || /^(SCRIPT|STYLE|TEXTAREA|INPUT)$/.test(n.tagName) && !n.placeholder) return;
  for (const a of ['placeholder', 'title', 'aria-label']) { const x = n.getAttribute(a); if (x && tr(x) !== x) n.setAttribute(a, tr(x)); }
  n.childNodes.forEach(walk);
}
const go = () => { walk(document.body); new MutationObserver((ms) => ms.forEach((m) => { m.addedNodes.forEach(walk); if (m.type === 'characterData') walk(m.target); })).observe(document.body, { childList: true, subtree: true, characterData: true }); };
document.readyState === 'loading' ? addEventListener('DOMContentLoaded', go) : go();
