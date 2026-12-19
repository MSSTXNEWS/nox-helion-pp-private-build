/* Статус NOX: здоровье, настроение, присутствие — каждая карточка со своим источником. */
import { sourceCard } from './real-kit.js';
export const build = () => [
  sourceCard('h', 'Здоровье (/v7/health)', '/v7/health'),
  sourceCard('m', 'Настроение', '/v7/state/mood_ui'),
  sourceCard('p', 'Присутствие', '/presence/state'),
];
