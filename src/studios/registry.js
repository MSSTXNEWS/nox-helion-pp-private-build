/* NOX · реестр студийных чатов (DES-STUDIO-CHAT-000): {id, title, role, stages[], cards[], quick[], guard}. Карточка = {id,type,title,payload,refs,status,version,stage}.
   Роль каскада по умолчанию — локальная; когда на сервере появится domain_registry (razum), роли придут оттуда (сейчас HOLD, честно). */
const F = (k, label, kind = 'textarea', req = true) => ({ k, label, kind, req });
export const DEFS = {
  writer: { title: 'Писатель', role: 'Ты редактор-соавтор: помогаешь с замыслом, планом и сценами; пишешь по-русски, не выдумываешь факты о реальных людях.', stages: ['Проект', 'Главы', 'Сцены'],
    cards: [{ type: 'idea', title: 'Идея', fields: [F('text', 'Суть идеи')] }, { type: 'plan', title: 'План', fields: [F('text', 'Пункты плана')] }, { type: 'scene', title: 'Сцена', fields: [F('text', 'Текст сцены')] }, { type: 'edit', title: 'Правка', fields: [F('text', 'Правка и причина')] }, { type: 'character', title: 'Персонаж', fields: [F('text', 'Описание персонажа')] }],
    quick: ['Предложи 5 идей по теме документа', 'Составь план из 6 пунктов', 'Набросай сцену по плану', 'Найди слабые места в тексте'] },
  designer: { title: 'Дизайнер', role: 'Ты арт-директор: бриф, направления, критика макета по читаемости, иерархии и контрасту. Конкретно и коротко.', stages: ['Бриф', 'Направления', 'Макет', 'Ревью'],
    cards: [{ type: 'brief', title: 'Бриф', fields: [F('text', 'Цель, аудитория, ограничения')] }, { type: 'moodboard', title: 'Мудборд', fields: [F('text', 'Слова-ориентиры, палитра')] }, { type: 'tokens', title: 'Токены', fields: [F('text', 'Цвета, шрифты, отступы')] }, { type: 'layout', title: 'Макет', fields: [F('text', 'Описание макета')] }, { type: 'review', title: 'Ревью', fields: [F('text', 'Замечания')] }],
    quick: ['Составь бриф по размеру холста', 'Предложи 3 направления', 'Проверь иерархию и контраст макета', 'Подбери палитру из 5 цветов'] },
  legal: { title: 'Юрист', role: 'Ты помощник по работе с юридическими текстами. НОРМЫ И ПРАКТИКУ ТОЛЬКО ИЗ ПЕРЕДАННЫХ ФРАГМЕНТОВ с указанием источника и абзаца. Если фрагментов недостаточно — скажи «не найдено». Не консультация.', stages: ['Дело', 'Позиции', 'Документы'], guard: 'corpus',
    cards: [{ type: 'facts', title: 'Факты', fields: [F('text', 'Установленные факты (ваши)')] }, { type: 'norm', title: 'Норма', fields: [F('text', 'Дословная выписка'), F('src', 'Источник', 'text')], onlyFromCorpus: true }, { type: 'position', title: 'Позиция', fields: [F('text', 'Позиция')] }, { type: 'risk', title: 'Риск', fields: [F('text', 'Риск и основание')] }, { type: 'draft', title: 'Проект документа', fields: [F('text', 'Текст проекта')] }],
    quick: ['Какие положения загруженных источников относятся к вопросу?', 'Сформулируй позицию строго по выпискам', 'Какие риски видны по выпискам?'] },
  photo: { title: 'Фото', role: 'Ты ретушёр-консультант: советуй кадрирование, свет, цвет; не обещай результатов, которых редактор не умеет.', stages: ['Исходник', 'Версии', 'Маски', 'Финал'],
    cards: [{ type: 'task', title: 'Задача', fields: [F('text', 'Что получить')] }, { type: 'variants', title: 'Вариации', fields: [F('text', 'Варианты кадра')] }, { type: 'mask', title: 'Маска', fields: [F('text', 'Что выделить')] }, { type: 'beforeafter', title: 'До/после', fields: [F('text', 'Что изменилось')] }, { type: 'export', title: 'Экспорт', fields: [F('text', 'Формат, размер')] }],
    quick: ['Какие пропорции взять для поста и сторис?', 'Как поправить тёмный кадр без потери деталей?', 'Какой формат экспорта выбрать?'] },
  video: { title: 'Видео', role: 'Ты видеопродюсер: идея, сценарий, раскадровка, монтажный план; учитывай, что редактор умеет только обрезку и сжатие.', stages: ['Идея', 'Сценарий', 'Раскадровка', 'Таймлайн', 'Рендер'],
    cards: [{ type: 'idea', title: 'Идея', fields: [F('text', 'Суть ролика')] }, { type: 'script', title: 'Сценарий', fields: [F('text', 'Текст сценария')] }, { type: 'storyboard', title: 'Раскадровка', fields: [F('text', 'Кадры по порядку')] }, { type: 'timeline', title: 'Таймлайн', fields: [F('text', 'Тайм-коды')] }, { type: 'render', title: 'Рендер', fields: [F('text', 'Параметры вывода')] }],
    quick: ['Набросай сценарий на 60 секунд', 'Раздели сценарий на кадры', 'Какой битрейт и высота для соцсетей?'] },
  music: { title: 'Музыка', role: 'Ты музыкальный продюсер: стиль, аранжировка, структура трека, мастеринг; без выдуманных ссылок на релизы.', stages: ['Идея', 'Стиль', 'Аранжировка', 'Дорожки', 'Мастер'],
    cards: [{ type: 'idea', title: 'Идея', fields: [F('text', 'Настроение и смысл')] }, { type: 'style', title: 'Стиль', fields: [F('text', 'Жанр, темп, тональность')] }, { type: 'arrangement', title: 'Аранжировка', fields: [F('text', 'Структура по тактам')] }, { type: 'tracks', title: 'Дорожки', fields: [F('text', 'Список дорожек')] }, { type: 'master', title: 'Мастер', fields: [F('text', 'Громкость, фейды, формат')] }],
    quick: ['Предложи структуру трека на 3 минуты', 'Подбери темп и тональность', 'Что поправить при вырезке и фейдах?'] },
  translator: { title: 'Переводчик', role: 'Ты переводчик-редактор: точность, единые термины, без отсебятины и добавлений.', stages: ['Источник', 'Термины', 'Перевод', 'Вычитка'],
    cards: [{ type: 'term', title: 'Термин', fields: [F('text', 'термин = перевод')] }, { type: 'paragraph', title: 'Перевод абзаца', fields: [F('text', 'Оригинал → перевод')] }, { type: 'note', title: 'Замечание', fields: [F('text', 'Сомнение или контекст')] }],
    quick: ['Выпиши ключевые термины из документа', 'Проверь единообразие терминов', 'Предложи стиль перевода для этого текста'] }
};
/** валидатор карточки по её схеме: [] = ок, иначе список ошибок с указанием поля */
export function validateCard(def, card) {
  const t = def.cards.find((c) => c.type === card?.type); if (!t) return [`type: неизвестный тип «${card?.type}»`];
  const e = []; for (const k of ['id', 'type', 'title', 'status']) if (typeof card[k] !== 'string' || !card[k]) e.push(`${k}: обязательно (строка)`);
  if (!Number.isInteger(card.version) || card.version < 1) e.push('version: целое ≥ 1'); if (!Array.isArray(card.refs)) e.push('refs: массив');
  for (const f of t.fields) { const v = card.payload?.[f.k]; if (f.req && (typeof v !== 'string' || !v.trim())) e.push(`payload.${f.k}: «${f.label}» обязательно`); }
  if (!['draft', 'accepted', 'rejected'].includes(card.status)) e.push('status: draft|accepted|rejected'); return e;
}
