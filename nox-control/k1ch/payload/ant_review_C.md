# Обзор репозиториев Anthropic / MCP для NOX HELION (отчёт C)

Дата снимка: 2026-12-22. Метод: shallow-клоны (`--depth 1`) шести репозиториев в `/home/claude/anthropics/*` и `/home/claude/modelcontextprotocol/servers`. Просмотрены полные деревья папок, манифесты (`plugin.json`, `marketplace.json`, `package.json`, `pyproject.toml`), README, LICENSE. Тела всех файлов (≈3000 файлов) НЕ читались построчно: описание каждого плагина взято из его манифеста. Где данных нет, стоит «нет данных».

## 1. Сводка по репозиториям

| Репозиторий | Коммит (дата) | Лицензия | Файлов | Состав |
|---|---|---|---|---|
| anthropics/claude-agent-sdk-python | bbfbf16 (2026-12-22) | MIT (pyproject + LICENSE), версия 0.2.202 | 172 | SDK: `src/claude_agent_sdk` (28 .py), 16 примеров, 19 e2e-тестов, 13 workflow-файлов |
| anthropics/claude-code-security-review | 0c6a49f (2026-02-11) | MIT | 42 | GitHub Action AI-ревью безопасности PR: `claudecode/` (21 .py-модуль), 2 workflow, docs, examples |
| anthropics/claude-plugins-official | c9308d8 (2026-12-18) | Apache-2.0 (корень). По плагинам — см. §3 | 976 | `plugins/` 43 шт., `external_plugins/` 14 шт., маркетплейс: 316 записей |
| anthropics/knowledge-work-plugins | cda82fc (2026-12-18) | Apache-2.0 (корень). Отдельные LICENSE у части плагинов | 1288 | 18 доменных каталогов + `partner-built/` (5), 256 SKILL.md, 123 записи в маркетплейсе |
| anthropics/courses | f4dbb13 (2025-11-13) | **CC BY-NC 4.0** (только некоммерческое использование) | 223 | 5 курсов, 67 .ipynb |
| modelcontextprotocol/servers | 27190e1 (2026-12-18) | Смешанная: Apache-2.0 для новых вкладов, MIT для части (LICENSE корня) | 525 | 7 референсных серверов в `src/`, 5 документов в `docs/`; 14 архивных серверов вынесены в отдельный репозиторий |

## 2. Таблица: репозиторий / путь → что это → лицензия → польза NOX → риск → брать

