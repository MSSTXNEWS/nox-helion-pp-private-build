/* <nox-owner-queue> · DSN-073: «Решения владельца» — читает реальную очередь действий NOX (/v7/state/act_queue).
   Только просмотр: принять/отклонить здесь нельзя (запись — вне дизайна). Статус берётся из api.classify:
   HOLD/OFFLINE/FAIL показываются как есть, список рисуется только из полученных данных. Ничего не выдумывается. */
import { poll, STATUS } from '../api.js';
import './nox-state.js';

const ENDPOINT = '/v7/state/act_queue';

/** массив элементов очереди из тела ответа; формы ответа заранее не известны — берём первый найденный массив */
export function queueItems(data) {
  if (!data || typeof data !== 'object') return null;
  const cands = [data, data.data, data.data?.items, data.items, data.queue, data.data?.queue];
  for (const c of cands) if (Array.isArray(c)) return c;
  return null;
}
/** подпись элемента: первое непустое текстовое поле либо «элемент без текста» */
export function itemLabel(it) {
  if (typeof it === 'string') return it;
  if (!it || typeof it !== 'object') return 'элемент без текста';
  for (const k of ['title', 'text', 'summary', 'name', 'question', 'action', 'id']) if (typeof it[k] === 'string' && it[k].trim()) return it[k].trim();
  return 'элемент без текста';
}

export class NoxOwnerQueue extends HTMLElement {
  #stop = null; #list = null; #note = null; #st = null;

  connectedCallback() {
    if (this.#list) return;
    this.innerHTML = `
      <wa-card appearance="outlined" class="oq-card">
        <div slot="header"><b id="oq-h">Решения владельца</b></div>
        <div class="oq-src"><nox-state id="oq-st" status="NA" label="Очередь" source="${ENDPOINT}"></nox-state></div>
        <ol class="oq-list" aria-labelledby="oq-h" aria-live="polite"></ol>
        <p class="oq-note">Только просмотр. Ответ на решение дают вне этого экрана.</p>
      </wa-card>`;
    this.#list = this.querySelector('.oq-list');
    this.#note = this.querySelector('.oq-note');
    this.#st = this.querySelector('#oq-st');
    this.#stop = poll(ENDPOINT, (r) => this.#apply(r), 30000);
  }

  disconnectedCallback() { this.#stop?.(); this.#stop = null; this.#list = null; }

  #apply(r) {
    this.#st.apply(r.cls);
    this.#list.replaceChildren();
    if (r.cls.status !== STATUS.LIVE) { this.#note.textContent = r.cls.reason || 'нет данных'; return; }
    const items = queueItems(r.data);
    if (!items) { this.#note.textContent = 'ответ получен, но массив решений в нём не найден'; return; }
    if (!items.length) { this.#note.textContent = 'очередь пуста: решений от NOX сейчас нет'; return; }
    this.#note.textContent = `решений: ${items.length}`;
    for (const it of items.slice(0, 50)) {
      const li = document.createElement('li');
      li.className = 'oq-item';
      li.textContent = itemLabel(it);
      this.#list.append(li);
    }
  }
}
if (!customElements.get('nox-owner-queue')) customElements.define('nox-owner-queue', NoxOwnerQueue);
