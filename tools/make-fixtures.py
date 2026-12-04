#!/usr/bin/env python3
"""Генератор NDJSON-фикстур РЕАЛЬНОЙ ФОРМЫ для тестов cardify / стрима / превью.
ЧЕСТНО: это НЕ записи с живого сервера (к :8080/:8081 у автора доступа не было). Форма кадров снята с исходников:
  deploy/serve_web_8080.sh  → {"t":"meta","cid","turn":"t1","model":"nox","rid"} · {"t":"delta","text"} · {"t":"error","error"} ·
                              {"t":"done","status","final","confidence","path","advisors","stages"}
  deploy/razum/smart_chat.py → токены дельтами; иллюстрация — ОТДЕЛЬНОЙ последней дельтой "\\n\\n"+illustrate()
  deploy/razum/illustrate.py → ```mermaid (pie/flowchart…) либо  ![alt](https://upload.wikimedia.org/…)\\n\\n*alt — Wikipedia*
Настоящие записи делайте tools/record-ndjson.py против staging :8081 — они лягут в tests/fixtures/recorded/ и прогоняются теми же тестами.
Доп. кадры level / meta.advisors / done.followups — расширенный контракт (его использует UI; сервер сегодня их не шлёт) → фикстура cascade_council.
Использование: python3 tools/make-fixtures.py"""
import json, os, random
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests', 'fixtures')
os.makedirs(OUT, exist_ok=True)
CID = 'f1xture-0001'; WIKI = 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/70/Argonauta_argo_%28Linnaeus%2C_1758%29.jpg/640px-Argonauta_argo_%28Linnaeus%2C_1758%29.jpg'

def meta(rid): return {"t": "meta", "cid": CID, "turn": "t1", "model": "nox", "rid": rid}
def delta(t): return {"t": "delta", "text": t}
def done(final, **kw): return dict({"t": "done", "status": "ok", "final": final, "confidence": 0.82, "path": "body", "advisors": None, "stages": {}}, **kw)

def tokens(text, seed=7, lo=2, hi=9):
    """режем текст на «токены» нерегулярной длины, как стрим тела (по границам, не по словам)"""
    r = random.Random(seed); i = 0; out = []
    while i < len(text):
        n = r.randint(lo, hi); out.append(text[i:i + n]); i += n
    return out

def write(name, frames):
    with open(os.path.join(OUT, name + '.ndjson'), 'w', encoding='utf-8') as f:
        for fr in frames: f.write(json.dumps(fr, ensure_ascii=False) + '\n')
    print('wrote', name, len(frames), 'frames')

# 1. диаграмма (авто-иллюстрация illustrate.make_chart: pie, ≥3 процента в ответе)
body = ("## Состав атмосферы Земли\n\nАтмосфера — смесь газов; по объёму сухого воздуха на уровне моря **азот ≈ 78%**, **кислород ≈ 21%**, аргон ≈ 0,9%, остальное — доли процента "
        "(углекислый газ, неон, гелий, метан).\n\n### Почему это важно\n\n1. Кислород поддерживает дыхание и горение.\n2. Азот разбавляет кислород и делает горение управляемым.\n3. Следовые газы влияют на климат: CO₂ и метан удерживают тепло.\n\n"
        "> Важно: доли указаны для **сухого** воздуха; водяной пар меняет картину от 0 до 4%.\n")
ill = '\n\n```mermaid\npie title Состав атмосферы, %\n    "Азот" : 78\n    "Кислород" : 21\n    "Аргон" : 0.9\n    "Прочее" : 0.1\n```'
write('pie_diagram', [meta('a1b2c3d4e5f6')] + [delta(t) for t in tokens(body)] + [delta(ill)] + [done(body + ill)])