| Репозиторий / путь | Что это | Лицензия | Чем полезно NOX | Риск | Брать |
|---|---|---|---|---|---|
| claude-agent-sdk-python / `src/claude_agent_sdk` | Python SDK для агентного цикла Claude Code: `query`, `client`, `hooks`, `permissions`, MCP-мост, хранилища сессий (`session_store`), подсистема транскриптов | MIT | Образец оркестрации агентов, колбэков `can_use_tool` и хуков на каждый вызов инструмента — основа для гейтов безопасности патчей | Пакет включает `_bundled` CLI (проприетарный бинарь Anthropic), NOX зависит от Claude API/CLI; опция `ask_when_auto_mode_cannot_check` завязана на сервис Anthropic | ПОТОМ (паттерны, не зависимость) |
| claude-agent-sdk-python / `examples/` | 16 примеров: агенты, хуки, MCP-калькулятор, стримы, плагины, session_stores (Postgres, Redis, S3) | MIT | Шаблоны хранения сессий и хуков для шины | Примеры не тестируют NOX-специфику | ПОТОМ |
| claude-agent-sdk-python / `e2e-tests/`, `tests/`, `scripts/` | 19 e2e-тестов (хуки, разрешения, сабагенты, структурированный вывод) и скрипты сборки/версий | MIT | Тест-набор для гейтов и проверки ответов подагентов | Привязан к CLI Anthropic | ПОТОМ |
| claude-code-security-review / `claudecode/` | AI-ревью безопасности изменений: аудит, фильтр ложных срабатываний (`findings_filter`, `prompts`), парсер JSON, evals | MIT | Готовая схема «аудит diff → фильтр → вердикт» для гейта перед применением самописного патча | README: «не защищён от prompt injection», только для доверенных PR; для самодописания нужна доработка | ДА (как паттерн гейта) |
| claude-code-security-review / `docs/`, `examples/` | Кастомные инструкции фильтрации и сканирования | MIT | Формат правил гейта, переносимый в NOX | Сами инструкции англоязычные, под GitHub | ДА |
| claude-code-security-review / `.github/`, `action.yml` | GitHub Action и workflow | MIT | Интеграции с GitHub не нужны, сервер NOX локальный | Требует API-ключ (противоречит решению «без ключей») | НЕТ |
| claude-plugins-official / `plugins/hookify` | Создание хуков, блокирующих нежелательное поведение по шаблонам диалога | нет данных | Идея «запрещающих правил» поверх действий агента | Нет данных по лицензии плагина | ПОТОМ |
| claude-plugins-official / `plugins/security-guidance` | Паттерн-предупреждения при правках + LLM-ревью diff на Stop + агент-ревьюер коммитов | нет данных | Второй слой гейта для самописного кода | Нет данных по лицензии | ДА (после проверки лицензии) |
| claude-plugins-official / `plugins/plugin-dev`, `plugins/mcp-server-dev`, `plugins/skill-creator` | Инструменты разработки плагинов, MCP-серверов и навыков | нет данных | Шаблоны для ролей и студий NOX, создание навыков | Нет данных по лицензии | ПОТОМ |
| claude-plugins-official / `plugins/code-review`, `pr-review-toolkit`, `code-simplifier`, `feature-dev`, `commit-commands` | Ревью PR через несколько агентов с оценкой уверенности; упрощение кода; сценарий фичи; git-команды | нет данных | Ревьюер-роль студии; упрощение кода в самодописании | Завязаны на git/GitHub | ПОТОМ |
| claude-plugins-official / `plugins/ralph-loop` | Самоссылочный цикл «while true» для итеративной разработки | нет данных | Идея автономных фаз 24/7 | Риск неконтролируемого цикла и расхода ресурсов без лимитов | ПОТОМ (только с лимитами) |
| claude-plugins-official / `plugins/code-modernization`, `math-olympiad`, `math-proof`, `playground`, `project-artifact`, `receipts`, `session-report`, `champion-kit`, `claude-for-manufacturing`, `cwc-makers`, `theme-examples`, `example-plugin`, `frontend-design`, `explanatory-output-style`, `learning-output-style`, `claude-md-management`, `claude-code-setup`, `mcp-tunnels`, `agent-sdk-dev` | Прикладные плагины: модернизация legacy-кода, проверка математики адверсариальными верификаторами, генераторы HTML-песочниц, отчёты об использовании, настройка CLAUDE.md, туннели MCP и др. | cwc-makers, theme-examples — Apache-2.0; остальные — нет данных | Адверсариальная проверка (math-olympiad) — образец верификатора; session-report — мониторинг расходов | Многие нишевые; mcp-tunnels тянет внешний туннель | НЕТ (для большинства); ПОТОМ — math-olympiad, session-report |
| claude-plugins-official / `plugins/*-lsp` (clangd, csharp, gopls, jdtls, kotlin, lua, php, pyright, ruby, rust-analyzer, swift, typescript) | Обёртки языковых серверов (LSP) для навигации и типов | нет данных | pyright-lsp — проверка типов для самописного Python | Нужны бинарники языков на сервере | ПОТОМ (pyright-lsp) |
| claude-plugins-official / `plugins/claude-security` | Командный сканер уязвимостей: агенты, хуки, workflows, сервер | **Проприетарная лицензия Anthropic.** Запрещено распространять и использовать «с любым не-Anthropic продуктом» | — | Лицензия несовместима с NOX (не-Anthropic продукт) | НЕТ |
| claude-plugins-official / `plugins/cwc-makers`, `plugins/theme-examples` | Онбординг устройства Cardputer; пример плагина с темами фона | Apache-2.0 | — | Не относится к NOX | НЕТ |
| claude-plugins-official / `external_plugins/github`, `gitlab`, `linear`, `asana`, `firebase`, `terraform`, `laravel-boost` | MCP-интеграции с внешними сервисами | нет данных | — | Сервисы вне локального сервера; потребуют токены (нарушают решение «без ключей») | НЕТ |
| claude-plugins-official / `external_plugins/context7` | Документация из удалённого хостед-сервера Context7 | нет данных | — | Запросы уходят наружу; NOX работает локально | НЕТ |
| claude-plugins-official / `external_plugins/playwright` | Автоматизация браузера и E2E-тесты (Microsoft) | нет данных | Тесты веб-интерфейса «Резонанс» | Выполнение действий в вебе — риск prompt injection со страниц | ПОТОМ |
| claude-plugins-official / `external_plugins/serena` | Семантический анализ кода через LSP, навигация и рефакторинг | нет данных | Навигация по коду самописания | Нет данных по лицензии | ПОТОМ |
| claude-plugins-official / `external_plugins/telegram`, `discord`, `imessage` | Мост сообщений к Claude Code с контролем доступа (pairing, allowlist) | нет данных | Канал уведомлений владельца | Доступ к личной переписке (imessage читает chat.db); токены мессенджеров | НЕТ (без отдельного аудита) |
| claude-plugins-official / `external_plugins/fakechat` | Локальный веб-чат для тестов | нет данных | Тестовый UI для шины | Описан как «без контроля доступа» | ПОТОМ (только локально) |
| knowledge-work-plugins / `productivity/` | Задачи, дневной план, память о работе (`memory-management`), дашборд | Apache-2.0 (корень), LICENSE у плагина есть, текст не сверял | Модель долговременной памяти по контексту | Коннекторы Slack, Notion, Jira и др. требуют ключи | ПОТОМ (взять память, без коннекторов) |
| knowledge-work-plugins / `engineering/` (10 навыков: architecture, code-review, debug, deploy-checklist, documentation, incident-response, standup, system-design, tech-debt, testing-strategy) | Инженерные процедуры для роли | Apache-2.0 (корень) | Промпты ролей инженерной студии | Коннекторы GitHub/Jira; навыки — текстовые инструкции | ДА (как промпты ролей) |
| knowledge-work-plugins / `data/` (10 навыков: sql-queries, validate-data, statistical-analysis, build-dashboard и др.) | Работа с данными: SQL, проверка, визуализации | Apache-2.0 (корень) | Проверка данных обучения и отчётов | Коннекторы Snowflake/BigQuery | ДА (промпты), коннекторы НЕТ |
| knowledge-work-plugins / `enterprise-search/` | Поиск по всем корпоративным источникам | Apache-2.0 (корень) | Поиск по базам NOX | Завязан на коннекторы SaaS | ПОТОМ |
| knowledge-work-plugins / `sales/` (36 навыков), `marketing/`, `customer-support/`, `product-management/`, `human-resources/`, `legal/`, `finance/`, `operations/`, `design/`, `bio-research/`, `small-business/` (44 навыка), `cowork-plugin-management/`, `pdf-viewer/` | Доменные процедуры под CRM, рекламу, поддержку, юридические и финансовые задачи | Apache-2.0 (корень), у части — свой LICENSE | Практически нерелевантны ядру NOX; `product-management` (write-spec, roadmap) — образец для ТЗ | Большая часть завязана на SaaS-коннекторы; юридические и финансовые советы — зона риска | НЕТ (кроме спецификаций из product-management: ПОТОМ) |
| knowledge-work-plugins / `partner-built/apollo`, `brand-voice`, `common-room`, `slack`, `zoom-plugin` | Партнёрские плагины | apollo, brand-voice, slack, zoom — MIT; common-room — нет данных | — | Партнёрские коннекторы с ключами | НЕТ |
| knowledge-work-plugins / `small-business/shared/` | Общие правила: точность отсутствия данных, сцепки, валюта и локаль, личные данные, безопасность почты | Apache-2.0 (корень) | Правила «отсутствие ≠ ноль», работа с личными данными — полезны гейтам NOX | Тексты описывают коннекторы | ДА (перенести правила) |
| anthropics/courses / `tool_use/`, `prompt_evaluations/`, `real_world_prompting/`, `anthropic_api_fundamentals/`, `prompt_engineering_interactive_tutorial/` | Учебные курсы, 67 ноутбуков, 223 файла | **CC BY-NC 4.0** | Чтение: методы оценки промптов (prompt_evaluations) для тестов NOX | Некоммерческая лицензия; курсы используют Claude 3 Haiku (устаревшая модель) | ПОТОМ (только чтение, код не копировать) |
| modelcontextprotocol/servers / `src/filesystem` | MCP-сервер файлов с ограничениями: белый список каталогов, read-only, подтверждение удаления, проверка путей | смешанная (см. выше) | Образец безопасного доступа к файлам для шины | Референсная реализация, не production (README) | ДА (паттерн проверки путей) |
| modelcontextprotocol/servers / `src/git` | MCP-сервер чтения и правки git-репозиториев | смешанная | Версионирование самописных патчей | Пишет в репозиторий — нужен гейт | ДА (с гейтом) |
| modelcontextprotocol/servers / `src/memory` | Граф знаний как постоянная память | смешанная | Мегаконтекст трёх моделей (граф фактов) | Референс, не production | ПОТОМ |
| modelcontextprotocol/servers / `src/sequentialthinking` | Пошаговое рассуждение с пересмотром шагов | смешанная | Идея структурированного мышления ролей | Полезность низкая, сам по себе ничего не проверяет | ПОТОМ |
| modelcontextprotocol/servers / `src/fetch` | Загрузка веб-страниц и конвертация в текст для LLM | Copyright Anthropic, PBC (лицензия MIT/Apache, точный текст не сверял) | Веб-поиск для NOX при необходимости | Исходящий HTTP — риск утечки и prompt injection | ПОТОМ (за прокси с allowlist) |
| modelcontextprotocol/servers / `src/time` | Время и часовые пояса | смешанная | Таймер для фаз 24/7 | Тривиально | ДА (если нужен) |
| modelcontextprotocol/servers / `src/everything` | Тестовый сервер, все возможности протокола | смешанная | Проверка своей шины на соответствие протоколу | Не для работы | ПОТОМ (как тест-фикстура) |
| modelcontextprotocol/servers / `docs/` (5 файлов: agent-guidance-inception, ai-software-factory, contribution-model, quality-gate, skill-authoring) | Документы о «фабрике ПО с агентами», гейтах качества и написании навыков | нет данных по лицензии документов | Идеи гейтов качества и фабрики — близки к NOX | Тексты не вычитывались построчно | ДА (прочитать и взять гейты) |
| modelcontextprotocol/servers / архив (14 серверов, перенесены в servers-archived) | aws-kb-retrieval, brave-search, everart, github, gitlab, gdrive, google-maps, postgres, puppeteer, redis, sentry, slack, sqlite | — | — | Архивированы, не поддерживаются | НЕТ |

