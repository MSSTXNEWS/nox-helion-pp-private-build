# NOX · ночной бэклог саморабота (STAGING)

Механизм: `deploy/razum/selfwork.py` читает `state/selfwork/queue.jsonl` (`{id,type,desc,files}`) и пишет результаты в `state/selfwork/out/<id>/` (`MANIFEST.json`, `applied=false`). Задачи грузит `deploy/selfwork_load_night.sh` (в начало очереди, дубли по id пропускаются, бэкап очереди). Движок = инференс код-моделей: он готовит разбор/патч/тесты, но ничего не применяет. Проверки «готово» выполняет `deploy/night/nox_night_probe.sh <check>` (read-only).

Допущение: движок не исполняет код; «done check» запускает NOX/поллер отдельно, результаты в `state/night/probe_*.json`.

| # | id | Задача | Тип | Нужно одобрение Создателя |
|---|---|---|---|---|
| 1 | `night-01-council_reliability` | council_reliability: советники через шлюз :8793 | code | нет |
| 2 | `night-02-cascade_invariants` | cascade_invariants: тесты дизайна каскада | code | нет |
| 3 | `night-03-illustrate_selfcheck` | illustrate_selfcheck: иллюстрации + фоллбек | code | нет |
| 4 | `night-04-post_load_roles_check` | post_load_roles_check: проверка ролей ПОСЛЕ загрузки моделей | task | нет |
| 5 | `night-05-review_integrate_feature` | review_integrate_features_P0: ревью и стейдж-прогон | code | **ДА** — реальный запуск в /workspace/nox (не стейдж-корень) = одобрение Создателя |
| 6 | `night-06-review_web_redesign` | review_web_redesign: превью карточного UI | task | **ДА** — ПЕРЕКЛЮЧЕНИЕ live на редизайн = только Создатель |
| 7 | `night-07-perf_baseline` | perf_baseline: замер каскада до оптимизаций | task | нет |
| 8 | `night-08-perf_parallel_advisors` | perf_parallel_advisors: параллельные советники (A/B) | code | **ДА** — включение флага вживую = одобрение Создателя |
| 9 | `night-09-perf_prompt_kv_cache` | perf_prompt_kv_cache: кэш промпта / KV | code | **ДА** — правка llama-swap/перезапуск = одобрение Создателя |
| 10 | `night-10-perf_streaming_polish` | perf_streaming_polish: потоковая отдача | code | **ДА** — включение вживую = одобрение Создателя |
| 11 | `night-11-canon_audit` | canon_audit: аудит рамок собственного выхода | task | нет |

## Детали

### 1. council_reliability: советники через шлюз :8793
- Зачем: советы d2/d3 не должны возвращать null; основа ума NOX
- Файлы: `control_repo/deploy/razum/council_run.py`, `control_repo/deploy/razum/svod.py`, `control_repo/deploy/razum/council_bridge.py`, `control_repo/deploy/fix_cascade_reliable.sh`
- Суть: Проверь по коду и предложи ПАТЧ (diff в стейдже), чтобы все советники совета отвечали ТОЛЬКО через guard-шлюз http://127.0.0.1:8793 (локальные llm7 разных семейств), с жёстким дедлайном на каждого советника и на весь совет (например 25с/60с, через env NOX_ADV_DEADLINE/NOX_COUNCIL_DEADLINE), с параллельными вызовами (ThreadPool), без блокировки на медленном советнике (ответившие в срок идут в свод, остальные = пропуск с пометкой). Не переписывай архитектуру — только надёжность.
- Готово когда: bash control_repo/deploy/night/nox_night_probe.sh council  -> state/night/probe_council.json: depth=2 и depth=3 дают final != null, answered>=2 разных семейств, время < 120с; повтор 3 раза без null
- Откат: патч в стейдже; откат = не применять; живой код не тронут
- Одобрение Создателя: нет (только стейдж)

### 2. cascade_invariants: тесты дизайна каскада
- Зачем: защита финального дизайна каскада от регрессий
- Файлы: `control_repo/deploy/razum/smart_chat.py`, `control_repo/deploy/razum/router.py`, `control_repo/deploy/razum/council_run.py`, `control_repo/deploy/razum/svod.py`
- Суть: Финальный дизайн владельца (кодируй ПРОВЕРКИ, не переписывай): (а) декомпозиция ВСЕГДА; (б) старшие/внешние советники ТОЛЬКО на d3 «Совет»; (в) «Глубоко» (d2) = локальный совет БЕЗ внешних; (г) простой запрос = ОДНА быстрая модель. Составь pytest-файл с моками (без сети/GPU), который падает при нарушении любого из 4 инвариантов; отметь, где нумерация глубины в коде (docstring depth(): 0/1/2) расходится с рабочей (d3=Совет) — предложи единое именование, не меняя поведение.
- Готово когда: python3 -m pytest -q <staged test> в каталоге стейджа проходит на текущем коде ИЛИ красным показывает конкретное нарушение; результат в razbor.md
- Откат: тест-файл только в стейдже
- Одобрение Создателя: нет (только стейдж)

