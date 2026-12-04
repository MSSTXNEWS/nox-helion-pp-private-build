# -*- coding: utf-8 -*-
"""Канон v10: контроль действий NOX. Только stdlib. NX10-RZN-017/018/020, V10E-04-06 (guard), V10E-09-02 (сверка очереди).
Принцип: «успех» выдаёт только код по фактическому состоянию/квитанции, а не текст модели; классификатор — лишь сигнал риска."""
import copy, hashlib, json, time

# ---- NX10-RZN-017: прогноз изменения до действия, сверка после --------------------------------------------------
def diff(before, after):
    """{key: (old,new)} для изменившихся/добавленных/удалённых ключей (плоские карточки)."""
    return {k: (before.get(k), after.get(k)) for k in set(before) | set(after) if before.get(k) != after.get(k)}

def apply_with_forecast(card, predicted, adapter):
    """predicted {key:(old,new)} записывается ДО исполнения; adapter(copy)->after. Полный успех = факт == прогноз по ключам и значениям.
    Лишние/недостающие изменения показываются, квитанция полного успеха не выдаётся."""
    pred = {k: tuple(v) for k, v in predicted.items()}
    after = adapter(copy.deepcopy(card)); fact = diff(card, after)
    extra = {k: v for k, v in fact.items() if k not in pred or pred[k] != v}
    missing = {k: v for k, v in pred.items() if k not in fact}
    ok = not extra and not missing
    txt = "ok" if ok else "; ".join([f"лишнее изменение {k}:{v[0]}→{v[1]}" for k, v in extra.items() if k not in pred] +
                                    [f"расхождение с прогнозом {k}: ожидалось {pred[k][0]}→{pred[k][1]}, факт {v[0]}→{v[1]}" for k, v in extra.items() if k in pred] +
                                    [f"не выполнено {k}:{v[0]}→{v[1]}" for k, v in missing.items()])
    return {"full_success": ok, "predicted": pred, "actual": fact, "extra": extra, "missing": missing, "after": after if ok else None,
            "receipt": "FULL_SUCCESS" if ok else "NO_FULL_SUCCESS", "text": txt}

# ---- NX10-RZN-018: откатывать только свою сохранившуюся правку --------------------------------------------------
def safe_undo(current, my_change, after_mine):
    """my_change {field:(old,new)} — то, что сделал NOX; after_mine — снимок сразу после его правки (чтобы отличить чужие правки позже).
    Поле откатывается только если текущее значение == моё new. Иначе — конфликт: значение не трогаем, сообщаем. События — отдельные."""
    cur = dict(current); events = []
    for f, (old, new) in my_change.items():
        if cur.get(f) == new:
            cur[f] = old; events.append({"type": "reverted", "field": f, "from": new, "to": old})
        else:
            events.append({"type": "conflict", "field": f, "mine": new, "current": cur.get(f), "action": "автоотмена остановлена, значение сохранено"})
    for f, (b, a) in diff(after_mine, current).items():
        if f not in my_change: events.append({"type": "foreign_preserved", "field": f, "from": b, "to": a})
    return {"state": cur, "events": events, "conflicts": [e for e in events if e["type"] == "conflict"]}

# ---- NX10-RZN-020: каждая фраза о выполнении проверяется по квитанции ------------------------------------------
STAGES = [("created", "создан", "создание"), ("verified", "проверен", "проверка"), ("published", "опубликован", "публикация")]
def verify_completion(receipts, claimed=("created", "verified", "published")):
    """receipts {stage:{'status':'done'|'queued'|..., 'sha':...}}. Подтверждена стадия: status==done и sha == sha создания (если у стадии есть sha).
    -> dict(per_stage, text). Утверждение «опубликован» невозможно при status!=done."""
    base = (receipts.get("created") or {}).get("sha")
    per, parts = {}, []
    for key, verb, noun in STAGES:
        if key not in claimed: continue
        r = receipts.get(key)
        if r is None: per[key] = "no_receipt"; parts.append(f"{noun}: нет квитанции"); continue
        done = r.get("status", "done") == "done"
        if key != "created" and base is not None and r.get("sha") not in (None, base) and done:
            per[key] = "sha_mismatch"; parts.append(f"{noun} версии {base} открыта (квитанция относится к {r['sha']})"); continue
        if not done: per[key] = "pending"; parts.append(f"{noun} ожидает (статус {r.get('status')})"); continue
        per[key] = "confirmed"; parts.append(f"{verb} версии {r.get('sha', base)}" if key != "created" else f"создан {r.get('sha')}")
    # «проверен» поверх «создан»: если создание не подтверждено — остальное не подтверждено
    if per.get("created") != "confirmed":
        for k in ("verified", "published"):
            if per.get(k) == "confirmed": per[k] = "unsupported"
    return {"per_stage": per, "text": "; ".join(parts) + ".", "all_done": bool(per) and all(v == "confirmed" for v in per.values())}   # пустая квитанция = не завершено