## 3. Лицензии: что проверено

- Корни всех репозиториев указывают лицензию. Для `claude-plugins-official` и `knowledge-work-plugins` сверено: Apache-2.0.
- В `claude-plugins-official` у отдельных плагинов есть свой LICENSE или поле `license`: `claude-security` (проприетарная), `cwc-makers` и `theme-examples` (Apache-2.0). У остальных ~50 плагинов и 4 внешних плагинов (discord, fakechat, imessage, telegram) LICENSE-файла нет. Для них лицензия — нет данных, и по умолчанию считается, что действует только Apache-2.0 корня (неподтверждённо).
- В `knowledge-work-plugins` LICENSE есть у большинства доменов, но первая строка файлов пустая: полный текст не сверял.
- `partner-built`: apollo, brand-voice, slack, zoom-plugin — MIT. common-room — нет данных.
- MCP-серверы: часть файлов содержит заявление о переходе с MIT на Apache-2.0, поэтому у каждого сервера лицензия может быть своей. Точно не сверено.

## 4. Топ-10 идей для NOX

1. Гейт патча по схеме claude-code-security-review: аудит diff, фильтр ложных срабатываний, вердикт перед применением (ДА).
2. Хуки и колбэк разрешений (`can_use_tool`) из claude-agent-sdk-python как точка контроля каждого действия агента (ДА, как паттерн).
3. Проверка путей и белые списки каталогов из MCP filesystem для любого доступа к файлам (ДА).
4. Правила «отсутствие данных ≠ ноль» и работа с личными данными из `small-business/shared` в гейтах (ДА).
5. Роли инженерной студии из `knowledge-work-plugins/engineering` как промпты ролей (ДА).
6. Адверсариальная проверка из `math-olympiad` (второй независимый проверяющий до принятия результата) для гейта качества (ПОТОМ, но высокая ценность).
7. Гейт качества и «фабрика ПО с агентами» из `modelcontextprotocol/servers/docs` (ДА после чтения).
8. Лимиты для автономных циклов: `ralph-loop` показывает идею, но без лимитов опасен; брать только с бюджетом и остановкой (ПОТОМ).
9. Память по граф-модели из MCP `memory` для мегаконтекста (ПОТОМ).
10. `pyright-lsp` как проверка типов для самописного Python (ПОТОМ).

