# Интерфейс подключаемых частей selfloop (plugins/)

Плагин = один файл `plugins/<имя>.py` (stdlib). Файлы `_*.py` и `test_*.py` ядро не грузит.
Все функции необязательны. Исключение в плагине ядро ловит, пишет квитанцию FAIL и идёт дальше.
Плагин — доверенный код (пишем мы, не модель); модель не может менять plugins/.

```python
NAME = "canon"                      # иначе имя файла

def collect(ctx) -> list[dict]:     # каждый цикл: новые задачи (canon, bus, heal). Дубли по id ядро отбрасывает.
def tick(ctx) -> dict | None:       # раз за цикл: наблюдение/самолечение/приём-отправка писем; dict попадёт в квитанцию
def gate(ctx) -> str | None:        # строка-причина = цикл в HOLD (например «идёт чат», «шина занята»)
def on_event(ctx, event: dict):     # каждая квитанция ядра (kind,id,decision,ts,...) — для отправки в шину.
                                    # Внутри on_event не вызывать ctx.receipt (вызов будет проигнорирован).
```

## Задача (dict)
```json
{"id": "CAN-LOOP-011-a",            // обязателен, стабилен: [A-Za-z0-9._-], до 80 знаков
 "goal": "что сделать и критерий приёмки",   // обязателен
 "target": "tools/generated/x.py",  // обязателен: относительный путь одного файла от NOX_ROOT
 "canon_ids": ["P09-037"],
 "title": "", "source": "canon", "priority": 2,   // 0 — самое срочное
 "context_files": ["ops/y.py"],     // модель получит их содержимое (только чтение)
 "tests": {"test_x.py": "import unittest ..."}}   // приёмочные тесты из доверенного источника; модель их не меняет
```
Тесты: stdlib `unittest`, имя `test_*.py`, `sys.path` уже содержит корень репозитория staging и папку target.
Изменение уже принятой задачи с тем же id не перезапускает её и не сбрасывает бюджет попыток (новый id = новая задача).

## ctx
| | |
|---|---|
| `ctx.root` | NOX_ROOT |
| `ctx.state_dir` | своя папка плагина для записи (`staging/selfloop_data/plugins/<имя>`) |
| `ctx.repo` | git-репозиторий staging (только читать) |
| `ctx.is_leader` | bool, только чтение |
| `ctx.stopped()` | список сработавших STOP; не пустой → ничего не делать. Проверять перед каждым действием |
| `ctx.receipt(kind, ident, decision, **extra)` | квитанция (decision: PASS/FAIL/HOLD/STOP/SKIP/REPORT) |
| `ctx.call_model(system, user, role="body"\|"review", max_tokens=2000)` | `(text\|None, meta)`; None = нет ответа, не подменять |
| `ctx.http_get(url)` | `(http_code\|None, error\|None)` |
| `ctx.env` | dict окружения (настройки плагина: префикс `SELFLOOP_<ИМЯ>_`) |

## Нельзя
Перезапускать службы, писать в боевые файлы NOX_ROOT, выставлять NOX_ROLE/NOX_NODE, открывать порты, удалять чужое.
Нет данных об интерфейсе → HOLD и «Нет данных», не выдумывать.