# 2. фото (illustrate.make_photo: ![alt](url)\n\n*alt — Wikipedia*)
body = ("## Аргонавт — «бумажный наутилус»\n\nАргонавты — род пелагических осьминогов. Самка строит тонкую **яйцевую раковину** из секрета рук и держит в ней кладку; "
        "самцы мельче в десятки раз.\n\n- Живут в открытом океане, у поверхности.\n- Раковина — не настоящая, а выделяемая рукой.\n- Питаются планктоном и мелкими моллюсками.\n")
ill = f'\n\n![Argonauta argo]({WIKI})\n\n*Argonauta argo — Wikipedia*'
write('photo_wikipedia', [meta('9f8e7d6c5b4a')] + [delta(t) for t in tokens(body, 3)] + [delta(ill)] + [done(body + ill)])

# 3. длинный поток: заголовок, проза, таблица, код, список-шаги, callout, flowchart, источники
long = ("## Выбор базы данных для сервиса отчётов\n\nКороткий вывод: для **аналитики по большим объёмам** берите колоночное хранилище, для **транзакций** — реляционную СУБД. Ниже — сравнение и пример запроса.\n\n"
        "### Сравнение\n\n| Критерий | PostgreSQL | ClickHouse | SQLite |\n|---|---|---|---|\n| Тип нагрузки | OLTP + умеренный OLAP | OLAP | встраиваемая |\n| Масштаб данных | до ~10 ТБ | сотни ТБ | до ~1 ТБ |\n| Транзакции | полноценные ACID | ограниченные | ACID, один писатель |\n| Порог входа | средний | высокий | низкий |\n\n"
        "### Пример запроса\n\n```sql\nSELECT date_trunc('day', created_at) AS day,\n       count(*)                    AS orders,\n       sum(total)                  AS revenue\nFROM   orders\nWHERE  created_at >= now() - interval '30 days'\nGROUP  BY 1\nORDER  BY 1;\n```\n\n"
        "### Как внедрять\n\n1. Снимите профиль нагрузки: чтение/запись, размер выборок.\n2. Поднимите реплику для отчётов — не нагружайте основную базу.\n3. Вынесите тяжёлые агрегаты в материализованные представления.\n4. Настройте мониторинг медленных запросов (`pg_stat_statements`).\n5. Раз в квартал пересматривайте индексы.\n\n"
        "> [!WARNING]\n> Не запускайте тяжёлые отчёты на основной базе в часы пик — это бьёт по задержкам транзакций.\n\n"
        "### Архитектура\n\n```mermaid\nflowchart TD\n    A[Приложение] --> B[(PostgreSQL)]\n    B --> C[Реплика для отчётов]\n    C --> D[ClickHouse]\n    D --> E[Дашборды]\n```\n\n" +
        ("Если данных меньше терабайта, ClickHouse почти наверняка избыточен: хватит PostgreSQL с партициями. " * 3) +
        "\n\n### Источники\n\n- [Документация PostgreSQL](https://www.postgresql.org/docs/)\n- [ClickHouse docs](https://clickhouse.com/docs)\n- [SQLite: when to use](https://sqlite.org/whentouse.html)\n")

# длинный хвост: несколько разделов с разной разметкой (абзацы, списки, вторая таблица, второй код, вложенный список, ссылки, формула-текст)
topics = [("Риски миграции", "Главный риск — расхождение данных между старой и новой системой во время переключения. Снижайте его двойной записью и построчной сверкой контрольных сумм."),
          ("Стоимость владения", "Считайте не только лицензии и железо, но и время дежурных инженеров. Для небольших команд решающим фактором часто становится простота резервного копирования."),
          ("Мониторинг", "Минимальный набор метрик: задержка p50/p99, число соединений, размер WAL, доля кэш-попаданий, длина очередей репликации."),
          ("Резервное копирование", "Проверяйте не факт создания копии, а факт восстановления: раз в месяц разворачивайте копию на отдельном стенде и прогоняйте контрольные запросы.")]
