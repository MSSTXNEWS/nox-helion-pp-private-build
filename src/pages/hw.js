/* CPU / GPU / VRAM: телеметрия сервера; отдельного эндпоинта нет → «н/д». Браузер — реальные поля navigator. */
import { sourceCard } from './real-kit.js';
const gpu = () => { try { const g = document.createElement('canvas').getContext('webgl'); const e = g?.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'н/д'; } catch { return 'н/д'; } };
export const build = () => [
  sourceCard('h', 'Тело сервера (health)', '/v7/health', { note: 'Телеметрия CPU/GPU/VRAM сервера: отдельного эндпоинта нет → «н/д», графики не рисуются.' }),
  `<section class="panel"><h2 class="nx-il-font-size-16px">Это устройство (браузер)</h2><dl class="nx-il-display-grid nx-il-grid-template-columns-max-content-1fr nx-il-gap-3px-14px nx-il-margin-8px-0-0">
    <dt class="dim mono">ядра CPU</dt><dd class="mono nx-il-margin-0">${navigator.hardwareConcurrency ?? 'н/д'}</dd>
    <dt class="dim mono">память, ГБ (≈)</dt><dd class="mono nx-il-margin-0">${navigator.deviceMemory ?? 'н/д'}</dd>
    <dt class="dim mono">GPU (WebGL)</dt><dd class="mono nx-il-margin-0">${gpu()}</dd></dl></section>`,
];
