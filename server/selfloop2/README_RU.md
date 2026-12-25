# NOX selfloop — автономный цикл 24/7 (патч по Канону v9.0)

Одна служба `selfloop.py` (python3 stdlib + requests). Всё пишется только в `/workspace/nox/staging`.

## Что делает
1. **Запуск (preflight):** 4 маяка STOP (`channel/STOP`, `STOP`, `state/STOP`, `/run/nox/STOP`) + `NOX_STOP=1` → STOP; свободно на SSD ≥ 22 ГиБ, иначе HOLD; каскад живой по `GET http://127.0.0.1:8200/v1/models`, иначе HOLD.
2. **Самодописание (staging):** потребность (`staging/needs/*.json`) → реальный вызов модели через `http://127.0.0.1:8200/v1` → **предложение** `staging/proposals/P-*.json` (`mode=proposals-only`, `allow_deploy=false`). Код кандидата лежит только в `staging/candidates/<id>/`. Проверки: deny-содержимое, политика пути, `py_compile`, тесты кандидата, `gitleaks`, `semgrep`. Только если ВСЕ PASS и запущен лидер K1 (`NOX_ROLE=leader`, `NOX_NODE=K1`) — файл копируется в разрешённое живое место (`ops/generated`, `tools/generated`, `web/generated`, `organs/generated`) с бэкапом в `staging/backups/<id>` и проверкой SHA-256 после записи.
3. **Самолечение:** watchdog только читает (HTTP-пробы) и пишет отчёт-квитанцию. Служб не перезапускает. Единственное «лечение» — проверка и восстановление собственных файлов selfloop из бэкапа в staging.
4. **Самоулучшение:** замер (3 реальных вызова модели) → гипотеза от модели (параметры `interval`, `max_tokens`, `temperature` в границах) → замер кандидата → ACCEPT, если успех не хуже и задержка ≤ 0,95 от базы, иначе REJECT. Результат — только `staging/state/tuning.json`.

Каждое решение — JSON-квитанция в `/workspace/nox/staging/receipts` (PASS/FAIL/HOLD/STOP/SKIP/ACCEPT/REJECT/PROMOTED/ROLLED_BACK/REPORT).

## Чего НЕ делает
- Не меняет ядро, `services/nox_core`, `organs/channels`, `patches`, `deploy/supervisor`, `secrets`, `bonds`, `channel`, `state/TRAIN_OK`, `config/soul/core.yaml`, веса и модели (deny-список приоритетнее allow-списка).
- Не управляет supervisor, не отключает защиты, аудит, модерацию, STOP.
- Не удаляет файлы (откат нового файла = перенос в `staging/quarantine`).
- Не требует ключей и паролей; секреты в коде кандидата → FAIL.
- Не симулирует: нет ответа модели, нет `semgrep`/`gitleaks`, нет тестов → HOLD/FAIL, никогда не PASS (PRIN-007).
- Не запускается сам: `autostart=false`.

## Установка и запуск (делает лидер K1)
```
bash install_selfloop.sh                      # только копирует в staging
NOX_ROLE=leader NOX_NODE=K1 python3 /workspace/nox/staging/selfloop/selfloop.py --preflight
NOX_ROLE=leader NOX_NODE=K1 python3 /workspace/nox/staging/selfloop/selfloop.py --once
```
Постоянная служба: лидер сам копирует `selfloop.conf` в каталог конфигов supervisor и стартует `nox_selfloop`. Без `NOX_ROLE=leader` промоут невозможен (HOLD), второй экземпляр не стартует (flock).

## Как откатить
- Конкретное применение: `python3 selfloop.py --rollback P-<id>` (восстановление из `staging/backups/<id>`; новый файл уходит в `staging/quarantine`).
- Остановить цикл: создать любой маяк STOP (например `touch /workspace/nox/state/STOP`) — цикл завершится.
- Полностью убрать патч: лидер убирает программу `nox_selfloop` из конфигов supervisor и выводит каталог `staging/selfloop` из обращения; живое ядро патч не менял.

## Тесты
`python3 test_selfloop.py` — 22 проверки на моках (мок-каскад, поддельные semgrep/gitleaks, временный корень): STOP, диск, каскад, deny-список, path traversal, proposals-only, отказ при semgrep, HOLD при отсутствии инструментов, лидер, идемпотентность, откат, flock, самолечение, самоулучшение.
Реальные semgrep/gitleaks/каскад на K1 этими тестами НЕ проверены — только на первом `--once` лидером.
