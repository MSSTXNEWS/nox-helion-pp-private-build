/* NOX · P5: стили второго окна чата и a11y-добивка. Подключается из p1fix.js. */
const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('../p5.css', import.meta.url).href; document.head.append(l);
import('./a11y.js').catch((e) => console.warn('p5 a11y', e));
