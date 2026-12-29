/* Старый нижний ряд убран (заменён доком оболочки и мобильным меню). Остаются зона наведения сверху и переход на Резонанс. */
const hot = document.createElement('div'); hot.id = 'rzhot';
document.body.append(hot);

// пустой адрес → сразу Резонанс
if (!/^#\/\w/.test(location.hash)) location.replace('#/chat');
