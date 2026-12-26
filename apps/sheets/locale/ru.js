(function (w) {
  var r = {
    toolbar: { undo: "Отменить", redo: "Повторить", print: "Печать", paintformat: "Формат по образцу", clearformat: "Очистить формат", format: "Формат", fontName: "Шрифт", fontSize: "Размер шрифта", fontBold: "Полужирный", fontItalic: "Курсив", underline: "Подчёркивание", strike: "Зачёркивание", color: "Цвет текста", bgcolor: "Цвет заливки", border: "Границы", merge: "Объединить ячейки", align: "Выравнивание по горизонтали", valign: "Выравнивание по вертикали", textwrap: "Перенос текста", freeze: "Закрепить ячейку", autofilter: "Фильтр", formula: "Функции", more: "Ещё" },
    contextmenu: { copy: "Копировать", cut: "Вырезать", paste: "Вставить", pasteValue: "Вставить только значения", pasteFormat: "Вставить только формат", hide: "Скрыть", insertRow: "Вставить строку", insertColumn: "Вставить столбец", deleteSheet: "Удалить", deleteRow: "Удалить строку", deleteColumn: "Удалить столбец", deleteCell: "Удалить ячейку", deleteCellText: "Удалить текст ячейки", validation: "Проверка данных", cellprintable: "Включить экспорт", cellnonprintable: "Отключить экспорт", celleditable: "Разрешить редактирование", cellnoneditable: "Запретить редактирование" },
    print: { size: "Размер бумаги", orientation: "Ориентация страницы", orientations: ["Альбомная", "Книжная"] },
    format: { normal: "Обычный", text: "Текст", number: "Число", percent: "Процент", rmb: "RMB", usd: "USD", eur: "EUR", date: "Дата", time: "Время", datetime: "Дата и время", duration: "Длительность" },
    formula: { sum: "Сумма", average: "Среднее", max: "Макс", min: "Мин", _if: "ЕСЛИ", and: "И", or: "ИЛИ", concat: "Сцепить" },
    validation: { required: "значение обязательно", notMatch: "не соответствует правилу проверки", between: "между {} и {}", notBetween: "не между {} и {}", notIn: "нет в списке", equal: "равно {}", notEqual: "не равно {}", lessThan: "меньше {}", lessThanEqual: "меньше или равно {}", greaterThan: "больше {}", greaterThanEqual: "больше или равно {}" },
    error: { pasteForMergedCell: "Невозможно для объединённых ячеек" },
    calendar: { weeks: ["Вс", "Пн", "Вт", "Ср", "Чт", "Пт", "Сб"], months: ["Января", "Февраля", "Марта", "Апреля", "Мая", "Июня", "Июля", "Августа", "Сентября", "Октября", "Ноября", "Декабря"] },
    button: { next: "Далее", cancel: "Отмена", remove: "Удалить", save: "Сохранить", ok: "ОК" },
    sort: { desc: "Сортировка Я → А", asc: "Сортировка А → Я" },
    filter: { empty: "пусто" },
    dataValidation: { mode: "Режим", range: "Диапазон ячеек", criteria: "Условие", modeType: { cell: "Ячейка", column: "Столбец", row: "Строка" }, type: { list: "Список", number: "Число", date: "Дата", phone: "Телефон", email: "Email" }, operator: { be: "между", nbe: "не между", lt: "меньше", lte: "меньше или равно", gt: "больше", gte: "больше или равно", eq: "равно", neq: "не равно" } }
  };
  w.x_spreadsheet && (w.x_spreadsheet.$messages = w.x_spreadsheet.$messages || {}, w.x_spreadsheet.$messages.ru = r);
  w.x_spreadsheet && w.x_spreadsheet.locale && w.x_spreadsheet.locale('ru', 'ru');
})(window);