## 5. Подозрительное и требует решения владельца

- **`plugins/claude-security`** — проприетарная лицензия Anthropic: запрет использования с не-Anthropic продуктами. Не брать код и промпты.
- **`anthropics/courses`** — CC BY-NC 4.0: некоммерческое использование. Брать только как материал для чтения.
- **~50 плагинов и 4 внешних плагина без своего LICENSE** — лицензия не ясна. Перед любым копированием нужна проверка.
- **`anthropics/claude-agent-sdk-python` / `_bundled`** — в пакете есть проприетарный бинарь CLI. Зависимость от него даёт привязку к Anthropic, в отличие от MIT-кода SDK.
- **`claude-code-security-review`** — сам README предупреждает, что action не защищён от prompt injection. Использовать только как паттерн, не как готовый гейт.
- **`external_plugins/telegram|discord|imessage|fakechat`** — доступ к переписке и мессенджерам; fakechat без контроля доступа.
- **Хостед-сервисы** (context7, github, linear, asana, firebase, terraform, gitlab, laravel-boost, playwright): данные уходят наружу и требуют токенов, что противоречит решению владельца «без ключей».
- **`plugins/ralph-loop`** — самоссылочный цикл без встроенных лимитов.
- **`external_plugins/*` и `plugins/*` с удалёнными MCP** — не проверены на исполняемый код внутри (не читались построчно).

