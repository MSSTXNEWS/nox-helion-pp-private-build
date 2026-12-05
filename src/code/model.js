/* NOX · Код-студия: чистая логика (без DOM) — тестируется в node.
   Ничего не выдумывает: статусы ворот и тестов берутся только из реального прогона в песочнице; эвристики критика — статический разбор текста. */
export const IS_TEST = (n) => /\.(test|spec)\.m?js$/.test(n);
export const IS_RUNNABLE = (n) => /\.m?js$/.test(n);
export const LANG_OF = (n) => (/\.(m?js|jsx)$/.test(n) ? 'js' : /\.tsx?$/.test(n) ? 'ts' : /\.py$/.test(n) ? 'py' : /\.json$/.test(n) ? 'json' : /\.html?$/.test(n) ? 'html' : /\.css$/.test(n) ? 'css' : 'txt');
export const hash = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0).toString(16); };
export const filesHash = (files) => hash(files.map((f) => f.name + '\0' + f.text).join('\u0001'));

/* ---------- пример (шаблон) — test-first: тесты красные, реализация-заглушка ---------- */
export const STARTER = () => ({
  spec: { task: 'Пример-шаблон: функция slugify(title) для адресов страниц. Замените на свою задачу или нажмите «Развернуть в планировщике».', src: 'template', model: '', ts: 0,
    goals: ['Заголовок превращается в безопасный адрес (a-z, 0-9, дефис)', 'Поведение закрыто тестами до реализации'],
    items: [
      { id: 'EP-001', title: 'slugify: регистр, пробелы, спецсимволы', refs: [], goal: 'Заголовок превращается в безопасный адрес', accept: 'slugify("Hello World") === "hello-world"; лишние символы и края убираются', lane: 'A', prio: 'P1', size: 'S', v1: '', v2: '', component: '' },
      { id: 'EP-002', title: 'slugify: пустой вход', refs: ['EP-001'], goal: 'Поведение закрыто тестами до реализации', accept: 'slugify("") === "" и slugify(null) не бросает исключение', lane: 'B', prio: 'P2', size: 'S', v1: '', v2: '', component: '' }] },
  files: [
    { name: 'slug.js', text: '// Реализация — заглушка. Сначала красные тесты (slug.test.js), потом код.\nfunction slugify(title) {\n  throw new Error(\'not implemented\');\n}\n', base: '' },
    { name: 'slug.test.js', text: '// test-first: имя теста содержит id пункта спека (EP-001) — так тест привязывается к воротам приёмки.\ndescribe(\'slugify\', () => {\n  test(\'EP-001: нижний регистр и дефисы\', () => {\n    expect(slugify(\'Hello World\')).toBe(\'hello-world\');\n  });\n  test(\'EP-001: лишние символы и края убираются\', () => {\n    expect(slugify(\'  A  &  B! \')).toBe(\'a-b\');\n  });\n  test(\'EP-002: пустой вход\', () => {\n    expect(slugify(\'\')).toBe(\'\');\n    expect(() => slugify(null)).not.toThrow();\n  });\n});\n', base: '' }],
  cur: 'slug.js', cascade: {}, ship: { port: 4180, path: '/apps/code-studio', mode: 'static' }, run: null, checks: {}
});

