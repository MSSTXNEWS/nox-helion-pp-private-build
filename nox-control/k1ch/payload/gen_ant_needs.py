#!/usr/bin/env python3
"""ANT-R01..R20 -> задачи для selfloop (staging/needs/ANT-Rxx.json). Только план/предложение, без выкладки."""
import json, os
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox"); ND = os.path.join(ROOT, "staging", "needs"); os.makedirs(ND, exist_ok=True)
I = [
("R01","Гейт патчей: находка подтверждается падающим тестом","quickstarts/pr-review-crew","selfloop verify: тест воспроизводит дефект до правки и проходит после"),
("R02","Инициализатор: план и список проверок до кода","quickstarts/autonomous-coding","need -> plan.json (шаги, проверки) -> код по плану"),
("R03","Сильная модель планирует, малые исполняют","cookbooks managed_agents","роли think/analyze планируют, bolt/reflex исполняют; квитанция по шагам"),
("R04","Оценщик отдельно от исполнителя (grader/comparator/analyzer)","patterns/agents/evaluator_optimizer; skills/skill-creator","отдельная роль-судья, критерии из acceptance, сравнение двух версий"),
("R05","Модерация по письменной политике","capabilities/content_moderation","политика текстом + Qwen3Guard, fail-closed"),
("R06","Контекст чанка перед эмбеддингом","capabilities/contextual-embeddings","при индексации знаний добавлять краткий контекст чанка в nox_mem"),
("R07","Поиск инструментов по эмбеддингам","tool_use/tool_search_with_embeddings","реестр инструментов роя + векторный выбор top-k"),
("R08","Сжатие контекста в длинных сессиях","tool_use/automatic-context-compaction","порог токенов -> сжатие -> заметки в nox_mem"),
("R09","Знания с источником и учётом конфликтов","quickstarts/managed-agents/knowledge-wiki","поле source и conflicts у каждого факта S03"),
("R10","Подтверждение владельца для рискованных действий","managed_agents gate","список OWNER-действий и очередь ожидания"),
("R11","Бюджет на сессию/задачу","managed_agents cap_session_spend","бюджет токенов и времени на need; остановка с квитанцией"),
("R12","Песочница на сессию с политикой сети","self-hosted-sandboxes","запуск чужих скриптов только в изоляции без сети"),
("R13","Трассировка вызовов OpenTelemetry","observability/opentelemetry_tracing","span на каждый вызов модели и гейт, связь с TRC96"),
("R14","Проверочные вопросы владельцу после содержательного ответа","skills/discernment-nudge","по включению владельцем, 2-3 вопроса"),
("R15","Палитры тем","skills/theme-factory","только графит+янтарь допустимы; остальные темы не брать"),
("R16","Автотесты веба на Playwright","skills/webapp-testing","with_server + сценарии для панели и чата"),
("R17","Правила выразительного UI","skills/frontend-design","чек-лист дизайна для веб-страниц roy"),
("R18","Реестр скиллов студий и ролей в формате SKILL.md","skills/template","каталог skills/ с name+description, тело по требованию"),
("R19","Хук до и после вызова инструмента, белые списки путей","claude-agent-sdk-python; MCP filesystem","точка встраивания ImmutableSafetyRing, только паттерн"),
("R20","Схема гейта патча на уязвимости","claude-code-security-review","diff -> список рисков -> тест; помнить о prompt injection"),
]
n = 0
for i, t, src, acc in I:
    need = {"id": "ANT-" + i, "kind": "plan", "title": t, "category": "anthropic_pattern", "priority": "P2",
            "acceptance": acc, "steps": ["прочитать источник: " + src, "описать, как встроить в NOX без внешних API и ключей", "указать файлы, тест, откат"],
            "mechanism": "паттерн из каталога Anthropic; код и лицензии не копировать без проверки fetch_integrate", "target": "ops/generated/ant/ANT-%s.md" % i,
            "style": "краткий проверяемый план: файлы, шаги, критерий приёмки; без выдумок; персоны на паузе"}
    fp = os.path.join(ND, "ANT-%s.json" % i)
    if not os.path.exists(fp):
        json.dump(need, open(fp, "w", encoding="utf-8"), ensure_ascii=False); n += 1
print(json.dumps({"ant_needs_written": n, "total": len(I)}))
