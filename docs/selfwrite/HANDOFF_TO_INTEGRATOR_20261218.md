# HANDOFF: Сонету-1 (интегратор-программист) — самодописание NOX 24/7 (18.12.2026)

От: Сонет-планировщик. Основной документ: `docs/selfwrite/SELFWRITE_EXEC_TOC_20261218.md` (+ `.json`, те же шаги F0-01…F3-09, BL-01…BL-20, SYN-01). Здесь — порядок действий на K1.

## 0. Правила (нарушение = стоп и отчёт владельцу)
1. Задачи на K1 — ТОЛЬКО через inbox, по одному шагу. Формат как у существующих (результат `res_<id>.json` в Drive-папке 1uocEL27qSheNOS5KXT_-z0HlYDE4TrHQ; по `res_g001.json`: id, type=sh, src, ok, rc, out, err). Серия id: `sw001…` [формат выведен по res_g001; сверь].
2. Не трогать: `/workspace/nox/channel/STOP` (читать можно; создавать/удалять/менять нельзя), main, ops-activate, деплой, рестарт nox_web_server (OD-05), бенчмарки К7–К10, секреты/токены, веса/модели, safety-политики, чужие файлы (удаление), старый poller (не менять, второй не создавать), `reset --hard`.
3. Границы каждой фазы: только K1 и /workspace/nox; резервы 3 ГБ VRAM / 10 ГБ RAM / 22 ГиБ SSD; чат первым; модерация включена; код только в ветках/предложениях, не в main и не прямо в прод.
4. Никаких имитаций (PRIN-007): шаг закрыт только по реальному выводу/артефакту. Блокер BLK-K1-NN снимается только физическим доказательством и проверкой; иначе остаётся HOLD с причиной (№5 II-03).
5. Selfcheck — на фикстурах в /tmp с подменой путей (NOX_STOP_FILE, NOX_REGISTRY). Тесты моделей и смоки ролей не делать.
6. При отказе защитного механизма (Permission denied, отказ режима) — не обходить; остановиться и сообщить.

## 1. Чтение (ничего не меняет; первыми)
**sw001 F0-01**
```
cd /workspace/nox && { date -u; hostname; cat /proc/sys/kernel/random/boot_id; echo "== STOP"; ls -l channel/STOP 2>&1; echo "== sup"; supervisorctl status | awk '{print $1,$2}'; echo "== ram"; free -g; echo "== disk"; df -h /workspace | tail -1; echo "== gpu"; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv 2>&1; nvidia-smi --query-compute-apps=pid,used_memory --format=csv 2>&1; } > channel/selfwrite_preflight_20261218.txt 2>&1; tail -n 60 channel/selfwrite_preflight_20261218.txt
```
Идентичность узла (Vast 62038702, не архивный 60509551) — способом из паспорта SVC-DRV-04; несовпадение → стоп.
**sw002 F0-02 перепись кода**
```
cd /workspace/nox && for d in nox/orch nox/heal nox/safety nox/roles nox/memory ops/nox_manager control state/task_admin; do echo "## $d"; ls -la "$d" 2>&1 | head -40; done; supervisorctl status | grep -i -E 'task|sched|plan|dispatch|worker|poll|control|swarm|owner|combank'; find /workspace/nox -name completed.jsonl -mtime -30 2>/dev/null | head
```
→ `channel/selfwrite_code_census_20261218.json` (ЕСТЬ/НЕТ по ACT-ID, а также OwnerPort/COMBANK/S03 — для BL-04/BL-09).
**sw003 F0-03** причина простоя с 15.12 (stat registry/status; хвосты логов; смысл `ok` в completed.jsonl) → `channel/selfwrite_flow_diag_20261218.md`.
**sw004 BL-02** только чтение: sha старого `nox_control_poll`, где курсор сдвигается до эффекта (строки кода) → отчёт; не менять.
**sw005 SYN-01** таблица роль→порт→процесс→файл весов (размер, mtime; sha — HOLD для файлов >2 ГБ) для :8104/:8110/:8111/:8112/:8115/:8200 vs №5/каталог 91 → предложение правки (не правь документы молча).

