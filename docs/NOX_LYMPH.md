# NOX ЛИМФА (`nox_lymph`) — авто-очистка диска 24/7

Реализация: `deploy/nox_lymph_daemon.py`, установка `deploy/nox_lymph_install.py`, слот `control/slot175.cmd`, бутстрап `deploy/nox_lymph_bootstrap.sh`, тест `deploy/tests/test_nox_lymph.py`.
Supervisor-программа `nox_lymph` (autostart/autorestart), канал №11 `lymph` в `nox_channels` (перезапускается 24/7-демоном каналов). Конфиг `state/lymph.json`. Отчёт `control_reports/lymph.txt`.

**По умолчанию DRY-RUN** (`enabled:false`): печатает план, ничего не удаляет. Живое удаление: `"enabled": true` в `state/lymph.json`. Откат: `"enabled": false` (демон подхватывает конфиг каждый проход).

Пороги (переопределяемы): `start_clean_pct` 85, `target_pct` 75, `hard_warn_pct` 95, `shm_start_pct` 85, `period_s` 180, `big_mb` 500.

| Уровень | Что | Условия |
|---|---|---|
| 1 (сама) | недокачки `*.part/.incomplete/.tmp`, битые шарды неучтённых весов, core-dumps, кэши pip/npm/hf(xet, downloads, datasets, blob-сироты)/torch/triton, `__pycache__`/`*.pyc`, `/tmp`-мусор >24ч, ротированные логи >7 сут, усечение логов >100 МБ (хвост 5 МБ, только писатели с O_APPEND), `control_reports/*` сверх последних 100, бэкапы сверх 3, пустые каталоги | не открыто процессом, не в белом списке, возраст, строка в `state/lymph_manifest/*.jsonl` до удаления |
| 2 (с доказательством) | немапнутые веса-сироты ≤ `big_mb`; веса-сироты в `/dev/shm` вне `/dev/shm/nox*` с побайтным двойником на диске | sha256 + манифест (fsync) + вторая независимая сверка (свежая карта, свежий /proc, supervisor-конфиги, cmdline, тот же size/mtime) + возраст ≥6 ч |
| 3 (только владельцу) | крупнее порога, единственные копии в `/dev/shm`, `models/shm_offload/orphans/*`, карантин `_to_delete`, дубли (sha), HF-хаб, битые шарды МАПНУТЫХ моделей | `state/lymph_proposals.json` с sha; авто-удаления нет |

Белый список (никогда): `control_repo`, `state`, `ops`, `venv`, `agent`, `selfwork`, память M0–M7/`memory`, пути flux/diffusion/controlnet/unet, всё из `model_map.json`, `model_pins.json`, манифестов ролей (`cpu_roles`, `integration_report`, `consolidated_roles`, `nox_compute.env`…), всё открытое процессами. Если `model_map.json` не найден/мал или ни один его путь не существует на сервере, или /proc слеп (не root) — Уровни 2/3 по весам отключаются.

Установка (мега-команда): `ssh <сервер> 'bash /workspace/nox/control_repo/deploy/nox_lymph_bootstrap.sh'` либо слот 175. Ручной прогон: `python3 -I ops/nox_lymph_daemon.py --once --dry-run`.
