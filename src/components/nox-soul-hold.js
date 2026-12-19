/* <nox-soul-hold> · DSN-076: панель «Душа» и визуализация суперконтекста / 100k-коры.
   Статус карточки — HOLD: источника данных для визуализации в проекте нет, владелец не выбрал формат.
   Поэтому компонент НЕ рисует ни графиков, ни чисел: показывает честную причину и ссылку на карточку.
   Когда источник появится, сюда подключается nox-state с src= (api.classify), без изменения разметки. */
import './nox-state.js';

export class NoxSoulHold extends HTMLElement {
  connectedCallback() {
    if (this.dataset.ready) return;
    this.dataset.ready = '1';
    this.innerHTML = `
      <wa-card appearance="outlined" class="soul-card">
        <div slot="header"><b>Душа</b></div>
        <nox-state status="HOLD" label="Суперконтекст" source="DSN-076"
          reason="визуализация суперконтекста и 100k-коры ждёт решения владельца и источника данных; график не показан"></nox-state>
        <p class="soul-note">Здесь будет состояние памяти души. Пока данных нет — значений не показано.</p>
      </wa-card>`;
  }
}
if (!customElements.get('nox-soul-hold')) customElements.define('nox-soul-hold', NoxSoulHold);
