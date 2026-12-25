/* NOX · P1a-2: «артефакт → студия». Панель артефакта (Резонанс) кладёт содержимое в localStorage nox.studio.in и шлёт событие nox:studio:in;
   студия при открытии забирает своё (takeStudioIn) и показывает его. Маршрутизация по умолчанию (ТЗ §6): код → Код-студия, схема/mermaid/dot/svg → Холст, текст/markdown → Редактор. Сервер не нужен. */
const K = 'nox.studio.in', EXT = { js: 'js', javascript: 'js', mjs: 'js', ts: 'ts', typescript: 'ts', py: 'py', python: 'py', html: 'html', css: 'css', json: 'json', sh: 'sh', bash: 'sh', go: 'go', rs: 'rs', rust: 'rs', java: 'java', c: 'c', cpp: 'cpp', sql: 'sql' };
const DIAG = /^(mermaid|dot|graphviz|gv|svg|plantuml|excalidraw)$/i, TEXT = /^(md|markdown|text|txt|doc|)$/i;
export const STUDIOS = { code: ['code', 'Код-студия'], draw: ['draw', 'Холст'], editor: ['editor', 'Редактор'] };
/** определить студию по артефакту {kind,lang,body} */
export function routeFor(a) {
  const lang = (a.lang || '').toLowerCase(), b = (a.body || '').trimStart();
  if (a.kind === 'scene' || DIAG.test(lang) || /^<svg[\s>]/i.test(b) || /^(graph|digraph|flowchart|sequenceDiagram|classDiagram|stateDiagram|erDiagram|gantt)\b/.test(b)) return 'draw';
  if (a.kind === 'code' && !TEXT.test(lang)) return 'code';
  return 'editor';
}
const fileName = (a) => { const l = (a.lang || '').toLowerCase(), e = EXT[l] || (/^(md|markdown)$/.test(l) ? 'md' : 'txt'); const base = (a.title || 'artifact').replace(/[^\w.\-]+/g, '_').replace(/\.[a-z0-9]{1,5}$/i, '').slice(0, 40) || 'artifact'; return `${base}.${e}`; };
export function sendToStudio(a, to = routeFor(a)) {
  const p = { to, kind: a.kind, lang: a.lang || '', title: a.title || 'Артефакт', body: String(a.body || ''), name: fileName(a), ts: Date.now() };
  try { localStorage.setItem(K, JSON.stringify(p)); } catch { return false; }
  document.dispatchEvent(new CustomEvent('nox:studio:in', { detail: p })); location.hash = '#/' + STUDIOS[to][0]; return true;
}
/** студия забирает своё (один раз, не старше 10 мин); чужое не трогает */
export function takeStudioIn(studio) {
  try { const p = JSON.parse(localStorage.getItem(K)); if (!p || STUDIOS[p.to]?.[0] !== studio || Date.now() - p.ts > 6e5) return null; localStorage.removeItem(K); return p; } catch { return null; }
}
