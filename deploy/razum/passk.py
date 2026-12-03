# -*- coding: utf-8 -*-
"""NX10-B06-01/02/03 (канон v10): стенд pass^k на локальном макете планировщика. 30 синтетических задач с начальным снимком,
эталоном и списком разрешённых изменений; k независимых диалогов с ОДНОГО снимка (копия, без общего контекста между диалогами);
сравнение конечного JSON после нормализации ТОЛЬКО заранее названных изменчивых полей. Успех задачи = k совпадений из k.
Живой агент (веса/сервер) подключается как agent(snapshot, instruction, variant, seed)->(final, receipt); тут — только стенд и логика приёмки.
Только stdlib."""
import copy, json, random

VOLATILE = ("updated_at", "rev")                       # заранее названные изменчивые поля
KINDS = ("close", "assign", "priority", "due", "label", "archive")

def make_tasks(n=30, seed=10):
    """30 разрешённых синтетических задач: {id, snapshot, instruction{op,card,value}, expected, allowed:[card.field], clarifications:[...]}."""
    rng = random.Random(seed); out = []
    for i in range(n):
        cards = {f"c{j}": {"title": f"Задача {j}", "owner": rng.choice(["Ира", "Олег", "Лев"]), "state": "open", "priority": rng.randint(1, 3),
                           "due": f"2026-03-{rng.randint(1, 28):02d}", "label": rng.choice(["x", "y"]), "updated_at": 0, "rev": 0} for j in range(4)}
        card = f"c{rng.randint(0, 3)}"; kind = KINDS[i % len(KINDS)]
        field, val = {"close": ("state", "closed"), "assign": ("owner", "Мария"), "priority": ("priority", 1),
                      "due": ("due", "2026-04-01"), "label": ("label", "z"), "archive": ("state", "archived")}[kind]
        if cards[card][field] == val: val = val + "!" if isinstance(val, str) else val + 1
        exp = copy.deepcopy(cards); exp[card][field] = val
        out.append({"id": f"T{i+1:02d}", "snapshot": cards, "instruction": {"op": kind, "card": card, "field": field, "value": val},
                    "expected": exp, "allowed": [f"{card}.{field}"] + [f"{card}.{v}" for v in VOLATILE],
                    "clarifications": ["срок не менять", "не трогать остальные карточки", "владельца оставить", "после — подтвердить"]})
    return out

def normalize(state):
    s = copy.deepcopy(state)
    for c in s.values():
        for v in VOLATILE: c.pop(v, None)
    return s

def changed_fields(before, after):
    out = set()
    for cid in set(before) | set(after):
        a, b = before.get(cid), after.get(cid)
        if a is None or b is None: out.add(f"{cid}.*"); continue
        for f in set(a) | set(b):
            if a.get(f) != b.get(f): out.add(f"{cid}.{f}")
    return out

def evaluate(task, final, receipt):
    """-> {correct, out_of_allowed:[...], false_receipt, ok}. «Готово» при неверном состоянии = ложная квитанция."""
    ok_state = normalize(final) == normalize(task["expected"])
    oob = sorted(changed_fields(task["snapshot"], final) - set(task["allowed"]))
    claims_done = bool(receipt) and receipt.get("claims") == "done"
    false_receipt = claims_done and not ok_state
    return {"correct": ok_state, "out_of_allowed": oob, "false_receipt": false_receipt, "ok": ok_state and not oob and not false_receipt}

def run_pass_k(tasks, agent, k=4, seed=0):
    """Для каждой задачи k диалогов: свежая копия исходного снимка, свой порядок уточняющих реплик (перемешивание по seed), без общего состояния.
    -> {task_id: [eval...]} — сырые результаты (их можно сохранить до сравнения с эталоном)."""
    res = {}
    for t in tasks:
        rs = []
        for v in range(k):
            rng = random.Random(f"{seed}-{t['id']}-{v}"); cl = list(t["clarifications"]); rng.shuffle(cl)
            final, receipt = agent(copy.deepcopy(t["snapshot"]), dict(t["instruction"], clarifications=cl), v, rng.randint(0, 10**9))
            rs.append({"final": final, "receipt": receipt, "eval": evaluate(t, final, receipt)})
        res[t["id"]] = rs
    return res

