/* r32_3 · функциональные правки (кнопки/меню/формы) */
/* Пустые wa-input / wa-textarea отдают value = null → `.value.trim()` падал в обработчиках кнопок. Отдаём ''. */
for (const tag of ['wa-input', 'wa-textarea']) {
  customElements.whenDefined(tag).then((C) => {
    let p = C.prototype, d = null;
    while (p && !(d = Object.getOwnPropertyDescriptor(p, 'value'))) p = Object.getPrototypeOf(p);
    if (d?.get) Object.defineProperty(C.prototype, 'value', { configurable: true, enumerable: true, get() { return d.get.call(this) ?? ''; }, set: d.set });
  });
}

/* Кинотеатр: плитка «Открыть видео» ссылалась на эту же страницу и ничего не делала — открываем выбор файла. */
document.addEventListener('click', (e) => {
  const a = e.target.closest?.('a[href="#/cinema"]');
  if (!a || location.hash !== '#/cinema' || a.textContent.trim() !== 'Открыть видео') return;
  const f = document.querySelector('#view #f[type="file"]');
  if (f) { e.preventDefault(); f.click(); }
});

/* Неактивные кнопки без объяснения: подсказка (title), почему нажать нельзя. «Отключена» в настройках — образец вида, не трогаем. */
const WHY = {
  decide: { '− вариант': 'Для сравнения нужны минимум два варианта' },
  music: { 'Играть': 'Сначала добавьте аудиофайл', '−10 с': 'Сначала добавьте аудиофайл', '+10 с': 'Сначала добавьте аудиофайл', 'Петля → WAV': 'Сначала добавьте аудиофайл и выделите петлю', 'Скачать трек': 'Сначала добавьте аудиофайл' },
  voice: { 'Озвучить': 'Сейчас озвучить нечем или нечего: нужен текст и голос в браузере' },
  install: { 'Установить NOX как приложение': 'Браузер сейчас не предлагает установку', 'Применить обновление': 'Нового обновления сейчас нет', 'Очистить кэши': 'Сейчас недоступно: сервис-воркер или кэш не обнаружен' },
  research: { 'Подготовить ход в чат': 'Сначала составьте план вопросов', 'Экспорт плана .md': 'Сначала составьте план вопросов' },
  world: { '＋ В сравнение': 'Сначала выберите страну', 'Очистить': 'Список сравнения пуст', 'Карточка .json': 'Сначала выберите страну' },
  legal: { 'Пункт': 'Чек-лист отмечается внутри дела: сначала создайте или откройте дело' },
  consilium: { 'Стоп': 'Совет не запущен — останавливать нечего' }
};
let whyT = 0;
const explain = () => {
  whyT = 0;
  const m = WHY[location.hash.replace(/^#\//, '').split(/[/?]/)[0]];
  if (!m) return;
  for (const b of document.querySelectorAll('#view :is(button, wa-button, input)[disabled]:not([title])')) {
    const t = m[(b.textContent || b.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ')];
    if (t) b.title = t;
  }
};
new MutationObserver(() => { whyT ||= setTimeout(explain, 500); }).observe(document.documentElement, { childList: true, subtree: true });
