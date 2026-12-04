# NOX HELION · мобильная версия (staging, ветка `web-live-mobile`)

Статичный SPA без сборки: откройте `mobile/index.html` через любой HTTP-сервер (тот же origin, что и razum, либо задайте адрес в Настройках).
Спека: `docs/NOX_MOBILE_SPEC.md` (ветка ops-activate). AI-код сюда не относится к `web-live`: это отдельная staging-ветка.

## Экраны (hash-роутер)
`#/home` Пульт · `#/chat[/id]` Чат (`/api/turn` NDJSON, STOP, `/api/conv`) · `#/ai` Голос · `#/services` · `#/world` Лента/Доска/События · `#/cinema` · `#/memory` · `#/self` · `#/settings` · `#/translate` · `#/studio/{writer,photo,video,music,design,legal}`

## Готовые движки (грузятся лениво с jsdelivr, в репо не бандлятся)
| Функция | Движок | Лицензия |
|---|---|---|
| Markdown в чате | marked + DOMPurify | MIT / Apache-2.0 или MPL |
| Хранилище | Dexie (запас: localStorage) | Apache-2.0 |
| Писатель | Tiptap (+StarterKit), DOCX через PizZip | MIT |
| Фото | Cropper.js; фон: Transformers.js + MODNet (локально) | MIT / Apache-2.0 |
| Видео | Mediabunny (WebCodecs) | MPL-2.0 |
| Музыка | WaveSurfer + Media Session | BSD-3-Clause |
| Дизайн | Fabric.js, jsPDF, PptxGenJS | MIT |
| Перевод | PDF.js, Tesseract.js, jsdiff | Apache-2.0 / BSD-3 |
| Юр-студия | docxtemplater, PizZip, MiniSearch | MIT |
| Голос | Whisper-tiny (Transformers.js, локально), Web Speech Synthesis | Apache-2.0 |
| Шрифт | Inter variable (самохост woff2) | OFL-1.1 |

## За флагом лицензии / решения владельца (заглушки, не бандлятся)
ComfyUI/FLUX-граф, Polotno, tldraw, NLLB, LibreTranslate, MusicGen (CC-BY-NC), ffmpeg.wasm (fallback), Piper (GPL). Web Speech STT (аудио уходит в Google): выключено по умолчанию, включается в Настройках.

## HOLD (нет эндпоинта на сервере, UI показывает HOLD и не падает)
`/v7/memory`, `/v7/translate`, `/v7/image`, `/v7/music`, `/v7/legal/*`; серверный перенос карточек доски; Bergamot/Opus-MT (локальный слой 2 перевода).

## Гардрейлы
Прозрачно ИИ, без заявлений о сознании/чувствах; три запрета в /self; юр-студия не выдумывает нормы (цитата из загруженных документов или «не найдено», везде «требует проверки юристом»); reduced-motion; цели >= 44 px.

## wow2026 (веб-дизайнер 2)
- Космо-сцены: `js/scenes.js` (процедурный SVG, светлые палитры + night для белого текста); лента ВК встык, истории, карточка-статья `js/feed.js` (шаблон выбирается по длине/структуре: hero, split, quote, list); читалка-лист.
- Библиотеки локально в `vendor/` (esbuild, без CDN): Tiptap 3.35.1, Fabric 7.4.0, WaveSurfer 8.1.1, PDF.js 6.5.438, Cropper 2.3.1, Mediabunny 1.66.5, marked 18.4, DOMPurify, Dexie, jsPDF 4.2, PptxGenJS 4, diff 9, PizZip, docxtemplater, MiniSearch. Исключение по размеру wasm/моделей: Transformers.js и Tesseract (CDN, только по явному действию).
- Пуш: `js/push.js` + `sw.js` (локальные уведомления; серверный Web Push = HOLD, нет `/v7/push/vapid`).
- Голос: орб реагирует на уровень микрофона (AnalyserNode), состояния и aria-live.
- Не сделано: Ionic-оболочка (оболочка своя на CSS), Embla, Style Dictionary, виртуализация списков, Bergamot; деплой Vercel блокирован биллингом (402).
