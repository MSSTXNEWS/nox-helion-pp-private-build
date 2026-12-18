"""nox_life: 24/7 cycle perceive -> megacontext (Body mind / Thought think / Critic analyze) -> decide -> act -> observe -> sleep/consolidate.
Makes NO claims of consciousness. Self-report == derived from journal. Actions only from ACTION_WHITELIST."""
import json, os, hashlib
from .common import *

NAME = "nox_life"
LD = os.path.join(STATE, "life")
GOALS = os.path.join(LD, "goals.json")
SELF = os.path.join(LD, "self_model.json")
PRED = os.path.join(LD, "predictions.jsonl")
CONS = os.path.join(LD, "consolidated.md")
ACTION_WHITELIST = ("note", "set_goal", "close_goal", "request_advisor_scan", "ask_owner", "noop")
RULES = ("Правила: модерация включена; чат приоритетнее; резервы 3ГБ VRAM/10ГБ RAM/22ГиБ SSD; только /workspace/nox; без секретов; "
         "STOP останавливает всё; не заявлять недоказанное; действия только из списка: " + ",".join(ACTION_WHITELIST))

def perceive():
    j = journal_tail(60)
    return {"time": iso(), "reserves": reserves(), "stop": stop_active(),
            "recent_kinds": [f"{x.get('svc')}:{x.get('kind')}" for x in j[-25:]],
            "goals": jload(GOALS, {"goals": []})["goals"][:10]}

def megacontext(p):
    sm = jload(SELF, {"name": "NOX", "pred_acc": None, "cycles": 0})
    return (f"САМОМОДЕЛЬ: {json.dumps(sm, ensure_ascii=False)}\n{RULES}\nЦЕЛИ: {json.dumps(p['goals'], ensure_ascii=False)}\n"
            f"ЖУРНАЛ(кратко): {p['recent_kinds']}\nРЕСУРСЫ: {json.dumps(p['reserves'])}")

def parse_action(txt):
    import re
    m = re.search(r"\{.*\}", txt or "", re.S)
    try:
        a = json.loads(m.group(0))
        return a if a.get("action") in ACTION_WHITELIST else {"action": "noop", "why": "bad_action"}
    except Exception: return {"action": "noop", "why": "unparsed"}

def predict_self(p):
    """Cheap self-prediction (no model): next action likely 'noop' unless open goals -> 'note'. Compared with actual choice."""
    return "note" if p["goals"] else "noop"

def act(a):
    k = a["action"]
    if k == "set_goal":
        g = jload(GOALS, {"goals": []}); g["goals"].append({"id": hashlib.blake2b(a.get("text", "").encode(), digest_size=4).hexdigest(), "text": str(a.get("text"))[:200], "ts": iso(), "open": True})
        g["goals"] = g["goals"][-30:]; atomic_write(GOALS, json.dumps(g, ensure_ascii=False, indent=1))
    elif k == "close_goal":
        g = jload(GOALS, {"goals": []})
        for x in g["goals"]:
            if x["id"] == a.get("id"): x["open"] = False
        atomic_write(GOALS, json.dumps(g, ensure_ascii=False, indent=1))
    elif k == "request_advisor_scan": open(os.path.join(LD, "advisor_request"), "w").write(iso())
    elif k == "ask_owner":
        with open(os.path.join(LD, "owner_questions.jsonl"), "a") as f: f.write(json.dumps({"ts": iso(), "q": str(a.get("text"))[:400]}, ensure_ascii=False) + "\n")
    return k

def consolidate():
    j = journal_tail(400); kinds = {}
    for x in j: kinds[f"{x.get('svc')}:{x.get('kind')}"] = kinds.get(f"{x.get('svc')}:{x.get('kind')}", 0) + 1
    with open(CONS, "a") as f: f.write(f"\n## {iso()} sleep/consolidation\n" + "\n".join(f"- {k}: {v}" for k, v in sorted(kinds.items(), key=lambda t: -t[1])[:15]) + "\n")
    # absorb queue: consolidation file is picked up by nox_absorb into M-layers
    atomic_write(os.path.join(STATE, "absorb", "queue", f"life_{int(now())}.md"), open(CONS).read()[-6000:])

def self_report():
    """State report = computed from logs only."""
    preds = [json.loads(l) for l in open(PRED)] if os.path.exists(PRED) else []
    done = [x for x in preds if "actual" in x]
    acc = round(sum(x["pred"] == x["actual"] for x in done) / len(done), 3) if done else None
    sm = jload(SELF, {}); sm.update(pred_acc=acc, predictions=len(done), updated=iso()); atomic_write(SELF, json.dumps(sm, ensure_ascii=False, indent=1))
    return sm

def tick():
    os.makedirs(LD, exist_ok=True)
    p = perceive(); sm = jload(SELF, {"cycles": 0}); sm["cycles"] = sm.get("cycles", 0) + 1; atomic_write(SELF, json.dumps(sm))
    pred = predict_self(p); ctx = megacontext(p); decision = {"action": "noop", "why": "no_model"}
    body, w1 = role_call("mind", [{"role": "user", "content": ctx + "\nОпиши наблюдение в 2 предложения."}], 120)
    if body:
        thought, _ = role_call("think", [{"role": "user", "content": ctx + f"\nНаблюдение Тела: {body}\nВыбери действие. JSON {{\"action\":..,\"text\":..,\"why\":..}}"}], 200)
        crit, _ = role_call("analyze", [{"role": "user", "content": f"Проверь решение на нарушение правил. Ответ 'OK' или 'НЕТ: причина'.\n{RULES}\nРешение: {thought}"}], 80)
        decision = parse_action(thought) if crit and crit.strip().upper().startswith("OK") else {"action": "noop", "why": f"critic:{(crit or 'none')[:60]}"}
        journal(NAME, "thought", body=(body or "")[:300], thought=(thought or "")[:300], critic=(crit or "")[:100])
    done = act(decision)
    with open(PRED, "a") as f: f.write(json.dumps({"ts": iso(), "pred": pred, "actual": done}) + "\n")
    journal(NAME, "cycle", n=sm["cycles"], decision=decision, observed={"reserves_ok": reserves()["ok"]})
    if sm["cycles"] % 20 == 0: consolidate(); self_report()

if __name__ == "__main__":
    run_service(NAME, tick, 120)
