// Динамические значения из данных → CSS-переменные (вместо style="" в разметке).
// Разметка несёт атрибуты data-cv-<имя>="<значение>"; applyCssVars(корень) после вставки
// разметки выставляет --<имя> каждому такому элементу через style.setProperty.
export function applyCssVars(root) {
  if (!root) return;
  const nodes = root.matches ? [root, ...root.querySelectorAll('*')] : [...root.querySelectorAll('*')];
  for (const el of nodes) {
    for (const a of el.attributes) if (a.name.startsWith('data-cv-')) el.style.setProperty('--' + a.name.slice(8), a.value);
  }
}
