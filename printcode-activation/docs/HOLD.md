# HOLD — что НЕ включено / не подтверждено

Весь пакет: reference-only, T0/HOLD_NATIVE_EVIDENCE. Не запускался на K1, не деплоится. Тесты tests/ — сборочная проверка в клоне (TL1), не нативное доказательство.

## Не включено из архива (HOLD)
- CAN-CODE-008..012, 021, 023, 024, 026 — исходники внутри ZIP: не распаковывались, нет SHA/ревью.
- CAN-CODE-016..018, 037 — многотомные/зашифрованные (нужны сборка частей + SHA).
- CAN-CODE-005/006/022 — справочные (печатные скрипты, серверные launch/teachers_warm), в runtime не берутся.
- CAN-CODE-025, 028..039 — бинарники/EXE, GitHub/GitLab ветки, Vercel, Notion — не перенесены.
- CAN-CODE-013 (K1 poller p03: nox_control_poll_source/v4_active, installer) — НЕ включён: poller исполняет control/slotN.cmd из удалённого git-репозитория (удалённое исполнение кода), установка — только владельцем после трёхстороннего diff по SHA (BLK-017). Точка стыка: nox.orch.boot / ACT-START, TODO(K1-native).
- CAN-CODE-001/002 (01_catalog, 03..06, 11..16 CLI) и CAN-CODE-004 (21_taskadmin_entry.patch, 22..26) — не вендорены (на Drive, не сверены SHA); интеграция по месту: PREFLIGHT/resource_probe/TaskAdmin-entry — HOLD до ревью и теста в клоне.
- CAN-CODE-003 nox3_owner.py — вендорен как справочный, адаптером НЕ используется (импортирует nox3_store, которого нет в выборке): HOLD_DEPENDENCY.
- CAN-CODE-007 (V25 print/runner K1, diagnostic/launch shell/cmd) — не включён (shell/cmd на K1 не запускать).

## Включено (вендорено дословно, SHA в nox/vendor_archive/SHA256SUMS.txt)
02_ledger.py, 06_journal.py, 06_next_task.py, 06_patch_gate.py, 06_ingest_native_queue.py, 06_relay_watchdog.py, nox3_gate.py, nox3_card.py (+ справочно nox3_owner.py).

## TODO нативных тестов на K1
Пороги resource_gate.STEP_REQ; схема TaskAdmin vs живой TaskAdmin; health-эндпоинты /chat,/council,/svod; AWAY_TTL; подписанные мандат/манифест ядра владельца; реальный model backend (ModelBackend); прогон sandbox (unshare -n); канарейка и rollback; WebAuthn-passkey для cool-off.
