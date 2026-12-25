/* NOX · реестр новых студий LAYER-016 (Перевод, Видео-монтаж). Отдельных маршрутов в routes.js НЕТ (файл не трогаем): вход — кнопка в шапке студии-хозяина
   (Редактор → Перевод, Кинотеатр → Видео-монтаж) и ссылка вида #/editor?s=translate, #/cinema?s=video. Когда владелец добавит routes `translate`/`video`
   (page: 'section' либо свои PAGES-модули `studios/translate.js`, `studios/video.js` с экспортом mount(el)) — модули подключаются без правок. */
export const STUDIOS = { translate: { title: 'Перевод', host: 'editor', back: 'Редактор' }, video: { title: 'Видео-монтаж', host: 'cinema', back: 'Кинотеатр' } };
export const wantStudio = (host) => { const s = new URLSearchParams(location.hash.split('?')[1] || '').get('s'); return STUDIOS[s]?.host === host ? s : null; };
export function goStudio(host, s) { const t = '#/' + host + (s ? '?s=' + s : ''); if (location.hash === t) return; location.hash = '#/home'; document.addEventListener('nox:route-ready', () => { location.hash = t; }, { once: true }); }
export const mountStudio = async (id, el) => (await import(`./${id}.js`)).mount(el);
/* кнопка-вход в шапке (.ws-hx) студии-хозяина */
export function studioLink(root, id) { const hx = root?.querySelector('.ws-hx'); if (!hx || hx.querySelector('[data-studio]')) return; const b = document.createElement('wa-button'); b.size = 's'; b.setAttribute('appearance', 'outlined'); b.setAttribute('variant', 'brand'); b.dataset.studio = id; b.textContent = STUDIOS[id].title + ' →'; b.title = 'Студия «' + STUDIOS[id].title + '» (локально в браузере)'; b.addEventListener('click', () => goStudio(STUDIOS[id].host, id)); hx.prepend(b); }
export function backBtn(id) { return `<wa-button size="s" appearance="outlined" data-back>← ${STUDIOS[id].back}</wa-button>`; }
export const bindBack = (root, id) => root.querySelector('[data-back]')?.addEventListener('click', () => goStudio(STUDIOS[id].host, null));
