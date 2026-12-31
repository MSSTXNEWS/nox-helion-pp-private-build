#!/usr/bin/env python3
"""Примеры вызова инструментов: счётные ответы вычисляются кодом, для сетевых инструментов учим только сам вызов."""
import json, random, sys
from pathlib import Path

SYSTEM = (Path(__file__).parent / "system_prompt.txt").read_text(encoding="utf-8")
CITIES = "Мадрид Валенсия Барселона Севилья Москва Берлин Токио Лима Осло Каир London Paris Rome Boston Toronto".split()
CUR = "EUR USD GBP RUB JPY CHF CNY PLN TRY MXN".split()
TOPICS = ["квантовые вычисления", "сон и память", "солнечные панели", "история Рима", "transformer models", "battery recycling",
          "кэширование в браузере", "WebGPU", "rust borrow checker", "python asyncio", "коралловые рифы", "black holes"]


def call(name, **args):
    body = "".join(f"<parameter={k}>\n{v}\n</parameter>\n" for k, v in args.items())
    return f"<tool_call>\n<function={name}>\n{body}</function>\n</tool_call>"


def computed(rnd):
    a, b, c = rnd.randint(12, 9999), rnd.randint(3, 999), rnd.randint(2, 97)
    kind = rnd.choice(["sum", "pct", "py_sum", "py_div"])
    if kind == "sum":
        q = rnd.choice(["Сколько будет {}?", "Посчитай {}.", "What is {}?", "Compute {} exactly."])
        expr, res = f"{a} * {b} + {c}", a * b + c
        return q.format(expr), call("calc", expression=expr), str(res), q.startswith(("С", "П"))
    if kind == "pct":
        p = rnd.choice([5, 7, 10, 12, 15, 18, 21, 25, 30])
        ru = rnd.random() < 0.5
        res = f"{a * p / 100:.14g}"
        return (f"Сколько это {p}% от {a}?" if ru else f"What is {p}% of {a}?"), call("calc", expression=f"{a} * {p} / 100"), res, ru
    ru = rnd.random() < 0.5
    if kind == "py_sum":
        q = f"Сумма квадратов чисел от 1 до {b}?" if ru else f"Sum of squares from 1 to {b}?"
        return q, call("python", code=f"print(sum(i*i for i in range(1, {b + 1})))"), str(sum(i * i for i in range(1, b + 1))), ru
    n = sum(1 for i in range(1, a + 1) if i % c == 0)
    q = f"Сколько чисел от 1 до {a} делятся на {c}?" if ru else f"How many numbers from 1 to {a} are divisible by {c}?"
    return q, call("python", code=f"print(sum(1 for i in range(1, {a + 1}) if i % {c} == 0))"), str(n), ru


def selection(rnd):
    city, topic = rnd.choice(CITIES), rnd.choice(TOPICS)
    x, y = rnd.sample(CUR, 2)
    n = rnd.randint(1, 5000)
    return rnd.choice([
        (f"Какая сейчас погода: {city}?", call("weather", city=city)),
        (f"Will it rain in {city} this week?", call("weather", city=city)),
        (f"Переведи {n} {x} в {y} по сегодняшнему курсу.", call("currency", amount=n, **{"from": x, "to": y})),
        (f"How much is {n} {x} in {y} right now?", call("currency", amount=n, **{"from": x, "to": y})),
        (f"Найди свежие новости: {topic}.", call("web_search", query=topic)),
        (f"Find research papers about {topic}.", call("papers", query=topic)),
        (f"Что обсуждают разработчики про {topic}?", call("hackernews", query=topic)),
        (f"Посоветуй книги: {topic}.", call("books", query=topic)),
        (f"Why do I get errors with {topic}? Look for answers.", call("stackoverflow", query=topic)),
        (f"Кто или что такое «{topic}»? Дай краткую карточку.", call("wikidata", query=topic)),
        (f"Открой https://example.org/page{n} и перескажи главное.", call("read_page", url=f"https://example.org/page{n}")),
        (f"Что в моих документах сказано про {topic}?", call("knowledge_search", query=topic)),
    ])


def main(out, n=6000, seed=1):
    rnd, seen, rows = random.Random(seed), set(), []
    for i in range(n * 5):
        if len(rows) >= n:
            break
        if i % 3:
            q, tool_call, result, ru = computed(rnd)
            tail = [{"role": "tool", "content": result},
                    {"role": "assistant", "content": f"{'Ответ' if ru else 'Answer'}: {result}"}]
        else:
            (q, tool_call), tail = selection(rnd), []
        if q not in seen:
            seen.add(q)
            rows.append({"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": q},
                                      {"role": "assistant", "content": tool_call}, *tail], "kind": "tools"})
    Path(out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print("toolcalls", len(rows))


if __name__ == "__main__":
    main(sys.argv[1], *map(int, sys.argv[2:]))
