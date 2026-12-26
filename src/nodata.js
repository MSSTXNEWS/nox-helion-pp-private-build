/* Пустые данные подписываем по-русски «Нет данных» вместо служебных «HOLD» и «н/д». Меняется только видимый текст интерфейса; ввод, документы и переписка не трогаются. */
const SKIP = 'textarea,input,[contenteditable],script,style,code,pre,deep-chat,iframe,.monaco-editor,.ProseMirror';
const fix = (s) => s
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
