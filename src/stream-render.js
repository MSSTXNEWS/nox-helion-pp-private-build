/* NOX · РЕЗОНАНС — инкрементальный рендер потока (redesign round 2).
   Проблема раунда 1: на каждый кадр delta вся ответная разметка пересобиралась (marked + DOMPurify + cardify) — O(n²), плюс незакрытый ```
   превращал хвост в «диаграмму/график» на лету → мерцание.
   Решение: текст режется на верхнеуровневые чанки по пустым строкам ВНЕ ограждений кода. Завершённые чанки «замораживаются»: рендерятся ОДИН раз
   и дальше не трогаются (DOM-узлы живут, ничего не мигает). Перерисовывается только хвост — последний, ещё растущий чанк.
   Незакрытое ограждение ```lang показывается как «строящийся блок» (сырой текст, без mermaid/echarts/hljs) до закрытия.
   Канонический результат даёт cardify() по полному тексту после done — модель блоков совпадает (проверяется тестами tests/cardify.test.js).
   Контракт не меняется: вход — накопленный текст ответа (m.content). */
import { createCardifier, needsLookahead } from './cards.js';
import { icon } from './icons.js';

const FENCE = /^ {0,3}(`{3,}|~{3,})\s*([\w+#.-]*)/;
const LISTM = /^\s*([-*+]|\d+[.)])\s+/;

/** текст → { chunks:[{text}], open:{lang,text}|null } ; open — незакрытое ограждение в конце */
export function splitChunks(text) {
  const lines = text.split('\n'); const raw = []; let cur = []; let fence = null;
  const flush = () => { if (cur.length) { raw.push(cur.join('\n')); cur = []; } };
  for (let i = 0; i < lines.length; i++) {
    const ln = lines[i];
    if (fence) { cur.push(ln); const m = ln.match(/^ {0,3}(`{3,}|~{3,})\s*$/); if (m && m[1][0] === fence.ch && m[1].length >= fence.n) fence = null; continue; }
    const m = ln.match(FENCE);
    if (m) { fence = { ch: m[1][0], n: m[1].length, lang: (m[2] || '').toLowerCase() }; cur.push(ln); cur.__fenceStart = cur.length - 1; cur.__lang = fence.lang; continue; }
    if (!ln.trim()) { flush(); continue; }
    cur.push(ln);
  }
  let open = null;
  if (fence) {   // хвост — незакрытое ограждение: отделяем его от текста перед ним
    const fs = cur.__fenceStart; const before = cur.slice(0, fs); open = { lang: cur.__lang || '', text: cur.slice(fs + 1).join('\n') };
    cur = before;
  }
  flush();
  // склейка «мягких» границ: продолжение списка / цитаты не должно рваться на два чанка
  const chunks = [];
  for (const t of raw) {
    const prev = chunks[chunks.length - 1]; const head = t.split('\n', 1)[0];
    if (prev) {
      const pf = prev.text.split('\n', 1)[0];
      const listCont = LISTM.test(pf) && (LISTM.test(head) || /^( {2,}|\t)\S/.test(head));
      const quoteCont = /^\s*>/.test(pf) && /^\s*>/.test(head);
      if (listCont || quoteCont) { prev.text += '\n\n' + t; continue; }
    }
    chunks.push({ text: t });
  }
  return { chunks, open };
}

const pendingLabel = (lang) => (lang === 'mermaid' ? 'Диаграмма строится…' : (lang === 'echarts' || lang === 'chart') ? 'График строится…' : (lang ? lang : 'код') + ' · пишется…');
function pendingBlock(open) {
  const b = document.createElement('section'); b.className = 'cb cb-code cb-pending'; b.dataset.type = 'code'; b.dataset.pending = '1'; b.dataset.lang = open.lang;
  b.innerHTML = `<header class="cb-h"><span class="cb-i" aria-hidden="true">${icon(open.lang === 'mermaid' ? 'topology-star-ring-3' : (open.lang === 'echarts' || open.lang === 'chart') ? 'chart-line' : 'terminal', 15)}</span><span class="cb-l"></span><span class="cb-x"><i class="cb-pulse" aria-hidden="true"></i></span></header><pre><code></code></pre>`;
  b.querySelector('.cb-l').textContent = pendingLabel(open.lang); b.querySelector('code').textContent = open.text;
  return b;
}

export class StreamRenderer {
  /** body — контейнер .card-b; md(text) → санитизированный HTML (marked+DOMPurify) */
  constructor(body, md) { this.body = body; this.md = md; this.reset(); }
  reset() {
    this.text = ''; this.F = 0; this.cf = createCardifier({ streaming: true }); this.stat = { frozen: 0, renders: 0, tailRenders: 0, chars: 0 };
    this.frozenEl = document.createElement('div'); this.frozenEl.className = 'cb-frozen'; this.tailEl = document.createElement('div'); this.tailEl.className = 'cb-tail';
    this.body.replaceChildren(this.frozenEl, this.tailEl); this.tailModel = { title: '', blocks: [] };
  }
  #nodes(mdText) { const t = document.createElement('div'); t.innerHTML = this.md(mdText); this.stat.renders++; this.stat.chars += mdText.length; return [...t.children]; }
  /** обновить накопленным текстом; возвращает модель {title, blocks} (замороженная часть + хвост) */
  update(text) {
    if (text === this.text) return this.model();
    if (!text.startsWith(this.text.slice(0, Math.max(0, this.text.length - 40)))) { const keep = this.body; this.reset(); this.body = keep; }   // текст «перескочил» (не append) — начать заново
    this.text = text;
    const { chunks, open } = splitChunks(text); const n = chunks.length + (open ? 1 : 0);
    // 1) заморозка завершённых чанков (подряд, начиная с F). Последний чанк ещё растёт — его не трогаем.
    let K = this.F;
    while (K < chunks.length && K < n - 1) {
      if (needsLookahead(chunks[K].text)) {                      // фото ждёт подпись, заголовок «Источники» — список
        const nx = K + 1; const nextComplete = nx < n - 1 || (nx === chunks.length && !!open);   // следом завершённый чанк либо открытый код (подписи не будет)
        if (!nextComplete) break;
      }
      K++;
    }
    if (K > this.F) {
      const nodes = this.#nodes(chunks.slice(this.F, K).map((c) => c.text).join('\n\n'));
      this.cf.add(nodes); this.frozenEl.append(this.cf.frag); this.stat.frozen += K - this.F; this.F = K;
    }
    // 2) хвост: растущий чанк + незакрытое ограждение (перерисовывается каждый кадр, но он мал)
    const tailText = chunks.slice(this.F).map((c) => c.text).join('\n\n'); const tcf = createCardifier({ streaming: true, first: this.F === 0 });
    if (tailText) tcf.add(this.#nodes(tailText));
    this.stat.tailRenders++;
    const frag = tcf.frag; if (open) frag.append(pendingBlock(open));
    this.tailEl.replaceChildren(frag); this.tailModel = tcf.model;
    return this.model();
  }
  model() {
    const f = this.cf.model, t = this.tailModel;
    return { title: f.title || (!f.blocks.length ? t.title : ''), blocks: [...f.blocks, ...t.blocks], open: !!this.tailEl.querySelector('.cb-pending') };
  }
}
