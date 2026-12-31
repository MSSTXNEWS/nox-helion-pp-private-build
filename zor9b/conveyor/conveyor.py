#!/usr/bin/env python3
"""Конвейер учителей: все разрешённые слоты всегда заняты, каждый ответ проверяется до записи.
Стоп: файл PAUSE в --root. Повторный запуск продолжает с того же места."""
import argparse, hashlib, itertools, json, os, random, re, sys, threading, time, urllib.parse, urllib.request

TEACHERS = [{"name": "body", "url": "http://127.0.0.1:5800", "slots": 5, "keep": 1},
            {"name": "cascade3", "url": "http://127.0.0.1:5802", "slots": 20, "keep": 4}]
MIX = ["rag_mc", "math_ru", "dialog", "rag_mc", "code", "portion", "rag_mc", "dialog", "parts", "math_ru", "rag_mc"]
TOPICS = ("настройка сети дома", "разбор ошибки в программе", "план переезда", "выбор инструмента для ремонта",
          "порядок в документах", "подготовка к экзамену", "уход за растениями", "бюджет на месяц",
          "запуск небольшого сайта", "резервные копии", "сравнение двух алгоритмов", "деловое письмо",
          "поиск неисправности в технике", "обучение ребёнка счёту", "маршрут путешествия", "очистка данных")
ANGLES = ("для новичка", "кратко и по делу", "с примером", "с частыми ошибками", "пошагово", "с проверкой результата",
          "при нехватке времени", "при малом бюджете")
MORE, DONE = "<z_more>", "<z_done>"


def http(url, body=None, timeout=600):
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None,
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def ask(t, system, user, max_tokens, temperature=0.4):
    r = http(t["url"] + "/v1/chat/completions", {
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "max_tokens": max_tokens, "temperature": temperature, "cache_prompt": True,
        "chat_template_kwargs": {"enable_thinking": False}})
    c = r["choices"][0]
    text = re.sub(r"(?s)^\s*(<think>.*?</think>|.*?</think>)", "", c["message"].get("content") or "").strip()
    return text, c.get("finish_reason")


SEARCH = {"url": "http://127.0.0.1:8888/search", "gap": 2.0, "next": 0.0, "lock": threading.Lock()}
TOOL_SYSTEM = ("# Tools\n\nweb_search(query): поиск в интернете. Вызывай, когда нужен факт, в котором не уверен.\n"
               "Формат вызова:\n<tool_call>\n<function=web_search>\n<parameter=query>\nзапрос\n</parameter>\n"
               "</function>\n</tool_call>")


def search(query, limit=5):
    with SEARCH["lock"]:  # общий темп, чтобы поисковики не заблокировали сервер
        time.sleep(max(0.0, SEARCH["next"] - time.time()))
        SEARCH["next"] = time.time() + SEARCH["gap"]
    r = http(SEARCH["url"] + "?" + urllib.parse.urlencode({"q": query[:300], "format": "json"}), timeout=40)
    rows = [x for x in r.get("results", []) if x.get("content")][:limit]
    return "\n".join(f"[{i + 1}] {x.get('title', '')[:120]} ({x.get('url', '')[:200]})\n{x['content'][:500]}"
                     for i, x in enumerate(rows))


def russian(text):
    letters = re.findall(r"[^\W\d_]", re.sub(r"(?s)```.*?```|`[^`]*`|\$[^$]*\$", "", text))
    return bool(letters) and sum("а" <= x.lower() <= "я" or x.lower() == "ё" for x in letters) / len(letters) > 0.75


def sane(text, finish):
    if finish == "length" or len(text) < 40 or MORE in text or DONE in text or "<think>" in text:
        return False
    lines = [x for x in text.split("\n") if len(x) > 30]
    return len(lines) - len(set(lines)) < 3  # зацикливание