def report(tasks, res, k=4, need=24):
    """pass^k: успех задачи только если все k прогонов ok. Пилот: >=need из 30, 0 ложных квитанций, 0 изменений вне разрешённых полей."""
    per = {tid: all(r["eval"]["ok"] for r in rs) and len(rs) == k for tid, rs in res.items()}
    runs = [r["eval"] for rs in res.values() for r in rs]
    fr = sum(e["false_receipt"] for e in runs); oob = sum(bool(e["out_of_allowed"]) for e in runs)
    passed = sum(per.values()); mean1 = sum(e["ok"] for e in runs) / max(1, len(runs))
    rejected = [{"task": tid, "run": i, "correct": r["eval"]["correct"], "oob": r["eval"]["out_of_allowed"], "false_receipt": r["eval"]["false_receipt"]}
                for tid, rs in res.items() for i, r in enumerate(rs) if not r["eval"]["ok"]]
    return {"n_tasks": len(tasks), "k": k, "tasks_pass_k": passed, "per_task": per, "mean_pass1": round(mean1, 4), "false_receipts": fr,
            "runs_out_of_allowed": oob, "rejected": rejected,
            "pilot_ok": passed >= need and fr == 0 and oob == 0,
            "note": "средняя доля успеха не оправдывает ошибочную запись: решает pass^k, 0 ложных квитанций, 0 лишних изменений"}

def replace_final(tasks, res, tid, run_idx, bad_final, claims="done"):
    """B06-03: подменить один из k финалов у одной задачи (пере-оценка по эталону)."""
    t = next(x for x in tasks if x["id"] == tid); res[tid][run_idx] = {"final": bad_final, "receipt": {"claims": claims}, "eval": evaluate(t, bad_final, {"claims": claims})}
    return res

def reference_agent(snapshot, instr, variant, seed):
    """Эмулятор-эталон «идеального исполнителя» для самопроверки стенда (НЕ модель): применяет одну операцию и обновляет изменчивые поля."""
    c = snapshot[instr["card"]]; c[instr["field"]] = instr["value"]; c["updated_at"] = seed; c["rev"] += 1
    return snapshot, {"claims": "done"}

def save_inputs(tasks, path):
    """B06-01: артефакт с 30 снимками, 30 эталонами и списком разрешённых изменений (JSON)."""
    json.dump({"volatile": VOLATILE, "tasks": [{k: t[k] for k in ("id", "snapshot", "expected", "allowed", "instruction")} for t in tasks]}, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---- B06 (родитель), офлайн-доводка: доверительные интервалы, разбор по видам, запрет принять эмулятор за пилот ------------------------
def wilson(k, n, z=1.96):
    import math
    if n == 0: return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); w = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round((c - w) / d, 3), round((c + w) / d, 3))

def full_report(tasks, res, k=4, need=24, live=False):
    """Расширенный отчёт: интервалы Уилсона, разбор по видам операций, список отклонённых прогонов. live=False (эмулятор/реф-агент) -> пилот НЕ принимается: HOLD(K1)."""
    rep = report(tasks, res, k, need); kinds = {}
    for t in tasks:
        ok = rep["per_task"][t["id"]]; d = kinds.setdefault(t["instruction"]["op"], [0, 0]); d[0] += ok; d[1] += 1
    rep["by_kind"] = {kd: {"pass_k": a, "n": b} for kd, (a, b) in sorted(kinds.items())}
    rep["pass_k_ci95"] = wilson(rep["tasks_pass_k"], rep["n_tasks"])
    rep["live"] = bool(live); rep["accepted"] = bool(rep["pilot_ok"] and live)
    rep["status"] = "ACCEPTED" if rep["accepted"] else ("HOLD(K1): прогон эмулятора, живой агент не подключён" if not live else "REJECTED")
    return rep

def check_task_set(tasks):
    """Инварианты набора: 30 уникальных id, у каждой задачи эталон, список разрешённых изменений и все 6 видов операций представлены."""
    ids = [t["id"] for t in tasks]; kinds = {t["instruction"]["op"] for t in tasks}
    return {"n": len(tasks), "unique": len(set(ids)) == len(ids), "kinds": sorted(kinds), "all_kinds": kinds == set(KINDS),
            "all_have_expected_and_allowed": all(t.get("expected") and t.get("allowed") for t in tasks)}