tail = ""
for i, (h, para) in enumerate(topics):
    tail += f"### {h}\n\n{para} " + (para.split('.')[0] + ". ") * 2 + "\n\n- Пункт один: коротко и по делу.\n- Пункт два: с `inline-кодом` и **выделением**.\n  - Вложенный пункт с пояснением.\n- Пункт три: [ссылка](https://example.org/" + str(i) + ").\n\n"
tail += "### Итоговая таблица рисков\n\n| Риск | Вероятность | Влияние | Мера |\n|---|---|---|---|\n| Потеря данных | низкая | высокое | сверка контрольных сумм |\n| Рост задержек | средняя | среднее | реплика под отчёты |\n| Блокировки DDL | средняя | высокое | миграции вне часов пик |\n\n"
tail += "### Скрипт проверки\n\n```bash\n#!/usr/bin/env bash\nset -euo pipefail\npsql \"$DSN\" -c 'SELECT count(*) FROM orders;'\npsql \"$DSN_REPLICA\" -c 'SELECT count(*) FROM orders;'\n```\n\n"
long = long.replace("### Источники", tail + "### Источники")

write('long_stream', [meta('1a2b3c4d5e6f')] + [delta(t) for t in tokens(long, 11, 2, 6)] + [done(long, confidence=0.9, stages={"route": 0.4, "gen": 11.8, "judge": 2.1})])

# 4. незакрытое ограждение: поток обрывается посреди ```mermaid (адаптер: «поток мозга оборвался»)
cut = "## План миграции\n\nШаги ниже.\n\n1. Заморозить схему.\n2. Прогнать на копии.\n\n```mermaid\nflowchart LR\n    A[Старая БД] --> B[Дамп]\n    B --> C[Новая"
write('unclosed_fence', [meta('0c0c0c0c0c0c')] + [delta(t) for t in tokens(cut, 5)] + [{"t": "error", "error": "поток мозга оборвался"}, {"t": "done", "status": "error"}])

# 5. график ECharts с «<18» и «x < y» в строках (регрессия фильтра /<\s*\w/ → /<[a-zA-Z/!]/)
opt = {"title": {"text": "Доля пользователей: возраст <18 и x < y"}, "legend": {}, "xAxis": {"type": "category", "data": ["<18", "18–24", "25–34", "35+"]}, "yAxis": {"type": "value", "name": "доля, %"}, "series": [{"name": "Пользователи", "type": "bar", "data": [12, 31, 38, 19]}, {"name": "Платящие", "type": "line", "smooth": True, "data": [2, 9, 15, 11]}]}
body = "## Аудитория по возрасту\n\nОсновная масса — 25–34; молодёжь **<18** почти не платит.\n\n```echarts\n" + json.dumps(opt, ensure_ascii=False) + "\n```\n"
write('lt18_chart', [meta('7e7e7e7e7e7e')] + [delta(t) for t in tokens(body, 9, 4, 12)] + [done(body)])

# 6. ошибка посреди потока
write('error_midstream', [meta('deaddeaddead'), delta('## Ответ\n\nНачинаю разбирать вопрос, сначала нужно '), delta('уточнить исходные данные: '), {"t": "error", "error": "мозг не ответил за 120с (каскад ещё считает); повтори или выбери «Обдуманно»"}, {"t": "done", "status": "error"}])

# 7. каскад/консилиум (расширенный контракт: advisors в meta, level-кадры, stages, followups в done)
body = ("## Стоит ли переписывать сервис на Rust?\n\nКоротко: **не сразу**. Сначала измерьте узкие места — выигрыш даёт перенос горячих участков, а не всего сервиса.\n\n"
        "1. Профилирование: найдите 2–3 функции, на которые уходит >50% времени.\n2. Прототип горячего пути на Rust (через PyO3/FFI).\n3. Сравнение: задержка p99, память, стоимость сопровождения.\n\n> Совет: если команда не знает Rust, закладывайте 2–3 месяца на вход.\n")
