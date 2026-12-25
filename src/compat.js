/* NOX · матрица совместимости world × кнопка(материал) × слой FX × качество. Источник правил: NOX_WEB_MASTER_SPEC_V6 §«Конструктор и совместимость»
   (CHRONOS не допускает liquid-кнопки, SYNAPSE — gear; embers: HELION/FORGE; lensing: HELION; steam: CHRONOS/FORGE; prism: SOMNIUM; signals: SYNAPSE;
   ECO запрещает дорогие слои lensing/prism; максимум один слой). Других правил в ТЗ нет — не выдумываем.
   Названия материалов в нашей оболочке — оформление исполнителя; соответствие кнопкам ТЗ (metal/gear/liquid/glass/plasma/mineral) ниже — тоже его выбор. */
export const BTN_OF_MAT = { obsidian: 'mineral', brass: 'gear', pearl: 'liquid', titanium: 'metal', glass: 'glass', ember: 'plasma' };
export const BTN_FORBIDDEN = { chronos: ['liquid'], synapse: ['gear'] };
export const LAYERS = [
  { id: '', name: 'Без слоя', note: 'только сцена мира' },
  { id: 'embers', name: 'Угли', note: 'искры вверх', worlds: ['helion', 'forge'] },
  { id: 'lensing', name: 'Линзирование', note: 'искажение света чёрным солнцем', worlds: ['helion'], hold: 'шейдер линзирования D02 не подключён в этой оболочке — HOLD' },
  { id: 'steam', name: 'Пар', note: 'вертикальные струи', worlds: ['chronos', 'forge'] },
  { id: 'prism', name: 'Призмы', note: 'вращающиеся грани', worlds: ['somnium'], costly: true },
  { id: 'signals', name: 'Сигналы', note: 'нейро-импульсы', worlds: ['synapse'] }
];
const L = (id) => LAYERS.find((l) => l.id === id);
const WN = { helion: 'HELION', chronos: 'CHRONOS', somnium: 'SOMNIUM', forge: 'FORGE', synapse: 'SYNAPSE' };
/** effMat — id материала (явный или по миру). Возвращает {ok, reasons[], alt:{mat?,layer?}} — альтернатива одна, согласованная. */
export function check({ world, mat, layer = '', quality = 'on' }, WORLD_MAT = {}) {
  const reasons = [], alt = {}, m = mat || WORLD_MAT[world] || 'obsidian', btn = BTN_OF_MAT[m];
  if ((BTN_FORBIDDEN[world] || []).includes(btn)) { reasons.push(`${WN[world]} не допускает кнопки «${btn}»`); alt.mat = WORLD_MAT[world] || ''; }
  const l = L(layer);
  if (l && l.id) {
    if (!l.worlds.includes(world)) { reasons.push(`слой «${l.name}» не для ${WN[world]} (допустимо: ${l.worlds.map((w) => WN[w]).join(', ')})`); alt.layer = ''; }
    else if (l.hold) { reasons.push(l.hold); alt.layer = ''; }
    else if (quality === 'eco' && l.costly) { reasons.push(`в ECO слой «${l.name}» запрещён (дорогой)`); alt.layer = ''; }
  }
  return { ok: !reasons.length, reasons, alt };
}
/** какие миры допустимы при текущих материале/слое: для блокировки плиток */
export const checkWorld = (world, cur, WORLD_MAT) => check({ world, ...cur }, WORLD_MAT);
