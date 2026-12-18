# NOX accel (branch claude/accel-20261218)
Ускорители/адаптеры. Ничего не применяется к работающим сервисам. Всё в `/workspace/nox/accel/`.
| Модуль | Что | Готовое | Самописное |
|---|---|---|---|
| nox_codec | типизированная шина (opcode, typed IR, blake2b-8 digest, schema v1, seq, права), msgpack+zstd, unix-сокет, мост код↔текст, адаптер журнала мыслей | msgpack, zstandard | схемы/права/кадр |
| nox_swap_policy | HOT/WARM/COLD → config для llama-swap (отдельный порт 8290, управляемые модели ≥8300) | llama-swap (MIT) | политика+валидатор |
| nox_prefix_cache | общий префикс мегаконтекста + slot save/restore llama.cpp | штатный /slots | хеш/манифест/оркестрация |
| ingest | идемпотентный конвейер «поглощения» в память | — | план+скрипт |
Включить: `install/install.sh`; swap: `python -m nox_swap_policy.cli policy.yaml > configs/llama-swap.yaml; nox_swap_policy/run_swap.sh start`. Откат: `install/rollback.sh`.
Тесты (CPU, без моделей): `python -m pytest tests`. Латентный (тензорный) обмен — только внутри одной архитектуры с обученным проектором; здесь код-уровень + текст на границе.
