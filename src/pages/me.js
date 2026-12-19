/* Я / Устройство: атлас, фаза, настроение с сервера; TRAITS — HOLD до подключения папки. */
import { sourceCard, holdCard } from './real-kit.js';
export const build = () => [
  sourceCard('a', 'Атлас (self_atlas)', '/v7/state/self_atlas'),
  sourceCard('p', 'Фаза', '/v7/state/phase'),
  sourceCard('m', 'Настроение', '/v7/state/mood_ui'),
  sourceCard('t', 'TRAITS', '/api/traits', { note: 'Папки TRAITS нет → HOLD, точка подключения NoxTraitsPanel.mount (vendor/v7/traits).' }),
];
