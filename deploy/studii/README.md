# deploy/studii (Кодер B) — NOX студии/голос/инфра
cascade.py (каскад: tiers disk/stream_ram/warm_gpu, аренда GPU state/gpu_lease.json, вытеснение советников по NOX_ADVISOR_EVICT_CMD) · voice.py (#16) · studio.py (#17) · legal.py (#18) · sensorium.py (#20) · models53.py (#21) · train_infra.py (#22, под гейтом TRAIN_OK, не включает).
Только stdlib; движки (whisper.cpp server :8300, ComfyUI :8188, kokoro/piper, silero onnx) подключаются лениво, нет движка -> HOLD с причиной.
Служба: `studii_service.py` :8791 (`studii_bringup.sh`; GET /health, POST /voice/* /studio/* /legal/* /sensorium /persona /media/*).
Установка: `bash deploy/studii/install.sh` (бэкап, тесты). Юр: нормы только из state/legal_corpus/{ru,es}/ — корпус пуст => HOLD.
HOLD: RU-TTS (Kokoro без русского; нужен piper+ru_RU модель), видео-генерация (нет сильной готовой модели в карте), корпус законов не загружен.

## Каскад / докачка
- `deploy/dl_daemon.py`: 10 потоков, порядок models53.priority (нано/мелкие первыми), резерв MARGIN (NOX_DL_MARGIN=8 ГБ) с оценкой размера через HF API; не влезло -> HOLD(диск) в логе.
- Генераторы (draw/sound) — тёплые веса: `with cascade.gpu("draw")` в studio.photo/video; нет ComfyUI/весов -> HOLD с причиной. Выгрузка: ComfyUI /free + NOX_ADVISOR_RESUME_CMD.
- Реестр: `python3 cascade.py registry` -> state/model_registry.json. stream_ok без диска живёт в /dev/shm (TTL NOX_SHM_TTL) и после ребута тянется заново.
- Самоулучшение: train_infra collect -> state/train_corpus/<день>/MANIFEST.json (sha); night без state/TRAIN_OK = GATED.

## Контракт GPU-аренды (для кодера A / мозга / советников / свода)
Файл `state/gpu_lease.json` = `{holder(pid),kind(draw|sound),phase(evicting|active|unloading),ts,ttl}`; API: `cascade.gpu_busy()`, `cascade.lease_info()`.
1. **Генератор в приоритете.** `studio.photo/video` -> `cascade.gpu("draw")`; `voice.tts/stt` при `NOX_VOICE_DEVICE=gpu` -> `cascade.gpu("sound")`. Аренда пишется ПЕРВЫМ (до вытеснения), поэтому `gpu_busy()` истинно с момента запроса.
2. **Советники уступают, не рвут.** Начатый запрос советника/свода доводится до конца. Перед КАЖДЫМ следующим шагом (новый советник в волне, новый раунд свода, следующий чанк саморабoты) — `while cascade.gpu_busy(): sleep(3)` (в razum это `selfwork.yield_gpu`; свод/консилиум обязан делать то же между шагами). Новые тяжёлые запросы на GPU при `gpu_busy()` не стартуют.
3. **Выгрузка и возврат.** После генерации (и при исключении): ComfyUI `/free {unload_models,free_memory}` + `NOX_UNLOAD_CMD_<KIND>` -> phase `unloading` -> аренда снимается -> `NOX_ADVISOR_RESUME_CMD`. Только когда аренда снята, советники возвращаются. Нет EVICT/RESUME-cmd -> `evict=lease_only` (честно: вытеснение держится на добровольной уступке по п.2).
4. **Heartbeat/TTL.** Долгая генерация продлевает аренду (`cascade.touch()` в опросе ComfyUI); без heartbeat аренда протухает за `NOX_GPU_LEASE_TTL` (900 с) — зависший владелец GPU не блокирует. Аренда чужого kind/живого процесса -> HOLD «GPU занят».
5. **cpu-звук без аренды.** `NOX_VOICE_DEVICE=cpu` (по умолч.): `evict=not_needed`, `gpu_busy()` не поднимается. Вложенные acquire того же kind re-entrant (выгрузка один раз на внешнем выходе).
6. **Guard.** Три запрета (`common.ban`: несовершеннолетние / реальные люди без согласия / нелегальное) проверяются ДО аренды в photo/video/tts: запрещённое не доходит до GPU.
7. **Реестр готовности.** `state/model_registry.json` -> `generators.{draw,sound}` = `{model,device,status: ready|HOLD, hold(причина), busy, weights}` + `lease`; обновляется `cascade.py registry` и автоматически на acquire/release. Проба сервера: `python3 probe_gen.py` (slot7/slot8; ничего тяжёлого не запускает).
HOLD (нет на сервере/в облаке): ComfyUI :8188 и flux-веса, piper+ru_RU модель, whisper-сервер :8300 — код пути готов, статус честно HOLD пока их нет.