/* ---------- спек ---------- */
export const nextId = (items) => 'EP-' + String(1 + Math.max(0, ...items.map((i) => +String(i.id).replace(/\D/g, '') || 0))).padStart(3, '0');
export function normPlan(pkg) {
  /* ответ планировщика :8777 → спек. Только то, что пришло; пустое остаётся пустым. */
  if (!pkg || typeof pkg !== 'object') return { error: 'ответ без данных' };
  if (pkg._error) return { error: String(pkg._error) };
  const arr = (v) => (Array.isArray(v) ? v : []), s = (v) => (v == null ? '' : String(v));
  const items = arr(pkg.items).map((i, k) => ({ id: s(i.id) || 'EP-' + String(k + 1).padStart(3, '0'), title: s(i.title), refs: arr(i.refs).map(s), goal: s(i.goal), accept: s(i.accept), lane: '', prio: s(i.prio), size: s(i.size), v1: s(i.v1), v2: s(i.v2), component: s(i.component) }));
  const ord = arr(pkg.priority_order).map(s); items.sort((a, b) => (ord.indexOf(a.id) + 1 || 1e9) - (ord.indexOf(b.id) + 1 || 1e9));
  items.forEach((it, k) => { it.lane = k % 2 ? 'B' : 'A'; });          // стартовая раскладка по двум дорожкам, правится руками
  return { spec: { task: s(pkg.task), goals: arr(pkg.goals).map(s), items, src: 'planner', model: s(pkg._model), ts: +pkg._ts || 0 } };
}
export function specIssues(spec) {
  const ids = spec.items.map((i) => i.id), out = [];
  spec.items.forEach((i) => {
    if (ids.filter((x) => x === i.id).length > 1) out.push({ id: i.id, t: 'дубликат id' });
    i.refs.filter((r) => r && !ids.includes(r)).forEach((r) => out.push({ id: i.id, t: 'ссылка на несуществующий ' + r }));
    if (i.refs.includes(i.id)) out.push({ id: i.id, t: 'пункт ссылается сам на себя' });
    if (!i.accept.trim()) out.push({ id: i.id, t: 'нет критерия приёмки — ворота не определены' });
  });
  return out;
}

/* ---------- ворота приёмки: один пункт = одни ворота; статус только из реального прогона ---------- */
export function gateStatus(item, run, stale) {
  if (!item.accept.trim()) return { st: 'none', why: 'нет критерия приёмки' };
  if (!run) return { st: 'na', why: 'Н/Д · тесты не запускались' };
  if (!Array.isArray(run.results) || !Array.isArray(run.errors)) return { st: 'red', why: 'неполная квитанция локального прогона' };
  if (run.errors.length) return { st: 'red', why: 'ошибка загрузки или исполнения тестов: ' + run.errors.length };
  const t = run.results.filter((r) => hasTestId(r.name, item.id));
  if (!t.length) return { st: 'notest', why: 'ворота без теста: нет теста с «' + item.id + '» в имени' };
  const bad = t.filter((r) => !r.ok).length;
  if (bad) return { st: 'red', why: bad + ' из ' + t.length + ' упало' + (stale ? ' (прогон устарел)' : '') };
  return { st: stale ? 'stale' : 'green', why: t.length + ' из ' + t.length + ' зелёных' + (stale ? ' · код изменён после прогона' : '') };
}

// Test names are a legacy wire format. Match a complete identifier, so
// EP-0010 or EP-001-extra cannot satisfy the EP-001 acceptance item.
export function hasTestId(name, id) {
  if (typeof name !== 'string' || typeof id !== 'string' || !id) return false;
  const escaped = id.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  return new RegExp('(^|[^\\p{L}\\p{N}_-])' + escaped + '(?=$|[^\\p{L}\\p{N}_-])', 'u').test(name);
}

