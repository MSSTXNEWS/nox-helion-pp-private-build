// Сборка preview/rezonans_redesign.html из исходников ветки (один самодостаточный файл, без сети).
// Нужен esbuild (инструмент сборки, не часть рантайма): npm i esbuild@0.25.0 --no-save && node tools/build-preview.mjs
import { build } from 'esbuild'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const WOW = process.argv[2] === 'wow';
const R = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'); const rd = (p) => fs.readFileSync(path.join(R, p), 'utf8');
const out = await build({ entryPoints: [path.join(R, WOW ? 'preview/preview-wow.src.js' : 'preview/preview.src.js')], bundle: true, minify: true, format: 'iife', write: false, define: { 'import.meta.url': '"https://preview.invalid/src/cards.js"' }, legalComments: 'none' });
const js = out.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
const ec = rd('vendor/echarts/echarts.min.js').replace(/<\/script/gi, '<\\/script');
const pvcss = `
html,body{margin:0;height:100%;background:#0a0506;color:var(--nox-text);font:14.5px/1.5 'Inter Variable',Inter,system-ui,-apple-system,'Segoe UI',sans-serif}
body{background:radial-gradient(1000px 600px at 70% -10%,oklch(.3 .12 40 / .55),transparent 60%),radial-gradient(800px 500px at 0% 100%,oklch(.25 .1 20 / .5),transparent 60%),#0a0506;display:flex;flex-direction:column}
.pv-bar{flex:none;display:flex;gap:10px;align-items:center;padding:6px 14px;font:600 11px system-ui;letter-spacing:.08em;text-transform:uppercase;color:#b8a89c;border-bottom:1px solid #ffffff14;background:#0006}
.pv-bar b{color:#ff9d66}.pv-bar span{margin-inline-start:auto;text-transform:none;letter-spacing:0;font-weight:500}
main{flex:1;min-height:0;display:flex;justify-content:center;padding:0}
nox-chat{display:flex;flex-direction:column;height:100%;width:min(920px,100%);min-height:0}
nox-chat .col-chat{height:100%}
.pv-send{all:unset;box-sizing:border-box;cursor:pointer;width:36px;height:36px;border-radius:50%;display:grid;place-items:center;flex:none;background:linear-gradient(135deg,var(--nox-accent),var(--nox-accent-2));color:oklch(.16 .02 var(--h));box-shadow:0 4px 16px -4px var(--nox-accent)}
nox-chat.busy .pv-send{background:var(--nox-bad)}
.mono{font-family:'JetBrains Mono',ui-monospace,Menlo,Consolas,monospace}.dim{color:var(--nox-text-dim)}
.cb-btn{all:unset;box-sizing:border-box;cursor:pointer;font:600 11px system-ui;padding:2px 8px;border:1px solid var(--rz-line);border-radius:7px;color:var(--rz-dim)}.cb-btn:hover{color:var(--rz-text)}
.code-box{margin:0}.code-h{display:flex;justify-content:space-between;align-items:center;padding:3px 8px}.code-l{font-size:11px;color:var(--rz-dim)}
.tbl-w{overflow-x:auto}.mm-cap{font-size:11px;margin-top:4px}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}`;
const html = `<!doctype html><html lang="ru" class="wa-dark" data-nox-world="helion"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>РЕЗОНАНС — ${WOW ? 'WOW preview' : 'redesign preview'} (mock)</title>
<style>${rd('src/tokens.css')}</style><style>${rd('src/chat.css')}</style><style>${rd('src/cards.css')}</style><style>${pvcss}</style>${WOW ? '<style>' + rd('src/wow-fx.css') + rd('vendor/notyf/notyf.min.css') + rd('vendor/hljs/theme.css') + '.wow-demo{position:fixed;right:14px;bottom:96px;z-index:50;display:flex;gap:6px}.wow-demo button{all:unset;cursor:pointer;font:600 11px system-ui;padding:5px 10px;border-radius:8px;border:1px solid #ffffff22;background:#0008;color:#eee}.wow-demo button:hover{border-color:var(--nox-accent)}</style>' : ''}</head>
<body><div class="pv-bar"><b>NOX HELION · РЕЗОНАНС</b> redesign preview <span>mock-данные, без бэкенда · кнопки в шапке: плотность / тема · колесо мыши вверх = история, «К последнему» · ввод закреплён</span></div>
<main><nox-chat></nox-chat></main>
<script>${ec}</script><script>${js}</script></body></html>`;
fs.writeFileSync(path.join(R, WOW ? 'preview/rezonans_wow.html' : 'preview/rezonans_redesign.html'), html); console.log('preview bytes', html.length);
