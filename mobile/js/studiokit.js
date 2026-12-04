/* NOX mobile: общий каркас студий: космо-шапка (своя палитра), шаги процесса, честная плашка (ИИ / на устройстве / требует проверки юристом).
   Названия движков в подзаголовок не выносим: пользователю важен результат, движки перечислены в README. */
import { esc, ic, header } from './core.js';
import { scene } from './scenes.js';

export const META = {
  'Писатель':  { pal: 'violet', kind: 'nebula', sub: 'тема, тон, длина, затем текст', steps: ['Тема', 'Текст', 'Экспорт'], ai: true, note: 'Текст создаёт ИИ: проверяйте факты и цифры.' },
  'Фото':      { pal: 'rose', kind: 'planet', sub: 'обрезка, фильтры, текст, фон', steps: ['Фото', 'Правка', 'Сохранить'], note: 'Правка идёт на устройстве, снимок никуда не отправляется.' },
  'Видео':     { pal: 'night', kind: 'orbit', sub: 'обрезка и экспорт MP4', steps: ['Клип', 'Обрезка', 'MP4'], note: 'Монтаж на устройстве, без загрузки на сервер.' },
  'Музыка':    { pal: 'lagoon', kind: 'dawn', sub: 'плеер, волна, петля', steps: ['Треки', 'Волна', 'Петля'], note: 'Играет только то, что вы добавили сами.' },
  'Дизайн':    { pal: 'dawn', kind: 'planet', sub: 'шаблон, поля, экспорт', steps: ['Шаблон', 'Поля', 'Экспорт'], note: 'Шаблонный дизайн без свободного холста; экспорт PNG, PDF, PPTX.' },
  'Присяжный перевод': { pal: 'lagoon', kind: 'orbit', sub: 'три слоя, спорные места', steps: ['Файл', 'Слои', 'Заверение'], ai: true, note: 'Перевод ИИ не заменяет заверение человеком-переводчиком.' },
  'Юр-студия': { pal: 'night', kind: 'nebula', sub: 'черновики и ответы по вашим документам', steps: ['Тип', 'Анкета', 'Черновик'], ai: true, legal: true, note: 'Ответ только цитатами из ваших документов, иначе «Не найдено».' }
};
export function studioHead(t, sub, body) {
  const m = META[t]; if (!m) return `${header(t, sub)}${body}`;
  const dark = m.pal === 'night';
  return `${header(t, m.sub)}<section class="shero ${dark ? 'dk' : ''}" aria-label="О студии: ${esc(t)}">${scene('studio-' + t, { kind: m.kind, palette: m.pal, h: 150, cls: 'bg' })}
  <ol class="steps" aria-label="Шаги">${m.steps.map((s, i) => `<li><b>${i + 1}</b><span>${esc(s)}</span></li>`).join('')}</ol>
  <p class="snote">${m.ai ? '<span class="bdg">ИИ · НЕ ЧЕЛОВЕК</span>' : '<span class="bdg loc">НА УСТРОЙСТВЕ</span>'}<span>${esc(m.note)}</span></p></section>${body}`;
}