/* ---------- песочница для тестов: sandbox="allow-scripts" без allow-same-origin; результат — postMessage ---------- */
const HARNESS = `(()=>{const T=[],E=[];let P='';window.describe=(n,f)=>{const o=P;P=(o?o+' › ':'')+n;try{f()}catch(e){E.push('describe «'+n+'»: '+e.message)}P=o};
window.test=window.it=(n,f)=>T.push({n:(P?P+' › ':'')+n,f});
const eq=(a,b)=>{if(Object.is(a,b))return true;if(typeof a!=='object'||typeof b!=='object'||!a||!b)return false;const ka=Object.keys(a),kb=Object.keys(b);return ka.length===kb.length&&ka.every(k=>eq(a[k],b[k]))};
const S=v=>{try{return typeof v==='string'?JSON.stringify(v):typeof v==='function'?'[функция]':JSON.stringify(v)}catch{return String(v)}};
const mk=(a,neg)=>{const ck=(ok,m)=>{if(neg?ok:!ok)throw new Error(m)};return{toBe:b=>ck(Object.is(a,b),'ожидалось '+(neg?'не ':'')+S(b)+', получено '+S(a)),toEqual:b=>ck(eq(a,b),'ожидалось '+(neg?'не ':'')+S(b)+', получено '+S(a)),toBeTruthy:()=>ck(!!a,'ожидалась истина, получено '+S(a)),toBeFalsy:()=>ck(!a,'ожидалась ложь, получено '+S(a)),toContain:b=>ck(a!=null&&a.includes&&a.includes(b),S(a)+(neg?' содержит ':' не содержит ')+S(b)),toMatch:b=>ck(b.test(String(a)),S(a)+(neg?' подходит под ':' не подходит под ')+b),toBeGreaterThan:b=>ck(a>b,S(a)+' не больше '+S(b)),toThrow:()=>{let t=false;try{a()}catch{t=true}ck(t,neg?'функция бросила исключение':'функция не бросила исключение')}}};
window.expect=a=>{const o=mk(a,false);o.not=mk(a,true);return o};window.assert=(c,m)=>{if(!c)throw new Error(m||'assert')};
const post=r=>parent.postMessage({nox:'code-tests',run:__RUN__,...r},'*');
window.addEventListener('error',e=>{E.push(e.message+(e.lineno?' (строка '+e.lineno+')':''))});
window.addEventListener('load',async()=>{const R=[];for(const t of T){const t0=performance.now();try{await Promise.race([Promise.resolve().then(t.f),new Promise((_,j)=>setTimeout(()=>j(new Error('таймаут 2 с')),2000))]);R.push({name:t.n,ok:true,ms:Math.round(performance.now()-t0)})}catch(e){R.push({name:t.n,ok:false,ms:Math.round(performance.now()-t0),err:String(e&&e.message||e)})}}post({results:R,errors:E})});})();`;
const safe = (s) => s.replace(/<\/(script)/gi, '<\\/$1');
export function buildHarness(files, runId) {
  const code = files.filter((f) => IS_RUNNABLE(f.name) && !IS_TEST(f.name)), tests = files.filter((f) => IS_TEST(f.name));
  const strip = (t) => t.replace(/^\s*export\s+default\s+/gm, '').replace(/^\s*export\s+/gm, '').replace(/^\s*import\s[^;\n]*;?\s*$/gm, '');
  return `<!doctype html><meta charset="utf-8"><script>${HARNESS.replace('__RUN__', JSON.stringify(runId))}<\/script>` + [...code, ...tests].map((f) => `<script>${safe(strip(f.text))}\n<\/script>`).join('');
}

/* ---------- vibe-ship: Caddy ---------- */
export const slugOf = (p) => (String(p || '').replace(/^\/+|\/+$/g, '').split('/').pop() || 'app').replace(/[^a-z0-9_-]+/gi, '-').toLowerCase();
export function caddySnippet({ mode, port, path }) {
  const p = '/' + String(path || '/apps/app').replace(/^\/+|\/+$/g, '');
  return mode === 'proxy'
    ? `handle_path ${p}/* {\n\treverse_proxy 127.0.0.1:${+port || 0}\n}`
    : `handle_path ${p}/* {\n\troot * /srv/nox/apps/${slugOf(p)}\n\tfile_server\n}`;
}
export function previewDoc(files) {
  const h = files.find((f) => /\.html?$/.test(f.name)), code = files.filter((f) => IS_RUNNABLE(f.name) && !IS_TEST(f.name)), css = files.filter((f) => /\.css$/.test(f.name));
  if (h) { let t = h.text; for (const f of css) t = t.replace(new RegExp(`<link[^>]*href=["']\\.?/?${f.name.replace(/\./g, '\\.')}["'][^>]*>`, 'i'), `<style>${f.text}</style>`); for (const f of code) t = t.replace(new RegExp(`<script[^>]*src=["']\\.?/?${f.name.replace(/\./g, '\\.')}["'][^>]*></script>`, 'i'), () => `<script>${safe(f.text)}<\/script>`); return t; }
  return null;
}

