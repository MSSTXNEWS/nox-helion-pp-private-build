#!/usr/bin/env node
// design_check.mjs — статическая проверка каталога дизайна (node >= 18, без зависимостей).
// Использование: node design_check.mjs <каталог>
// Вывод: JSON в stdout. Код возврата: 0 — синтаксических ошибок нет; 1 — есть ошибки;
// 2 — неверные аргументы / каталог не найден.
//
// Синтаксические ошибки (дают код 1):
//   - node --check для каждого *.js;
//   - дисбаланс ()[]{} в *.js и *.css (с учётом строк, комментариев, шаблонов, regex-литералов — эвристика);
//   - нераспознаваемые селекторы в *.css (пустой, висящий комбинатор, двойной комбинатор, незакрытые [] или ()).
// Метрики (код 0 не меняют):
//   - border-radius вне {22px,14px,999px,50%} (значения-токены, var(...) считается отдельно);
//   - !important (в CSS — без комментариев; в JS/HTML — сырой текст);
//   - inline style (style="...", style={...}, .style.prop = ..., setAttribute('style', ...)) в JS/HTML.

import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative, extname, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';

const ALLOWED_RADIUS = new Set(['22px', '14px', '999px', '50%']);
const SKIP_DIRS = new Set(['node_modules', '.git', '.hg', '.svn']);
const MAX_LIST = 200; // ограничение длины списков ошибок в выводе (счётчики — полные)

function walk(dir, out = []) {
  for (const name of readdirSync(dir)) {
    if (name.startsWith('.') && statSync(join(dir, name)).isDirectory()) continue;
    const full = join(dir, name);
    const st = statSync(full);
    if (st.isDirectory()) {
      if (SKIP_DIRS.has(name)) continue;
      walk(full, out);
    } else if (st.isFile()) {
      out.push(full);
    }
  }
  return out;
}

// Заменяет содержимое строк/комментариев пробелами (длина и переносы строк сохраняются),
// чтобы позиции и номера строк совпадали с исходником.
function blankCss(src) {
  let out = '';
  let i = 0;
  const n = src.length;
  while (i < n) {
    const c = src[i];
    const d = src[i + 1];
    if (c === '/' && d === '*') {
      const end = src.indexOf('*/', i + 2);
      const stop = end === -1 ? n : end + 2;
      out += src.slice(i, stop).replace(/[^\n]/g, ' ');
      i = stop;
    } else if (c === '"' || c === "'") {
      let j = i + 1;
      while (j < n && src[j] !== c && src[j] !== '\n') {
        if (src[j] === '\\') j++;
        j++;
      }
      const stop = Math.min(j + 1, n);
      out += c + src.slice(i + 1, stop - 1).replace(/[^\n]/g, ' ') + src.slice(stop - 1, stop).replace(/[^\n]/g, c === src[stop - 1] ? c : ' ');
      i = stop;
    } else {
      out += c;
      i++;
    }
  }
  return out;
}

function lineOf(src, idx) {
  let line = 1;
  for (let k = 0; k < idx && k < src.length; k++) if (src[k] === '\n') line++;
  return line;
}

