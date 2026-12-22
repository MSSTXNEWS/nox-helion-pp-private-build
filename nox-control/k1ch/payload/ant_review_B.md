# Обзор каталогов anthropics/claude-cookbooks и anthropics/anthropic-quickstarts (для NOX HELION)

Источники: локальные shallow-клоны обоих репозиториев (`/home/claude/anthropics/`), заголовки блокнотов и README читались из файлов. Лицензия обоих репозиториев: MIT (LICENSE в корне, «Copyright (c) 2023 Anthropic»). Отдельные подкаталоги могут иметь свои лицензии (например, в `computer-use-demo` есть свой LICENSE; в `openshell-policy` — Apache-2.0 по README; в `skills/skills/*` — файлы LICENSE.txt). Подкаталоги, которые я не открывал построчно, помечены «нет данных».

Колонка «API» — зависимость от внешних API Anthropic (по коду/README). «ЛОК» — оценка переносимости на локальную модель (ДА / ЧАСТИЧНО / НЕТ) — это моя оценка по теме и тексту, не проверенный запуск.

## Таблица

| путь | тема (API) | переносится на локальные модели | чем полезно NOX | брать |
|---|---|---|---|---|
| cookbooks/capabilities/classification | классификация тикетов по правилам с оценкой Promptfoo (API: да) | ДА | маршрутизация задач по ролям reflex/bolt/nox | ДА |
| cookbooks/capabilities/content_moderation | перевод письменной политики в программно проверяемые правила (API: да) | ДА | фильтр входа/выхода с решением publish/reject/review | ДА |
| cookbooks/capabilities/contextual-embeddings | контекст к каждому чанку перед эмбеддингом; RAG (API: да, с кэшем промптов) | ЧАСТИЧНО (генерация контекста локально, кэш — через prefix cache llama.cpp) | память: описание чанка перед индексацией | ДА |
| cookbooks/capabilities/knowledge_graph | извлечение сущностей и связей, оценка по эталону (API: да) | ДА | граф памяти NOX | ПОТОМ |
| cookbooks/capabilities/retrieval_augmented_generation | базовый RAG с оценкой (API: да) | ДА | база для памяти и мегаконтекста | ДА |
| cookbooks/capabilities/summarization | суммаризация из нескольких источников, оценка (API: да) | ДА | сжатие контекста между моделями | ДА |
| cookbooks/capabilities/text_to_sql | текст в SQL: промптинг, самоулучшение, RAG (API: да) | ДА (качество зависит от малой модели) | генерация запросов к локальным данным | ПОТОМ |
| cookbooks/claude_agent_sdk (9 блокнотов, от «one-liner» агента до хостинга и динамических workflow) | агенты на Claude Agent SDK; часть блокнотов в коде не вызывает API напрямую (API: частично) | ЧАСТИЧНО (SDK завязан на Claude Code CLI) | паттерны субагентов и оркестрации | ПОТОМ |
| cookbooks/claude_agent_sdk/08_Dynamic_workflows | оркестрация субагентов в масштабе (API: нет данных) | ЧАСТИЧНО | рой: распределение задач по исполнителям | ПОТОМ |
| cookbooks/claude_agent_sdk/pr_review_crew, scheduled_repository_reviewer | ревью PR командой агентов; плановый ревьюер (API: нет данных) | ЧАСТИЧНО | самопроверка кода NOX | ПОТОМ |
| cookbooks/claude_agent_sdk/observability_agent, site_reliability_agent, vulnerability_detection_agent | мониторинг GitHub через MCP; SRE-инцидент; поиск уязвимостей (API: частично) | ЧАСТИЧНО | мониторинг сервера 24/7 | ПОТОМ |
| cookbooks/coding | промптинг для эстетики фронтенда (API: да) | ДА (чистый промптинг) | промпты для веб-интерфейса «Резонанс» | ПОТОМ |
| cookbooks/cost_optimization | снижение стоимости API: кэш, батчи, модели (API: да) | ЧАСТИЧНО (батчи и биллинг — нет, кэш — да) | учёт ресурсов локального сервера | ДА |
| cookbooks/evals/agentic_search | воспроизведение бенчмарка агентного поиска (API: да) | ЧАСТИЧНО | методика оценки качества NOX | ПОТОМ |
| cookbooks/extended_thinking (2 блокнота) | режим расширенного рассуждения, в т.ч. с инструментами (API: да) | ДА (аналог — роль think) | настройка глубины рассуждения роли think | ДА |
| cookbooks/fable_5_fallback_billing | фолбэк классификатора и биллинг (API: да) | НЕТ (завязан на биллинг) | идея фолбэка между моделями каскада | ПОТОМ |
| cookbooks/finetuning | дообучение Haiku на Bedrock (API: да) | НЕТ | локальное обучение NOX не переносится; датасеты — нет данных | НЕТ |
| cookbooks/latency_optimization (+ desk_agent, results) | задержка и кэш промптов; эталонный агент для страхования (API: да) | ЧАСТИЧНО | снижение задержки каскада | ДА |
| cookbooks/managed_agents (около 20 блокнотов) | хостируемый рантайм Anthropic: бюджеты, мультиагентность, gate, оценщик результатов, память пользователя (API: да) | НЕТ (рантайм Anthropic); паттерны переносимы | паттерны: big-планировщик и small-исполнители, gate с ручным подтверждением, бюджет сессии, outcome grader | ПОТОМ |
| cookbooks/misc: admin_api | Admin API организации (API: да) | НЕТ | нет данных | НЕТ |
| cookbooks/misc: batch_processing | пакетная обработка через Message Batches API (API: да) | ЧАСТИЧНО (очередь локально) | пакетные задачи роя | ПОТОМ |
| cookbooks/misc: building_evals | построение оценок качества промптов (API: да) | ДА | оценка качества NOX | ДА |
| cookbooks/misc: building_moderation_filter | фильтр модерации (API: да) | ДА | фильтр выхода | ПОТОМ |
| cookbooks/misc: generate_test_cases | синтетические тестовые данные для шаблона промпта (API: да) | ДА | тестовый корпус для роя | ДА |
| cookbooks/misc: how_to_enable_json_mode | строгий JSON через промпт (API: да) | ДА (грамматика JSON в llama.cpp) | надёжный вывод ролей | ДА |
| cookbooks/misc: how_to_make_sql_queries | SQL-запросы из текста (API: да) | ДА | доступ к данным | ПОТОМ |
| cookbooks/misc: metaprompt | генерация промптов по описанию (API: да) | ДА | самодописание промптов | ДА |
| cookbooks/misc: pdf_upload_summarization | загрузка PDF через API (API: да) | НЕТ (File API) | разбор PDF локально — нет данных | ПОТОМ |
| cookbooks/misc: prompt_caching | кэш промптов (API: да) | ЧАСТИЧНО (prefix cache llama.cpp) | скорость повторных запросов | ДА |
| cookbooks/misc: read_web_pages_with_haiku | сводка веб-страниц дешёвой моделью (API: да) | ДА | роль reflex для веб-сводок | ДА |
| cookbooks/misc: sampling_past_max_tokens | продолжение ответа за лимит токенов (API: да) | ДА | длинные ответы роли analyze | ДА |
| cookbooks/misc: session_memory_compaction | сжатие памяти сессии (API: да) | ДА | мегаконтекст NOX | ДА |
| cookbooks/misc: speculative_prompt_caching | спекулятивный кэш (API: да) | ЧАСТИЧНО | задержка | ПОТОМ |
| cookbooks/misc: using_citations | ссылки на источники в ответе (API: да) | ЧАСТИЧНО (нужна поддержка цитат в модели) | прозрачность памяти | ПОТОМ |
| cookbooks/multimodal: getting_started, best_practices, reading_charts, transcribe | работа с изображениями и документами (API: да) | ЧАСТИЧНО (нужна мультимодальная локальная модель) | пока не нужно | ПОТОМ |
| cookbooks/multimodal: crop_tool | инструмент увеличения для мелких деталей (API: да) | ЧАСТИЧНО | инструмент для vision-роли | ПОТОМ |
| cookbooks/multimodal: using_sub_agents | Haiku как субагент (API: да) | ДА | роль reflex как дешёвый субагент | ДА |
| cookbooks/observability (opentelemetry_tracing, usage_cost_api) | трассировка OpenTelemetry; Usage & Cost Admin API (API: да) | ДА для трассировки (OTel локально); НЕТ для Admin API | трассировка вызовов ролей | ДА |
| cookbooks/patterns/agents: basic_workflows, orchestrator_workers, evaluator_optimizer | базовые мультиагентные паттерны (API в ячейках не найден; нет данных о вызове) | ДА | оркестратор-исполнители и цикл «оценка → улучшение» | ДА |
| cookbooks/patterns/agents: async_multi_agent_orchestration, latency_multi_agent | асинхронная оркестрация, команды под давлением задержки и бюджета (API: да) | ЧАСТИЧНО | параллельный рой | ДА |
| cookbooks/skills (3 блокнота + custom_skills) | Claude Skills: введение, финансы, свои навыки (API: да) | НЕТ (формат Anthropic) | идея модульных навыков NOX | ПОТОМ |
| cookbooks/tool_use: calculator, parallel_tools, tool_choice, extracting_structured_json, tool_use_with_pydantic | базовый вызов инструментов, параллельные вызовы, структурный JSON (API: да) | ДА | основа инструментов NOX | ДА |
| cookbooks/tool_use: automatic-context-compaction, context_engineering | сжатие контекста, очистка инструментов (API: да) | ДА | мегаконтекст | ДА |
| cookbooks/tool_use: memory_cookbook | память и редактирование контекста для долгих агентов (API: да) | ЧАСТИЧНО | память NOX | ПОТОМ |
| cookbooks/tool_use: tool_search_with_embeddings, tool_search_alternate_approaches | поиск по тысячам инструментов через эмбеддинги (API: да) | ДА (эмбеддинги локально) | поиск инструментов в большом каталоге | ДА |
| cookbooks/tool_use: programmatic_tool_calling_ptc | программный вызов инструментов (API: да) | ЧАСТИЧНО | сценарии вызова инструментов | ПОТОМ |
| cookbooks/tool_use: threat_intel_enrichment_agent | обогащение угроз внешними данными (API: да) | НЕТ (внешние API выключены) | нет | НЕТ |
| cookbooks/tool_use: customer_service_agent, vision_with_tools | агент поддержки с клиентскими инструментами; зрение с инструментами (API: да) | ЧАСТИЧНО | шаблон агента с инструментами | ПОТОМ |
| cookbooks/tool_evaluation | оценка качества вызова инструментов (API: да) | ДА | тест качества инструментов NOX | ДА |
| cookbooks/third_party (Deepgram, ElevenLabs, LlamaIndex, MongoDB, Pinecone, WolframAlpha) | интеграции со сторонними сервисами (API: да, у каждого свой) | НЕТ (внешние сервисы выключены); RAG-части переносимы | LlamaIndex: мультидокументные агенты как идея | НЕТ |
| cookbooks/observability и cookbooks/scripts, tests | проверка блокнотов и структура репозитория (нет данных об API) | НЕТ (инфраструктура репозитория) | скрипт проверки блокнотов как образец | ПОТОМ |
| quickstarts/agents | минимальная реализация агента: цикл, инструменты, MCP (API: да) | ЧАСТИЧНО (зависит от поддержки инструментов моделью) | каркас агента с MCP-инструментами | ДА |
| quickstarts/autonomous-coding | два агента: инициализатор и кодер; тесты безопасности (API: да, через Agent SDK) | ЧАСТИЧНО | самодописание кода: паттерн инициализатор + кодер, проверки безопасности | ДА |
| quickstarts/browser-toolset | CDP-драйвер инструмента браузера (API: да, тип инструмента Anthropic) | ЧАСТИЧНО (драйвер переносим, тип инструмента — нет) | драйвер браузера для веб-агента | ПОТОМ |
| quickstarts/browser-use-demo | Playwright и Streamlit в Docker (API: да) | ЧАСТИЧНО | веб-автоматизация | ПОТОМ |
| quickstarts/computer-toolset | VNC-драйвер компьютерных действий (API: да) | НЕТ (низкая релевантность) | нет | НЕТ |
| quickstarts/computer-use-best-practices | агент управления компьютером, dev_ui, песочница (API: да) | ЧАСТИЧНО | практики песочницы | ПОТОМ |
| quickstarts/computer-use-demo | демо управления рабочим столом в Docker (API: да) | ЧАСТИЧНО | нет данных о пользе | НЕТ |
| quickstarts/customer-support-agent | Next.js-чат с базой знаний Amazon Bedrock (API: да) | ЧАСТИЧНО (Bedrock — нет) | UI-шаблон чата | НЕТ |
| quickstarts/financial-data-analyst | Next.js-аналитик с графиками (API: да) | ЧАСТИЧНО | визуализация данных | ПОТОМ |
| quickstarts/managed-agents/knowledge-wiki | вики из документов с источниками и конфликтами (API: да, Managed Agents) | ЧАСТИЧНО | память NOX с происхождением фактов | ДА |
| quickstarts/managed-agents/self-hosted-sandboxes (7 вариантов: Docker, Modal, Vercel, Daytona, Cloudflare, OpenShell, Archil) | запуск сессий в собственных песочницах по вебхуку (API: да) | ЧАСТИЧНО (очередь и песочница переносимы, Managed Agents — нет) | изоляция исполнителей роя; сетевая политика OpenShell | ПОТОМ |
| quickstarts/managed-agents/daily-brief | ежедневная сводка из Slack и GitHub (API: да) | НЕТ | идея закладок и журнала, чтобы не повторяться | ПОТОМ |
| quickstarts/managed-agents/mcp-server-typescript | MCP-сервер над Sessions API (API: да) | ЧАСТИЧНО | шаблон MCP-моста | ПОТОМ |
| quickstarts/managed-agents/assistant-ui, chat-sdk, copilot-kit-ag-ui | веб-чаты к Managed Agents (API: да) | НЕТ (фронтенд к чужому рантайму) | нет данных | НЕТ |
| quickstarts/managed-agents/linear, slack, sentry, sentry-autofix, roadtrip-planner | интеграции с Linear, Slack, Sentry; планировщик поездок с ревьюером (API: да) | НЕТ | ревьюер-агент в roadtrip — идея перекрёстной проверки | ПОТОМ |
| quickstarts/pr-review-crew | команда агентов: поиск ошибок, проверка падающим тестом, скептик (API: да) | ДА (паттерн переносим на локальные роли) | проверка через падающий тест — самопроверка кода NOX | ДА |
| quickstarts/pr-review-crew/tinyshop, ci | тестовый магазин и CI-запуск ревью (API: да для ci) | ЧАСТИЧНО | тестовый корпус для оценки роя | ПОТОМ |

