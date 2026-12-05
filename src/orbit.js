/* NOX · <nox-orbit> — ОРБИТАЛЬНОЕ МЕНЮ (канон v10 WEB 004: 8 CoreID C01–C08). В центре <nox-sun>; вокруг орбита с 8 узлами-кнопками.
   Приёмка: каждый из восьми открывается клавиатурой (Tab/стрелки, Enter/Space) и указателем; маршрут соответствует выбранному ID; возврат (назад) восстанавливает фокус.
   Состав CoreID — по канону (Восемь подсистем): C01 CONSCIOUSNESS, C02 PERSONA, C03 ATLAS, C04 VOICE, C05 REFLECTION, C06 CORE, C07 NEXUS, C08 FORGE.
   Маршрут узла = существующий экран NOX, ближайший по смыслу (карта ниже; меняется одной строкой). */
import './sun.js';
export const COREIDS = [
  ['C01', 'CONSCIOUSNESS', 'Цель и план', 'brain'], ['C02', 'PERSONA', 'Характер и память', 'life'], ['C03', 'ATLAS', 'Источники', 'atlas'], ['C04', 'VOICE', 'Речь', 'voice'],
  ['C05', 'REFLECTION', 'Проверка', 'consilium'], ['C06', 'CORE', 'Состояние ядра', 'status'], ['C07', 'NEXUS', 'Инструменты', 'tools'], ['C08', 'FORGE', 'Создание', 'code']
];
const KEY = 'nox.orbit.last';
export class NoxOrbit extends HTMLElement {
  connectedCallback() {
    const n = COREIDS.length;
    this.innerHTML = `<div class="orb-stage" role="group" aria-label="Орбитальное меню: восемь CoreID"><i class="orb-ring" aria-hidden="true"></i><i class="orb-ring r2" aria-hidden="true"></i><nox-sun class="orb-sun" size="104" src="/v7/health"></nox-sun>
      ${COREIDS.map(([id, name, hint, route], i) => { const a = (i / n) * 2 * Math.PI - Math.PI / 2; return `<a class="orb-node" href="#/${route}" data-id="${id}" style="--x:${(Math.cos(a) * 50 + 50).toFixed(2)}%;--y:${(Math.sin(a) * 50 + 50).toFixed(2)}%" aria-label="${id} ${name}: ${hint}"><b>${id}</b><span>${name}</span></a>`; }).join('')}<span class="orb-state" aria-live="polite"></span></div>`;
    const sun = this.querySelector('nox-sun'), st = this.querySelector('.orb-state'), paint = () => { const v = sun.getAttribute('state'); st.textContent = v === 'na' ? 'ядро: н/д (нет связи)' : v === 'busy' ? 'ядро: занято' : 'ядро: готово'; st.dataset.s = v; };
    new MutationObserver(paint).observe(sun, { attributes: true, attributeFilter: ['state'] }); paint();
    this.addEventListener('click', (e) => { const a = e.target.closest('.orb-node'); if (a) try { sessionStorage.setItem(KEY, a.dataset.id); } catch { /* */ } });
    this.addEventListener('keydown', (e) => {
      const nodes = [...this.querySelectorAll('.orb-node')], i = nodes.indexOf(document.activeElement); if (i < 0) return;
      const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (d) { e.preventDefault(); nodes[(i + d + nodes.length) % nodes.length].focus(); }
      if (e.key === ' ') { e.preventDefault(); document.activeElement.click(); }
    });
    let last = ''; try { last = sessionStorage.getItem(KEY) || ''; } catch { /* */ }
    if (last) requestAnimationFrame(() => this.querySelector(`.orb-node[data-id="${last}"]`)?.focus({ preventScroll: true })); /* возврат восстанавливает фокус */
  }
}
if (!customElements.get('nox-orbit')) customElements.define('nox-orbit', NoxOrbit);