// Баланс ()[]{} с учётом строк, комментариев, шаблонных строк и regex-литералов (эвристика).
// Возвращает массив {line, msg}.
function checkBalanceJs(src) {
  const errs = [];
  const stack = [];
  const pairs = { ')': '(', ']': '[', '}': '{' };
  let i = 0;
  let lastSig = ''; // последний значимый символ — для различения regex и деления
  const n = src.length;
  const regexPrefix = new Set(['', '(', ',', '=', ':', '[', '!', '&', '|', '?', '{', '}', ';', '+', '-', '*', '%', '<', '>', '~', '^']);
  const push = (ch, at) => stack.push({ ch, at });
  while (i < n) {
    const c = src[i];
    const d = src[i + 1];
    if (c === '\n' || c === ' ' || c === '\t' || c === '\r') { i++; continue; }
    if (c === '/' && d === '/') {
      const e = src.indexOf('\n', i);
      i = e === -1 ? n : e;
      continue;
    }
    if (c === '/' && d === '*') {
      const e = src.indexOf('*/', i + 2);
      if (e === -1) { errs.push({ line: lineOf(src, i), msg: 'незакрытый /* */' }); break; }
      i = e + 2;
      continue;
    }
    if (c === '"' || c === "'") {
      let j = i + 1;
      while (j < n && src[j] !== c) {
        if (src[j] === '\\') j++;
        else if (src[j] === '\n') { errs.push({ line: lineOf(src, i), msg: 'строка без закрывающей кавычки' }); break; }
        j++;
      }
      i = j + 1;
      lastSig = 'a';
      continue;
    }
    if (c === '`') {
      // шаблонная строка: учитываем ${ ... } как вложенный код с балансом скобок
      let j = i + 1;
      const tplStack = [];
      let closed = false;
      while (j < n) {
        const cj = src[j];
        if (cj === '\\') { j += 2; continue; }
        if (tplStack.length === 0) {
          if (cj === '`') { closed = true; j++; break; }
          if (cj === '$' && src[j + 1] === '{') { tplStack.push(1); j += 2; continue; }
          j++;
        } else {
          // внутри ${ } — упрощённо: считаем скобки, строки и вложенные шаблоны пропускаем
          if (cj === '{') tplStack[tplStack.length - 1]++;
          else if (cj === '}') {
            tplStack[tplStack.length - 1]--;
            if (tplStack[tplStack.length - 1] === 0) tplStack.pop();
          } else if (cj === '"' || cj === "'") {
            let k = j + 1;
            while (k < n && src[k] !== cj && src[k] !== '\n') { if (src[k] === '\\') k++; k++; }
            j = k;
          }
          j++;
        }
      }
      if (!closed) errs.push({ line: lineOf(src, i), msg: 'незакрытая шаблонная строка' });
      i = j;
      lastSig = 'a';
      continue;
    }
    if (c === '/' && regexPrefix.has(lastSig)) {
      // regex-литерал
      let j = i + 1;
      let inClass = false;
      let ok = false;
      while (j < n && src[j] !== '\n') {
        const cj = src[j];
        if (cj === '\\') { j += 2; continue; }
        if (cj === '[') inClass = true;
        else if (cj === ']') inClass = false;
        else if (cj === '/' && !inClass) { ok = true; break; }
        j++;
      }
      if (ok) {
        j++;
        while (j < n && /[a-z]/i.test(src[j])) j++;
        i = j;
        lastSig = 'a';
        continue;
      }
      // не regex — деление
      i++;
      lastSig = '/';
      continue;
    }
    if (c === '(' || c === '[' || c === '{') { push(c, i); lastSig = c; i++; continue; }
    if (c === ')' || c === ']' || c === '}') {
      const top = stack.pop();
      if (!top || top.ch !== pairs[c]) {
        errs.push({ line: lineOf(src, i), msg: `лишняя или несовпадающая «${c}»` });
      }
      lastSig = c;
      i++;
      continue;
    }
    lastSig = /[A-Za-z0-9_$]/.test(c) ? 'a' : c;
    i++;
  }
  for (const top of stack) errs.push({ line: lineOf(src, top.at), msg: `не закрыта «${top.ch}»` });
  return errs;
}

function checkBalanceCss(clean) {
  const errs = [];
  const stack = [];
  const pairs = { ')': '(', ']': '[', '}': '{' };
  for (let i = 0; i < clean.length; i++) {
    const c = clean[i];
    if (c === '(' || c === '[' || c === '{') stack.push({ ch: c, at: i });
    else if (c === ')' || c === ']' || c === '}') {
      const top = stack.pop();
      if (!top || top.ch !== pairs[c]) errs.push({ line: lineOf(clean, i), msg: `лишняя или несовпадающая «${c}»` });
    }
  }
  for (const top of stack) errs.push({ line: lineOf(clean, top.at), msg: `не закрыта «${top.ch}»` });
  return errs;
}

