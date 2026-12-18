Патчи НЕ применены. Проверены `git apply --check` на 9a62713 (claude/web-9plus-20261218), оба независимы; после применения обоих: 0 JS-ошибок, headless 1440 и 390.
- market-tiles-mosaic.patch — market.css/market.js: плитки large 2×2 / wide 2×1 / medium, категории плитками (вместо чипов на главной), лента сеткой, коллекции 2 колонки на мобиле, CTA-пилюля, тап-зона точек карусели ≥44.
- shell-home-section-world-tiles.patch — shell.css, home.js, section.js, world.js: быстрые действия главной — иконки-плитки, hero-плитка в разделах, страны плиткой-флагом, content-visibility для длинных рядов.
Защищённые файлы (tokens.css, api.js, server/, deploy/, scene.js, nox-nav.js, index.html) не затронуты.
Применение: git apply docs/web-tiles/patches/<файл>; откат: git apply -R.
