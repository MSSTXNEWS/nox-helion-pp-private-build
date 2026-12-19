/* CPU / GPU / VRAM: телеметрия сервера; отдельного эндпоинта нет → «н/д». Браузер — реальные поля navigator. */
import { sourceCard } from './real-kit.js';
const gpu = () => { try { const g = document.createElement('canvas').getContext('webgl'); const e = g?.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'н/д'; } catch { return 'н/д'; } };
export const build = () => [
  sourceCard('h', 'Тело сервера (health)', '/v7/health', { note: 'Телеметрия CPU/GPU/VRAM сервера: отдельного эндпоинта нет → «н/д», графики не рисуются.' }),
  `<section class="panel"><h2 style="font-size:16px">Это устройство (браузер)</h2><dl style="display:grid;grid-template-columns:max-content 1fr;gap:3px 14px;margin:8px 0 0">
    <dt class="dim mono">ядра CPU</dt><dd class="mono" style="margin:0">${navigator.hardwareConcurrency ?? 'н/д'}</dd>
    <dt class="dim mono">память, ГБ (≈)</dt><dd class="mono" style="margin:0">${navigator.deviceMemory ?? 'н/д'}</dd>
    <dt class="dim mono">GPU (WebGL)</dt><dd class="mono" style="margin:0">${gpu()}</dd></dl></section>`,
];
