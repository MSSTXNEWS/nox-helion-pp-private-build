/* Главная: сцена — герой; поверх только честная полоса статусов. Ничего не выдумываем: нет данных → н/д. */
import { getWorld, WORLDS, getMood } from '../worlds.js';
export function mount(el) {
  const w = WORLDS.find((x) => x.id === getWorld());
  el.innerHTML = `<div class="home"><div class="home-strip" aria-label="Состояние">
    <span class="chip">Мир <b>${w.name}</b></span>
    <span class="chip">Тело <nox-state id="hBody" src="/v7/health" every="20000" compact></nox-state></span>
    <span class="chip">Настроение <b id="hMood">н/д</b></span>
    <span class="chip dim">Ctrl+K — поиск · солнце — главная</span></div></div>`;
  const on = (e) => { const d = e.detail?.data?.data; el.querySelector('#hMood').textContent = d && (d.label || d.mood) ? (d.label || d.mood) : 'н/д'; };
  document.addEventListener('nox:mood', on); if (window.__noxMood) on({ detail: window.__noxMood });
  return () => document.removeEventListener('nox:mood', on);
}
