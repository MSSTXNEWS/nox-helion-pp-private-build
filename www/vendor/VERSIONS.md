# vendor/VERSIONS.md — реестр библиотек «Цитадели»

Дата сверки: 24.12.2026. Источник: реестр npm `https://registry.npmjs.org`, скачивание `npm pack <пакет>@<версия> --ignore-scripts`, скрипты пакетов не запускались. Из архива копировались только файлы, перечисленные в листе (раздел 6.2). Без CDN.

## Новые пакеты (этап 0, H01)

| Папка | Пакет и версия | Лицензия (поле license и файл) | Скопированные файлы | Где виден | Кто использует | Заметка |
|---|---|---|---|---|---|---|
| minisearch | minisearch 7.3.0 | MIT, `LICENSE.txt` | `minisearch.js` (из dist/umd/index.js) | Ctrl+K, поиск по чатам | H02, H05 | |
| idb-keyval | idb-keyval 6.3.0 | Apache-2.0, `LICENCE` | `idb-keyval.js` (из dist/umd.js) | офлайн-очередь, черновики | H01, H04 | |
| vad | @ricky0123/vad-web 0.0.31 | ISC, `LICENSE.txt` создан | `bundle.min.js`, `vad.worklet.bundle.min.js`, `silero_vad_legacy.onnx` | конец фразы | H09 | в архиве нет файла лицензии: создан `LICENSE.txt` |
| onnx | onnxruntime-web 1.31.1 | MIT, `LICENSE.txt` создан | `ort.wasm.min.js`, `ort-wasm-simd-threaded.mjs`, `ort-wasm-simd-threaded.wasm` | для vad-web | H09 | только WASM-вариант, нужный vad |

## Уже лежит в vendor (6.3), не перекачивалось
ECharts 6.1.0 (Apache-2.0), TipTap 3.35.3 (MIT), Konva 10.14.0 (MIT), GrapesJS 0.23.9 (BSD-3-Clause, патч `grapesjs/NOX_PATCH.txt`), Monaco 0.58.0 (MIT), Excalidraw 0.18.1 (MIT), Drawflow 0.0.60 (MIT), Media Chrome 4.19.5 (MIT), WaveSurfer 8.1.6 (BSD-3-Clause), PhotoSwipe 5.4.4 (MIT), Leaflet 1.9.4 (BSD-2-Clause), SortableJS 1.15.7 (MIT), marked 18.4.4 (MIT), DOMPurify 3.5.2 (Apache-2.0), vanilla-tilt 1.8.1 (MIT), Swiper (MIT), countup.js (MIT).

## Не скачано (этап 7 или не берётся)
- @capacitor/core, cli, android 9.2.1 (MIT): этап 7, Android (H04), ставится в `design/next/android/`, не в vendor. Не скачано на этапе 0.
- workbox-build 7.4.1 (MIT): скачан в `design/next/tools/workbox-build/` (инструмент сборки, в страницу не попадает). Зависимости не устанавливались.
- Не берутся, причины в разделе 6.4 листа: @awesome.me/webawesome, pixi.js, vanta, @rive-app/canvas, @lottiefiles/dotlottie-web, atropos, lenis, countup 2.10.1, uplot, lightweight-charts, maplibre-gl, framework7, konsta, @vkontakte/vkui, deep-chat, @phosphor-icons/core, lucide-static, @excalidraw/mermaid-to-excalidraw, axe-core, GSAP, Envato, Storyblocks.


## Убрано 24.12.2026 (S1): на странице ничего из этого не загружалось
animejs, boardgame, chess, cm-chessboard, cytoscape, diff, diff2html, docx, epub, fullcalendar, gridstack, html-to-image, jspdf, jszip, mermaid, paper-shaders, pdfjs, qrcode, tinykeys, tsparticles. При необходимости взять заново из npm той же версии.

## R3 (24.12.2026): значки кнопок и меню (док и рейка-картинки не трогаются)
| Папка | Пакет и версия | Лицензия | Скопированные файлы | Кто использует | Заметка |
|---|---|---|---|---|---|
| phosphor-core | @phosphor-icons/core 2.1.1 | MIT, `LICENSE` (из архива npm) | `duotone/*-duotone.svg`, 86 значков (кнопки и меню; имена = файлы в папке) | `x/r3-ui.js` (`data-r3-icon`): icons.js, x/h02-edges.js, wow.js, index.html | скачано `npm pack --ignore-scripts`; #dock и #rail не используют |

