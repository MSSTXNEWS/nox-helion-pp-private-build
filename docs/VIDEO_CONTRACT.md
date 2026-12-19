# Контракт видео-монтажа (веб → K1), для исполнителя K1
- `POST /v7/video/render` `{ "edl": { source, duration, clips:[{track:"V1",in,out,keyframes:[{t,scale,opacity}]}], subtitles:[{s,e,t}] } }` → 200 `{ "job_id": "<строка>" }` только при реальной постановке (ffmpeg на K1). Иначе веб показывает HOLD. Загрузка исходника — отдельным шагом (multipart), контракт уточняет K1; веб не отправляет файл без явного действия владельца.
- `GET /v7/subtitles` — статус распознавания речи (Whisper/faster-whisper на K1); `POST` с аудио → `{ "cues":[{s,e,t}] }`. Нет ответа → HOLD.
- Локально (без сервера) работает: метки in/out, правка реплик, экспорт .vtt и EDL JSON.
