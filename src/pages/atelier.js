/* Ателье (графика): генератор на S2/ПК — отправка отключена честно; поля промпта работают локально. */
import { sourceCard, holdCard } from './real-kit.js';
export const build = () => [
  sourceCard('g', 'Генератор графики', '/v7/graphics/status', { note: 'Мастер-промпт, позитив/негатив/общий. Отправка: POST /v7/graphics/submit → NOX_IMG; генератор на S2/ПК, на S1 его нет — кнопка отключена, пока сервер не ответит LIVE.' }),
  `<section class="panel"><h2 class="nx-il-font-size-16px">Промпт (3 поля, локально)</h2>
    <wa-textarea label="Позитивный" rows="2" resize="auto" id="pos"></wa-textarea>
    <wa-textarea label="Негативный" rows="2" resize="auto" id="neg"></wa-textarea>
    <wa-textarea label="Общий (мастер)" rows="2" resize="auto" id="gen"></wa-textarea>
    <p class="dim nx-il-margin-8px-0-0">Текст хранится только в этой вкладке, на сервер не уходит.</p>
    <p class="nx-il-margin-top-10px"><wa-button disabled>Отправить</wa-button> <span class="dim">HOLD: генератор недоступен на S1</span></p></section>`,
  holdCard('Варианты 2–3 и история', 'вариантов и истории нет: отправка не работает (см. карточку генератора)'),
];
