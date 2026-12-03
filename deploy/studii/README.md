# deploy/studii (Кодер B) — NOX студии/голос/инфра
voice.py (#16) · studio.py (#17) · legal.py (#18) · sensorium.py (#20) · models53.py (#21) · train_infra.py (#22, под гейтом TRAIN_OK, не включает).
Только stdlib; движки (whisper.cpp server :8300, ComfyUI :8188, kokoro/piper, silero onnx) подключаются лениво, нет движка -> HOLD с причиной.
Установка: `bash deploy/studii/install.sh` (бэкап, тесты). Юр: нормы только из state/legal_corpus/{ru,es}/ — корпус пуст => HOLD.
HOLD: RU-TTS (Kokoro без русского; нужен piper+ru_RU модель), видео-генерация (нет сильной готовой модели в карте), корпус законов не загружен.