function splitTopLevelCommas(s) {
  const parts = [];
  let depth = 0;
  let cur = '';
  for (const ch of s) {
    if (ch === '(' || ch === '[') depth++;
    if (ch === ')' || ch === ']') depth--;
    if (ch === ',' && depth === 0) { parts.push(cur); cur = ''; } else cur += ch;
  }
  parts.push(cur);
  return parts;
}

function validSelector(sel) {
  const s = sel.trim();
  if (s === '') return 'пустой селектор';
  if (/[>+~]\s*$/.test(s)) return 'селектор заканчивается комбинатором';
  if (/^\s*[>+~]/.test(s) && !/^\s*[>+~]\s*\S/.test(s)) return 'селектор начинается с комбинатора без аргумента';
  if (/[>+~]\s*[>+~]/.test(s)) return 'двойной комбинатор';
  if (/\.\./.test(s) || /##/.test(s) || /,,/.test(s)) return 'недопустимая последовательность';
  if (/(^|[\s>+~(,])\.\d/.test(s)) return 'имя класса начинается с цифры';
  if (/\[\s*\]/.test(s)) return 'пустой атрибутивный селектор []';
  let sq = 0, pr = 0;
  for (const ch of s) {
    if (ch === '[') sq++; else if (ch === ']') sq--;
    else if (ch === '(') pr++; else if (ch === ')') pr--;
    if (sq < 0 || pr < 0) return 'незакрытые [] или ()';
  }
  if (sq !== 0 || pr !== 0) return 'незакрытые [] или ()';
  return null;
}

// Разбор CSS: правила, at-правила, объявления. Собирает ошибки селекторов,
// объявления border-radius и !important.
function parseCss(clean) {
  const selErrors = [];
  const structErrors = [];
  const decls = []; // {prop, value, at}
  let pos = 0;
  const n = clean.length;
  const KEYFRAME_AT = /^@(-[a-z]+-)?keyframes\b/i;
  const NESTED_AT = /^@(media|supports|container|layer|document|scope|starting-style)\b/i;

  // Читает блок содержимого до соответствующей закрывающей '}' (pos — после '{').
  function parseBlock(ctx) {
    while (pos < n) {
      // пропуск пробелов
      while (pos < n && /\s/.test(clean[pos])) pos++;
      if (pos >= n) break;
      if (clean[pos] === '}') { pos++; return; }
      if (clean[pos] === ';') { pos++; continue; }
      // читаем prelude до ';' '{' '}' (на текущем уровне; скобки ( ) учитываем)
      const start = pos;
      let paren = 0;
      while (pos < n) {
        const ch = clean[pos];
        if (ch === '(') paren++;
        else if (ch === ')') paren--;
        if (paren <= 0 && (ch === ';' || ch === '{' || ch === '}')) break;
        pos++;
      }
      const prelude = clean.slice(start, pos).trim();
      const at = lineOf(clean, start);
      const term = clean[pos];
      if (term === '{') {
        pos++; // после '{'
        if (prelude.startsWith('@')) {
          if (KEYFRAME_AT.test(prelude)) parseBlock({ kind: 'keyframes' });
          else if (NESTED_AT.test(prelude)) parseBlock({ kind: 'nested' });
          else parseBlock({ kind: 'decl-at' }); // @font-face, @page и пр.
        } else if (ctx.kind === 'keyframes') {
          // from / to / 50%
          if (!/^(from|to|[\d.]+%)(\s*,\s*(from|to|[\d.]+%))*$/i.test(prelude)) {
            selErrors.push({ at, sel: prelude, msg: 'недопустимый keyframe-селектор' });
          }
          parseBlock({ kind: 'style' });
        } else {
          for (const s of splitTopLevelCommas(prelude)) {
            const why = validSelector(s);
            if (why) selErrors.push({ at, sel: prelude.slice(0, 160), msg: why });
          }
          parseBlock({ kind: 'style' });
        }
        if (pos > n) break;
      } else {
        // объявление (если term ';' или '}' или конец)
        if (term === ';') pos++;
        if (prelude !== '') {
          const colon = prelude.indexOf(':');
          if (colon <= 0) {
            structErrors.push({ at, msg: `объявление без двоеточия: ${prelude.slice(0, 80)}` });
          } else {
            const prop = prelude.slice(0, colon).trim().toLowerCase();
            const value = prelude.slice(colon + 1).trim();
            decls.push({ prop, value, at });
          }
        }
        if (term === '}') { pos++; return; }
      }
    }
    if (ctx.kind !== 'top') structErrors.push({ at: lineOf(clean, n - 1), msg: 'не закрыт блок «{»' });
  }

  // верхний уровень: блоки закрываются '}' без открытия → ошибка
  while (pos < n) {
    const before = pos;
    parseBlock({ kind: 'top' });
    if (pos === before) break;
  }
  // лишние '}' на верхнем уровне отлавливаются в checkBalanceCss
  return { selErrors, structErrors, decls };
}

function analyseCssDecls(decls) {
  const radius = { total: 0, outside: 0, varRefs: 0, outsideValues: {} };
  let important = 0;
  for (const { prop, value } of decls) {
    if (/!\s*important\s*$/i.test(value)) important++;
    if (/^(border(-(top|bottom)-(left|right))?-radius)$/.test(prop)) {
      const v = value.replace(/!\s*important\s*$/i, '').trim();
      for (const tok of v.split(/[\s/]+/).filter(Boolean)) {
        radius.total++;
        if (/^var\(/.test(tok)) { radius.varRefs++; radius.outside++; radius.outsideValues[tok] = (radius.outsideValues[tok] || 0) + 1; continue; }
        if (!ALLOWED_RADIUS.has(tok)) {
          radius.outside++;
          radius.outsideValues[tok] = (radius.outsideValues[tok] || 0) + 1;
        }
      }
    }
  }
  return { radius, important };
}

// Инлайн-стили в JS/HTML (сырой текст).
const INLINE_PATTERNS = [
  { name: 'style-attr', re: /\sstyle\s*=\s*["'`{]/g },
  { name: 'style-prop-assign', re: /\.style\.[A-Za-z_$][\w$]*\s*=(?!=)/g },
  { name: 'style-cssText', re: /\.style\.cssText\s*[+]?=/g },
  { name: 'setAttribute-style', re: /setAttribute\(\s*['"`]style['"`]/g },
];
const IMPORTANT_RAW = /!\s*important\b/gi;

function countInline(src) {
  const found = {};
  let total = 0;
  for (const p of INLINE_PATTERNS) {
    const m = src.match(p.re);
    const c = m ? m.length : 0;
    if (c) found[p.name] = c;
    total += c;
  }
  return { total, found };
}

function main() {
  const arg = process.argv[2];
  if (!arg) {
    process.stderr.write('usage: node design_check.mjs <каталог>\n');
    process.exit(2);
  }
  const root = resolve(arg);
  let rootStat;
  try { rootStat = statSync(root); } catch { rootStat = null; }
  if (!rootStat || !rootStat.isDirectory()) {
    process.stderr.write(`каталог не найден: ${root}\n`);
    process.exit(2);
  }

  const files = walk(root).sort();
  const counts = { js: 0, css: 0, html: 0, other: 0 };
  const syntaxErrors = [];   // {file, line, msg, kind}
  const bracketErrors = [];
  const selectorErrors = [];
  const radiusByFile = {};
  const radiusOutsideTotals = { total: 0, outside: 0, varRefs: 0, outsideValues: {} };
  const importantByFile = {};
  const inlineByFile = {};
  let importantTotal = 0;
  let inlineTotal = 0;

  for (const file of files) {
    const rel = relative(root, file);
    const ext = extname(file).toLowerCase();
    if (ext === '.js' || ext === '.mjs' || ext === '.cjs') {
      counts.js++;
      const src = readFileSync(file, 'utf8');
      const chk = spawnSync(process.execPath, ['--check', file], { encoding: 'utf8' });
      if (chk.status !== 0) {
        const msgLine = (chk.stderr || '').split('\n').filter((l) => /SyntaxError|Error/.test(l)).slice(0, 2).join(' | ') || `rc=${chk.status}`;
        syntaxErrors.push({ file: rel, kind: 'node --check', msg: msgLine.slice(0, 300) });
      }
      for (const e of checkBalanceJs(src)) bracketErrors.push({ file: rel, ...e });
      const imp = src.match(IMPORTANT_RAW);
      if (imp) { importantByFile[rel] = (importantByFile[rel] || 0) + imp.length; importantTotal += imp.length; }
      const inl = countInline(src);
      if (inl.total) { inlineByFile[rel] = inl; inlineTotal += inl.total; }
    } else if (ext === '.css') {
      counts.css++;
      const src = readFileSync(file, 'utf8');
      const clean = blankCss(src);
      for (const e of checkBalanceCss(clean)) bracketErrors.push({ file: rel, ...e });
      const { selErrors, structErrors, decls } = parseCss(clean);
      for (const e of selErrors) selectorErrors.push({ file: rel, ...e });
      for (const e of structErrors) selectorErrors.push({ file: rel, kind: 'struct', ...e });
      const { radius, important } = analyseCssDecls(decls);
      if (radius.total) {
        radiusByFile[rel] = { total: radius.total, outside: radius.outside, varRefs: radius.varRefs };
        radiusOutsideTotals.total += radius.total;
        radiusOutsideTotals.outside += radius.outside;
        radiusOutsideTotals.varRefs += radius.varRefs;
        for (const [k, v] of Object.entries(radius.outsideValues)) {
          radiusOutsideTotals.outsideValues[k] = (radiusOutsideTotals.outsideValues[k] || 0) + v;
        }
      }
      if (important) { importantByFile[rel] = (importantByFile[rel] || 0) + important; importantTotal += important; }
    } else if (ext === '.html' || ext === '.htm') {
      counts.html++;
      const src = readFileSync(file, 'utf8');
      const imp = src.match(IMPORTANT_RAW);
      if (imp) { importantByFile[rel] = (importantByFile[rel] || 0) + imp.length; importantTotal += imp.length; }
      const inl = countInline(src);
      if (inl.total) { inlineByFile[rel] = inl; inlineTotal += inl.total; }
    } else {
      counts.other++;
    }
  }

  const bracketsTotal = bracketErrors.length;
  const selectorTotal = selectorErrors.length;
  const syntaxTotal = syntaxErrors.length + bracketsTotal + selectorTotal;

  const report = {
    root,
    files: { scanned: files.length, ...counts },
    ok: syntaxTotal === 0,
    syntax_errors: {
      total: syntaxTotal,
      node_check: { total: syntaxErrors.length, items: syntaxErrors.slice(0, MAX_LIST) },
      brackets: { total: bracketsTotal, items: bracketErrors.slice(0, MAX_LIST) },
      css_selectors: { total: selectorTotal, items: selectorErrors.slice(0, MAX_LIST) },
    },
    border_radius: {
      allowed: [...ALLOWED_RADIUS],
      tokens_total: radiusOutsideTotals.total,
      outside_total: radiusOutsideTotals.outside,
      var_refs_outside: radiusOutsideTotals.varRefs,
      outside_values: radiusOutsideTotals.outsideValues,
      by_file: radiusByFile,
    },
    important: { total: importantTotal, by_file: importantByFile },
    inline_style: { total: inlineTotal, by_file: inlineByFile },
  };
  process.stdout.write(JSON.stringify(report, null, 2) + '\n');
  process.exit(syntaxTotal === 0 ? 0 : 1);
}

main();
