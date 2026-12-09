#!/usr/bin/env node
/* NOX · линтер «честной жизни» (CAN-ALIVE-007, AUD2-L10, PRIN-007/LOOP-007). Запрет фейковых живых данных в UI. Запуск: node tools/lint-live.mjs [--update-baseline]
   Правила:
   L1  бесконечная CSS-анимация (animation*: ... infinite) без привязки к сигналу: в правиле/строке/предыдущей строке нет [data-live-src] | [data-demo] | комментарий nox-live-ok: причина
   L2  Math.random() как «данные» (вне идентификаторов uid/randomUUID/toString(36)) без комментарий nox-live-ok: причина
   L3  data-live-src="X": X — ключ схемы liveStore (cascade, cores, context.fill …) или путь API (начинается с '/')
   L4  жёстко прописанный hash-маршрут '#/id' / nox:///id, которого нет в routes.js (единый источник маршрутов, K01)
   L5  routes.js: validateRoutes() = [] (дубли/пустые поля)
   Базлайн tools/lint-live.baseline.json фиксирует УЖЕ существующие нарушения (ключ rule|file|sha1 строки): CI падает только на НОВЫЕ; список только сокращается (--update-baseline не разрешает рост без ревью: в CI запрещён). */
import { readFileSync, writeFileSync, readdirSync, statSync, existsSync } from 'node:fs';
import { join, relative, resolve, dirname } from 'node:path';
import { createHash } from 'node:crypto';
import { pathToFileURL, fileURLToPath } from 'node:url';
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..'), SRC = join(ROOT, 'src'), BASE = join(ROOT, 'tools/lint-live.baseline.json');
const walk = (d) => readdirSync(d).flatMap((n) => { const p = join(d, n); return statSync(p).isDirectory() ? walk(p) : [p]; });
const files = walk(SRC).filter((f) => /\.(js|css|html)$/.test(f)), found = [];
const sha = (s) => createHash('sha1').update(s.trim()).digest('hex').slice(0, 10), OK = /nox-live-ok\s*:\s*\S/;
const add = (rule, f, i, line, msg) => found.push({ rule, file: relative(ROOT, f).replaceAll('\\', '/'), line: i + 1, msg, key: `${rule}|${relative(ROOT, f).replaceAll('\\', '/')}|${sha(line)}` });
const routes = await import(pathToFileURL(join(SRC, 'routes.js')).href), IDS = new Set(routes.ROUTES.map((r) => r.id));
/* допустимые источники data-live-src: верхние ключи схемы liveStore (OPUS-01) + секции OwnerPort; допускается путь через точку (context.fill) */
const SECT = new Set(['presence', 'cascade', 'cores', 'context', 'advisors', 'idle', 'load', 'ledger_tail', 'away', 'sleep', 'continuity', 'preemption', 'owner']);
for (const f of files) {
  const L = readFileSync(f, 'utf8').split('\n'), css = f.endsWith('.css');
  L.forEach((line, i) => {
    const ctx = [L[i - 2], L[i - 1], line].join('\n');
    if (css && /animation(-iteration-count)?\s*:[^;{}]*\binfinite\b/.test(line) && !OK.test(ctx) && !/\[data-(live-src|demo)/.test(ctx)) {
      let k = i; while (k >= 0 && !/\{/.test(L[k])) k--; const sel = L[k] || '';
      if (!/\[data-(live-src|demo)/.test(sel) && !OK.test(sel)) add('L1', f, i, line, 'бесконечная анимация без источника сигнала (data-live-src) / метки демо / nox-live-ok');
    }
    if (!css && /Math\.random\s*\(/.test(line) && !/uid|randomUUID|toString\(36\)|nox-live-ok/.test(ctx)) add('L2', f, i, line, 'Math.random как данные: фиктивная живость запрещена');
    for (const m of line.matchAll(/data-live-src\s*=\s*["']([^"']+)["']/g)) if (!SECT.has(m[1].split('.')[0]) && !m[1].startsWith('/')) add('L3', f, i, line, `data-live-src="${m[1]}" не секция live.sections и не путь API`);
    if (!f.endsWith('routes.js')) for (const m of line.matchAll(/(?:href\s*=\s*["']|["'`(])(?:#\/|nox:\/\/\/)([a-z0-9_-]+)(?=[?"'`/)&])/gi)) if (!IDS.has(m[1]) && !/^(a-|ext|id$)/.test(m[1]) && !OK.test(ctx)) add('L4', f, i, line, `маршрут "${m[1]}" отсутствует в routes.js`);
  });
}
for (const b of routes.validateRoutes()) found.push({ rule: 'L5', file: 'src/routes.js', line: 0, msg: b, key: 'L5|' + b });
const base = existsSync(BASE) ? new Set(JSON.parse(readFileSync(BASE, 'utf8')).keys) : new Set();
if (process.argv.includes('--update-baseline')) {
  if (process.env.CI) { console.error('lint-live: --update-baseline запрещён в CI'); process.exit(2); }
  const keys = [...new Set(found.map((x) => x.key))].sort(); writeFileSync(BASE, JSON.stringify({ note: 'существующие нарушения (долг); только сокращать', keys }, null, 1) + '\n'); console.log('baseline:', keys.length); process.exit(0);
}
const fresh = found.filter((x) => !base.has(x.key)), gone = [...base].filter((k) => !found.some((x) => x.key === k));
for (const x of fresh) console.error(`${x.rule} ${x.file}:${x.line} ${x.msg}`);
console.log(`lint-live: всего ${found.length}, в базлайне ${found.length - fresh.length}, НОВЫХ ${fresh.length}; устранено из базлайна ${gone.length}`);
process.exit(fresh.length ? 1 : 0);
