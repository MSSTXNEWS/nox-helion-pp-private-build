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