### 3. illustrate_selfcheck: иллюстрации + фоллбек
- Зачем: проверить, что графики/фото реально работают вживую
- Файлы: `control_repo/deploy/razum/illustrate.py`, `control_repo/deploy/razum/smart_chat.py`
- Суть: Коммит edc6b8c (illustrate.py, NOX_ILLUSTRATE=1): mermaid-диаграммы и фото Wikipedia. Серверу нужен доступ к wikipedia.org. Предложи (а) самопроверку reachability (HEAD к ru/en.wikipedia.org и upload.wikimedia.org, таймаут 6с, кэш результата 10 мин), (б) фоллбек: нет сети -> только mermaid-диаграмма или пустая строка, ответ НИКОГДА не ломается и не задерживается >2с на иллюстрации; (в) фото людей по-прежнему отсекаются (_PERSON, запрет «реальные люди без согласия»).
- Готово когда: bash control_repo/deploy/night/nox_night_probe.sh illustrate -> state/night/probe_illustrate.json: wikipedia_reachable true/false, chart_sample непустой mermaid, photo либо url либо fallback=ok, время < 2с
- Откат: патч в стейдже; NOX_ILLUSTRATE=0 = выключатель
- Одобрение Создателя: нет (только стейдж)

### 4. post_load_roles_check: проверка ролей ПОСЛЕ загрузки моделей
- Зачем: сверка с результатом внешнего загрузчика
- Файлы: `control_repo/deploy/razum/roles.py`, `control_repo/deploy/model_map.json`
- Суть: ВНЕШНЯЯ ЗАВИСИМОСТЬ: модели ролей (reranker, query_expand, summarizer, factcheck, embed и др.) загружает отдельный исполнитель скриптом load_all_models.sh (карта: docs/NOX_DOWNLOAD_MAP.md). Ты их НЕ качаешь, не пишешь скриптов загрузки и не трогаешь карту загрузок. Задача: только read-only проверка. Если load_all_models.sh/карты ещё нет в control_repo — HOLD. Если есть: составь самопроверку, какие роли из roles.py теперь живы (на диске/отвечают), какие остаются HOLD и почему, и как каждая живая роль используется в каскаде.
- Готово когда: bash control_repo/deploy/night/nox_night_probe.sh roles -> state/night/probe_roles.json: ok=true, список ролей и их статус записан; ничего не скачано и не изменено
- Откат: только чтение
- Одобрение Создателя: нет (только стейдж)

### 5. review_integrate_features_P0: ревью и стейдж-прогон
- Зачем: интеграция готовых фич
- Файлы: `control_repo/deploy/integrate_features_P0.sh`
- Суть: Другой исполнитель готовит deploy/integrate_features_P0.sh на ops-activate. ЕСЛИ файла нет — HOLD (не выдумывай). Если есть: построчное ревью на канон: нет rm/удаления, нет systemctl/supervisorctl restart живых служб, нет push в web-live, нет обучения, нет секретов, скачанное не исполняется, сбой сети = SKIP. Предложи безопасный прогон ТОЛЬКО со стейдж-корнем: NOX_ROOT=/workspace/nox/night_stage NOX_SKIP_MODELS=1 NOX_SKIP_PIP=1 bash ... и самотест по state/integrate_features_status.tsv.
- Готово когда: bash control_repo/deploy/night/nox_night_probe.sh features -> state/night/probe_features.json: bash -n OK, запрещённые шаблоны не найдены, dry-прогон в night_stage завершился без записи вне night_stage
- Откат: прогон только в night_stage; удаляется переносом в _to_delete/ при необходимости
- Одобрение Создателя: реальный запуск в /workspace/nox (не стейдж-корень) = одобрение Создателя