/* ---------- критик: эвристики по тексту, НЕ LLM. sev: block | warn | info ---------- */
const RULES = [
  { id: 'eval', sev: 'block', re: /\beval\s*\(|\bnew\s+Function\s*\(/, t: 'eval/new Function: исполнение строки как кода', langs: ['js', 'ts', 'html'] },
  { id: 'secret', sev: 'block', re: /(api[_-]?key|secret|password|passwd|token)\s*[:=]\s*['"][^'"\s]{8,}['"]/i, t: 'похоже на секрет в коде — ключи только из env', langs: ['js', 'ts', 'py', 'json', 'html'] },
  { id: 'cdn', sev: 'block', re: /https?:\/\/(cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com|unpkg\.com|cdn\.skypack\.dev|esm\.sh)/i, t: 'CDN в коде: правило — npm → vendor/, не CDN', langs: ['js', 'ts', 'html', 'css'] },
  { id: 'stub', sev: 'block', re: /not implemented|NotImplemented|TODO: implement/i, t: 'заглушка вместо реализации', langs: ['js', 'ts', 'py'], skipTests: true },
  { id: 'html', sev: 'warn', re: /\.(innerHTML|outerHTML)\s*=(?!=)|insertAdjacentHTML|document\.write\s*\(/, t: 'запись HTML строкой: XSS, если данные не очищены (DOMPurify)', langs: ['js', 'ts', 'html'] },
  { id: 'catch', sev: 'warn', re: /catch\s*(\([^)]*\))?\s*\{\s*\}/, t: 'пустой catch: ошибка проглочена', langs: ['js', 'ts'] },
  { id: 'except', sev: 'warn', re: /except[^:\n]*:\s*\n?\s*pass\b/, t: 'except: pass — ошибка проглочена', langs: ['py'] },
  { id: 'eqeq', sev: 'warn', re: /[^=!<>]==(?!=)[^=]|!=(?!=)/, t: 'нестрогое сравнение (== / !=) — используйте === / !==', langs: ['js', 'ts'], skipComment: true },
  { id: 'settimeout', sev: 'warn', re: /set(Timeout|Interval)\s*\(\s*['"`]/, t: 'setTimeout со строкой = eval', langs: ['js', 'ts'] },
  { id: 'color', sev: 'warn', re: /#[0-9a-fA-F]{3,8}\b|\brgba?\s*\(|\bhsla?\s*\(/, t: 'цвет задан вручную: берите var(--nox-*) из токенов темы (design-system-aware)', langs: ['css', 'html'], skipVar: true },
  { id: 'todo', sev: 'info', re: /\b(TODO|FIXME|XXX|HACK)\b/, t: 'незакрытая пометка', langs: ['js', 'ts', 'py', 'css', 'html'], skipTests: true },
  { id: 'log', sev: 'info', re: /\bconsole\.(log|debug)\s*\(|\bprint\s*\(/, t: 'отладочный вывод', langs: ['js', 'ts', 'py'], skipTests: true }
];
export function critique(files, spec) {
  const out = [];
  for (const f of files) {
    const lang = LANG_OF(f.name), isT = IS_TEST(f.name), lines = f.text.split('\n');
    for (const r of RULES) {
      if (!r.langs.includes(lang) || (r.skipTests && isT)) continue;
      lines.forEach((ln, k) => {
        if (r.skipComment && /^\s*(\/\/|\*|#)/.test(ln)) return;
        if (r.id === 'eqeq' && /(['"`]).*==.*\1/.test(ln)) return;
        if (r.skipVar && /var\(--/.test(ln)) return;
        if (r.id === 'color' && lang === 'html' && !/(style=|color|background|fill|stroke|border)/i.test(ln)) return;
        if (r.id === 'color' && /&#\d/.test(ln) && !/(color|background|fill|stroke)/i.test(ln)) return;
        if (r.re.test(ln)) out.push({ rule: r.id, sev: r.sev, file: f.name, line: k + 1, t: r.t, src: ln.trim().slice(0, 90) });
      });
    }
    if (IS_RUNNABLE(f.name) && /\bfetch\s*\(/.test(f.text) && !/\bcatch\b|\.catch\s*\(/.test(f.text)) out.push({ rule: 'fetch', sev: 'warn', file: f.name, line: (lines.findIndex((l) => /\bfetch\s*\(/.test(l)) + 1) || 1, t: 'fetch без обработки ошибок/офлайна', src: '' });
    if (isT && !/\b(expect|assert)\s*\(/.test(f.text)) out.push({ rule: 'noassert', sev: 'block', file: f.name, line: 1, t: 'в файле тестов нет ни одной проверки (expect/assert) — тест ничего не доказывает', src: '' });
  }
  for (const i of spec.items) if (i.accept.trim() && !files.some((f) => IS_TEST(f.name) && hasTestId(f.text, i.id))) out.push({ rule: 'gate', sev: 'warn', file: 'спек', line: 0, t: `${i.id}: ворота без теста — в тестах нет «${i.id}»`, src: i.title });
  for (const s of specIssues(spec)) out.push({ rule: 'spec', sev: 'warn', file: 'спек', line: 0, t: `${s.id}: ${s.t}`, src: '' });
  const order = { block: 0, warn: 1, info: 2 }; return out.sort((a, b) => order[a.sev] - order[b.sev] || a.file.localeCompare(b.file) || a.line - b.line);
}
// Preserve the existing UI size limits, but never silently remove source code.
// These character guards are not a model token budget or a complete dependency
// analysis. Large files need a separate, version-bound patch/read route.
function completeSource(text, maxChars, label) {
  if (text.length > maxChars) {
    const error = new RangeError(`${label}: исходник содержит ${text.length} символов, предел этого маршрута ${maxChars}. Неполное чтение: отправка и полная замена заблокированы; нужен маршрут адресного чтения и patch.`);
    error.code = 'NOX_CONTEXT_INCOMPLETE';
    throw error;
  }
  return text;
}
export function criticPrompt({ spec, files, tokens, useTokens }) {
  const code = completeSource(files.map((f) => `### ${f.name}\n\`\`\`\n${completeSource(f.text, 5000, f.name)}\n\`\`\``).join('\n'), 14000, 'Пакет ревью');
  return `Ты — адверсарный ревьюер. Задача: найти дыры и баги, а не хвалить. Для каждой находки: файл:строка, что сломается, как воспроизвести, как исправить. Если дыр не нашёл — скажи явно, что именно проверил. Не выдумывай то, чего нет в коде.\n\nСПЕК: ${spec.task}\nВорота приёмки:\n${spec.items.map((i) => `- ${i.id}: ${i.accept || '(критерий не задан)'}`).join('\n')}\n` + (useTokens ? `\nТокены дизайн-системы (цвета/шрифты брать только из них):\n${tokens.map((t) => `${t[0]}: ${t[1]}`).join('\n')}\n` : '') + `\nКОД:\n${code}`;
}
export function agentPrompt({ spec, item, file, tokens, useTokens }) {
  const source = completeSource(file.text, 8000, file.name);
  return `Реализуй пункт спека ${item.id}: ${item.title}\nКритерий приёмки (ворота): ${item.accept}\nКонтекст задачи: ${spec.task}\n` + (useTokens ? `Дизайн-токены (используй var(--имя), не хекс-цвета): ${tokens.map((t) => t[0]).join(', ')}\n` : '') + `Верни ПОЛНОЕ новое содержимое файла ${file.name} одним блоком кода, без пояснений.\n\nТЕКУЩИЙ ${file.name}:\n\`\`\`\n${source}\n\`\`\``;
}
export const extractCode = (t) => { const m = /```[a-z]*\n([\s\S]*?)```/i.exec(t); return m ? m[1].replace(/\n$/, '\n') : null; };
