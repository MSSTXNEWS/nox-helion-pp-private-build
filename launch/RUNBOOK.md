# Runbook самолечения/запуска (NOX, 18.12.2026)
Стоп: `touch /workspace/nox/channel/STOP` (службы простаивают, удаление файла — продолжают). Откат служб: `bash /workspace/nox/services/bootstrap.sh --rollback`.
Здоровье: `supervisorctl status | grep nox_svc_`; `python -m nox_svc.<имя> --health` (PYTHONPATH=/workspace/nox/services). Журнал: state/selfheal/journal.jsonl; панель: state/self_panel.json; тесты: state/self_tests.json.
Симптомы: служба FATAL -> `tail logs/nox_svc_<имя>.log`, rollback одной службы: `supervisorctl stop nox_svc_<имя>`; reserve_breach -> службы не вызывают модели; chat_busy -> фоновые вызовы пропускаются.
Пилот: pilot_select.py -> pilot_run.py (лимит 3 слота, TTL 24ч); засчитывается только receipt ok=True.
Запрещено службам: секреты, main/ops-activate, удаление весов/данных, отключение модерации.