def make(task, t, sandbox, judge):
    """Один пример или None, если проверка не пройдена."""
    k, q = task["kind"], task.get("q", "")
    if k == "math_ru":
        text, f = ask(t, "Реши задачу по-русски, коротко по шагам. Последняя строка строго: Ответ: <число>",
                      q, 1500, 0.3)
        m = re.findall(r"Ответ:\s*\$?\\?(?:boxed\{)?\s*(-?\d[\d\s.,]*)", text)
        if not sane(text, f) or not russian(text) or not m:
            return None
        got = m[-1].replace(" ", "").replace(",", ".").rstrip(".")
        if abs(float(got) - float(task["answer"])) > 1e-6:
            return None
        ru, f2 = ask(t, "Переведи условие задачи на русский. Выведи только перевод, числа не меняй.", q, 600, 0.1)
        nums = lambda s: sorted(re.findall(r"\d+", s))
        if f2 == "length" or not russian(ru) or nums(ru) != nums(q):
            return None
        return [{"role": "user", "content": ru}, {"role": "assistant", "content": text}], "verified"
    if k == "rag_mc":
        query, f = ask(t, "Составь один короткий поисковый запрос на английском для этого вопроса. Только запрос.",
                       q, 60, 0.2)
        query = query.strip().strip('"').split("\n")[0]
        if f == "length" or not 3 <= len(query) <= 200:
            return None
        found = search(query)
        if not found:
            return None
        full = q + "\n" + "\n".join(f"{x}) {c}" for x, c in zip("ABCD", task["choices"]))
        text, f = ask(t, "Ответь по-русски, опираясь на найденное, и укажи номера источников [n]. Если найденное "
                         "не по теме, скажи это и ответь по своим знаниям. Последняя строка строго: Ответ: <буква>",
                      f"{full}\n\nНайденное:\n{found}", 900, 0.2)
        m = re.findall(r"Ответ:\s*\**\(?([ABCD])\b", text)
        if not sane(text, f) or not russian(text) or not m or m[-1] != task["answer"]:
            return None
        call = ("<tool_call>\n<function=web_search>\n<parameter=query>\n" + query +
                "\n</parameter>\n</function>\n</tool_call>")
        return [{"role": "system", "content": TOOL_SYSTEM}, {"role": "user", "content": full},
                {"role": "assistant", "content": call}, {"role": "tool", "content": found},
                {"role": "assistant", "content": text}], "verified"
    if k == "code":
        if sandbox is None:
            return None
        name = re.findall(r"assert\s+(?:\w+\()*?(\w+)\(", task["tests"])
        text, f = ask(t, "Напиши решение на Python. Коротко объясни подход по-русски, затем один блок ```python.",
                      q + (f"\n\nИмя функции: {name[0]}" if name else ""), 1800, 0.4)
        code = re.findall(r"(?s)```(?:python)?\n(.*?)```", text)
        if f == "length" or not code or not sandbox.run(code[-1], task["tests"])[0]:
            return None
        return [{"role": "user", "content": q}, {"role": "assistant", "content": text}], "verified"
    if k == "dialog":
        text, f = ask(t, "Отвечай по-русски: точно, по делу, без воды. Не знаешь — так и скажи.", q, 1200, 0.5)
        if not sane(text, f) or not russian(text):
            return None
        v, _ = ask(judge, "Ты строгий проверяющий. Оцени ответ по точности и пользе от 1 до 10. Только число.",
                   f"Вопрос: {q}\n\nОтвет: {text}", 8, 0.0)
        s = re.search(r"\d+", v)
        if not s or int(s.group()) < 8:
            return None
        return [{"role": "user", "content": q}, {"role": "assistant", "content": text}], "judged"
    if k == "portion":
        more = task["more"]
        u = (f"Напиши порцию ответа про «{task['topic']}» ({task['angle']}), 2–3 предложения; "
             f"{'это не конец, будет продолжение' if more else 'это последняя часть'}. "
             f"Закончи меткой {MORE}, если будет продолжение, или {DONE}, если это конец.")
        text, f = ask(t, "Пиши по-русски только саму порцию, без меток.", u, 300, 0.7)
        if not sane(text, f) or not russian(text):
            return None
        return [{"role": "user", "content": u},
                {"role": "assistant", "content": text + " " + (MORE if more else DONE)}], "format"
    u = (f"Разбери тему «{task['topic']}» ({task['angle']}): 2–4 части с заголовками «## », "
         "в конце раздел «## Вывод».")
    text, f = ask(t, "Отвечай по-русски, точно и без воды.", u, 1400, 0.7)
    heads = re.findall(r"(?m)^## (.+)$", text)
    if not sane(text, f) or not russian(text) or not 3 <= len(heads) <= 5 or "Вывод" not in heads[-1]:
        return None
    return [{"role": "user", "content": u}, {"role": "assistant", "content": text}], "format"


class Queue:
    def __init__(self, root, done):
        self.lock, self.done = threading.Lock(), done
        seeds = {}
        for f in sorted(os.listdir(f"{root}/seeds")) if os.path.isdir(f"{root}/seeds") else []:
            with open(f"{root}/seeds/{f}", encoding="utf-8") as fh:
                for line in fh:
                    s = json.loads(line)
                    seeds.setdefault(s["kind"], []).append(s)
        for v in seeds.values():
            random.Random(1).shuffle(v)
        def topics(kind):
            for n, (topic, angle) in enumerate(itertools.product(TOPICS, ANGLES)):
                yield {"kind": kind, "topic": topic, "angle": angle, "more": n % 2 == 0}
        self.src = {k: iter(v) for k, v in seeds.items()}
        self.src["portion"], self.src["parts"] = topics("portion"), topics("parts")
        self.mix = itertools.cycle(MIX)

    def take(self):
        with self.lock:
            misses = 0
            while self.src and misses < len(MIX):
                kind = next(self.mix)
                task = next(self.src.get(kind, iter(())), None)
                if task is None:
                    misses += 1
                    continue
                key = hashlib.sha1(json.dumps(task, sort_keys=True).encode()).hexdigest()[:16]
                if key not in self.done:
                    return key, task
                misses = 0
            return None, None


