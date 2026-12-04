import { boot } from './core.js';
import './views.js';
import './chat.js';
import './studios1.js';
import './studios2.js';
import { checkMorning } from './push.js';
boot();
setTimeout(() => checkMorning().catch(() => {}), 2500); document.addEventListener('visibilitychange', () => { if (!document.hidden) checkMorning().catch(() => {}); });
if ('serviceWorker' in navigator && location.protocol.startsWith('http')) navigator.serviceWorker.register('./sw.js').catch(() => {});
