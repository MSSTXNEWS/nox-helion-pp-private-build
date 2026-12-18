# NOX — ТЗ: Слой 3. Связки и настройки · 18.12.2026

Каскад MEMORY→S0→R0→A1→S1→A2→R1→S2→evidence fusion→BODY→review→memory; прокси :8200 с ролями mind/think/analyze/reflex/translate; чат всегда первым.

Все команды K1 исполняются штатным каналом основным агентом (очередь K1 этим ТЗ не трогается). «Smoke» = один функциональный запрос, не бенчмарк; пока нет слова владельца (OD-16) приёмка идёт по /health, журналам и py_compile.

| ID | Цель | Вход → выход | Пути и команды (Диск / интернет / репо / K1) | Приёмка (evidence) | Кто · порядок · зависит |
|---|---|---|---|---|---|
| WIR-01 | Карта ролей прокси :8200 | role→порт→модель; единый JSON | K1: ops/nox_manager/role_aliases.json | python -I features/router/role_router.py → ROUTER_SELFTEST OK | Sonnet-A · 1 · MOD-09 |
| WIR-02 | chat_core через алиасы | _p3_direct8104 → :8200; fallback прямой :8104 | K1: web/pkg/server/chat_core.py; features/chat_core_roles.patch | py_compile OK; state/chat_roles.off откатывает | сделано 18.12, ждёт M-05 |
| WIR-03 | Оркестратор каскада | модуль nox/orch/cascade.py: стадии, таймауты, пропуск стадии при STOP/нагрузке, режимы fast/auto/deep | Репо: новый файл; Диск: 1PWjclBz | юнит-тест на заглушках-эмуляторах ролей (локально, без K1) | Sonnet-A код · Sonnet-B ревью · 3 · WIR-01 |
| WIR-04 | Сигнал «владелец активен» | файл state/owner_active с TTL 60 с, ставит chat_core; воркеры читают и уступают | K1: nox/orch/resource_gate.py (ACT-RUN-02/04) | при ходе чата фоновые задачи получают pause за ≤2 с (журнал) | Sonnet-A · 3 · M-08 |
| WIR-05 | Суперкод между ядрами | валидатор по supercode_v12_contract.json; обычный текст между ядрами запрещён | Репо SUPERCODE_ONLY_V12_13; Диск 1nnnZVO4 | валидатор отклоняет текст и принимает пример из контракта | Sonnet-B · 5 · — |
| WIR-06 | Поиск → доказательства | T-Search + trafilatura/markitdown → evidence fusion (источник, дата, фрагмент ≤15 слов) | K1: features/ingest/loaders.py | в ответе deep есть список источников с URL | Sonnet-A · 4 · MOD-06 |
| WIR-07 | Память RAG | bm25s + sqlite-vec + bge-m3 + flashrank над s03.db; чтение и запись каждый ход | K1: features/rag/memory_search.py; config.json | факт, записанный в ходе N, находится в ходе N+1 (smoke по слову владельца) | Sonnet-A · 4 · MOD-13 |
| WIR-08 | Структурные выходы | instructor/json-repair через :8200 JSON mode для диспетчера и ревизора | K1: features/struct/structured.py | схема-валидатор принимает 5 образцов из фикстур | Sonnet-B · 5 · WIR-01 |
| WIR-09 | PII-фильтр перед журналом и памятью | presidio + spaCy ru/en + GLiNER | K1: features/pii/pii_filter.py | фикстура с телефоном/почтой → в логе маски | Sonnet-B · 4 · — |
| WIR-10 | Перевод в цепочке | Hy-MT3 для RU↔EN запросов поиска и ответа; отключается если язык совпал | K1: alias translate | журнал хода: translate вызван только при смене языка | Sonnet-A · 6 · MOD-08 |
| WIR-11 | Контракт SSE для веба | события stage / token / advisors / draft / suggest / done.meta{models,advisors,latency} — JSON-схема | Репо: docs/tz/contracts/sse_events.json (новый) | схема валидирует 3 образца; веб-ТЗ ссылается | Sonnet-A · 2 · — |
| WIR-12 | Сводный /health/all | честные LIVE/DEGRADED/OFFLINE только из проб; имя активной модели | K1: web/pkg/server; страница Мониторинг | при остановке одного порта статус DEGRADED, не LIVE | Sonnet-A · 5 · M-12 |
| WIR-13 | Цепочка отказа | BODY недоступен → T-pro соло → честный OFFLINE с причиной | chat_core + WIR-12 | журнал: fallback_level; в чате плашка | Sonnet-B · 6 · WIR-12 |
| WIR-14 | Диспетчер и его дубль | использовать существующий диспетчер, дубль = второй процесс того же кода (новых диспетчеров нет — правило ЕИЛ 17.12; см. OD-13) | K1: nox/orch/taskadmin.py | два процесса, взаимный рестарт по health | Sonnet-A · 6 · M-12 |
| WIR-15 | Мастер-промпты страниц | страница графики/обучения/студий передаёт мастер-промпт автоматически | Репо: web/src/pages/*; Диск: 1XftQaaA, 1jrlk01S (Прил. D) | запрос со страницы графики несёт role=designer в мета | Sonnet-A · 7 · WIR-11 |
