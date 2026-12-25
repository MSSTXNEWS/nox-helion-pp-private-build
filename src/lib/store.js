/* NOX · D-A хранилище (W8-73 + база Консилиума/артефактов/индекса чатов). Отдельная Dexie-БД «nox-d1» (схемы чужих БД не трогаем).
   Экспорт/импорт «весь NOX в один .zip» (JSZip): все Dexie-БД браузера + localStorage nox.* (кроме ключей с token/secret/password). Всё локально. */
import Dexie from '../../vendor/dexie/dexie.mjs';
import { esc, fmtBytes, loadScript, toastUndo } from './db.js';
export const d1 = new Dexie('nox-d1');
d1.version(1).stores({ council_runs: 'id, at', artifacts: 'id, updatedAt, kind', artifact_versions: 'id, aid, ts', chat_index: 'id, cid, ts' });
const SECRET = /token|secret|passw|apikey|api_key/i;
export const quota = async () => { try { const e = await navigator.storage.estimate(); return { used: e.usage || 0, max: e.quota || 0 }; } catch { return null; } };
const walk = (v, blobs, d = 0) => { if (v instanceof Blob) { const p = 'blobs/' + blobs.length; blobs.push([p, v]); return { __b: p, type: v.type }; }
  if (v instanceof ArrayBuffer || ArrayBuffer.isView(v)) { const b = new Blob([v]); const p = 'blobs/' + blobs.length; blobs.push([p, b]); return { __ab: p, view: v.constructor.name }; }
  if (d < 4 && v && typeof v === 'object') { if (Array.isArray(v)) return v.map((x) => walk(x, blobs, d + 1)); const o = {}; for (const k in v) o[k] = walk(v[k], blobs, d + 1); return o; } return v; };
const unwalk = async (v, zip, d = 0) => { if (v && typeof v === 'object') { if (v.__b) return new Blob([await zip.file(v.__b).async('arraybuffer')], { type: v.type }); if (v.__ab) { const buf = await zip.file(v.__ab).async('arraybuffer'); return v.view === 'ArrayBuffer' ? buf : new (self[v.view] || Uint8Array)(buf); }
  if (d < 4) { if (Array.isArray(v)) return Promise.all(v.map((x) => unwalk(x, zip, d + 1))); const o = {}; for (const k in v) o[k] = await unwalk(v[k], zip, d + 1); return o; } } return v; };
const names = async () => { const n = await Dexie.getDatabaseNames(); return n.includes('nox-d1') ? n : [...n, 'nox-d1']; };
export async function stats() { const out = []; for (const n of await names()) { const db = n === 'nox-d1' ? d1 : new Dexie(n); try { if (db !== d1) await db.open(); out.push({ name: n, tables: await Promise.all(db.tables.map(async (t) => [t.name, await t.count()])) }); } catch { /* недоступна */ } finally { if (db !== d1) db.close(); } }
  const keys = Object.keys(localStorage).filter((k) => k.startsWith('nox.') && !SECRET.test(k)); return { dbs: out, ls: keys.length }; }