## R1 и R2 (24.12.2026): эффекты и меню
| Папка | Пакет и версия | Лицензия | Скопированные файлы | Кто использует | Заметка |
|---|---|---|---|---|---|
| three | three 0.188.0 | MIT, `LICENSE` | `three.module.js`, `three.core.js`, `addons/` (postprocessing, shaders) | `x/r1-fx.js` | ранее был убран (S1), взят заново |
| motion | motion 15.0.3 | MIT, `LICENSE.md` | `motion.js` (UMD) | `x/r1-fx.js` | ранее был убран (S1), взят заново |
| zag | @zag-js/dialog, menu, vanilla 1.49.5 | MIT, `LICENSE` | `zag.min.js` (сборка esbuild), `README.md` | `x/r2-menus.js` | скрипты пакетов не запускались |

## S4a (24.12.2026): эталонные студии Писатель, Юридическая, Дизайнер, Фото
| Папка | Пакет и версия | Лицензия | Скопированные файлы | Кто использует | Заметка |
|---|---|---|---|---|---|
| pdfmake | pdfmake 0.3.16 | MIT, `LICENSE` | `pdfmake.min.js`, `vfs_fonts.js` (шрифт Roboto) | x/h06-etalon.js: PDF с кириллицей | Roboto внутри vfs — Apache-2.0 |
| docx | docx 9.20.0 | MIT, `LICENSE` | `docx.umd.js` | x/h06-etalon.js: DOCX | |
| mammoth | mammoth 1.13.1 | BSD-2-Clause, `LICENSE` | `mammoth.browser.min.js` | импорт DOCX | |
| diff | diff 10.0.1 | BSD-3-Clause, `LICENSE` | `diff.min.js` | сравнение версий, редактура | ранее убран (S1), взят заново |
| fflate | fflate 0.8.4 | MIT, `LICENSE` | `fflate.js` | упаковка EPUB | |
| typograf | typograf 7.9.1 | MIT, `LICENSE.md` | `typograf.min.js` | редактура | |
| cropperjs | cropperjs 1.6.2 | MIT, `LICENSE` | `cropper.min.js`, `cropper.min.css` | Фото: кадрирование | |
| exifr | exifr 7.1.3 | MIT, `LICENSE` | `exifr.js` (dist/full.umd.js) | Фото: сведения о файле | |
| qrcode-generator | qrcode-generator 2.0.4 | MIT, `LICENSE.txt` создан | `qrcode.js` | Дизайнер: слой QR | |
- mermaid 11.17.2 (MIT): mermaid/mermaid.min.js — «Построить из текста» в схемах
- chess.js 1.4.0 (BSD-2-Clause): chess/chess.js — правила шахмат в студии «Игры»
- gridstack 12.6.0 (MIT): gridstack/ — перетаскиваемые панели «Мостика»
- three 0.188.0 (MIT): addons/controls/OrbitControls.js — 3D-студия

| cytoscape | 3.35.1 | MIT | dist/cytoscape.min.js | граф связей (R1-FUN-02), x/h03-home.js |
| html-to-image | 1.11.13 (в листе указана 2.3.3: в ней нет dist-сборки) | MIT | dist/html-to-image.js | ответ → PNG (R2-CHAT-14), x/h05-more.js |
- bottom-sheet/ — pure-web-bottom-sheet 1.1.1 (MIT, npm) — нижние листы телефона

## S1 (25.12.2026): модули d01–d07
| Папка | Пакет и версия | Лицензия | Кто использует |
|---|---|---|---|
| notyf | notyf 3.10.0 | MIT, LICENSE | x/d07-toast.js (все сообщения NOXx.toast) |
| tsparticles | @tsparticles/slim версия в файле не найдена | MIT, LICENSE | x/d06-fx.js |
| swiper | Swiper 11.2.10 | MIT, LICENSE | x/d05-carousel.js (ленты полок) |
