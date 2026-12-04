/* РЕЗОНАНС · WOW preview: то же превью, что rezonans_redesign, + aurora (OGL), подсказки (Floating UI), тосты (Notyf), числа (CountUp), салют, AutoAnimate.
   Сборка: node tools/build-preview.mjs wow  → preview/rezonans_wow.html */
import './_wow-pre.js';
import './preview.src.js';
import { decorateEmpty, celebrate, toast, installTips, fxOn } from '../src/wow-fx.js';
installTips();
const feed = document.getElementById('feed');
const seen = new WeakSet(); const scan = () => feed.querySelectorAll('.empty').forEach((e) => { if (!seen.has(e)) { seen.add(e); decorateEmpty(e); } });
new MutationObserver(scan).observe(feed, { childList: true }); scan();
const bar = document.createElement('div'); bar.className = 'wow-demo';
bar.innerHTML = '<button type="button" data-a="c" data-tip="Салют (canvas-confetti)">Салют</button><button type="button" data-a="t" data-tip="Тост (Notyf)">Уведомление</button><button type="button" data-a="f" data-tip="Выключить/включить эффекты">Эффекты</button>';
bar.addEventListener('click', (e) => { const a = e.target.dataset.a; if (a === 'c') celebrate(); else if (a === 't') toast('Готово: уведомление Notyf', 'success'); else if (a === 'f') { const off = fxOn(); localStorage.setItem('nox.wow.fx', off ? '0' : '1'); document.dispatchEvent(new CustomEvent('nox:wow-fx')); toast(off ? 'Эффекты выключены (перезагрузите для возврата)' : 'Эффекты включены (перезагрузите)'); } });
document.body.append(bar);
