/* NOX · единый markdown-конвейер чата: marked 18 + DOMPurify 3 (vendor/, не CDN). Один и тот же md() у <nox-chat>, у инкрементального рендера и у тестов. */
import { marked } from '../vendor/marked.esm.js';
import DOMPurify from '../vendor/purify.es.mjs';
marked.setOptions({ gfm: true, breaks: true });
DOMPurify.addHook('afterSanitizeAttributes', (n) => { if (n.tagName === 'A') { n.setAttribute('target', '_blank'); n.setAttribute('rel', 'noopener noreferrer'); } });
export const md = (t) => DOMPurify.sanitize(marked.parse(t || ''), { USE_PROFILES: { html: true } });
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