write('cascade_council', [{"t": "meta", "cid": CID, "turn": "t1", "model": "nox", "rid": "c0c0c0c0c0c0", "advisors": [{"id": "a1", "name": "Инженер"}, {"id": "a2", "name": "Скептик"}, {"id": "a3", "name": "Архитектор"}]},
    {"t": "level", "level": "glm", "backend": "rte"}, {"t": "level", "level": "nox", "backend": "core", "fallback": False}] + [delta(t) for t in tokens(body, 21)] +
    [done(body, confidence=0.77, path="council", advisors=["Инженер", "Скептик", "Архитектор"], stages={"route": 0.3, "wave1": 6.4, "wave2": 4.9, "judge": 2.2},
          followups=["Как замерить p99 до переписывания?", "Сравни PyO3 и cffi", "Оцени стоимость сопровождения"])])

# 8. R3: STOP посреди хода. Форма — как serve_web_8080.sh/_finish_json при отмене: {"t":"done","status":"cancelled","path":"cancelled"} (клиент трактует и stopped)
stop_body = "## План миграции на новую схему\n\nНачнём с инвентаризации: список таблиц, размеров, зависимостей между сервисами и окон обслуживания. Затем — профиль нагрузки по часам, чтобы выбрать окно переключения. Дальше\n"
write('stopped_midstream', [meta('5707000057a0')] + [delta(t) for t in tokens(stop_body, 33, 3, 8)] + [{"t": "done", "status": "cancelled", "path": "cancelled"}])

# 9. R3: схема-flowchart как авто-иллюстрация (illustrate.make_chart: flowchart TD, до 8 узлов) — отдельной последней дельтой
body = "## Как устроен конвейер выкатки\n\nКод проходит четыре этапа: сборка, тесты, canary и полный выпуск. На каждом этапе есть условие остановки.\n"
ill = '\n\n```mermaid\nflowchart TD\n    A[Коммит] --> B[Сборка]\n    B --> C{Тесты}\n    C -- да --> D[Canary 5%]\n    C -- нет --> A\n    D --> E{Метрики в норме}\n    E -- да --> F[Полный выпуск]\n    E -- нет --> G[Откат]\n```'
write('diagram_flowchart', [meta('f10f10f10f10')] + [delta(t) for t in tokens(body, 41)] + [delta(ill)] + [done(body + ill)])

# 10. R4: ответ с числовыми ссылками [n] и блоком «Источники» (карточка источника при hover, паттерн Perplexity)
body = ("## Что выбрать для сервиса отчётов\n\nPostgreSQL лучше при параллельной записи [1], SQLite — для встраиваемых сценариев и тестов [2]. Для тяжёлой аналитики смотрят на колоночные движки [3].\n\n"
        "## Источники\n\n- [Документация PostgreSQL](https://www.postgresql.org/docs/)\n- [SQLite: when to use](https://sqlite.org/whentouse.html)\n- [ClickHouse docs](https://clickhouse.com/docs)\n")
write('cited_sources', [meta('c17ed0c17ed0')] + [delta(t) for t in tokens(body, 51, 4, 10)] + [done(body, followups=["Сравни по стоимости", "Покажи пример схемы"])])

# 11. R4 шаблоны карточек: сравнение / данные / шаги / объяснение (+ фото и схема как финальные дельты illustrate.py)
body = ("## PostgreSQL vs SQLite для сервиса отчётов\n\nКоротко: **PostgreSQL** — для параллельной записи и роста, **SQLite** — для встраиваемых сценариев.\n\n"
        "| Критерий | PostgreSQL | SQLite |\n|---|---|---|\n| Параллельная запись | да | нет |\n| Развёртывание | отдельный сервер | один файл |\n| Масштабирование | реплики, партиции | один узел |\n| Подходит для тестов | да | да |\n\n"
        "Если нагрузка растёт, **начните с PostgreSQL**; для прототипа хватит SQLite.\n")
