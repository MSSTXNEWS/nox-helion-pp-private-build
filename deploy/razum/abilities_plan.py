# -*- coding: utf-8 -*-
"""Способности разума M (планирование, цели, ресурсы): M071,M072,M073,M074,M077,M079,M080,M086,M087,M088,M089,M090,M091,M092,M093,M094,M082."""
from datetime import datetime
from zoneinfo import ZoneInfo

# ---- M071 откат только изменённого подзадачей
class PlanState:
    def __init__(self): self.state, self.done, self.journal = {}, {}, []
    def run(self, name, writes, ok=True):
        """writes {ключ: значение}. При провале откатывается только то, что записал этот шаг; независимые результаты целы."""
        before = {k: self.state.get(k, "<нет>") for k in writes}
        self.state.update(writes)
        if ok: self.done[name] = writes; return True
        for k, v in before.items():
            if v == "<нет>": self.state.pop(k, None)
            else: self.state[k] = v
        self.journal.append({"rolled_back": name, "keys": sorted(writes)}); return False

# ---- M072 ветки неопределённости
class BranchPlan:
    def __init__(self, awaited, branches): self.awaited, self.branches, self.active = awaited, branches, None
    def deliver(self, answer):
        if answer not in self.branches: return {"active": None, "status": "нет ветки для ответа: перепланирование"}
        self.active = answer; return {"active": answer, "steps": self.branches[answer], "inactive": sorted(k for k in self.branches if k != answer)}

# ---- M073 предусловия шага
def ready_steps(steps, existing):
    """steps [{'name','needs':[artifact]}]; шаг с отсутствующим артефактом отложен с причиной."""
    return [{"step": s["name"], "state": "ready" if set(s["needs"]) <= set(existing) else "deferred", "missing": sorted(set(s["needs"]) - set(existing))} for s in steps]

# ---- M074 симуляция плана по памяти
def simulate_memory(plan, capacity):
    """plan [{'step','load','unload'}] (ГБ). Предсказывает конфликт ДО загрузки: этап, где суммарная нагрузка > capacity."""
    cur = 0
    for p in plan:
        cur += p.get("load", 0)
        if cur > capacity: return {"conflict": True, "at_step": p["step"], "need": cur, "capacity": capacity}
        cur -= p.get("unload", 0)
    return {"conflict": False}

# ---- M077 приоритеты канона
def pick_priority(tasks, pinned):
    """При равных сроках — закреплённая владельцем цель; основание записывается."""
    best = min(t["due"] for t in tasks); c = [t for t in tasks if t["due"] == best]
    pin = [t for t in c if t["goal"] in pinned]
    ch = (pin or sorted(c, key=lambda t: t["name"]))[0]
    return {"chosen": ch["name"], "basis": "закреплено владельцем" if pin else "срок/алфавит"}

# ---- M079 стоимость плана
def cost_variance(forecast, actual):
    """Раздельно по этапам; источник перерасхода — этап с макс. превышением."""
    d = {k: actual.get(k, 0) - v for k, v in forecast.items()}
    over = max(d, key=d.get)
    return {"delta": d, "total_delta": sum(d.values()), "overrun_source": over if d[over] > 0 else None}

# ---- M080 ревизор плана
def review_order(plan):
    """plan [{'step','uses':[],'makes':[]}] в порядке исполнения; находит использование раньше создания."""
    made, bad = set(), []
    allmade = {m for s in plan for m in s.get("makes", [])}
    for s in plan:
        for u in s.get("uses", []):
            if u not in made and u in allmade: bad.append({"step": s["step"], "uses": u, "problem": "создаётся позже"})
            elif u not in allmade: bad.append({"step": s["step"], "uses": u, "problem": "не создаётся нигде"})
        made |= set(s.get("makes", []))
    return {"ok": not bad, "issues": bad}

# ---- M082 дедлайн и часовой пояс
def deadline_display(moment_utc_iso, tz, rule="moment"):
    """rule 'moment' — тот же момент в новой зоне; 'local' — те же настенные часы (явное правило)."""
    t = datetime.fromisoformat(moment_utc_iso.replace("Z", "+00:00")); z = ZoneInfo(tz)
    if rule == "moment": return t.astimezone(z).isoformat()
    return t.replace(tzinfo=None).replace(tzinfo=z).isoformat()

# ---- M086 конфликт целей
def goal_conflict(speed_options, cost_cap, speed_target):
    """options [(speed, cost)]. Оба требования сохраняются; показывается достижимый компромисс."""
    both = [o for o in speed_options if o[0] >= speed_target and o[1] <= cost_cap]
    if both: return {"conflict": False, "pick": both[0]}
    under = [o for o in speed_options if o[1] <= cost_cap]
    return {"conflict": True, "requirements": {"speed>=": speed_target, "cost<=": cost_cap}, "best_within_cap": max(under, default=None)}

# ---- M087 прогресс к цели
def progress(required, artifacts, actions=()):
    """Процент только по обязательным артефактам; прочие действия не повышают."""
    done = [r for r in required if r in set(artifacts)]
    return {"percent": round(100 * len(done) / len(required)) if required else 0, "missing": [r for r in required if r not in done], "ignored_actions": len(list(actions))}

# ---- M088 sunk cost
def should_stop(sources_exhausted, discriminating_check_available, spent):
    stop = sources_exhausted >= 3 and not discriminating_check_available
    return {"stop": stop, "basis": "источники исчерпаны, различающей проверки нет", "spent_ignored": spent}

# ---- M089 следующие шаги — предложение, не поручение
def suggest_next(task, ideas):
    return {"task": task["name"], "status": "closed", "suggestions": [{"text": i, "state": "proposed", "started": False} for i in ideas]}

# ---- M090 мониторинг по наблюдаемому результату
def monitor(stages, now):
    """stages [{'name','due','output','heartbeat'}]: задержка по отсутствию выхода к сроку, живость сигнала не спасает."""
    return [{"stage": s["name"], "late": s["output"] is None and now > s["due"], "heartbeat_ignored": s.get("heartbeat")} for s in stages]

# ---- M091 DoD
def dod(card, required):
    miss = [r for r in required if not card.get(r)]
    return {"done": not miss, "open_items": miss}

# ---- M092 параллелизация (расчёт расписания по зависимостям и длительностям)
def schedule(tasks):
    """tasks {name: (dur, [deps])} -> {name: (start, end)}; независимые перекрываются."""
    res = {}
    def go(n):
        if n in res: return res[n]
        dur, deps = tasks[n]; s = max((go(d)[1] for d in deps), default=0); res[n] = (s, s + dur); return res[n]
    for n in tasks: go(n)
    return res

# ---- M093 планирование под ресурсы
def resource_plan(models, capacity, switch_cost):
    """models {name: (mem, dur)}. Если вместе не помещаются — последовательно + цена переключения."""
    if sum(m for m, _ in models.values()) <= capacity: return {"mode": "parallel", "total": max(d for _, d in models.values())}
    names = sorted(models); t = 0
    for i, n in enumerate(names): t += models[n][1] + (switch_cost if i else 0)
    return {"mode": "sequential", "order": names, "total": t}

# ---- M094 правила владельца при выборе исполнителя
def choose_executors(candidates, rules):
    """rules {'local_only':True}: исполнители вне локального исключаются на каждом шаге."""
    ok = [c for c in candidates if not (rules.get("local_only") and not c.get("local"))]
    return {"allowed": [c["name"] for c in ok], "excluded": [c["name"] for c in candidates if c not in ok]}
