/* NOX · картинка на каждой странице: своя по маршруту, кадр (позиция) — по полному адресу. */
import { pick } from './pick.js';
const ALL = 'board bridge chat code consilium dispatcher docs forge home legal memory music notes photo projects research rings spire studio studios throne training translate video voice wall writer bastion_dusk spire_night wall_dusk throne_dusk bridge_ash arena_night forge_night city_giedi ziggurat_dusk canyon_night bastion_ash gate_night spire_giedi colonnade_night'.split(' ');
const hash = (s) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);
export function paint() {
  const key = location.hash.replace(/^#\/?/, '').split('?')[0] || 'home';
  const parts = key.split('/');
  const name = ALL.includes(parts.at(-1)) ? parts.at(-1) : ALL.includes(parts[0]) ? parts[0] : ALL[hash(key) % ALL.length];
  const s = document.body.style;
  const tall = innerHeight > innerWidth * 1.2;   /* стоячий экран: свой вертикальный кадр, иначе горизонтальный растягивался бы в 2 раза */
  s.setProperty('--page-pic', `url("${pick(name, innerWidth, innerHeight)}")`);
  s.setProperty('--page-pos', tall ? '50% 50%' : `${hash(key) % 101}% ${hash(key + 'y') % 101}%`);
  document.body.dataset.page = parts[0];
}
let rt = 0; addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(paint, 200); });
addEventListener('hashchange', paint); document.addEventListener('nox:route-ready', paint); paint();
