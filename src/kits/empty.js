/* NOX · empty-state: готовый блок HyperUI «Empty states → Create first item» (центр, заголовок, пояснение, действие), перекраска «Затмение» в kits/ws.css (.ws-empty). */
import { icon } from '../icons.js';
export const emptyHtml = (ic, title, text, action = '') => `<div class="ws-empty"><span class="ws-empty-i" aria-hidden="true">${icon(ic, 26)}</span><h2>${title}</h2><p>${text}</p>${action}</div>`;
