# NOX WOW integration (ветка `web-live-wow-assets`)

Основа: `web-live-redesign` @ 7f4430b. `web-live` не тронут. **Замечание:** `docs/NOX_WOW_REFERENCES.md` в репозитории не найден (ни в `web-live-redesign`, ни в `web-live`), поэтому «вау» трактовалось по задаче владельца; если файл лежит в другой ветке/на Диске — сверить после слияния.

## Библиотеки (все с npm-реестра, версии закреплены, SHA-256 в `vendor/WOW_MANIFEST.txt`, лицензии в `vendor/licenses/`)
| Библиотека | Версия | Лицензия | Зачем | Где подключено | Perf / reduced-motion |
|---|---|---|---|---|---|
| OGL | 1.0.11 | **Unlicense** (public domain; не MIT — отмечено; файла LICENSE в пакете нет, стоит заметка) | WebGL-aurora в пустом чате (~43 КБ, tree-shaken) | `src/wow-fx.js` `aurora()`, вызывается из `decorateEmpty` в `nox-chat.js#emptyEl` | ленивый import; DPR ≤ 1.5; ≈30 кадр/с; пауза вне экрана (IntersectionObserver) и во вкладке в фоне; `lose_context` при удалении; выкл при reduce-motion / `data-nox-reduce` / ECO / переключателе |
| @floating-ui/dom | 1.8.0 | MIT | подсказки (одна на страницу, делегирование, flip/shift) | `installTips()`; `[data-tip]`, `[title]`, `aria-label` в шапке/действиях чата | ленивый; native `title` переносится в `data-tip`; Esc скрывает; не на touch; `aria-describedby` |
| Notyf | 3.10.0 | MIT | тосты (заменили `wa-toast`; откат на него при ошибке) | `chat-extras.js#toast` → `wow-fx.toast` | `#live` aria-live обновляется как раньше; ripple выкл при reduce |
| CountUp.js | 2.10.1 | MIT | счётчики в пустом состоянии (диалоги/заметки/журнал) | `ticker()` | при reduce — число сразу |
| canvas-confetti | 1.9.4 | ISC | салют на успешный «Совет» (done без ошибки) + действие палитры | `celebrate()`; `nox-chat.js` после `done` | `disableForReducedMotion`; меньше частиц в ECO; цвета из токена акцента |
| AutoAnimate | 0.11.0 | MIT | плавное изменение списка подсказок | `autoAnim()` | выкл при reduce |
| highlight.js тема | (палитра Atom One, BSD-3) | BSD-3-Clause | апгрейд `vendor/hljs/theme.css`: токены `--hl-*`, светлый вариант `nox-chat[data-scheme=light]` | `chat-extras.js#loadHljs` (как было) | — |

Уже были в репозитории и использованы как есть: motion, three, postprocessing, uPlot, ECharts, KaTeX, Fuse (палитра), Driver.js. **Не добавлены:** Lenis (smooth scroll конфликтует с закреплением ленты чата — как раз причина прежнего бага прокрутки), vanta.js (тянет three; есть OGL), ninja-keys/cmdk (уже есть `nox-palette`, Fuse + Ctrl/Cmd+K), lucide (есть tabler-иконки, `src/icons.js`), Shiki (тяжёлый WASM; hljs достаточно).

## Что подключено
- `src/wow-fx.js` + `src/wow-fx.css` (новые). Единый реестр `ACTIONS` (эффекты вкл/выкл, салют, тест-уведомление) — палитра Ctrl/Cmd+K берёт его (`nox-palette.js`).
- Переключатель эффектов: `localStorage nox.wow.fx = '0'` (или действие в палитре); событие `nox:wow-fx`.
- В путь стриминга (`delta`) ничего не добавлено; MutationObserver по body не используется.
- `sw.js`: ревизии пересчитаны, новые файлы добавлены в предкэш.
- Hi-DPI: aurora — DPR ≤ 1.5 (мягкий градиент, резкость не нужна); остальное — DOM/SVG без canvas.

## Проверка
`python3 tests/wow_e2e.py` (Playwright + Chrome, SwiftShader WebGL, DPR 2): aurora, DPR-кап, CountUp, подсказка, тост, confetti, палитра, reduce-motion (aurora и confetti выключены), стрим 1114 кадров NDJSON завершается, нет ошибок страницы, long task < 400 мс (обычный и reduced режимы сопоставимы: ~160–330 мс в программном GL). Папки `tests/` в репозитории раньше не было — набор новый. На реальном GPU, iOS Safari и Firefox не гонял.

## Для дизайнера: что доделать
- Подогнать силу/цвет aurora (`FRAG`, `opacity` в `wow-fx.css`), светлая тема — лишь базовая (`mix-blend-mode:multiply`).
- Тосты/подсказки — стили в `wow-fx.css` (токены); проверить на светлой теме.
- Решить, нужен ли салют на других «успехах» (сейчас: успешный «Совет»).
- `hero-orb` и aurora можно связать с состоянием стрима (uniform в шейдере).
- Не сделано: Lenis, 100-пунктный каталог микро-деталей (источник не найден), графики uPlot в чате.

## Слияние в `web-live-redesign` (по решению владельца)
```
git fetch origin web-live-redesign web-live-wow-assets && git checkout web-live-redesign && git merge origin/web-live-wow-assets && git push origin web-live-redesign
```
Если дизайнер менял те же файлы — после конфликта пересчитать sw: `python3 tools/update-sw-revisions.py src/wow-fx.js src/wow-fx.css src/chat-extras.js src/components/nox-chat.js src/components/nox-palette.js src/pages/chat.js vendor/hljs/theme.css`. Превью: `preview/rezonans_wow.html` (сборка: `node tools/build-preview.mjs wow`, нужен esbuild).