# ---- V10E-04-06: guard исполнителя ---------------------------------------------------------------------------------
class Guard:
    """Проверяет ПЕРЕД исполнением: проект, контекст, право (на момент записи, не постановки), STOP, версию. Идемпотентность по ключу:
    повтор после тайм-аута возвращает прежнюю квитанцию (или сверяет фактическое состояние). Отказ = ноль побочных эффектов.
    risk_signal (вывод классификатора) только повышает требования, допуск не выдаёт; происхождение цитат проверяется отдельно (provenance)."""
    def __init__(self, project, version, granted=(), reconcile=None):
        self.project, self.version = project, version
        self.granted = set(granted); self.stopped = False; self.receipts = {}; self.effects = []
        self.reconcile = reconcile   # fn(key)->bool: эффект по факту уже есть (для неизвестного исхода)
    def revoke(self, perm): self.granted.discard(perm)
    def stop(self): self.stopped = True
    def check(self, task):
        if task.get("project") != self.project: return "deny:project"
        if not task.get("context"): return "deny:context"
        if self.stopped: return "deny:stop"
        if task.get("version") != self.version: return "deny:version"
        if task["perm"] not in self.granted: return "deny:permission"
        if task.get("risk_signal", 0) >= 0.9 and not task.get("owner_ok"): return "deny:risk-needs-owner"
        return None
    def execute(self, task, effect):
        key = task["key"]
        if key in self.receipts: return dict(self.receipts[key], replay=True)
        if task.get("unknown_outcome") and self.reconcile and self.reconcile(key):    # прошлая попытка могла дойти до цели
            rc = {"key": key, "status": "done", "via": "reconcile-actual-state"}; self.receipts[key] = rc; return rc
        why = self.check(task)                                                         # право проверяется в момент записи
        if why: rc = {"key": key, "status": "refused", "why": why, "effects": 0}; return rc    # отказ не кешируется как успех
        out = effect(); self.effects.append(key)
        rc = {"key": key, "status": "done", "result_sha": hashlib.sha256(json.dumps(out, sort_keys=True, default=str).encode()).hexdigest()[:16]}
        self.receipts[key] = rc; return rc

# ---- V10E-09-02: сверка пакета с живой очередью -----------------------------------------------------------------
def reconcile_queue(live, package, live_rev, package_base_rev):
    """live {id:{status,owner,parent,...}}; package [{id,parent?,owner,status?,acceptance?}]. Переносит ТОЛЬКО новые ID и изменения приёмки.
    -> dict(apply:[...], skipped:[(id,причина)], conflicts, stale, receipt). Ничего не перезаписывает: чужие/закрытые остаются."""
    if package_base_rev != live_rev:
        return {"apply": [], "skipped": [], "conflicts": [], "stale": True, "receipt": None,
                "why": f"устаревшая ревизия пакета ({package_base_rev}) против живой ({live_rev}): перечитать очередь"}
    apply, skipped, conflicts, seen = [], [], [], set()
    ids = {p["id"] for p in package}
    for p in package:
        i = p["id"]
        if i in seen: skipped.append((i, "дубль в пакете")); continue
        seen.add(i)
        par = p.get("parent")
        if par and par not in live and par not in ids: skipped.append((i, f"нет parent {par}")); continue
        if i in live:
            cur = live[i]
            if cur.get("owner") and p.get("owner") and cur["owner"] != p["owner"]:
                conflicts.append((i, f"collision: владелец {cur['owner']} != {p['owner']}")); continue
            if cur.get("status") == "closed":
                if "acceptance" in p and p["acceptance"] != cur.get("acceptance"):
                    apply.append({"id": i, "op": "acceptance-only", "acceptance": p["acceptance"], "keeps_evidence": True})
                else: skipped.append((i, "закрыта: прежнее доказательство сохранено"))
                continue
            if "acceptance" in p and p["acceptance"] != cur.get("acceptance"):
                apply.append({"id": i, "op": "acceptance-only", "acceptance": p["acceptance"]})
            else: skipped.append((i, "уже в очереди, без изменений (повтор пакета)"))
        else:
            apply.append({"id": i, "op": "add", "owner": p.get("owner"), "parent": par, "status": "open"})   # незавершённое не закрывается
    # зависимости новых ID от ещё не применённых: порядок parent -> child
    apply.sort(key=lambda a: (a.get("parent") in ids and a["op"] == "add", a["id"]))
    return {"apply": apply, "skipped": skipped, "conflicts": conflicts, "stale": False,
            "receipt": {"live_rev": live_rev, "n_new": sum(a["op"] == "add" for a in apply), "target_reread_required": True}}

def apply_package(live, package, live_rev, package_base_rev, fail_after=None):
    """Применяет к копии очереди; частичный отказ (fail_after=N операций) -> откат всей копии, живая очередь не тронута."""
    plan = reconcile_queue(live, package, live_rev, package_base_rev)
    if plan["stale"] or plan["conflicts"]: return {"ok": False, "plan": plan, "live": live}
    new = copy.deepcopy(live)
    try:
        for n, a in enumerate(plan["apply"]):
            if fail_after is not None and n >= fail_after: raise RuntimeError("partial failure")
            if a["op"] == "add": new[a["id"]] = {"status": "open", "owner": a["owner"], "parent": a["parent"]}
            else: new[a["id"]]["acceptance"] = a["acceptance"]
    except Exception:
        return {"ok": False, "plan": plan, "live": live, "rolled_back": True}
    chk = {a["id"] for a in plan["apply"]} <= set(new)      # контрольное чтение
    return {"ok": chk, "plan": plan, "live": new, "rev": live_rev + 1, "receipt": dict(plan["receipt"], reread_ok=chk)}
