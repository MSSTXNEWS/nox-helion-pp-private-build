// Сборка preview/rezonans_redesign.html: ОДИН самодостаточный файл (без сети) с РЕАЛЬНЫМ <nox-chat> + WA + mermaid + echarts + hljs + шрифты, бэкенд = replay NDJSON.
// Нужен esbuild (только инструмент сборки, в рантайм/репозиторий не входит):  npm i esbuild@0.25.0 --no-save && node tools/build-preview.mjs
import { build } from 'esbuild'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const R = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'); const rd = (p) => fs.readFileSync(path.join(R, p), 'utf8'); const safe = (s) => s.replace(/<\/script/gi, '<\\/script');
const out = await build({ entryPoints: [path.join(R, 'preview/preview.src.js')], bundle: true, minify: true, format: 'iife', write: false, legalComments: 'none', loader: { '.ndjson': 'text' },
  define: { 'import.meta.url': '"https://preview.invalid/src/x.js"' }, logLevel: 'warning' });
const js = safe(out.outputFiles[0].text);
// шрифты (latin+cyrillic, OFL) → data: URI, чтобы типографика миров была настоящей
let fonts = rd('vendor/fonts/fonts.css').replace(/url\(\.\/([\w.-]+\.woff2)\)/g, (_, f) => `url(data:font/woff2;base64,${fs.readFileSync(path.join(R, 'vendor/fonts', f)).toString('base64')})`);
const pvcss = `
html,body{margin:0;height:100%}
body{display:flex;flex-direction:column;overflow:hidden;color:var(--nox-text);font:15px/1.5 var(--nox-font-body);
  background:radial-gradient(1100px 620px at 78% -12%,oklch(.32 .12 var(--h) / .55),transparent 62%),radial-gradient(900px 520px at -6% 108%,oklch(.26 .1 calc(var(--h) - 24) / .5),transparent 62%),var(--nox-bg)}
:root[data-nox-scheme="light"] body{background:radial-gradient(1000px 560px at 78% -12%,oklch(.9 .07 var(--h) / .7),transparent 62%),radial-gradient(900px 520px at -6% 108%,oklch(.93 .05 calc(var(--h) - 24) / .6),transparent 62%),var(--nox-bg)}
.pv-bar{flex:none;display:flex;gap:10px 12px;align-items:center;flex-wrap:wrap;padding:6px 14px;font:600 11px var(--nox-font-body);color:var(--nox-text-dim);border-bottom:1px solid var(--nox-line);background:linear-gradient(to bottom,oklch(0 0 0 / .35),transparent);position:relative;z-index:30}
:root[data-nox-scheme="light"] .pv-bar{background:linear-gradient(to bottom,oklch(1 0 0 / .8),transparent)}
.pv-brand{font:700 12px var(--nox-font-head);letter-spacing:.2em;color:var(--nox-text)}.pv-brand i{color:var(--nox-accent);font-style:normal}.pv-tag{font-weight:500;opacity:.85;margin-inline-end:auto}
.pv-f{display:inline-flex;gap:6px;align-items:center}.pv-bar select{font:600 11px var(--nox-font-body);color:var(--nox-text);background:var(--nox-surface-2);border:1px solid var(--nox-line);border-radius:8px;padding:4px 6px;max-width:230px}
.pv-g{display:inline-flex;padding:2px;border-radius:10px;border:1px solid var(--nox-line);background:var(--nox-surface)}
.pv-g button,.pv-b{all:unset;box-sizing:border-box;cursor:pointer;padding:4px 9px;border-radius:8px;font:650 10.5px var(--nox-font-body);letter-spacing:.08em;color:var(--nox-text-dim)}
.pv-b{border:1px solid var(--nox-line);background:var(--nox-surface)}.pv-g button:hover,.pv-b:hover{color:var(--nox-text)}.pv-g button[aria-pressed="true"]{background:var(--nox-accent-soft);color:var(--nox-text);box-shadow:inset 0 0 0 1px var(--nox-line-strong)}
.pv-go{background:linear-gradient(135deg,var(--nox-accent),var(--nox-accent-2));color:oklch(.16 .02 var(--h));border-color:transparent}:root[data-nox-scheme="light"] .pv-go{color:#fff}.pv-go:disabled{opacity:.6;cursor:default}
.pv-bar button:focus-visible,.pv-bar select:focus-visible{outline:2px solid var(--nox-accent);outline-offset:1px}
.pv-sw button{width:20px;height:20px;padding:0;border-radius:50%;margin:0 1px;background:oklch(.75 .16 var(--sw));border:2px solid transparent;box-sizing:border-box}.pv-sw button[aria-pressed="true"]{border-color:var(--nox-text);background:oklch(.75 .16 var(--sw))}
.pv-sw button[data-k="world"]{background:conic-gradient(var(--nox-accent),var(--nox-accent-2),var(--nox-accent))}.pv-sw [data-k=gold]{--sw:76}.pv-sw [data-k=copper]{--sw:42}.pv-sw [data-k=glacier]{--sw:244}.pv-sw [data-k=ion]{--sw:185}.pv-sw [data-k=amethyst]{--sw:303}.pv-sw [data-k=platinum]{--sw:242}
main{flex:1;min-height:0;display:flex}nox-chat{flex:1;display:flex;flex-direction:column;min-height:0;min-width:0}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}.mono{font-family:var(--nox-font-mono);font-size:12px}.dim{color:var(--nox-text-dim)}
.code-box{margin:0}.code-h{display:flex;justify-content:space-between;align-items:center;padding:3px 8px}`;
const css = [fonts, rd('vendor/webawesome/styles/webawesome.css'), rd('vendor/webawesome/styles/themes/default.css'), rd('src/tokens.css'), rd('src/shell.css').replace(/body\{[^}]*\}/, ''), rd('src/chat.css'), rd('src/cards.css'), rd('src/cards2.css'), rd('src/light.css'), rd('src/theme.css'), rd('src/r4.css'), rd('src/desk2026.css'), rd('vendor/hljs/theme.css'), pvcss].join('\n');
const html = `<!doctype html><html lang="ru" class="wa-dark" data-nox-world="helion"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>РЕЗОНАНС — redesign r4 (real nox-chat + replay NDJSON)</title>
<style>${css}</style></head><body>
<script>${safe(rd('vendor/echarts/echarts.min.js'))}</script><script>${safe(rd('vendor/mermaid/mermaid.min.js'))}</script><script>${js}</script></body></html>`;
fs.writeFileSync(path.join(R, 'preview/rezonans_redesign.html'), html); console.log('preview bytes', html.length, '(' + (html.length / 1048576).toFixed(2) + ' MiB)');
