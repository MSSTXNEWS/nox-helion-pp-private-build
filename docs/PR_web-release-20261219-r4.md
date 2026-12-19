# web-release r4 (от r3 56d00d4) — НЕ мёржить без слова владельца
- Плитки <nox-market>: 4 варианта «стекло 2026» (solid/warm/glass/touch), forced-colors, reduced-motion/transparency; src/tiles-glass-2026.css.
- Каталог = экосистема (VK-сервисы → органы NOX): src/market/ecosystem.js, nox-catalog.js; адаптер статуса src/market/tiles-source.js. Цен/бейджей/фото нет (NOX — не магазин).
- Исправлено: 4 CSS студий (Видео/Хаб/Persona/Холст) нигде не подключались → lib/css.js loadCss().
- A11y/PWA: font 9–11px→12px (0 осталось), outline:none → focus-visible, Save-Data → ECO, sw regen (990).
- Проверки: node --check всё src, design_check ok, refs 417/0, mk_line 3.14, тесты 46/46. Браузерных замеров нет (OD-16).
