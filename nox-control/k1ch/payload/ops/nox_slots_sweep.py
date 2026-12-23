#!/usr/bin/env python3
"""Sweep concurrency against local model servers; report aggregate tok/s and the knee."""
import json, time, sys, urllib.request, concurrent.futures as cf
SERVERS = {"tpro": 6010, "body": 6020, "cascade2": 8111, "bolt": 5900}
LEVELS = [1, 2, 4, 8, 16, 32]
Q = "Перечисли способы ускорить локальную языковую модель."

def get(port, path):
    return json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=5))

def one(port):
    body = {"messages": [{"role": "user", "content": Q}], "max_tokens": 48,
            "thinking_budget_tokens": 0, "ignore_eos": True}
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",
                                 json.dumps(body).encode(), {"Content-Type": "application/json"})
    t = time.time()
    r = json.load(urllib.request.urlopen(req, timeout=120))
    return time.time() - t, r.get("usage", {}).get("completion_tokens", 0)

def main():
    for name, port in SERVERS.items():
        try:
            slots = get(port, "/props").get("total_slots")
        except Exception as e:
            print(name, "нет связи", type(e).__name__, flush=True); continue
        print(f"== {name} слотов={slots}", flush=True)
        best = 0
        for n in LEVELS:
            t = time.time()
            try:
                with cf.ThreadPoolExecutor(n) as ex:
                    res = list(ex.map(lambda _: one(port), range(n)))
            except Exception as e:
                print(f" n={n} ошибка {type(e).__name__}", flush=True); break
            wall = time.time() - t
            rate = sum(c for _, c in res) / wall
            print(f" n={n} всего={rate:.1f} ток/с  ждать={max(d for d, _ in res):.1f}с  за {wall:.1f}с", flush=True)
            if rate < best * 1.10 or wall > 45:
                break
            best = max(best, rate)
    print("ГОТОВО", flush=True)

main()
