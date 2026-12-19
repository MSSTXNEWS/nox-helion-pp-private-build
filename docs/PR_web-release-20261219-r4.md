# web-release r4 (от r3 56d00d4) — НЕ мёржить без слова владельца
- Плитки <nox-market>: Плитки-сервисы (H-W1): 4 вида solid/warm/glass/touch, ярлык: иконка/название/статус/«Открыть»/счётчик events; src/tiles-variants.css.
- Каталог = экосистема (VK-сервисы → органы NOX): src/market/ecosystem.js, nox-catalog.js; адаптер статуса src/market/tiles-source.js. Цен/бейджей/фото нет (NOX — не магазин).
- Исправлено: 4 CSS студий (Видео/Хаб/Persona/Холст) нигде не подключались → lib/css.js loadCss().
- A11y/PWA: font 9–11px→12px (0 осталось), outline:none → focus-visible, Save-Data → ECO, sw regen (990).
- Проверки: node --check всё src, design_check ok, refs 417/0, mk_line 3.14, тесты 46/46. Браузерных замеров нет (OD-16).
- Радиусы токенов в наборе {22,14,999,50%} (tokens.css), ai-moderation/ai-scope на странице ИИ, STOP-хоткей в nox-chat (DESIGN_DECISIONS 11–14).
