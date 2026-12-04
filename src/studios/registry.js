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
/* ---- Ajv 8 (JSON Schema, vendor/ajv): схема карточки по типу + схема самого реестра. Контракт прежний: validateCard(def, card) -> [] | ['поле: причина'] ---- */
const { Ajv } = await import('../../vendor/ajv/ajv.bundle.mjs');
const ajv = new Ajv({ allErrors: true, strict: false });
export const cardSchema = (t) => ({ $id: 'card-' + t.type + '-' + Math.random().toString(36).slice(2, 7), type: 'object', required: ['id', 'type', 'title', 'status', 'version', 'refs', 'payload'],
  properties: { id: { type: 'string', minLength: 1 }, type: { const: t.type }, title: { type: 'string', minLength: 1 }, status: { enum: ['draft', 'accepted', 'rejected'] }, version: { type: 'integer', minimum: 1 }, refs: { type: 'array', items: { type: 'string' } }, stage: { type: 'string' },
    payload: { type: 'object', required: t.fields.filter((f) => f.req).map((f) => f.k), properties: Object.fromEntries(t.fields.map((f) => [f.k, { type: 'string', ...(f.req ? { pattern: '\\S' } : {}) }])) } } });
const compiled = new WeakMap();
const fmt = (def, t, e) => {
  const path = (e.instancePath || '').replace(/^\//, '').replace(/\//g, '.'); const f = (k) => t.fields.find((x) => x.k === k);
  if (e.keyword === 'required') { const k = e.params.missingProperty, full = path ? path + '.' + k : k; return `${full}: ${path === 'payload' && f(k) ? '«' + f(k).label + '» ' : ''}обязательно`; }
  if (e.keyword === 'pattern' || e.keyword === 'minLength') return `${path}: не должно быть пустым${path.startsWith('payload.') && f(path.slice(8)) ? ' («' + f(path.slice(8)).label + '»)' : ''}`;
  if (e.keyword === 'enum') return `${path}: ${e.params.allowedValues.join('|')}`; if (e.keyword === 'minimum') return `${path}: целое ≥ 1`;
  return `${path || '(карточка)'}: ${e.message}`;
};
/** валидатор карточки по её JSON Schema (Ajv): [] = ок, иначе список ошибок с указанием поля */
export function validateCard(def, card) {
  const t = def.cards.find((c) => c.type === card?.type); if (!t) return [`type: неизвестный тип «${card?.type}»`];
  let v = compiled.get(t); if (!v) { v = ajv.compile(cardSchema(t)); compiled.set(t, v); }
  return v(card) ? [] : [...new Set(v.errors.map((e) => fmt(def, t, e)))];
}
/* схема реестра студий: неверное описание студии отклоняется с указанием поля (DES-STUDIO-CHAT-000) */
const fieldS = { type: 'object', required: ['k', 'label', 'kind', 'req'], properties: { k: { type: 'string', minLength: 1 }, label: { type: 'string', minLength: 1 }, kind: { enum: ['text', 'textarea'] }, req: { type: 'boolean' } } };
export const registrySchema = { type: 'object', minProperties: 1, additionalProperties: { type: 'object', required: ['title', 'role', 'stages', 'cards', 'quick'], properties: { title: { type: 'string', minLength: 1 }, role: { type: 'string', minLength: 10 }, guard: { enum: ['corpus'] }, stages: { type: 'array', minItems: 1, items: { type: 'string', minLength: 1 } }, quick: { type: 'array', items: { type: 'string', minLength: 1 } },
  cards: { type: 'array', minItems: 1, items: { type: 'object', required: ['type', 'title', 'fields'], properties: { type: { type: 'string', minLength: 1 }, title: { type: 'string', minLength: 1 }, onlyFromCorpus: { type: 'boolean' }, fields: { type: 'array', minItems: 1, items: fieldS } } } } } } };
const regV = ajv.compile(registrySchema);
export const validateRegistry = (defs) => (regV(defs) ? [] : [...new Set(regV.errors.map((e) => `${(e.instancePath || '/').slice(1).replace(/\//g, '.') || '(реестр)'}: ${e.message}${e.params?.missingProperty ? ' «' + e.params.missingProperty + '»' : ''}`))]);
export const REGISTRY_ERRORS = validateRegistry(DEFS);
if (REGISTRY_ERRORS.length) console.error('реестр студий невалиден:', REGISTRY_ERRORS);
