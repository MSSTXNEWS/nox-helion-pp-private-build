/* <nox-consent> · подтверждение опасных действий (канон §2.6: деньги / удаление / рассылка / ключи — только Создатель).
   Поток: PREVIEW (что именно произойдёт) → CONSENT (явное согласие) → EXECUTE → LOG (журнал в localStorage) → UNDO (если действие обратимо).
   Обёртка над wa-dialog / wa-button / wa-input / wa-checkbox / wa-toast. Фокус по умолчанию на «Отмена».
   API:  const r = await NoxConsent.ask({ category:'delete', title, preview:'…', execute: async () => {...}, undo: async () => {...} });
         r = { confirmed, executed, error?, receipt? }.  Если execute не передан — только решение (confirmed).
   Нет выдуманных квитанций: receipt есть только то, что вернул execute(). */
import '../../vendor/webawesome/components/dialog/dialog.js';
import '../../vendor/webawesome/components/button/button.js';
import '../../vendor/webawesome/components/checkbox/checkbox.js';
import '../../vendor/webawesome/components/input/input.js';
import '../../vendor/webawesome/components/toast/toast.js';
import '../../vendor/webawesome/components/toast-item/toast-item.js';
const CATS = {
  money:     { label: 'ДЕНЬГИ',    word: 'ОПЛАТИТЬ', warn: 'Списание денег. Отменить может быть нельзя.' },
  delete:    { label: 'УДАЛЕНИЕ',  word: 'УДАЛИТЬ',  warn: 'Данные будут удалены.' },
  broadcast: { label: 'РАССЫЛКА',  word: 'ОТПРАВИТЬ', warn: 'Сообщения уйдут другим людям. Вернуть нельзя.' },
  keys:      { label: 'КЛЮЧИ',     word: 'ПОДТВЕРДИТЬ', warn: 'Доступ/ключи/секреты. Только Создатель.' },
  other:     { label: 'ДЕЙСТВИЕ',  word: '', warn: '' }
};
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const J = 'nox.journal';
function logJournal(rec) { try { const a = JSON.parse(localStorage.getItem(J) || '[]'); a.push(rec); localStorage.setItem(J, JSON.stringify(a.slice(-200))); } catch { /* журнал недоступен */ } }

