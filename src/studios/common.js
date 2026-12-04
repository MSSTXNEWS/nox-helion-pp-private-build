/* NOX · СТУДИИ: общее. Реестр движков (версии «сверить» с npm на 2026-12-05), честный вызов НОКС, изолированная локальная БД, помощники.
   Правило: ничего не имитируется. Нет бэкенда/модели/лицензии → статус HOLD с причиной; решение по платным/GPL/нестандартным лицензиям — за владельцем. */
import Dexie from '../../vendor/dexie/dexie.mjs';
import { streamTurn } from '../api.js';
export { esc, fmtBytes, REDUCE, uid } from '../lib/db.js';

/* Отдельная БД, чтобы не трогать схему nox-local (её правят другие ветки). */
export const sdb = new Dexie('nox-studios');
sdb.version(1).stores({ legal: 'id, ts', designs: 'id, updatedAt', jobs: 'id, studio, ts', glossary: 'id, ts' });
sdb.version(2).stores({ legal: 'id, ts', designs: 'id, updatedAt', jobs: 'id, studio, ts', glossary: 'id, ts', chat: 'id, studio, ts', cards: 'id, studio, ts' });

/* Движки. state: LIVE — вшито в vendor/ и работает; HOLD — не подключено (причина); decision — решение владельца. */
export const ENGINES = {
  writer: [
    { n: 'Tiptap', v: '3.x (vendor) · npm latest 3.35.1', lic: 'MIT', st: 'LIVE', note: 'ядро редактора; StarterKit, TaskList, Highlight, Placeholder' },
    { n: 'Turndown', v: 'vendor', lic: 'MIT', st: 'LIVE', note: 'экспорт HTML → Markdown' }
  ],
  designer: [
    { n: 'Fabric.js', v: '7.4.0', lic: 'MIT', st: 'LIVE', note: 'холст, объекты, слои, экспорт PNG/SVG/JSON' },
    { n: 'tldraw', v: '5.7.0', lic: 'LICENSE.md (не MIT: watermark/коммерческая лицензия)', st: 'HOLD', note: 'не подключён', decision: 'Решение владельца: нужна ли коммерческая лицензия tldraw. Пока вместо него Fabric (MIT) и Excalidraw (MIT, раздел «Холст схем»).' }
  ],
  legal: [
    { n: 'MiniSearch', v: '7.2.0', lic: 'MIT', st: 'LIVE', note: 'полнотекстовый поиск по загруженным источникам' },
    { n: 'docxtemplater', v: '3.71.1', lic: 'MIT (ядро)', st: 'LIVE', note: 'сборка .docx из шаблона с полями' },
    { n: 'PizZip', v: '3.3.0', lic: 'MIT или GPL-3.0 (выбран MIT)', st: 'LIVE', note: 'zip-слой docxtemplater', decision: 'Платные модули docxtemplater (image/html/styling) НЕ подключены — решение владельца, нужны ли.' },
    { n: 'PDF.js', v: '6.5.438', lic: 'Apache-2.0', st: 'LIVE', note: 'текст из PDF-источников' }
  ],
  photo: [
    { n: 'Cropper.js', v: '2.3.1', lic: 'MIT', st: 'LIVE', note: 'кадрирование, поворот, пропорции' },
    { n: 'MODNet (удаление фона)', v: '—', lic: 'веса и рантайм не вшиты', st: 'HOLD', note: 'нужны ONNX-рантайм + веса модели (десятки МБ)', decision: 'Решение владельца: какие веса/рантайм и лицензия (MODNet — отдельный репозиторий весов; @imgly/background-removal — нестандартная лицензия). Без решения кнопка отключена.' }
  ],
  video: [
    { n: 'Mediabunny', v: '1.66.5', lic: 'MPL-2.0', st: 'LIVE', note: 'чтение/перекодирование через WebCodecs: обрезка, сжатие', decision: 'MPL-2.0: файловый copyleft (файлы библиотеки без изменений — допустимо). Подтвердить владельцу.' },
    { n: 'WebCodecs', v: 'API браузера', lic: '—', st: 'LIVE', note: 'нужен Chromium/Edge/Safari 16.4+; иначе честный FAIL' }
  ],
  music: [
    { n: 'WaveSurfer.js', v: '8.1 (vendor)', lic: 'BSD-3-Clause', st: 'LIVE', note: 'волна, регионы, спектрограмма; вырезка в WAV' },
    { n: 'ACE-Step', v: '—', lic: 'сверить', st: 'HOLD', note: 'генерация музыки — серверная модель (GPU), на сервере не подключена', decision: 'Решение владельца: ставить ACE-Step на сервер (ресурс GPU, лицензия весов).' }
  ],
  translator: [
    { n: 'PDF.js', v: '6.5.438', lic: 'Apache-2.0', st: 'LIVE', note: 'текстовый слой PDF' },
    { n: 'Tesseract.js', v: '7 (vendor)', lic: 'Apache-2.0', st: 'LIVE', note: 'OCR rus+eng офлайн для сканов' },
    { n: 'Перевод (НОКС)', v: '/api/turn', lic: '—', st: 'HOLD', note: 'работает, только когда мозг НОКС доступен; иначе абзацы остаются не переведёнными' }
  ]
};

