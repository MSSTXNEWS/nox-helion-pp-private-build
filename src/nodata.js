/* Пустые данные подписываем по-русски «Нет данных» вместо служебных «HOLD» и «н/д». Меняется только видимый текст интерфейса; ввод, документы и переписка не трогаются. */
const SKIP = 'textarea,input,[contenteditable],script,style,code,pre,deep-chat,iframe,.monaco-editor,.ProseMirror';
const fix = (s) => s
  /* служебные адреса, порты и внутренние коды пользователю не показываем */
  .replace(/\s*\((?:[^()]*?(?:\/(?:v7|api|council)\/|:\d{4}\b|WOW )[^()]*)\)/g, '')
  .replace(/\s*(?<![\wА-Яа-я])\/(?:v7|api|council)\/[\w\/.-]*/g, '')
  .replace(/IndexedDB(?:\s*\/\s*localStorage)?/g, 'память браузера')
  .replace(/реестр Creative Studio V5 не загружен\.?\s*/g, '')
  .replace(/роли W01–W18(?: — названия рабочие:)?/g, '18 ролей')
  .replace(/стадия V(?![\wА-Яа-я])/g, 'этап проверки').replace(/стадии V(?![\wА-Яа-я])/g, 'этапа проверки')
  .replace(/\s*·\s*имя HOLD/g, '')
  .replace(/(?<![\wА-Яа-я])(?:HOLD|[Нн]\/[Дд])(?:\s*[·:—–-]\s*(?:HOLD|[Нн]\/[Дд]))*(?![\wА-Яа-я])/g, 'Нет данных');
const one = (n) => { if (n.parentElement?.closest(SKIP)) return; const v = fix(n.nodeValue); if (v !== n.nodeValue) n.nodeValue = v; };
const walk = (root) => {
  if (root.nodeType === 3) return one(root);
  if (root.nodeType !== 1 && root.nodeType !== 11) return;
  if (root.shadowRoot) watch(root.shadowRoot);
  for (const c of root.childNodes) walk(c);
};
const seen = new WeakSet();
function watch(root) {
  if (seen.has(root)) return; seen.add(root);
  new MutationObserver((list) => { for (const m of list) m.type === 'characterData' ? one(m.target) : m.addedNodes.forEach(walk); }).observe(root, { childList: true, subtree: true, characterData: true });
  walk(root);
}
watch(document.body);
