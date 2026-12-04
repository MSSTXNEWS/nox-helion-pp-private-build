/* NOX · глобальная светлая/тёмная схема (redesign round 2). Раньше светлая тема действовала только внутри чата; теперь — на <html data-nox-scheme>:
   шапка, нижняя пилюля, панели, сцена-подложка, Web Awesome, чат, Mermaid и ECharts читают одни и те же токены (light.css).
   Хранение: localStorage nox.scheme = auto|dark|light (миграция с прежнего nox.chat.scheme). auto = prefers-color-scheme. */
const KEY = 'nox.scheme'; const root = document.documentElement;
const LS = { g(k) { try { return localStorage.getItem(k); } catch { return null; } }, s(k, v) { try { localStorage.setItem(k, v); } catch { /* нет хранилища */ } } };
const mq = matchMedia('(prefers-color-scheme: light)');
export const getScheme = () => { const v = LS.g(KEY) || LS.g('nox.chat.scheme') || 'auto'; return ['auto', 'dark', 'light'].includes(v) ? v : 'auto'; };
export const effective = (v = getScheme()) => (v === 'auto' ? (mq.matches ? 'light' : 'dark') : v);
export function applyScheme() {
  const eff = effective(); root.dataset.noxScheme = eff; root.dataset.noxSchemePref = getScheme();
  root.classList.toggle('wa-dark', eff === 'dark'); root.style.colorScheme = eff;
  let m = document.querySelector('meta[name="theme-color"]'); if (!m) { m = document.createElement('meta'); m.name = 'theme-color'; document.head.append(m); }
  m.content = eff === 'light' ? '#f4efe9' : '#0a0506';
  document.dispatchEvent(new CustomEvent('nox:scheme', { detail: { pref: getScheme(), eff } })); return eff;
}
export function setScheme(v) { LS.s(KEY, v); return applyScheme(); }
export function cycleScheme() { const o = ['auto', 'dark', 'light']; return setScheme(o[(o.indexOf(getScheme()) + 1) % 3]); }
mq.addEventListener?.('change', () => { if (getScheme() === 'auto') applyScheme(); });
applyScheme();
