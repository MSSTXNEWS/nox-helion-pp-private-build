/* NOX · ЕДИНАЯ точка конфигурации API. Все обращения к бэкендам идут через url() и относительные пути
   (/api/*, /council/*, /planner/*, /v7/*, /presence/*, /memory/*, /ship), проксируемые Caddy (см. deploy/Caddyfile.nox).
   Переопределение без пересборки: ./config.runtime.js (classic-скрипт, задаёт window.NOX_API = {base, council, planner, ship}). */
const W = (typeof window !== 'undefined' && window.NOX_API) || {};
const trim = (s) => String(s || '').replace(/\/$/, '');
export const API_BASE = trim(W.base);                         // '' = тот же origin (Caddy)
export const COUNCIL_BASE = trim(W.council);                  // '' = API_BASE + /council/...
export const PLANNER_BASE = trim(W.planner) || (API_BASE + '/planner');
export const SHIP_BASE = trim(W.ship) || (API_BASE + '/ship');
/** путь → URL: абсолютные http(s) не трогаем, '/x' получает API_BASE */
export const url = (p) => (/^https?:\/\//i.test(p) || !API_BASE || !String(p).startsWith('/') || String(p).startsWith(API_BASE + '/')) ? p : API_BASE + p;
export const NOX_CONFIG = Object.freeze({ API_BASE, COUNCIL_BASE, PLANNER_BASE, SHIP_BASE });
