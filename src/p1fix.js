/* NOX · P1-фикс: подключает адаптеры p1/*. Один MutationObserver на #view. */
import { pickers } from './p1/pickers.js'; import { heads } from './p1/head.js'; import { hero } from './p1/home.js';
const view = document.querySelector('#view'); if (view) { let t = 0; const run = () => { cancelAnimationFrame(t); t = requestAnimationFrame(() => { try { heads(view); hero(view); } catch (e) { console.warn('p1', e); } }); };
  new MutationObserver(run).observe(view, { childList: true, subtree: true }); run(); pickers(view); }
import './p2/boot.js';
import './p3/boot.js';
import './p4/boot.js';
import './p5/boot.js';
