/* Память: факты только из POST /memory/api (op: list); провенанс требует install_hook. */
import { sourceCard, holdCard } from './real-kit.js';
export const build = () => [
  sourceCard('f', 'Факты памяти', '/memory/api', { method: 'POST', body: { op: 'list' }, note: 'Список фактов с сервера; ничего не кэшируется как «факт».' }),
  holdCard('Провенанс «откуда я это знаю»', 'MEM provenance.install_hook не установлен — колонка provenance не заполняется'),
];
