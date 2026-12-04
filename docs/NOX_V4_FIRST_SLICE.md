# NOX Лист 4 — первый рабочий срез: трасса «карточка → код → проверка → откат»

Источник: `docs/NOX_EXEC_4_UNIFIED_OPTIMIZATION_v4.md` (Drive `1QbdCtVKt4nUSrV5H6UVlJ-ZCSTsKNgdZ`, 2 710 776 байт, sha256 `1d09e3af7bec47e42a766876b0736ca382423587f22fd156a9ecafdb0fa21c14`, получен полностью, revision Google не выдумывается: `source.revision=null`, идентичность = export sha256).
Статус: **staging, applied=false**. Обучение OFF. Реальный эффект на модели-теле/K1 не измерялся (fixture/unit): задержка, качество RU/ES, VRAM-peak, prefill reuse = NOT_RUN.

Проверка всего среза: `python3 tools/nox_model_probe.py --suite v4-all --output state/eval/v4-all.json` (слот `control/slot160.cmd`).

| Карточка | Что сделано | Файлы | Откат |
|---|---|---|---|
| SRV-SELFWORK-014-V4-01 | task view по allowlist (`public_view`), `leak_check`, статусы HARNESS_TIMEOUT/HARNESS_ERROR/solver_error отдельно от model-fail, `validate_task_contract`, `corpus_manifest` (20+20, раздельные знаменатели), path-escape guard | `deploy/studii/vibe_code.py`, `deploy/studii/tests/test_vibe_code.py` | `git revert`; старые результаты помечать INVALID_EVALUATION, не удалять |
| SRV-SELFWORK-015-V4-01 | неизменяемый пакет (id = hash содержимого, `open 'x'`), importer карточки листа с канонической строкой, версии/дрейф/delta, идемпотентный импорт, перенос разрешения без расширения области, таблица patch→пакет→канон→base, spec-hash по цели/области/итогу/провалу/base, новые code/test ID на версию | `deploy/nox_v4/taskpacket.py`, `vibe_code.make_spec/change_goal/receipt_fresh`, `selfwork.norm` (сохраняет provenance) | `Store.rollback_projection()`; версии и события сохраняются |
| SRV-SELFWORK-019-V4-01/-02 | capability registry всего каталога (92 + кандидаты) вместо CODE_RX и B×0.6; состояния measured/partial/unknown/cold/unavailable; независимость (alias/семейство); трасса выбора/отказа; revise при провале; verified outcome → КОМБАНК (`компетенции_v4`), повтор квитанции не усиливает; гипотезы отдельно | `deploy/nox_v4/capability.py`, `exclusion_policy.json` (23), `candidates.json`, `selfwork.code_models` (флаг) | `NOX_SELFWORK_V4` не задан = прежнее поведение |
| SRV-CASCADE-004-V4-02 | карта репозитория (ast/regex/rg), бюджет токенов, явное усечение, `get_span` с blob SHA, инкрементальное обновление, ключи index/prefix cache, telemetry-gate для prefill | `deploy/nox_v4/repomap.py`, `selfwork.read_ctx` (флаг) | флаг выкл. = `files[:4]/read(12000)` |
| SRV-CASCADE-001-V4-01 | `plan_turn`: один содержательный ход holder, критик только при конфликте/риске/просьбе, механический STOP без LLM, Ledger (purpose/tokens/receipt), before/after по стадиям | `deploy/nox_v4/holder_turn.py`, hook в `deploy/razum/smart_chat.py` | `NOX_V4_HOLDER_TURN` не задан (по умолчанию выкл.) |
| SRV-OPS-030-V4-01 | реальные worktrees с проверкой (rev-parse/porcelain), настоящий three-way merge и объединённое дерево на точном tree SHA, «соло PASS / вместе FAIL» блокирует, sandbox user+mount+net ns с доказательством, один межпроцессный GPU admission, CPU-бюджет по cpu.max/affinity | `deploy/nox_v4/worktrees.py`, `vibe_code.merge_patches/integrate/receipt_valid`, `selfwork.call` (флаг) | остановить продвижение; ветки сохраняются |
| SRV-MODEL-003-V4-01 | манифест Qwen4-Strata: один pack + одна PLE + closure, 4 дисковых комплекта 34.16/44.40/39.60/49.84, optional по флагам, UNMEASURED для host/VRAM | `deploy/nox_v4/strata_manifest.py`, `strata_qwen4_manifest.json`, `model_pins.json` (`_qwen4_strata_v4`) | вернуть прежний accepted профиль; загрузка не выполнялась |
| SRV-MODEL-005-V4-01 | контракт снятия: HTTP-200 health, квитанция покрытия функция/языки/версия, artifact set, SHA-ERR блокирует, symlink-родитель, частично занятый набор, /proc UNKNOWN, st_dev/st_ino/mtime_ns/sha, lease, state machine, stop-on-partial, роль только для committed, owner_consent по plan_sha; опечатки cov исправлены | `deploy/nox_v4/removal_contract.py`, `deploy/nox_consolidate_remove.py` | **ничего не удалялось**; dry-run: `control/slot161.cmd` |

## Что ждёт владельца (гейты)

* Физическое снятие моделей: `state/owner_consent.json` → `{"consolidate_remove": {"approved_by": "owner", "plan_sha": "<sha из state/consolidate_plan.*.json>"}}` и флаг `--i-understand-physical-removal`. Пока нет `state/successor_receipts.json` (реальные RU/ES-проверки преемников) все 22 позиции BLOCKED.
* Промоут selfwork (applied=true) и включение флагов `NOX_SELFWORK_V4=1`, `NOX_V4_HOLDER_TURN=1` на живом сервере.
* Загрузка Qwen4-Strata (Ultra 28.08 + PLE Q8 21.76 GB), Ornith-1.5, Swift-1.5: ждут `owner_consent.json`. sha256 в манифесте — `CARD_CLAIMED_UNVERIFIED`; tokenizer/template, revision и release binary SHA не закреплены (на карточке отсутствуют).
* Обучение/finetune/LoRA/SFT/DPO — OFF, не затрагивалось.
