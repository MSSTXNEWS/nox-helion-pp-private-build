# -*- coding: utf-8 -*-
"""SMX-04 непрерывная жизнь. state/continuity.json: цель, незавершённое, дедлайн самопроверки, обработанные event-id.
В простое по дедлайну берёт ОДНУ разрешённую задачу из канона (стейджинг), пишет прогноз, безопасный шаг, итог, артефакт
в state/night_artifacts/. Идемпотентно по event id (дубль -> ровно один артефакт). Без денег/удаления/отправки/обучения;
код ИИ только applied=false. Честно: шаг = план-заготовка, а не выполнение; результат не выдаётся за проверенный."""
import os, json, time, hashlib
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
STATE = ROOT + "/state"; CF = STATE + "/continuity.json"; ART = STATE + "/night_artifacts"
IDLE_S = int(os.environ.get("NOX_IDLE_S", "900")); INTERVAL_S = int(os.environ.get("NOX_REVIEW_S", "3600"))
CHAT_TS = os.environ.get("NOX_LAST_CHAT_FILE", STATE + "/last_owner_chat")
TASKS = [ROOT + "/control_repo/deploy/canon_tasks/tasks.jsonl", ROOT + "/control_repo/deploy/canon_tasks/selfwork_seed.jsonl"]
FORBIDDEN = ("деньг", "плат", "удал", "delete", "send", "отправ", "обуч", "train", "рассыл")

def _load():
    try: return json.load(open(CF, encoding="utf-8"))
    except Exception: return {"goal": None, "unfinished": [], "next_review": 0, "done": {}}

def _save(c):
    os.makedirs(STATE, exist_ok=True); t = CF + ".tmp"
    json.dump(c, open(t, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(t, CF)

def idle_for():
    try: return time.time() - float(open(CHAT_TS).read().strip())
    except Exception:
        try: return time.time() - os.path.getmtime(CHAT_TS)
        except Exception: return 1e9   # отметки чата нет: считаем простоем (допущение, не факт)

def _allowed(t):
    blob = json.dumps(t, ensure_ascii=False).lower()
    return not any(w in blob for w in FORBIDDEN)

def pick_task(done):
    for p in TASKS:
        try:
            for l in open(p, encoding="utf-8"):
                try: t = json.loads(l)
                except Exception: continue
                if t.get("id") and t["id"] not in done.values() and _allowed(t): return t
        except Exception: continue
    return None

def model_used():
    """Какая модель РЕАЛЬНО сделала выбор: env NOX_ACTIVE_MODEL (пишет мозг/swap) -> иначе honest 'unknown' (не выдумываем)."""
    return os.environ.get("NOX_ACTIVE_MODEL") or "unknown"

def pick_ideas(task):
    """S32: две обдуманные идеи, делается ОДНА (по умолчанию первая, безопасная); вторая сохраняется для следующего выбора."""
    return [{"kind": "explanation", "idea": "объяснение: " + (task.get("title") or task["id"])},
            {"kind": "experiment", "idea": "дешёвый эксперимент по: " + (task.get("title") or task["id"])}]

def event_id(task):
    return hashlib.sha256(("task:%s" % task["id"]).encode()).hexdigest()[:16]

def run_event(eid, task, c):
    """Идемпотентно: если eid уже обработан — ничего не пишем, возвращаем существующий артефакт."""
    if eid in c["done"]: return {"dup": True, "artifact": c["done"][eid].get("artifact")}
    os.makedirs(ART, exist_ok=True); path = "%s/%s.json" % (ART, eid)
    if os.path.exists(path): c["done"][eid] = {"artifact": path, "task": task["id"]}; return {"dup": True, "artifact": path}
    pred = {"ts": int(time.time()), "откуда_цель": "плановая самопроверка в простое", "действие": "staging-заготовка по " + task["id"],
            "ожидал": "будет составлен план шагов без изменения живого", "как_пойму_ошибку": "артефакта нет или applied=true"}
    step = {"plan": (task.get("action") or task.get("desc") or "")[:600], "close_criterion": (task.get("close_criterion") or "")[:300]}
    ideas = pick_ideas(task); step["ideas"] = ideas; step["chosen_idea"] = 0
    art = {"event_id": eid, "model": model_used(), "reasons": "самопроверка по дедлайну; задача первая из разрешённых канона; владелец не писал %d с" % int(idle_for()),
           "project_scope": os.environ.get("NOX_PROJECT", "current"), "knowledge_for_next": {"unused_idea": ideas[1]}, "task": task["id"], "prediction": pred, "step": step, "result": "план-заготовка составлена; не проверено",
           "applied": False, "staging_only": True, "когда": time.strftime("%F %T"),
           "honesty": "артефакт — черновик плана; выполнение и проверка за владельцем/конвейером"}
    tmp = path + ".tmp"; json.dump(art, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, path)
    try:
        with open(STATE + "/self_model.jsonl", "a", encoding="utf-8") as f: f.write(json.dumps({**pred, "continuity": eid}, ensure_ascii=False) + "\n")
    except Exception: pass
    c["done"][eid] = {"artifact": path, "task": task["id"]}
    return {"dup": False, "artifact": path}

def cycle(now=None):
    now = now or time.time(); c = _load()
    if now < c.get("next_review", 0) or idle_for() < IDLE_S: return {"skipped": True}
    t = pick_task({k: v["task"] for k, v in c["done"].items()})
    if not t:
        c["next_review"] = now + INTERVAL_S; _save(c); return {"skipped": True, "reason": "нет разрешённых задач"}
    eid = event_id(t); c["goal"] = t["id"]; c["unfinished"] = [t["id"]]; c["reasons"] = "дедлайн самопроверки; модель: " + model_used(); c["model"] = model_used()
    r = run_event(eid, t, c)
    c["unfinished"] = []; c["next_review"] = now + INTERVAL_S; c["last_event"] = eid; _save(c)
    print(json.dumps({"continuity": eid, **r}, ensure_ascii=False)); return r

if __name__ == "__main__":
    cycle()
