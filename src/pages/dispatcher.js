/* Диспетчер: службы и апстримы — только с сервера. */
import { sourceCard } from './real-kit.js';
export const build = () => [
  sourceCard('d', 'Службы (DSP)', '/v7/state/dsp_state', { note: 'Таблица служб по телеметрии сервера; граф Cytoscape строится только от этих данных.' }),
  sourceCard('h', 'Апстримы', '/v7/health'),
];