## 6. Что не удалось проверить (нет данных)

- Построчное содержимое ≈3000 файлов: проверены структуры, манифесты, README, LICENSE.
- Лицензии ~50 плагинов `claude-plugins-official` и 4 внешних плагинов: LICENSE-файлов нет, данных нет.
- Полные тексты LICENSE у доменов `knowledge-work-plugins` (первые строки пустые).
- Git LFS-объекты: клонировано с `GIT_LFS_SKIP_SMUDGE=1`, если в репозиториях есть LFS, эти файлы пришли заглушками.
- Поведение кода в рантайме не запускалось.

## 7. Что разобрано (число каталогов)

- Репозиториев: 6.
- Каталогов верхнего уровня: claude-plugins-official — 43 плагина + 14 внешних; knowledge-work-plugins — 18 доменов + 5 partner-built; MCP — 7 серверов + `docs/`; courses — 5 курсов; SDK — `src`, `examples`, `e2e-tests`, `tests`, `scripts`, `.github`, `.claude`; security-review — `claudecode`, `docs`, `examples`, `scripts`, `.github`, `.claude`.
- Итого разобрано каталогов/плагинов/серверов/курсов: 43 + 14 + 18 + 5 (partner-built) + 7 + 5 = 92 (partner-built уже учтён в 5; служебные папки не считаются).