export const dl = (name, data, type = 'application/octet-stream') => {
  const b = data instanceof Blob ? data : new Blob([data], { type });
  const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = name; document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
};
export const safeName = (s, d = 'файл') => (String(s || '').replace(/[^\p{L}\p{N}_-]+/gu, '_').replace(/^_+|_+$/g, '') || d).slice(0, 60);

/** Честный вызов НОКС. Возвращает {ok:true,text} либо {ok:false,state:'HOLD'|'OFFLINE',reason}. Ничего не подставляется. */
export async function askBrain({ cid, prompt, signal, onDelta }) {
  let acc = '';
  try {
    await streamTurn({ cid, message: prompt, mode: 'auto', signal, onDelta: (t) => { acc += t; onDelta?.(acc); } });
    return acc.trim() ? { ok: true, text: acc } : { ok: false, state: 'OFFLINE', reason: 'НОКС вернул пустой ответ' };
  } catch (er) {
    if (er.name === 'AbortError') return { ok: false, state: 'ABORT', reason: 'остановлено' };
    return { ok: false, state: [404, 405, 501, 503].includes(er.http) ? 'HOLD' : 'OFFLINE', reason: er.message || 'нет связи с НОКС' };
  }
}

/** Блок «движки и лицензии» (раскрывающийся) — виден в каждой студии. */
export function enginesHtml(id) {
  const rows = ENGINES[id] || [];
  return `<details class="st-eng"><summary>Движки и лицензии · ${rows.length}</summary><table class="st-tbl"><caption class="sr-only">Движки студии</caption><thead><tr><th scope="col">Движок</th><th scope="col">Версия</th><th scope="col">Лицензия</th><th scope="col">Статус</th></tr></thead><tbody>${rows.map((r) => `<tr><th scope="row">${esc(r.n)}</th><td>${esc(r.v)}</td><td>${esc(r.lic)}</td><td><b class="st-pill" data-st="${r.st}">${r.st}</b></td></tr>${r.note || r.decision ? `<tr class="st-sub"><td colspan="4">${esc(r.note || '')}${r.decision ? ` <span class="st-owner">РЕШЕНИЕ ВЛАДЕЛЬЦА: ${esc(r.decision)}</span>` : ''}</td></tr>` : ''}`).join('')}</tbody></table></details>`;
}
function esc(s) { return String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])); }

/** Предложение НОКС: карточка «принять / отклонить» (текст меняется только по согласию). */
export function suggestionCard(host, title) {
  const c = document.createElement('div'); c.className = 'st-sug'; c.innerHTML = `<div class="dim mono">${esc(title)}</div><div class="st-sug-out" aria-live="polite"><span class="dim">…</span></div><div class="st-sug-act"></div>`;
  host.prepend(c); return { card: c, out: c.querySelector('.st-sug-out'), act: c.querySelector('.st-sug-act') };
}
export const stateHtml = (st, reason, source) => `<nox-state status="${st}" reason="${esc(reason)}" source="${esc(source || '')}" compact></nox-state>`;
export const fmtTime = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
