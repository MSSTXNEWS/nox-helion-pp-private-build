# NOX — ТЗ: Слой 1. Оптимизация машины (K1) · 18.12.2026

Фундамент: сначала среда, потом функции. Резервы 3 GB VRAM / 10 GB RAM / 22 GiB SSD и STOP /workspace/nox/channel/STOP неприкосновенны.

Все команды K1 исполняются штатным каналом основным агентом (очередь K1 этим ТЗ не трогается). «Smoke» = один функциональный запрос, не бенчмарк; пока нет слова владельца (OD-16) приёмка идёт по /health, журналам и py_compile.

| ID | Цель | Вход → выход | Пути и команды (Диск / интернет / репо / K1) | Приёмка (evidence) | Кто · порядок · зависит |
|---|---|---|---|---|---|
| M-01 | Паспорт железа K1 только чтением | nvidia-smi -L/-q, free -g, lscpu, df -h → channel/hw_20261218.json | K1: /workspace/nox/channel/; без нагрузки | файл есть, поля GPU/VRAM/RAM/ядра/диск заполнены | K1-агент · 1 · — |
| M-02 | Сторож резервов 3/10/22 | cgroup memory.max/current, nvidia-smi --query-gpu, df → state/reserve.json каждые 30 с | K1: ops/nox_manager/reserve_watch.py (новый, ~40 строк); supervisor-юнит | при нарушении резерва state/reserve.json=BREACH и новые загрузки моделей получают HOLD; py_compile OK | Sonnet-A пишет, Sonnet-B проверяет · 2 · M-01 |
| M-03 | STOP на каждом обороте | stat STOP → пауза воркеров и прерывание стрима чата | K1: web/pkg/server/chat_core.py (флаг), nox/orch/boot.py | создание файла STOP → в журнале stop_ack за ≤5 с; удаление → возобновление | Sonnet-A · 2 · M-02 |
| M-04 | Каскад :8111 под supervisor | ik_llama-server -fa on -rtr (сейчас вне supervisor) → юнит с backoff | K1: features/cascade_ik_cmd.txt; откат channel/cascade_old_cmd.txt.bak_20261218 | supervisorctl status показывает RUNNING, /health :8111 200 | K1-агент · 3 · M-03 |
| M-05 | Рестарт nox_web_server для chat_roles (решение владельца OD-05) | бэкап chat_core.py.bak_20261218_integ → рестарт → маршрут через :8200 | K1: state/chat_roles.off как мгновенный откат | /health 200; в журнале хода роль=alias; откат файлом за 1 с | K1-агент · после слова владельца |
| M-06 | Флаги llama.cpp по железу | KV-cache q8_0, -fa, --threads=физ.ядра, --n-cpu-moe для MoE (A1/Bolt), -ngl по таблице M-09 | Интернет: ik_llama.cpp/llama.cpp README; K1: файлы cmd в features/ | сервер стартует, /health 200; скорость сравнивается только по живым логам (без бенчмарков) | Sonnet-A · 4 · M-01, MOD-11 |
| M-07 | Совпадение CUDA/драйвера со сборкой | сравнить driver/CUDA и arch сборки; при расхождении пересобрать -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=<cc> | Интернет: llama.cpp build docs; K1: bin/*.bak_YYYYMMDD | бинарь запускается, старый сохранён .bak | K1-агент · 4 · M-01 |
| M-08 | Приоритеты процессов: чат первым | фон (ingest/rag/обучение) nice 19 + ionice idle; чат без понижения; cgroup cpu.weight | K1: ops/nox_manager/prio.sh | ps -o ni показывает 19 у фоновых; чат 0 | Sonnet-B · 3 · M-02 |
| M-09 | Таблица раскладки VRAM/RAM/CPU по ролям | измерить RSS и VRAM по /proc и nvidia-smi → docs/tz/placement.json | K1: чтение; репо: docs/tz/ | сумма ≤ железо − резервы; каждая роль имеет место и порт | Sonnet-A · 3 · M-01 |
| M-10 | Уборка кешей без вопросов (правило 25.11) | белый список: pip/npm/hf tmp, build/*, *.bak старше 14 дней; НЕ models/warm, НЕ веса | K1: ops/nox_manager/clean.sh --dry-run → затем --apply | отчёт channel/clean.json: что и сколько GiB; models/warm нетронут | K1-агент · 5 · M-02 |
| M-11 | Ротация логов и журналов | logrotate/ограничение размера journal и channel/*.log | K1: /etc/logrotate.d либо cron в ops/ | рост логов ≤ лимита; свободно ≥ 22 GiB | Sonnet-B · 5 · M-10 |
| M-12 | Сторож здоровья :8104/:8110–:8112/:8115/:8200 | GET /health каждые 30 с → state/health.json; рестарт с backoff; при STOP не рестартовать | K1: nox/heal/watchdog.py (ACT-HEAL-01/02) | убийство одного процесса → возврат ≤30 с в журнале (по факту живого сбоя, без хаос-теста) | Sonnet-A+B пара · 4 · M-04 |
| M-13 | Подъём после перезагрузки (REBOOT_PERSIST) | порядок body → brain → cascade → taskadmin → воркеры | K1: supervisor autostart=true; nox/orch/boot.py | проверка конфигом: autostart у всех юнитов (чтение) | K1-агент · 5 · M-12 |
| M-14 | Резервные копии памяти и состояния | ежечасный снимок s03.db и state/ с ротацией 3; внешняя копия на Диск/ПК — после авторизации rclone (OD-12) | K1: ops/backup_state.sh | локальный снимок есть и открывается sqlite3 PRAGMA integrity_check | Sonnet-B · 4 · M-10 |
| M-15 | Открытые порты и сеть | список слушающих портов ↔ реестр портов; закрыть лишнее | K1: ss -ltnp (чтение) | все порты в реестре или помечены | Sonnet-B · 6 · M-09 |