write('tpl_compare', [meta('7c0a7c0a7c0a')] + [delta(t) for t in tokens(body, 61, 4, 10)] + [done(body, followups=["Сравни по стоимости"])])
opt = {"title": {"text": "Время отчёта, с"}, "xAxis": {"type": "category", "data": ["До", "После"]}, "yAxis": {"type": "value"}, "series": [{"type": "bar", "data": [42, 11]}]}
body = ("## Ускорение отчётов после оптимизации\n\nСредняя загрузка отчёта упала с **42 с** до **11 с** — это **−74%**. Доля запросов из кэша выросла до **63%**, а нагрузка на БД снизилась на **38%**.\n\n"
        "```echarts\n" + json.dumps(opt, ensure_ascii=False) + "\n```\n\n> Вывод: основной выигрыш дал кэш, индексы добавили около трети.\n")
write('tpl_data', [meta('7c0b7c0b7c0b')] + [delta(t) for t in tokens(body, 62, 4, 10)] + [done(body)])
body = ("## Как перенести базу без простоя\n\n1. **Заморозьте схему**: запретите DDL на время переноса.\n2. **Снимите дамп** и разверните его на копии.\n3. **Включите репликацию** и дождитесь нулевого лага.\n4. **Переключите трафик** на новую БД.\n5. **Проверьте метрики** и оставьте откат на сутки.\n")
write('tpl_steps', [meta('7c0c7c0c7c0c')] + [delta(t) for t in tokens(body, 63, 4, 10)] + [done(body)])
body = ("## Что такое блокировка строк в базе данных\n\nБлокировка строки не даёт двум транзакциям одновременно менять одну запись. Пока первая транзакция не завершилась, вторая ждёт; при взаимном ожидании возникает **взаимоблокировка**, и СУБД прерывает одну из транзакций. "
        "Блокировки на уровне строк дешевле табличных, но требуют памяти на каждую запись. Поэтому длинные транзакции с массовыми обновлениями лучше разбивать на пачки.\n")
ill = '\n\n```mermaid\nflowchart LR\n    A[Транзакция 1] --> B[Блокирует строку]\n    C[Транзакция 2] --> D{Строка свободна}\n    B --> D\n    D -- нет --> E[Ожидание]\n    D -- да --> F[Изменение]\n```'
write('tpl_explainer', [meta('7c0d7c0d7c0d')] + [delta(t) for t in tokens(body, 64, 4, 10)] + [delta(ill)] + [done(body + ill)])

# манифест фикстур (какой файл — какой сценарий; synthetic=true пока не заменён записью tools/record-ndjson.py)
MAN = [('pie_diagram', 'diagram', 'illustrate.make_chart pie'), ('diagram_flowchart', 'diagram', 'illustrate.make_chart flowchart'), ('photo_wikipedia', 'photo', 'illustrate.make_photo'), ('long_stream', 'long', 'таблица+код+схема+источники, 1114 кадров'),
       ('unclosed_fence', 'unclosed_fence', 'обрыв посреди ```mermaid'), ('error_midstream', 'error', 'error+done(error) посреди ответа'), ('stopped_midstream', 'stop', 'done cancelled посреди ответа'), ('lt18_chart', 'echarts', 'график со строкой «<18»'), ('cited_sources', 'citations', 'ответ с [1][2][3] и блоком Источники'), ('tpl_compare', 'template', 'шаблон Сравнение: vs + таблица'), ('tpl_data', 'template', 'шаблон Данные: цифры + ECharts + вывод'), ('tpl_steps', 'template', 'шаблон Шаги: нумерованный список'), ('tpl_explainer', 'template', 'шаблон Объяснение: текст + финальная mermaid-схема'), ('cascade_council', 'cascade', 'расширенный контракт: level/advisors/followups')]
json.dump([{'id': n, 'file': n + '.ndjson', 'kind': k, 'about': d, 'synthetic': True} for n, k, d in MAN], open(os.path.join(OUT, 'manifest.json'), 'w'), ensure_ascii=False, indent=1)