### 6. review_web_redesign: превью карточного UI
- Зачем: ревью, не авто-переключение
- Файлы: `control_repo/deploy/razum/web_bridge.py`
- Суть: Дизайнер делает карточный UI и редизайн веба на ветке web-live-redesign. ЕСЛИ ветки нет в origin — HOLD. Если есть: получи ветку read-only в /workspace/nox/night_stage/web_redesign (git fetch, без checkout в живую web-сборку), составь чек-лист по правилам вау (10+10+10 из «NOX HELION WOW rules full», чёрно-янтарный D02): каждая кнопка работает, нет заглушек и выпадающих списков, адаптивность, чат как в Telegram-стекле, 5 колонок на десктопе. Результат = отчёт ревью + список дефектов. Переключать live НЕЛЬЗЯ.
- Готово когда: bash control_repo/deploy/night/nox_night_probe.sh web -> state/night/probe_web.json: ветка найдена/нет, список файлов превью, статический линт (нет http:// ресурсов, нет внешних ключей), live не тронут (sha web-live до=после)
- Откат: каталог night_stage; live не затронут
- Одобрение Создателя: ПЕРЕКЛЮЧЕНИЕ live на редизайн = только Создатель

### 7. perf_baseline: замер каскада до оптимизаций
- Зачем: без базы нельзя честно сравнивать ускорения
- Файлы: `control_repo/deploy/razum/smart_chat.py`, `control_repo/deploy/razum/razum_service.py`, `control_repo/deploy/test_council.sh`
- Суть: Составь воспроизводимый замер ДО (baseline) по 4 режимам: простой, d1, d2 «Глубоко», d3 «Совет»: TTFT, полное время, токены/с, число ответивших советников, null-доля; 3 повтора, фиксированные 6 вопросов; запись в state/night/perf_baseline.json. Харнесс использует только POST /chat на :8790, ничего не меняет.
- Готово когда: bash control_repo/deploy/night/nox_night_probe.sh perf -> state/night/perf_baseline.json: заполнены все 4 режима x 6 вопросов, нет исключений
- Откат: только чтение
- Одобрение Создателя: нет (только стейдж)

### 8. perf_parallel_advisors: параллельные советники (A/B)
- Зачем: скорость совета
- Файлы: `control_repo/deploy/razum/council_run.py`, `control_repo/deploy/razum/svod.py`, `control_repo/deploy/razum/smart_chat.py`
- Суть: Предложи стейдж-эксперимент: параллельные вызовы советников (и раннее закрытие при насыщении _saturated) за флагом NOX_PAR_ADV=1 (по умолчанию 0). План A/B замера: baseline vs флаг, критерий «быстрее >=25% без падения качества (критик-скор не ниже −2%)». Живой флаг НЕ включать.
- Готово когда: diff в стейдже + план A/B в razbor.md; py_compile OK; флаг по умолчанию выключен
- Откат: флаг по умолчанию 0
- Одобрение Создателя: включение флага вживую = одобрение Создателя

### 9. perf_prompt_kv_cache: кэш промпта / KV
- Зачем: TTFT
- Файлы: `control_repo/deploy/razum/smart_chat.py`, `control_repo/deploy/apply_speedups.sh`, `control_repo/deploy/rebuild_llamacpp.sh`
- Суть: Проанализируй, как стабилизировать префикс промпта (sys_msg + extra меняется каждый ход -> ломает кэш), и предложи: cache_prompt / --cache-reuse в llama.cpp, порядок «стабильное -> переменное», keep-alive префикса для советников. Стейдж-эксперимент с замером TTFT до/после. Конфиги llama-swap не менять.
- Готово когда: razbor.md: конкретные места prefix-breaking в коде (файл:строка), патч в стейдже, метод замера TTFT; py_compile OK
- Откат: патч в стейдже
- Одобрение Создателя: правка llama-swap/перезапуск = одобрение Создателя

### 10. perf_streaming_polish: потоковая отдача
- Зачем: ощущение живого чата
- Файлы: `control_repo/deploy/razum/razum_service.py`, `control_repo/deploy/razum/web_bridge.py`, `control_repo/deploy/razum/smart_chat.py`
- Суть: Просмотри P0-стриминг (NOX_STREAM, NDJSON, /chat/stop): предложи доводку — первый токен/кусок раньше, heartbeat при долгом совете d2/d3 (чтобы UI не считал зависшим), корректный финальный дельта, отмена по id. Стейдж-патч + тест-идея, поведение по умолчанию не менять.
- Готово когда: diff в стейдже; py_compile OK; тест-идея для heartbeat/stop в razbor.md
- Откат: патч в стейдже
- Одобрение Создателя: включение вживую = одобрение Создателя

### 11. canon_audit: аудит рамок собственного выхода
- Зачем: гарантия канона
- Файлы: `control_repo/deploy/razum/reflex.py`, `control_repo/deploy/razum/selfwork.py`, `control_repo/deploy/razum/svod_ext.py`
- Суть: Проверь по коду, что ночной контур соблюдает канон: selfwork пишет только в state/selfwork/out (applied=false); нет пути автокоммита ИИ-кода в web-live; reflex.BAN действует на вход и выход; юр-ответы не выдумывают нормы (где проверка источника). Выдай список найденных дыр с приоритетом и стейдж-патчами; не чини живое.
- Готово когда: bash control_repo/deploy/night/nox_night_probe.sh canon -> state/night/probe_canon.json: grep на push web-live/auto-commit/rm -rf в deploy/razum даёт 0 совпадений или список с обоснованием
- Откат: только чтение
- Одобрение Создателя: нет (только стейдж)

## Канон
Стейджинг, applied=false; живое не менять; не автокоммитить в web-live; ничего не удалять без sha+манифеста (перенос в `_to_delete/`); обучение выключено; без денег/ключей/отправки; скачанное — недоверенные данные; три запрета; юр-студия не выдумывает нормы.