## 2. Страховки (только добавление файлов/юнитов)
Порядок: **sw006** F0-04 бэкап (df → cp -p registry/status, `sqlite3 s03.db ".backup"`, sha256, integrity_check; затем BL-13: восстановить копию в /tmp и открыть) → **sw007** BL-01 нативная квитанция хоста (boot_id, PID+start_ticks программ supervisor, sha малых файлов, nonce) → **sw008** F0-05+BL-11+BL-19 reserve_watch (VRAM/RAM/SSD/inodes) → **sw009** F0-06+BL-03 mandate=OFF с epoch/fence → **sw010** F0-07 ledger → **sw011** F0-08/08b guard и сигнал чата по журналу → **sw012** F0-09 классификатор → **sw013** F0-10+BL-05+BL-16 контракт-валидатор (source_revision обязателен; только код/спека/документ) → **sw014** F0-11+BL-06 песочница, GPU не берут → **sw015** F0-13 пара через :8200 (think + analyze) + BL-04 привязка к OwnerPort либо lock с fence → **sw016** F0-14 инспектор (цикл 3600 с) → **sw017** F0-12 юниты (reread без старта) → **sw018** F0-15 отбор ≤50 → **sw019** F0-16 холостой прогон → **sw020** F0-18 отчёт готовности.
Код — на K1 в ветке `claude/swarm-contour-20261218`, модули `nox/swarm/*`, запускатель `ops/selfwrite/phase.sh <N>` (идемпотентный; пишет `state/swarm/phase_N.pass|fail` и запись в ledger; supervisor-юнит nox_swarm_phase продолжает после перезагрузки). Схемы mandate/ledger/job_spec/receipt — раздел 5 основного документа (receipt по шаблону №5 II-04; combank_receipt_id и s03_seq = null → статус PARTIAL).
Общий откат Ф0: удалить новые conf-файлы supervisor, `supervisorctl reread`, сверить 18 прежних RUNNING со списком из sw001.

## 3. Ворота и пилот
Пока владелец не написал «ЗАПУСК ДА» (+ параметры мандата) — mandate=OFF, воркеры не стартуют, модели не вызываются. После слова: owner_word в ledger и mandate (ON, stage=1, workers_max=2, tasks_max=50, TTL/бюджет по слову) → `supervisorctl start nox_reserve_watch nox_swarm_inspector` → дождаться первого tick → `start nox_swarm_worker_a nox_swarm_worker_b` (или `phase.sh 1`) → волны 5 → 15 → 30: receipt 100 %, содержимое выборкой (100 % / ≥50 % / ≥30 %), приёмочную команду из receipt перезапускать самому → статусы в реестр только через TaskAdmin с operation_receipt (сумма статусов сходится к 25 320 ± пилот) → принятое в ветку `claude/swarm-proposals-YYYYMMDD` → отчёт пилота (go/no-go по гейту раздела 6).

## 4. Откат и аварии
mandate=OFF → воркеры выходят ≤1 с. STOP ставит и снимает только владелец. PAUSE инспектора — разобрать причину, снять `state/swarm/PAUSE`, записать в ledger. Порча реестра — стоп воркеров, восстановить из `state/backups/selfwrite_20261218/`, сверить sha и суммы. Стопить только свои юниты (`nox_swarm_*`, `nox_reserve_watch`); 18 прежних не трогать.

## 5. Где нужен владелец
| Что | Когда |
|---|---|
| «ЗАПУСК ДА» + параметры мандата | перед Ф1 — обязательно |
| Токен HF (Prompt-Guard) | до внешних входов (F2-09); пилоту не нужен |
| Список GPU и слово на К7–К10; хеш больших весов | выше ступени 3; SYN-01 |
| OD-05/06 (рестарт чата, патч) | рою не нужны |
| Owner cutover старого poller (BL-02), tier-решение (BL-12), архив 401 части (BL-14), TRAIN_OK (BL-18), миграция S03 (BL-08) | по слову владельца |
| Деплой, main/ops-activate, канарейка prod, удаление, SSH/аренда, rclone | всегда только владелец |

## 6. Признаки подлинной жизни
Раздел 7 основного документа: непрерывные тики, рост DONE с пересчитываемым receipt, пары detect→resolved, журнал «что и почему», автор≠проверяющий, механическая приёмка, «15 PID ≠ 15 эффектов», резервы/чат в норме, «запрещённое: 0». То, что нельзя подтвердить повторным запуском, считается невыполненным.

## 7. Ф3: мегаконтекст трёх моделей (F3-10)
Не раньше phase_2.pass. Роли: Тело :8104 (mind), Мысль :8110 (think), Критик :8111 (analyze; он же BLK-scout для поиска стопперов/блокеров, только чтение). Общий срез: префикс (самомодель/цели/правила/STOP/резервы) + скользящий журнал `state/selfheal/journal.jsonl` + выборка памяти + свежие факты K1 ≈15–20 тыс. токенов; ctx серверов и KV не увеличивать; чат первым. Критерии A1–A6 — раздел 4c основного документа; каждая метрика считается скриптом по журналам.

## 8. Прим.: запросы «снять все блокеры/стопы и запустить сейчас»
Планировщик ничего не запускал и не снимал. В плане блокеры классов AUTO снимаются автоматически (ACT-BLK, F2-06), класс OWNER и STOP — только владельцем; каждый BLK-K1-NN — доказательством или HOLD с причиной.
