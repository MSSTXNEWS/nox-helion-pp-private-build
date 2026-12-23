#!/usr/bin/env python3
"""Каскад ВАУ (стенд): шаг 0 -> углубление -> черновик -> критика другой моделью -> свод. Живой чат не трогает.
   python3 cascade_wow.py "вопрос"   -> JSON: ответ и время каждого шага."""
import json, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
BODY, DEEP, CRITIC = 8104, 8110, 8111
STAT = []

def ask(port, prompt, n, stage, temp=0.3):
    t = time.time()
    try:
        ids = json.load(urllib.request.urlopen("http://127.0.0.1:%d/v1/models" % port, timeout=30))["data"]
        req = urllib.request.Request("http://127.0.0.1:%d/v1/chat/completions" % port, json.dumps({
            "model": ids[0]["id"], "messages": [{"role": "user", "content": prompt}], "max_tokens": n,
            "temperature": temp, "chat_template_kwargs": {"enable_thinking": False}}).encode(), {"Content-Type": "application/json"})
        ch = json.load(urllib.request.urlopen(req, timeout=600))["choices"][0]
        out = (ch["message"].get("content") or "").split("</think>")[-1].strip()
        err = "" if out else "пустой ответ"
        if ch.get("finish_reason") == "length": err = "обрезан по длине"
    except Exception as e:
        out, err = "", repr(e)[:120]
    STAT.append({"stage": stage, "port": port, "sec": round(time.time() - t, 1), "chars": len(out), "err": err})
    return out

def step0(q):
    raw = ask(BODY, 'Шаг 0. Разбери вопрос, не отвечая на него. Верни только JSON: {"level":"simple|deep","goal":"чего человек хочет на самом деле",'
                    '"parts":["до 4 подвопросов, без которых ответ будет поверхностным"]}\n\nВопрос: ' + q, 500, "шаг0", 0.1)
    try: return json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
    except ValueError: return {"level": "deep", "goal": q, "parts": []}

def run(q):
    t = time.time(); del STAT[:]
    plan = step0(q)
    if plan.get("level") == "simple":
        ans = ask(BODY, q, 700, "быстрый ответ")
    else:
        parts = [str(p) for p in plan.get("parts") or []][:4] + ["Что здесь чаще всего упускают, где риски и ограничения?"]
        with ThreadPoolExecutor(4) as ex:
            notes = list(ex.map(lambda p: ask(BODY, "Вопрос пользователя: %s\nРазбери только одну часть, конкретно, с цифрами и примерами там, где уверен; в чём не уверен - так и напиши.\nЧасть: %s" % (q, p), 500, "углубление"), parts))
        ctx = "\n\n".join("## %s\n%s" % (p, n) for p, n in zip(parts, notes) if n)
        draft = ask(DEEP, "Вопрос: %s\nЦель: %s\n\nЗаметки (могут содержать ошибки, проверяй):\n%s\n\nНапиши полный, точный ответ по-русски." % (q, plan.get("goal"), ctx), 1500, "черновик")
        crit = ask(CRITIC, "Ты строгий критик. Вопрос: %s\n\nОтвет: %s\n\nНазови до 5 конкретных ошибок, пробелов или выдумок. Если их нет, напиши НЕТ." % (q, draft), 350, "критик", 0.1)
        ans = ask(DEEP, "Вопрос: %s\n\nЧерновик:\n%s\n\nЗамечания критика:\n%s\n\nСобери окончательный ответ по-русски: исправь только обоснованные замечания, начни с сути, без воды. Неизвестное назови неизвестным." % (q, draft, crit), 1600, "свод") or draft
    return {"q": q, "level": plan.get("level"), "parts": plan.get("parts"), "answer": ans, "sec": round(time.time() - t, 1), "stages": STAT}

if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1]), ensure_ascii=False))
