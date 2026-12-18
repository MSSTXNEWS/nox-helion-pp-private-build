# nox_unhold
Служба 24/7: сбор HOLD → диагноз причины (AUTO/ADVISOR/OWNER) → один шаг runbook → квитанция проверенного факта.
Режимы: `state/unhold/MODE` = diagnose (по умолчанию) | apply. STOP (`channel/STOP`) только читается.
Файлы: ledger.json, receipts.jsonl, OWNER_QUEUE.md, ADVISOR_QUEUE.jsonl, ADVISOR_NOTES.jsonl, LESSONS.md, HOURLY.md, status.json, heartbeat.json.
APPLY: ≤3 исправлений за цикл, волны 3→10→30 после 2 зелёных циклов, любой провал → 3. Попыток 3 с паузой 10/40/160 мин, затем карантин.
Остановка: `supervisorctl stop nox_unhold`; откат: `rollback.sh`. Тесты: `python3 tests/test_unhold.py`.
Не автоматизировано в v1 (см. runbooks/not_implemented.yaml): пересборка реестра, model_truth, перепостановка задач, ротация чужих логов.
