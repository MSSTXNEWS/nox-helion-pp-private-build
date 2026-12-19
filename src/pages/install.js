/* Установка: версия из health; откат — только через nox-consent, сейчас HOLD. */
import { sourceCard, holdCard, S2 } from './real-kit.js';
export const build = () => [
  sourceCard('v', 'Версия (health)', '/v7/health', { note: 'Версия и sha берутся из ответа сервера.' }),
  holdCard('Установка / откат', S2 + '. Откат пойдёт через <nox-consent> (категория «ключи/удаление»)', 'Старая страница: <a href="install.html" target="_blank" rel="noopener">install.html</a>'),
];
