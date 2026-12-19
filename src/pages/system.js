/* Система: оценка, атлас и здоровье — только с сервера. */
import { sourceCard } from './real-kit.js';
export const build = () => [
  sourceCard('e', 'Оценка (eval_top)', '/v7/state/eval_top'),
  sourceCard('a', 'Атлас (self_atlas)', '/v7/state/self_atlas'),
  sourceCard('h', 'Здоровье (health)', '/v7/health'),
];
