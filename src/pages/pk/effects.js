/* NOX · каталог эффектов: бюджет и правило на каждый; наклон — готовый Atropos (MIT), предел 6°. */
import Atropos from '../../../vendor/atropos/atropos.min.mjs';
const FX = [['Стекло', 'плашки интерфейса; без размытия фона на приборных страницах', 'Только поверх крупного кадра; текст читается без эффекта.'],
  ['Комета по кромке', 'один оборот за 7 с, только рамка', 'Включается переключателем; стоит при «уменьшить движение».'],
  ['Наклон', 'не больше 6° по каждой оси', 'Только крупные карточки-герои; не на тексте ввода и таблицах; выключен при «уменьшить движение» и ECO.'],
  ['Магнит', 'сдвиг не больше 4 px', 'Только мышь и только кнопки и плитки; стоит при «уменьшить движение».']];
export function mount(host, sig) {
  for (const [id, f] of [['atropos-css', '../../../vendor/atropos/atropos.min.css'], ['pk-css-effects', './effects.css']]) if (!document.getElementById(id)) { const l = document.createElement('link'); l.id = id; l.rel = 'stylesheet'; l.href = new URL(f, import.meta.url).href; document.head.append(l); }
  const sec = document.createElement('section'); sec.className = 'panel pk-fx'; sec.style.marginTop = '14px';
  sec.innerHTML = `<h2 style="font-size:16px">Каталог: бюджет и правило</h2><div class="pk-fx-g"><table><thead><tr><th>Эффект</th><th>Бюджет</th><th>Правило</th></tr></thead><tbody>${FX.map((r) => `<tr>${r.map((c, i) => (i ? `<td>${c}</td>` : `<th scope="row">${c}</th>`)).join('')}</tr>`).join('')}</tbody></table>
    <div class="atropos pk-tilt" role="img" aria-label="Проба наклона до 6 градусов"><div class="atropos-scale"><div class="atropos-rotate"><div class="atropos-inner"><b data-atropos-offset="4">Наклон</b><small data-atropos-offset="2">наведите указатель · до 6°</small></div></div></div></div></div>`;
  host.append(sec);
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.noxQEff === 'eco';
  if (still) { sec.querySelector('small').textContent = 'наклон выключен: «уменьшить движение» или ECO'; return; }
  const a = Atropos({ el: sec.querySelector('.pk-tilt'), rotateXMax: 6, rotateYMax: 6, shadow: false, highlight: true });
  sig.addEventListener('abort', () => a.destroy());
}
