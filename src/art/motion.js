/* NOX · адаптер vendor/motion (≤40 строк): плавные появления страниц/карточек/тостов. reduce-motion → ничего не анимируем. */
import { motion } from '../lib/db.js';
import { isReduce } from '../worlds.js';
let M = null; motion().then((m) => { M = m; });
export const reveal = (els, opt = {}) => {
  if (!M || isReduce()) return; const list = [...els].filter((e) => e.isConnected); if (!list.length) return;
  try { M.animate(list, { opacity: [0, 1], transform: ['translateY(10px)', 'translateY(0px)'] }, { duration: .38, delay: M.stagger ? M.stagger(.035, { startDelay: opt.delay || 0 }) : 0, ease: [.2, .7, .2, 1] }); } catch { /* */ }
};
export const slideIn = (el) => { if (!M || isReduce()) return; try { M.animate(el, { opacity: [0, 1], transform: ['translateY(14px) scale(.97)', 'translateY(0px) scale(1)'] }, { duration: .3, ease: [.2, .8, .2, 1] }); } catch { /* */ } };
