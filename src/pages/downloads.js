/* Загрузки: файлов и sha-квитанций на S1 нет — честный HOLD. */
import { holdCard, S2 } from './real-kit.js';
export const build = () => [
  holdCard('Загрузки (карточки файлов + sha-квитанции)', S2, 'Старая страница: <a href="downloads.html" target="_blank" rel="noopener">downloads.html</a> (прямая ссылка остаётся)'),
];
