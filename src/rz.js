/* Резонанс: низ — один низкий ряд с полукругом; верх выезжает при наведении (настройки, цвета). */
import { SCHEMES, setScheme } from './worlds.js';
const icon = (n) => `<wa-icon src="./vendor/tabler/${n}.svg"></wa-icon>`;
const L = [['writer','Писатель','✍️'],['studios','Креатив','💡'],['video','Видео','🎬'],['translate','Перевод','🌐'],['photo','Фото','🖼️'],['music','Музыка','🎵'],['voice','Голос','🎙️'],['code','Код','💻'],['studio','Дизайн','🎨'],['legal','Юрист','⚖️']];
const R = [['research','Поиск','🔎'],['docs','Анализ','📄'],['consilium','Совет','👥'],['board','Доска','🗂️'],['memory','Память','🧠'],['notes','Заметки','📝'],['projects','Проекты','📁'],['training','Учёба','🎓'],['dispatcher','Диспетч.','📊'],['home','Главная','🏠']];
const b = ([id, t]) => `<a class="rzb" href="#/${id}" title="${t}" style="background-image:url(./vendor/pics/${id}.webp)"><small>${t}</small></a>`;
const nav = document.createElement('nav'); nav.id = 'rzdock'; nav.setAttribute('aria-label', 'Разделы');
nav.innerHTML = L.map(b).join('') + '<a class="rzcore" href="#/chat" title="Резонанс" aria-label="Резонанс"><i></i><i></i></a>' + R.map(b).join('');
const hot = document.createElement('div'); hot.id = 'rzhot';
const pal = document.createElement('div'); pal.id = 'rzpal'; pal.innerHTML = SCHEMES.map((s) => `<button type="button" data-s="${s.id}" title="${s.name}" aria-label="${s.name}" style="background:linear-gradient(135deg,${s.sw[0]} 50%,${s.sw[2]} 50%)"></button>`).join('');
pal.addEventListener('click', (e) => { const t = e.target.closest('[data-s]'); if (t) setScheme(t.dataset.s); });
document.body.append(nav, hot, pal);
const bk = document.createElement('button'); bk.type = 'button'; bk.className = 'rznav'; bk.textContent = '←'; bk.title = 'Назад'; bk.onclick = () => history.back();
const sr = document.createElement('a'); sr.className = 'rznav'; sr.href = '#/search'; sr.textContent = '🔍'; sr.title = 'Поиск';
pal.prepend(bk, sr);
const low = document.createElement('div'); low.id = 'rzlow'; nav.before(low);

// пустой адрес → сразу Резонанс
if (!/^#\/\w/.test(location.hash)) location.replace('#/chat');
