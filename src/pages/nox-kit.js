/* NOX: собственные палитра и значки (без чужих наборов). Общие для всех переделанных страниц. */
export const C = { graphite: '#1d1a19', basalt: '#2c2624', ember: '#86321a', blood: '#5c1517', amber: '#a9661f', sand: '#8d7148', bronze: '#5d4024', ash: '#4b4441' };
// собственные значки NOX (48×48): клинья, диск чёрного солнца, кольца; .g-spin крутится, .g-pulse дышит
export const R = (r, d = '', c = '') => `<circle class="${c}" cx="24" cy="24" r="${r}" fill="none" stroke="currentColor" stroke-width="2.4"${d ? ` stroke-dasharray="${d}"` : ''}/>`;
export const F = (d, c = '') => `<path class="${c}" d="${d}" fill="currentColor"/>`;
export const L = (d, c = '', w = 2.6) => `<path class="${c}" d="${d}" fill="none" stroke="currentColor" stroke-width="${w}"/>`;
export const G = {
  chat: R(19, '22 8', 'g-spin') + R(11) + F('M24 19a5 5 0 1 0 .1 0z', 'g-pulse'),
  voice: F('M22 8h4v32h-4zM14 16h4v16h-4zM30 16h4v16h-4z', 'g-eq') + F('M6 21h4v6H6zM38 21h4v6h-4z', 'g-pulse'),
  consilium: R(8, '', 'g-pulse') + `<g class="g-spin">${F('M24 2l5 9H19zM24 46l-5-9h10zM2 24l9-5v10zM46 24l-9 5V19z')}</g>`,
  memory: L('M8 14l16-8 16 8-16 8z') + L('M8 24l16 8 16-8', 'g-pulse') + L('M8 33l16 9 16-9'),
  dispatcher: L('M8 40h14V24h4V8h14') + F('M5 37h6v6H5zM37 5h6v6h-6z') + F('M21 21h6v6h-6z', 'g-pulse'),
  status: R(20, '4 4', 'g-spin') + L('M9 24h8l4-10 6 20 4-10h8', 'g-dash'),
  advisors: F('M24 5l17 12-6 24H13L7 17z', 'g-pulse') + '<path d="M16 24h6l-1 4h-5zM32 24h-6l1 4h5z" fill="#14100e"/>',
  widgets: F('M7 7h15v22H7zM26 7h15v12H26z') + F('M7 33h15v8H7zM26 23h15v18H26z', 'g-pulse'),
  board: F('M7 8h9v32H7z') + F('M19.5 8h9v22h-9z', 'g-pulse') + F('M32 8h9v27h-9z'),
  notes: L('M11 6h20l8 8v28H11z') + L('M17 20h16M17 27h16M17 34h9', 'g-dash'),
  projects: L('M5 13h15l4 5h19v23H5z') + F('M24 24l7 6-7 6-7-6z', 'g-pulse'),
  code: L('M17 11L5 24l12 13M31 11l12 13-12 13') + L('M28 8l-8 32', 'g-pulse'),
  editor: F('M8 40l4-12L32 8l8 8-20 20z') + L('M8 43h32', 'g-dash'),
  journal: F('M10 34l4-6V19a10 10 0 0 1 20 0v9l4 6z') + F('M19 38h10l-5 6z', 'g-pulse'),
  finance: F('M7 40V28h8v12zM20 40V18h8v22z') + F('M33 40V7h8v33z', 'g-pulse'),
  decide: L('M24 6v36M12 42h24M8 14h32') + F('M2 26l6-11 6 11zM34 26l6-11 6 11z', 'g-pulse'),
  training: F('M2 17l22-10 22 10-22 10z') + L('M12 24v10c6 6 18 6 24 0V24', 'g-dash'),
  services: R(19, '26 4', 'g-spin') + F('M24 11l4 9 9 4-9 4-4 9-4-9-9-4 9-4z', 'g-pulse'),
  studios: F('M7 7h15v15H7zM26 26h15v15H26z') + F('M33.500 5l9.500 9.500-9.500 9.500-9.500-9.500zM14.500 24l9.500 9.500-9.500 9.500L5 33.500z', 'g-pulse'),
  music: R(19) + R(12, '10 6', 'g-spin') + F('M24 20a4 4 0 1 0 .1 0z'),
  writer: F('M40 5C24 9 14 20 11 37l-4 7 8-5c14 0 22-10 25-34z') + L('M14 36L30 17', 'g-dash'),
  photo: L('M6 12h36v26H6z') + R(8, '12 4', 'g-spin') + F('M31 15h7v4h-7z', 'g-pulse'),
  translate: L('M6 12h22M17 6v6M24 12c-2 10-9 17-17 21M11 19c4 8 9 12 15 14') + L('M26 43l8-20 8 20M29 36h10', 'g-pulse'),
  docs: L('M9 5h22l8 8v30H9z') + F('M15 24h18v3H15zM15 32h18v3H15z') + F('M15 15h10v4H15z', 'g-pulse'),
  cinema: R(19, '18 6', 'g-spin') + F('M19 14l16 10-16 10z', 'g-pulse'),
  video: L('M4 12h28v24H4z') + F('M35 20l10-7v22l-10-7z', 'g-pulse'),
  history: R(19, '96 24', 'g-rev') + L('M24 13v12l9 5'),
  books: F('M5 9c8-3 14-1 17 3v29c-4-4-10-5-17-3zM43 9c-8-3-14-1-17 3v29c4-4 10-5 17-3z', 'g-pulse'),
  settings: R(17, '7 6.4', 'g-spin') + R(9) + F('M24 21a3 3 0 1 0 .1 0z'),
  cmdX: L('M11 11l26 26M37 11L11 37', '', 4), cmdStop: F('M12 12h24v24H12z', 'g-pulse') + R(21), cmdDown: L('M24 6v26M13 22l11 11 11-11') + L('M8 42h32'), cmdUp: L('M24 42V16M13 26l11-11 11 11') + L('M8 6h32'), cmdBottom: L('M24 6v26M13 22l11 11 11-11', 'g-dash') + L('M8 42h32'), cmdFold: L('M24 4v13M17 11l7 7 7-7M24 44V31M17 37l7-7 7 7') + L('M8 24h32', 'g-pulse'), cmdFind: R(12) + L('M33 33l10 10', '', 4) + F('M24 21a3 3 0 1 0 .1 0z', 'g-pulse'),
  favorites: F('M24 4l6 14 14 6-14 6-6 14-6-14-14-6 14-6z', 'g-pulse')
};
export const glyph = (id) => `<svg class="st-gl" viewBox="0 0 48 48" aria-hidden="true">${G[id] || G.chat}</svg>`;
