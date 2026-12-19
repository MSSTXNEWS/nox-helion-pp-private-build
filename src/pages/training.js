/* Обучение: итоги ночи — только если SLP отдаёт sleep_cycle; обучение на паузе. */
import { sourceCard } from './real-kit.js';
export const build = () => [
  sourceCard('m', 'Итоги ночи (morning_report)', '/api/nox/morning', { note: 'Обучение на паузе — честно: данные покажутся, только если SLP sleep_cycle их отдаёт.' }),
  sourceCard('e', 'Оценка (eval_top)', '/v7/state/eval_top'),
];
