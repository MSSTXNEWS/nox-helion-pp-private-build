/* <nox-notes> · DSN-024 (+DSN-009): карточка «Заметки» — первая в колонке «Виджеты» (канон HYP-043, W5).
   Хранение: только localStorage (ключ nox.widget.notes.v1). Серверного API заметок в проекте нет —
   поэтому без localStorage карточка ЧЕСТНО показывает «не сохранится», а не делает вид, что сохранила.
   Синхронизация между вкладками — событие storage. Очистка — двойным нажатием (без confirm()). */
const KEY = 'nox.widget.notes.v1';
const MAX = 4000;
const DEBOUNCE = 300;
const ARM_MS = 4000;

function read() {
  try { const v = localStorage.getItem(KEY); return { ok: true, text: typeof v === 'string' ? v : '' }; }
  catch { return { ok: false, text: '' }; }
}
function write(text) {
  try { localStorage.setItem(KEY, text); return true; } catch { return false; }
}

export class NoxNotes extends HTMLElement {
  #ta = null; #cnt = null; #st = null; #clr = null; #timer = 0; #armT = 0; #onStorage = null; #ok = true;

  connectedCallback() {
    if (this.#ta) return;
    this.innerHTML = `
      <wa-card appearance="outlined" class="notes-card">
        <div slot="header"><b id="nn-title">Заметки</b></div>
        <label class="sr-only" for="nn-ta">Текст заметок</label>
        <textarea id="nn-ta" class="notes-ta" rows="6" maxlength="${MAX}" aria-describedby="nn-st nn-cnt"
          placeholder="Запишите мысль — она сохранится в этом браузере"></textarea>
        <div class="notes-row">
          <span id="nn-cnt" class="notes-cnt" aria-live="off"></span>
          <span id="nn-st" class="notes-st" role="status" aria-live="polite"></span>
          <button type="button" id="nn-clr" class="notes-clr">Очистить</button>
        </div>
      </wa-card>`;
    this.#ta = this.querySelector('#nn-ta');
    this.#cnt = this.querySelector('#nn-cnt');
    this.#st = this.querySelector('#nn-st');
    this.#clr = this.querySelector('#nn-clr');

    const r = read();
    this.#ok = r.ok;
    this.#ta.value = r.text;
    this.#count();
    if (!r.ok) { this.#ta.disabled = true; this.#say('не сохранится: хранилище браузера недоступно', 'bad'); }
    else this.#say(r.text ? 'загружено из этого браузера' : 'пусто', '');

    this.#ta.addEventListener('input', () => { this.#count(); this.#queue(); });
    this.#clr.addEventListener('click', () => this.#clear());
    this.#clr.addEventListener('blur', () => this.#disarm());
    this.#onStorage = (e) => {
      if (e.key !== KEY || e.storageArea !== localStorage) return;
      if (document.activeElement === this.#ta) return;   // не перезаписываем набор
      this.#ta.value = e.newValue ?? '';
      this.#count();
      this.#say('обновлено из другой вкладки', '');
    };
    window.addEventListener('storage', this.#onStorage);
  }

  disconnectedCallback() {
    if (this.#onStorage) window.removeEventListener('storage', this.#onStorage);
    clearTimeout(this.#timer); clearTimeout(this.#armT);
    if (this.#ok && this.#ta) this.#flush();   // уходя — дописать последнее
    this.#ta = null;
  }

  #count() { this.#cnt.textContent = `${this.#ta.value.length} / ${MAX}`; }

  #queue() {
    if (!this.#ok) return;
    this.#say('сохраняю…', '');
    clearTimeout(this.#timer);
    this.#timer = setTimeout(() => this.#flush(), DEBOUNCE);
  }

  #flush() {
    clearTimeout(this.#timer);
    if (!this.#ta) return;
    const ok = write(this.#ta.value);
    this.#say(ok ? 'сохранено в этом браузере' : 'не сохранено: нет места или запись запрещена', ok ? '' : 'bad');
  }

  #clear() {
    if (!this.#ta) return;
    if (!this.#clr.classList.contains('arm')) {
      this.#clr.classList.add('arm');
      this.#clr.textContent = 'Нажмите ещё раз';
      this.#say('очистка: подтвердите вторым нажатием', '');
      clearTimeout(this.#armT);
      this.#armT = setTimeout(() => this.#disarm(), ARM_MS);
      return;
    }
    this.#disarm();
    this.#ta.value = '';
    this.#count();
    clearTimeout(this.#timer);
    const ok = write('');
    this.#say(ok ? 'очищено' : 'очищено на экране, но не сохранено', ok ? '' : 'bad');
    this.#ta.focus();
  }

  #disarm() {
    clearTimeout(this.#armT);
    if (!this.#clr) return;
    this.#clr.classList.remove('arm');
    this.#clr.textContent = 'Очистить';
  }

  #say(text, tone) {
    if (!this.#st) return;
    this.#st.textContent = text;
    this.#st.dataset.tone = tone;
  }
}

if (!customElements.get('nox-notes')) customElements.define('nox-notes', NoxNotes);
