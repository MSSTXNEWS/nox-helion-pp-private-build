/* NOX · Каскад 1: общий подключатель стилей c1.css (токены --s-*, --line, --accent). Подключается страницами блока. */
export function useC1() {
  if (document.getElementById('c1-css')) return;
  const l = document.createElement('link'); l.id = 'c1-css'; l.rel = 'stylesheet'; l.href = new URL('./c1.css', import.meta.url).href; document.head.append(l);
}
export const dl = (name, data, type = 'application/json') => { const a = document.createElement('a'); a.href = URL.createObjectURL(data instanceof Blob ? data : new Blob([data], { type: type + ';charset=utf-8' })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 3000); };