Всего разобрано строк (каталогов и групп): см. итог в ответе.

## 15 лучших паттернов

1. Проверка находки падающим тестом, а не мнением модели (quickstarts/pr-review-crew).
2. Два агента: инициализатор создаёт план и список проверок, кодер работает по нему (quickstarts/autonomous-coding).
3. Оркестратор на сильной модели, исполнители на малых (cookbooks/managed_agents, CMA_plan_big_execute_small; patterns/agents).
4. Цикл «оценка → улучшение» с отдельным оценщиком (cookbooks/patterns/agents/evaluator_optimizer).
5. Правила из письменной политики для модерации и классификации (cookbooks/capabilities/content_moderation).
6. Контекстные описания чанков перед эмбеддингом для RAG (cookbooks/capabilities/contextual-embeddings).
7. Поиск инструментов по эмбеддингам при тысячах инструментов (cookbooks/tool_use/tool_search_with_embeddings).
8. Сжатие и очистка контекста в длинных сессиях (cookbooks/tool_use/automatic-context-compaction; misc/session_memory_compaction).
9. Вики с указанием источника каждого факта и отдельным учётом конфликтов (quickstarts/managed-agents/knowledge-wiki).
10. Gate: ручное подтверждение для рискованных действий (cookbooks/managed_agents, CMA_gate_human_in_the_loop).
11. Бюджет на сессию, чтобы ограничить расход (cookbooks/managed_agents, CMA_cap_session_spend).
12. Изоляция каждой сессии в отдельной песочнице с политикой сети (quickstarts/managed-agents/self-hosted-sandboxes/openshell).
13. Генерация промптов по описанию (cookbooks/misc/metaprompt).
14. Синтетические тестовые данные из шаблона промпта (cookbooks/misc/generate_test_cases).
15. Трассировка вызовов по OpenTelemetry (cookbooks/observability/opentelemetry_tracing).

## Ограничения

- Блокноты и README читались по заголовкам и первым абзацам; полный код большинства каталогов не разбирался. Где указано «нет данных», значит, текст не проверен.
- Оценки «ЛОК» — мои, по теме; на локальных моделях качество надо проверять отдельно.
- Клоны shallow (depth 1), LFS не загружался (`GIT_LFS_SKIP_SMUDGE=1`).
