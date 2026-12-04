import { boot } from './core.js';
import './views.js';
import './chat.js';
import './studios1.js';
import './studios2.js';
boot();
if ('serviceWorker' in navigator && location.protocol.startsWith('http')) navigator.serviceWorker.register('./sw.js').catch(() => {});
