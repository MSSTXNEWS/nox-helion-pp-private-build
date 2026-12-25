/* NOX · ds2/lut.js (Дизайнер-2): таблица токенов режимов схемы для проверки контраста и подписей. Источник значений — d2.css (дублировать нельзя менять отдельно:
   проверка в settings показывает контраст из ЭТИХ OKLCH-пар через canvas, как worlds.cssRgb). Цвета только OKLCH. */
export const SCHEME_LUT = {
  '':    { bg: 'oklch(.125 .02 40)',  text: 'oklch(.95 .012 40)', dim: 'oklch(.76 .02 40)', accent: 'oklch(.76 .17 40)' },
  day:   { bg: 'oklch(.965 .008 80)', text: 'oklch(.2 .02 60)',   dim: 'oklch(.42 .02 60)', accent: 'oklch(.47 .13 40)' },
  kino:  { bg: 'oklch(.1 .012 230)',  text: 'oklch(.93 .02 215)', dim: 'oklch(.74 .03 220)', accent: 'oklch(.82 .13 205)' },
  oled:  { bg: 'oklch(0 0 0)',        text: 'oklch(.95 .012 40)', dim: 'oklch(.76 .02 40)', accent: 'oklch(.76 .17 40)' },
  bronze: { bg: 'oklch(.14 .02 60)', text: 'oklch(.94 .03 75)', dim: 'oklch(.76 .04 70)', accent: 'oklch(.72 .12 62)' },
  deep: { bg: 'oklch(.12 .03 265)', text: 'oklch(.94 .015 265)', dim: 'oklch(.75 .03 265)', accent: 'oklch(.75 .14 280)' },
  dawn: { bg: 'oklch(.16 .03 15)', text: 'oklch(.95 .02 40)', dim: 'oklch(.78 .04 30)', accent: 'oklch(.78 .14 40)' },
  neon: { bg: 'oklch(.1 .02 300)', text: 'oklch(.95 .02 320)', dim: 'oklch(.76 .05 310)', accent: 'oklch(.8 .22 330)' }
};
const lin = (c) => (c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4);
const lum = ([r, g, b]) => .2126 * lin(r) + .7152 * lin(g) + .0722 * lin(b);
/** контраст WCAG между двумя rgb[0..1] */
export const contrast = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