export class NoxConsent extends HTMLElement {
  #r; #dlg; #resolve; #opts; #busy = false;
  connectedCallback() {
    if (this.#r) return; this.#r = this.attachShadow({ mode: 'open' });
    this.#r.innerHTML = `<style>
      :host{display:contents} .cat{font:700 11px var(--nox-font-mono,monospace);letter-spacing:.1em;color:var(--nox-warn)}
      .pre{background:var(--nox-bg);border:var(--nox-edge);border-radius:var(--nox-radius);padding:12px;white-space:pre-wrap;font:13px/1.45 var(--nox-font-mono,monospace);max-height:30vh;overflow:auto;margin:10px 0}
      .warn{color:var(--nox-text-dim)} .err{color:var(--nox-bad);margin-top:8px} .row{display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap}
      wa-input{margin-top:10px}</style>
      <wa-dialog id="d" label="Подтверждение" light-dismiss>
        <div class="cat" id="cat"></div><div id="ttl" style="font:600 16px var(--nox-font-head);margin:6px 0"></div>
        <div class="warn" id="warn"></div><div class="pre" id="pre"></div>
        <wa-checkbox id="ack">Я понимаю, что произойдёт, и разрешаю</wa-checkbox>
        <wa-input id="word" size="s" autocomplete="off" spellcheck="false" hidden></wa-input>
        <div class="err" id="err" role="alert"></div>
        <div slot="footer" class="row"><wa-button id="no" autofocus>Отмена</wa-button><wa-button id="go" variant="danger" disabled>Подтвердить</wa-button></div>
      </wa-dialog>`;
    const $ = (i) => this.#r.getElementById(i); this.#dlg = $('d');
    const check = () => { $('go').disabled = this.#busy || !$('ack').checked || (!$('word').hidden && $('word').value.trim().toUpperCase() !== this.#opts.word); };
    $('ack').addEventListener('change', check); $('word').addEventListener('input', check);
    $('no').addEventListener('click', () => this.#finish({ confirmed: false, executed: false }));
    $('go').addEventListener('click', () => this.#confirm());
    this.#dlg.addEventListener('wa-hide', (e) => { if (e.target === this.#dlg && this.#resolve && !this.#busy) this.#finish({ confirmed: false, executed: false }); });
  }
  /** показать PREVIEW → CONSENT; вернуть решение (и результат execute, если передан) */
  request(o) {
    this.connectedCallback(); const c = CATS[o.category] || CATS.other; const $ = (i) => this.#r.getElementById(i);
    this.#opts = { ...o, word: (o.word || c.word || '').toUpperCase(), cat: o.category || 'other' };
    $('cat').textContent = c.label; $('ttl').textContent = o.title || 'Подтвердить действие'; $('warn').textContent = o.warn || c.warn;
    $('pre').textContent = o.preview || '(предпросмотр не передан — действие нельзя подтвердить вслепую)'; $('err').textContent = '';
    $('ack').checked = false; const needWord = !!this.#opts.word && o.category !== 'other'; const w = $('word'); w.hidden = !needWord; w.value = '';
    if (needWord) w.label = `Введите «${this.#opts.word}» для подтверждения`;
    $('go').textContent = o.confirmLabel || 'Подтвердить'; $('go').disabled = true; $('go').loading = false;
    // нет предпросмотра — подтверждать нечего
    if (!o.preview) $('ack').disabled = true; else $('ack').disabled = false;
    this.#dlg.open = true; return new Promise((res) => { this.#resolve = res; });
  }
  async #confirm() {
    const $ = (i) => this.#r.getElementById(i), o = this.#opts; let out = { confirmed: true, executed: false };
    if (o.execute) {
      this.#busy = true; $('go').loading = true; $('go').disabled = true; $('no').disabled = true;
      try { const receipt = await o.execute(); out = { confirmed: true, executed: true, receipt };
        logJournal({ ts: Date.now(), cat: o.cat, title: o.title, ok: true, receipt: receipt ?? null }); }
      catch (e) { this.#busy = false; $('go').loading = false; $('no').disabled = false; $('go').disabled = false;
        $('err').textContent = 'Не выполнено: ' + (e && e.message ? e.message : e); logJournal({ ts: Date.now(), cat: o.cat, title: o.title, ok: false, error: String(e && e.message || e) }); return; }
      this.#busy = false;
    } else logJournal({ ts: Date.now(), cat: o.cat, title: o.title, ok: true, decision: 'confirmed' });
    this.#finish(out);
    if (out.executed && o.undo) NoxConsent.toastUndo(o.title, o.undo);
  }
  #finish(res) { const r = this.#resolve; this.#resolve = null; this.#dlg.open = false; r?.(res); }
  static #inst;
  static ask(o) { if (!NoxConsent.#inst) { NoxConsent.#inst = document.createElement('nox-consent'); document.body.append(NoxConsent.#inst); } return NoxConsent.#inst.request(o); }
  static async toastUndo(title, undo) {
    let t = document.querySelector('wa-toast#nox-toast'); if (!t) { t = document.createElement('wa-toast'); t.id = 'nox-toast'; t.placement = 'bottom-center'; document.body.append(t); await customElements.whenDefined('wa-toast'); }
    const it = await t.create(`<span>${esc(title)}: выполнено</span> <wa-button size="s" appearance="plain" id="u">Отменить</wa-button>`, { variant: 'success', duration: 10000 }).catch(() => null);
    it?.querySelector('#u')?.addEventListener('click', async () => { try { await undo(); logJournal({ ts: Date.now(), title, undone: true }); it.hide?.(); } catch (e) { alert('Не удалось отменить: ' + (e.message || e)); } });
  }
}
customElements.define('nox-consent', NoxConsent);
