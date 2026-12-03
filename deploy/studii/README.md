# deploy/studii (Кодер B) — NOX студии/голос/инфра
cascade.py (каскад: tiers disk/stream_ram/warm_gpu, аренда GPU state/gpu_lease.json, вытеснение советников по NOX_ADVISOR_EVICT_CMD) · voice.py (#16) · studio.py (#17) · legal.py (#18) · sensorium.py (#20) · models53.py (#21) · train_infra.py (#22, под гейтом TRAIN_OK, не включает).
Только stdlib; движки (whisper.cpp server :8300, ComfyUI :8188, kokoro/piper, silero onnx) подключаются лениво, нет движка -> HOLD с причиной.
Установка: `bash deploy/studii/install.sh` (бэкап, тесты). Юр: нормы только из state/legal_corpus/{ru,es}/ — корпус пуст => HOLD.
HOLD: RU-TTS (Kokoro без русского; нужен piper+ru_RU модель), видео-генерация (нет сильной готовой модели в карте), корпус законов не загружен.

## Каскад / докачка
- `deploy/dl_daemon.py`: 10 потоков, порядок models53.priority (нано/мелкие первыми), резерв MARGIN (NOX_DL_MARGIN=8 ГБ) с оценкой размера через HF API; не влезло -> HOLD(диск) в логе.
- Генераторы (draw/sound) — тёплые веса: `with cascade.gpu("draw")` в studio.photo/video; нет ComfyUI/весов -> HOLD с причиной. Выгрузка: ComfyUI /free + NOX_ADVISOR_RESUME_CMD.
- Реестр: `python3 cascade.py registry` -> state/model_registry.json. stream_ok без диска живёт в /dev/shm (TTL NOX_SHM_TTL) и после ребута тянется заново.
- Самоулучшение: train_infra collect -> state/train_corpus/<день>/MANIFEST.json (sha); night без state/TRAIN_OK = GATED.