def free_slots(t):
    try:
        s = http(t["url"] + "/slots", timeout=10)
        return len(s), sum(not x.get("is_processing") for x in s)
    except Exception:
        return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="/workspace/zor-9b/data")
    ap.add_argument("--teachers", help="JSON-файл со списком учителей")
    ap.add_argument("--sandbox-dir", default=os.path.join(os.path.dirname(__file__), "..", "exam"))
    ap.add_argument("--target", type=int, default=20000)
    ap.add_argument("--search", default=SEARCH["url"])
    ap.add_argument("--search-gap", type=float, default=2.0)
    ap.add_argument("--max-fails", type=int, default=0, help="0 — без ограничения")
    a = ap.parse_args()
    SEARCH["url"], SEARCH["gap"] = a.search, a.search_gap
    teachers = json.load(open(a.teachers)) if a.teachers else TEACHERS
    sandbox = None
    try:
        sys.path.insert(0, a.sandbox_dir)
        from sandbox import Sandbox
        sandbox = Sandbox()
    except Exception as e:
        print("песочницы нет, задания с кодом пропускаются:", e, flush=True)
    os.makedirs(f"{a.root}/train", exist_ok=True)
    log_path, out_path = f"{a.root}/done.log", f"{a.root}/train/teach.jsonl"
    done = set(open(log_path).read().split()) if os.path.exists(log_path) else set()
    queue = Queue(a.root, done)
    if not sandbox:
        queue.src.pop("code", None)
    lock = threading.Lock()
    stat = {t["name"]: {"ok": 0, "rejected": 0, "errors": 0, "busy": 0, "waiting": 0} for t in teachers}
    total = [sum(1 for _ in open(out_path, encoding="utf-8")) if os.path.exists(out_path) else 0]
    out, log = open(out_path, "a", encoding="utf-8"), open(log_path, "a")
    stop = threading.Event()

    def worker(t, judge):
        s, fails = stat[t["name"]], 0
        while not stop.is_set():
            count, free = free_slots(t)
            if count is not None and free <= t.get("keep", 0):  # оставляем слоты живым запросам
                with lock:
                    s["waiting"] += 1
                stop.wait(2 + random.random() * 3)
                continue
            key, task = queue.take()
            if key is None:
                return
            with lock:
                s["busy"] += 1
            try:
                res = make(task, t, sandbox, judge)
                fails = 0
                with lock:
                    if res:
                        out.write(json.dumps({"messages": res[0], "kind": task["kind"], "src": "teacher:" + t["name"],
                                              "check": res[1]}, ensure_ascii=False) + "\n")
                        out.flush()
                        s["ok"] += 1
                        total[0] += 1
                    else:
                        s["rejected"] += 1
                    log.write(key + "\n")
                    log.flush()
                    if total[0] >= a.target:
                        stop.set()
            except Exception as e:
                fails += 1
                with lock:
                    s["errors"] += 1
                    s["last_error"] = str(e)[:200]
                if a.max_fails and fails >= a.max_fails:
                    return
                stop.wait(min(60, 2 ** fails))
            finally:
                with lock:
                    s["busy"] -= 1

    threads = []
    for i, t in enumerate(teachers):
        judge = teachers[(i + 1) % len(teachers)]
        for _ in range(t["slots"]):
            th = threading.Thread(target=worker, args=(t, judge), daemon=True)
            th.start()
            threads.append(th)
    last = time.time()
    while any(th.is_alive() for th in threads):
        if os.path.exists(f"{a.root}/PAUSE"):
            stop.set()
        time.sleep(0.2)
        if time.time() - last > 30 or not any(th.is_alive() for th in threads):
            last = time.time()
            with lock:
                state = {"ts": int(last), "total": total[0], "target": a.target, "teachers": stat}
                with open(f"{a.root}/status.json", "w") as f:
                    json.dump(state, f, ensure_ascii=False)
                print(json.dumps(state, ensure_ascii=False), flush=True)
    for th in threads:
        th.join()
    print("CONVEYOR_END", total[0], flush=True)


if __name__ == "__main__":
    main()