export async function exportAll() {
  await loadScript(new URL('../../vendor/jszip/jszip.min.js', import.meta.url).href); const zip = new window.JSZip(), blobs = [], man = { app: 'NOX', format: 1, at: new Date().toISOString(), dbs: {}, ls: 0 };
  for (const n of await names()) { const db = n === 'nox-d1' ? d1 : new Dexie(n); try { if (db !== d1) await db.open(); man.dbs[n] = { ver: Math.round(db.verno), schema: Object.fromEntries(db.tables.map((t) => [t.name, [t.schema.primKey.src, ...t.schema.indexes.map((i) => i.src)].join(',')])), counts: {} };
      for (const t of db.tables) { const rows = await t.toArray(); man.dbs[n].counts[t.name] = rows.length; zip.file(`db/${n}/${t.name}.json`, JSON.stringify(rows.map((r) => walk(r, blobs)))); } } catch (e) { man.dbs[n] = { error: String(e.message || e) }; } finally { if (db !== d1) db.close(); } }
  const ls = {}; Object.keys(localStorage).filter((k) => k.startsWith('nox.') && !SECRET.test(k)).forEach((k) => { ls[k] = localStorage.getItem(k); }); man.ls = Object.keys(ls).length; zip.file('localStorage.json', JSON.stringify(ls));
  blobs.forEach(([p, b]) => zip.file(p, b)); zip.file('manifest.json', JSON.stringify(man, null, 1)); return { blob: await zip.generateAsync({ type: 'blob', compression: 'DEFLATE' }), man };
}
/** разбор и ВАЛИДАЦИЯ файла (без записи): {zip, man} или бросает Error с причиной */
export async function inspect(file) {
  await loadScript(new URL('../../vendor/jszip/jszip.min.js', import.meta.url).href); const zip = await window.JSZip.loadAsync(file).catch(() => { throw new Error('это не архив NOX (не zip)'); });
  const f = zip.file('manifest.json'); if (!f) throw new Error('нет manifest.json — это не экспорт NOX'); let man; try { man = JSON.parse(await f.async('string')); } catch { throw new Error('manifest.json повреждён'); }
  if (man.app !== 'NOX' || man.format !== 1 || typeof man.dbs !== 'object') throw new Error('неизвестный формат экспорта'); return { zip, man };
}
export async function importAll({ zip, man }) {
  let rows = 0; for (const [n, info] of Object.entries(man.dbs)) { if (info.error || !info.schema) continue; const db = n === 'nox-d1' ? d1 : new Dexie(n); let own = db !== d1;
    try { if (own) { const had = (await Dexie.getDatabaseNames()).includes(n); if (had) await db.open(); else { db.version(Math.max(1, info.ver)).stores(info.schema); await db.open(); } }
      for (const t of Object.keys(info.schema)) { const f = zip.file(`db/${n}/${t}.json`); if (!f || !db.table(t)) continue; const arr = JSON.parse(await f.async('string')), out = []; for (const r of arr) out.push(await unwalk(r, zip)); await db.table(t).bulkPut(out); rows += out.length; }
    } finally { if (own) db.close(); } }
  const lf = zip.file('localStorage.json'); let k = 0; if (lf) { const ls = JSON.parse(await lf.async('string')); for (const [a, b] of Object.entries(ls)) if (a.startsWith('nox.') && !SECRET.test(a) && typeof b === 'string') { try { localStorage.setItem(a, b); k++; } catch { /* квота */ } } }
  return { rows, keys: k };
}
export async function openStore() {
  document.querySelector('#d1Store')?.remove(); const d = document.createElement('wa-dialog'); d.id = 'd1Store'; d.label = 'Хранилище NOX · экспорт и импорт'; d.style.setProperty('--width', 'min(640px, 96vw)'); d.open = true;
  d.innerHTML = '<div class="d1-st"><p class="d1-note">Всё хранится только в этом браузере. Экспорт собирает диалоги, артефакты, архив Совета, холсты, заметки и настройки в один .zip; ключи и токены не включаются.</p><div id="d1sQ" class="mono">считаю…</div><div id="d1sT"></div><div class="d1-bar"><wa-button id="d1sE" variant="brand" size="s">Экспортировать всё</wa-button><label class="d1-file"><input type="file" id="d1sF" accept=".zip,application/zip" hidden><wa-button size="s" appearance="outlined" id="d1sI">Импортировать…</wa-button></label></div><div id="d1sM" role="status" class="mono"></div></div>';
  document.body.append(d); d.addEventListener('wa-after-hide', () => d.remove()); const $ = (s) => d.querySelector(s), msg = (t) => { $('#d1sM').textContent = t; };
  const paint = async () => { const [s, q] = await Promise.all([stats(), quota()]); $('#d1sQ').textContent = q ? `занято ${fmtBytes(q.used)} из ${fmtBytes(q.max)} (оценка браузера)` : 'квота: браузер не сообщает';
    $('#d1sT').innerHTML = '<table class="d1-tb">' + s.dbs.map((x) => `<tr><th colspan="2">${esc(x.name)}</th></tr>` + x.tables.map(([t, c]) => `<tr><td>${esc(t)}</td><td class="mono">${c}</td></tr>`).join('')).join('') + `<tr><th>localStorage nox.*</th><td class="mono">${s.ls}</td></tr></table>`; }; paint();
  $('#d1sE').addEventListener('click', async () => { msg('собираю…'); try { const { blob, man } = await exportAll(), a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `nox-export-${new Date().toISOString().slice(0, 10)}.zip`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); msg(`готово: ${fmtBytes(blob.size)}, ${Object.keys(man.dbs).length} БД, ${man.ls} ключей`); } catch (e) { msg('ошибка экспорта: ' + e.message); } });
  $('#d1sI').addEventListener('click', () => $('#d1sF').click());
  $('#d1sF').addEventListener('change', async (e) => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; try { const pk = await inspect(f), n = Object.values(pk.man.dbs).reduce((s, x) => s + Object.values(x.counts || {}).reduce((a, b) => a + b, 0), 0);
    if (!confirm(`Импорт из «${f.name}» (${pk.man.at}):\n${n} записей в ${Object.keys(pk.man.dbs).length} БД и ${pk.man.ls} ключей настроек.\nСуществующие записи с тем же id будут заменены, остальные сохранятся. Продолжить?`)) { msg('импорт отменён'); return; }
    msg('импортирую…'); const r = await importAll(pk); msg(`импортировано: ${r.rows} записей, ${r.keys} ключей. Перезагрузите страницу.`); paint(); document.dispatchEvent(new CustomEvent('nox:artifacts')); } catch (er) { msg('импорт отклонён: ' + er.message); } });
}
export { toastUndo };
