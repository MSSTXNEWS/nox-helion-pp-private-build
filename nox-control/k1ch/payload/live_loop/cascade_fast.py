#!/usr/bin/env python3
"""Быстрый каскад (стенд): все модели уже в памяти, без свопа, этапы с жёсткими дедлайнами.
шаг0 -> (BODY ∥ T-pro ∥ советник на CPU) -> свод потоком. Живой чат не трогает.
python3 cascade_fast.py "вопрос" -> JSON с ответом и временем каждого этапа."""
import json, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
BODY, DEEP, CPU_A, CPU_B = 8104, 8110, 8111, 8112
STAT, IDS = [], {}

def model(port):
    if port not in IDS:
        IDS[port] = json.load(urllib.request.urlopen("http://127.0.0.1:%d/v1/models" % port, timeout=5))["data"][0]["id"]
    return IDS[port]

def ask(port, prompt, n, stage, limit, t0):
    """Поток с обрывом по дедлайну: что успело прийти, то и берём."""
    start, out, first, err, k = time.time(), [], None, "", 0
    try:
        body = {"model": model(port), "messages": [{"role": "user", "content": prompt}], "max_tokens": n, "temperature": 0.3,
                "stream": True, "cache_prompt": True, "chat_template_kwargs": {"enable_thinking": False}}
        req = urllib.request.Request("http://127.0.0.1:%d/v1/chat/completions" % port, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=limit) as r:
            for line in r:
                if line.startswith(b"data: ") and b"[DONE]" not in line:
                    d = (json.loads(line[6:]).get("choices") or [{}])[0].get("delta", {}).get("content")
                    if d:
                        first = first or time.time(); out.append(d); k += 1
                if time.time() - start >= limit: err = "обрезан дедлайном"; break
    except Exception as e:
        err = repr(e)[:90]
    end = time.time()
    STAT.append({"stage": stage, "port": port, "from": round(start - t0, 1), "sec": round(end - start, 1),
                 "first": round(first - start, 2) if first else None, "tok": k,
                 "tps": round(k / (end - first), 1) if first and end - first > 0.2 else None, "err": err})
    return "".join(out).split("</think>")[-1].strip()

def run(q):
    del STAT[:]; t0 = time.time()
    plan = ask(DEEP, "Вопрос: %s\nНе отвечай. Одной строкой назови цель человека, затем 3 коротких пункта, без которых ответ будет поверхностным." % q, 90, "шаг0 T-pro", 2.0, t0)
    base = "Вопрос: %s\nЧто обязательно раскрыть:\n%s\n" % (q, plan)
    with ThreadPoolExecutor(3) as ex:
        a = ex.submit(ask, BODY, base + "Ответь по-русски, конкретно и по сути.", 260, "ответ BODY", 4.5, t0)
        b = ex.submit(ask, DEEP, base + "Ответь по-русски: причины, расчёт или порядок действий, оговорки.", 260, "ответ T-pro", 4.5, t0)
        c = ex.submit(ask, CPU_A, base + "Ты советник. До 4 коротких строк: что чаще всего упускают и где риск ошибиться.", 90, "советник CPU", 4.5, t0)
        a, b, c = a.result(), b.result(), c.result()
    final = ask(DEEP, "Вопрос: %s\n\nОтвет А:\n%s\n\nОтвет Б:\n%s\n\nСоветник:\n%s\n\nДай один лучший ответ по-русски: сначала суть, потом шаги. Ошибки не переноси." % (q, a, b, c), 450, "свод T-pro", 12, t0)
    return {"q": q, "plan": plan, "answer": final, "total": round(time.time() - t0, 1), "stages": STAT}

if __name__ == "__main__":
    for p in (BODY, DEEP):  # прогрев: загрузка весов не входит в замер, если модель выгружалась
        ask(p, "ок", 1, "прогрев", 120, time.time())
    warm = list(STAT)
    res = run(sys.argv[1]); res["warmup"] = warm
    print(json.dumps(res, ensure_ascii=False))
