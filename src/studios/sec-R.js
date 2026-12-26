/* NOX · R-разделы (Кинотеатр, Музыка, Голос, Код): цели управления ≥44 px только внутри своей области (.nx-R). Общий слой (фокус, материал, Reduced Motion) — у лидера в w10.* */
let linked = false;
export function secR(root) {
  if (!root) return;
  root.classList.add('nx-R');
  if (linked) return;
  linked = true;
  const l = document.createElement('link');
  l.rel = 'stylesheet';
  l.href = new URL('./sec-R.css', import.meta.url).href;
  document.head.append(l);
}
