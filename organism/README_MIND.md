# nox mind extras (ветка claude/nox-mind-20261218)
Что: `nox_organism_core/extras/` — критик think→analyze, калибровка T5 (Brier/latency), непрерывность T7, граф убеждений с неизменяемым ядром, пробник модерации, цикл ≥15 мин из `life.tick`. Без демона, stdlib, без заявлений о сознании.
Отвергнуто из v7: фиктивный continuity=1.0 на первом снимке; константная ставка 0.82; самотест critic_ok=True; «5 сил» с вбитыми impact/risk; voice capsule с придуманными DA/NE/5HT (дублирует neurochem); демон supervisor; перезапись SOUL.md/goals.
Установка (только через канал K1): `bash organism/deploy/mind_install.sh` (dry-run) → `--apply` (MIND_MODE=dry). Включить live: `echo live > /workspace/nox/soul/MIND_MODE`. Выкл: `touch soul/MIND_OFF`. Откат: `mind_rollback.sh` (данные state/mind сохраняются).
Файлы данных: state/mind/{calibration_metrics,continuity,cycle_latest,beliefs,moderation_probe}.json, predictions.jsonl, revisions.jsonl.
Честные пороги: t5_pass=None пока resolved<10; continuity=None на первом снимке; NO_VERDICT при пустом/нечитаемом ответе критика (не PASS); цикл уступает чату и STOP.
`mind_tokens.sh` — патч role_call; на K1 пол токенов уже есть (REASONING_FLOOR) — не применять.
Тесты: `python3 -m unittest discover -s organism/tests` (42).
