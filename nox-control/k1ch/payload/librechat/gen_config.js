// Writes librechat.yaml (graphite + amber via native interface.theme) and .env (random keys, never printed).
const fs = require('fs'), crypto = require('crypto');
const D = '/workspace/nox/staging/librechat', A = D + '/app';
const req = require('module').createRequire(A + '/api/package.json');
const yaml = req('js-yaml'), dp = req('librechat-data-provider');
const css = fs.readFileSync(A + '/packages/client/src/theme/defaults.css', 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
const block = (re) => { const o = {}; const m = css.match(re); for (const [, k, v] of (m ? m[1] : '').matchAll(/--([a-z0-9-]+):\s*([^;]+);/g)) o[k] = v.trim(); return o; };
const root = block(/:root\s*\{([^}]*)\}/), dark = block(/\n\.dark\s*\{([^}]*)\}/);
const v = { ...root, ...dark };
Object.assign(v, { 'gray-20': '232 233 236', 'gray-50': '244 244 246', 'gray-100': '232 233 236', 'gray-200': '218 220 224',
  'gray-300': '198 201 207', 'gray-400': '146 151 160', 'gray-500': '90 95 105', 'gray-600': '62 67 75', 'gray-650': '52 56 63',
  'gray-700': '41 44 50', 'gray-800': '28 30 35', 'gray-850': '21 23 27', 'gray-875': '17 18 22', 'gray-900': '13 14 17' });
const res = (s, n = 0) => { if (!s || n > 8) return null; const m = s.match(/^var\(--([a-z0-9-]+)\)$/); return m ? res(v[m[1]], n + 1) : (/^\d{1,3} \d{1,3} \d{1,3}$/.test(s) ? s : null); };
const colors = {};
const tokens = dp.themeColorTokens || [...new Set(Object.keys(v).map((k) => 'rgb-' + k))];
for (const t of tokens) { const c = res(v[t.slice(4)]); if (c) colors[t] = c; }
const amber = { 'rgb-accent-primary': '217 119 6', 'rgb-accent-primary-hover': '180 83 9', 'rgb-surface-submit': '180 83 9',
  'rgb-surface-submit-hover': '146 64 14', 'rgb-ring-primary': '245 158 11', 'rgb-focus-outline': '251 191 36',
  'rgb-border-field-focus': '245 158 11', 'rgb-link': '251 191 36', 'rgb-link-hover': '252 211 77', 'rgb-link-inline': '251 191 36',
  'rgb-brand-purple': '245 158 11', 'rgb-checkbox-fill': '180 83 9' };
for (const [k, c] of Object.entries(amber)) if (k in colors || tokens.includes(k)) colors[k] = c;
const mode = { colors };
const cfg = { version: '1.3.19', cache: true,
  interface: { theme: { version: 1, name: 'nox-graphite', modes: { light: mode, dark: mode } },
    customWelcome: 'NOX', modelSelect: true, marketplace: { use: false }, webSearch: false, fileSearch: false, runCode: false },
  registration: { socialLogins: [] },
  endpoints: { custom: [{ name: 'NOX', apiKey: 'local-no-key', baseURL: 'http://127.0.0.1:8111/v1',
    models: { default: ['nox-a1'], fetch: false }, titleConvo: true, titleModel: 'nox-a1', modelDisplayLabel: 'NOX',
    tokenConfig: { 'nox-a1': { prompt: 0, completion: 0, context: 8192 } } }] } };
const r = dp.configSchema.strict().safeParse(cfg);
if (!r.success) { console.log('CONFIG INVALID', JSON.stringify(r.error.issues.slice(0, 8))); process.exit(1); }
if (dp.collectThemeIssues) console.log('theme issues', JSON.stringify(dp.collectThemeIssues(cfg.interface.theme)).slice(0, 600));
fs.writeFileSync(D + '/librechat.yaml', yaml.dump(cfg, { lineWidth: 200, noRefs: true }));
const env = A + '/.env';
if (!fs.existsSync(env)) {
  const h = (n) => crypto.randomBytes(n).toString('hex');
  const sock = encodeURIComponent(D + '/run/mongo.sock');
  const e = { HOST: '127.0.0.1', PORT: '3080', NODE_ENV: 'production', MONGO_URI: `mongodb://${sock}/LibreChat`, CONFIG_PATH: D + '/librechat.yaml',
    DOMAIN_CLIENT: 'http://localhost:3080', DOMAIN_SERVER: 'http://localhost:3080', NO_INDEX: 'true', ENDPOINTS: 'custom', SEARCH: 'false',
    APP_TITLE: 'NOX', HELP_AND_FAQ_URL: '/', ALLOW_EMAIL_LOGIN: 'true', ALLOW_REGISTRATION: 'true', ALLOW_SOCIAL_LOGIN: 'false',
    ALLOW_SOCIAL_REGISTRATION: 'false', ALLOW_PASSWORD_RESET: 'false', ALLOW_SHARED_LINKS: 'false', ALLOW_SHARED_LINKS_PUBLIC: 'false',
    CREDS_KEY: h(32), CREDS_IV: h(16), JWT_SECRET: h(32), JWT_REFRESH_SECRET: h(32) };
  fs.writeFileSync(env, Object.entries(e).map(([k, x]) => `${k}=${x}`).join('\n') + '\n', { mode: 0o600 });
}
console.log('config ok, theme colors:', Object.keys(colors).length);
