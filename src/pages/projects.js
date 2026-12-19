/* Проекты: список проектов на S1 не отдаётся — HOLD. */
import { holdCard, S2 } from './real-kit.js';
export const build = () => [
  holdCard('Проекты', S2, 'Старая страница: <a href="projects.html" target="_blank" rel="noopener">projects.html</a> (прямая ссылка остаётся)'),
];
