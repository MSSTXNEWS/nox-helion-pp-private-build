import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
globalThis.location = { origin: 'http://x', search: '', hostname: 'x' };
const { summarizeLicenses } = await import('../src/licenses/view.js');
const reg = JSON.parse(fs.readFileSync(new URL('../src/licenses/registry.json', import.meta.url)));
test('каждая папка vendor есть в реестре (кроме licenses и sw.src.js)', () => {
  const dirs = fs.readdirSync(new URL('../vendor/', import.meta.url)).filter((x) => x !== 'licenses' && x !== 'sw.src.js');
  const have = new Set(reg.items.map((x) => x.path.replace('vendor/', '')));
  assert.deepEqual(dirs.filter((d) => !have.has(d)), [], 'реестр устарел: python3 tools/gen_licenses.py');
});
test('нет выдуманных лицензий: без файла — «не найдено»', () => { for (const x of reg.items) if (!x.licenseFiles.length) assert.deepEqual(x.spdx, ['не найдено']); });
test('summarizeLicenses', () => assert.deepEqual(summarizeLicenses([{ spdx: ['MIT'] }, { spdx: ['не найдено'] }]), { total: 2, missing: 1, by: { MIT: 1, 'не найдено': 1 } }));
