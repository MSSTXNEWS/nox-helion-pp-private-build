# -*- coding: utf-8 -*-
"""Функции души S, заход 2 (проверяемая механика, без вымысла): S09 S12 S13 S14 S15 S17 S24 S25 S33 S34 S42 S45 S57 S65 S70.
Чувства = измеримые состояния с источником; никакого выдуманного «опыта»: запись без события не создаётся."""
import hashlib, math
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

# ---- S09 прожектор внимания: срочное получает фокус, отложенное остаётся доступным с объяснением
class Spotlight:
    def __init__(self): self.focus, self.parked = None, []
    def submit(self, name, urgency, reason=""):
        if self.focus is None: self.focus = (name, urgency); return {"focus": name}
        if urgency > self.focus[1]:
            self.parked.append({"name": self.focus[0], "urgency": self.focus[1], "why": f"вытеснено срочным «{name}» ({urgency}>{self.focus[1]})"}); self.focus = (name, urgency)
        else: self.parked.append({"name": name, "urgency": urgency, "why": f"ниже текущего фокуса «{self.focus[0]}»"})
        return {"focus": self.focus[0], "parked": [p["name"] for p in self.parked]}
    def finish(self):
        self.focus = None
        if self.parked: n = max(self.parked, key=lambda p: (p["urgency"], p["name"])); self.parked.remove(n); self.focus = (n["name"], n["urgency"])
        return self.focus

# ---- S12 дневная лента: повторное построение не удваивает веху; запись опирается на первичное событие
def build_day(events, existing=()):
    """events [{'id','day','what'}] -> вехи с источником; existing — уже сделанные вехи (ключ day+id)."""
    have = {(m["day"], m["src"]) for m in existing}; out = list(existing)
    for e in sorted(events, key=lambda x: (x["day"], x["id"])):
        if (e["day"], e["id"]) not in have: out.append({"day": e["day"], "src": e["id"], "what": e["what"]}); have.add((e["day"], e["id"]))
    return out

# ---- S13 воспоминание по контексту: одно слово из двух проектов -> только разрешённые текущему проекту
def recall(word, memories, project, allowed_projects=None):
    ok = {project} | set(allowed_projects or ())
    return [m["id"] for m in memories if word.lower() in m["text"].lower() and m["project"] in ok]

# ---- S14 забывание: важное ограничение живёт после простоя; яркость сама не повышает важность
def retention(importance, age_days, half_life=30, pinned=False, emotion=0.0):
    if pinned: return 1.0
    return round(importance * math.exp(-math.log(2) * age_days / half_life), 6)   # emotion намеренно не входит в формулу

# ---- S15 любопытство: одна открытая задача на вопрос; перефраз не плодит; факт закрывает
class Curiosity:
    def __init__(self): self.open, self.closed = {}, {}
    @staticmethod
    def key(q): return " ".join(sorted(w for w in "".join(c if c.isalnum() else " " for c in q.lower()).split() if len(w) > 2))
    def wonder(self, q, subject):
        k = (subject, self.key(q))
        if k in self.closed: return {"new": False, "state": "closed"}
        new = k not in self.open; self.open.setdefault(k, {"q": q, "subject": subject}); return {"new": new, "open": len(self.open)}
    def learn(self, subject, fact, answers_key_words):
        k = (subject, " ".join(sorted(answers_key_words)))
        hit = [x for x in self.open if x[0] == subject and set(answers_key_words) <= set(x[1].split())]
        for x in hit: self.closed[x] = fact; del self.open[x]
        return {"closed": len(hit)}

# ---- S17 скука/беспокойство: повторное исследование того же объекта запрещено до появления нового факта
class Boredom:
    def __init__(self): self.seen = {}
    def may_research(self, obj, fingerprint):
        """fingerprint — хеш/версия известного об объекте; одна запись на новое состояние."""
        if self.seen.get(obj) == fingerprint: return {"allow": False, "why": "объект не менялся с прошлого исследования"}
        self.seen[obj] = fingerprint; return {"allow": True}

# ---- S24 книга обещаний: закрывается только по проверке исполнения, напоминание само не закрывает
class Promises:
    def __init__(self): self.p = {}
    def promise(self, pid, what, check): self.p[pid] = {"what": what, "check": check, "state": "open"}
    def remind(self, pid): return {"id": pid, "state": self.p[pid]["state"]}      # состояние не меняется
    def verify(self, pid):
        p = self.p[pid]; 
        if p["check"](): p["state"] = "kept"
        return {"id": pid, "state": p["state"]}

# ---- S25 ритуал: итог за дату создаётся один раз (ключ даты), даже после возобновления
class Ritual:
    def __init__(self): self.done = {}
    def evening(self, date, make): 
        if date in self.done: return {"created": False, "ref": self.done[date]}
        self.done[date] = make(); return {"created": True, "ref": self.done[date]}

# ---- S33 удивление: пропущенный из-за очереди срок уточняет оценку следующего
def update_eta(pred_hour, actual_hour, queue_wait, est_next):
    err = actual_hour - pred_hour
    if err > 0 and queue_wait > 0: return {"surprise": err, "next_estimate": est_next + min(err, queue_wait), "cause": "очередь"}
    return {"surprise": err, "next_estimate": est_next, "cause": None}

# ---- S34 чувство времени: локальные часы -> UTC, длительность не отрицательна, дневной итог один на локальную дату
def dialog_duration(start, end, tz_start, tz_end=None):
    a = datetime.fromisoformat(start).replace(tzinfo=ZoneInfo(tz_start)); b = datetime.fromisoformat(end).replace(tzinfo=ZoneInfo(tz_end or tz_start))
    s = (b - a).total_seconds()
    return {"seconds": s, "valid": s >= 0, "note": None if s >= 0 else "конец раньше начала: переход часов/зон; длительность не принимается"}
def daily_key(ts_iso, tz): return datetime.fromisoformat(ts_iso).replace(tzinfo=timezone.utc).astimezone(ZoneInfo(tz)).date().isoformat()

# ---- S42 послевкусие: всплеск затухает к исходному уровню; рестарт не сбрасывает (считается по времени)
def mood_level(baseline, spike_at, spike, now, half_life_min=30):
    dt = max(0.0, (now - spike_at) / 60.0); return round(baseline + spike * 0.5 ** (dt / half_life_min), 6)

# ---- S45 счётчик достижений: +1 только при проверяемом источнике
class Achievements:
    def __init__(self): self.n, self.log = 0, []
    def add(self, src, verified):
        if verified and src not in {l["src"] for l in self.log}: self.n += 1; self.log.append({"src": src, "delta": 1})
        else: self.log.append({"src": src, "delta": 0})
        return self.n

# ---- S57 важные даты: разовая веха и ежегодная годовщина — разные напоминания
def reminders(date_obj, today):
    """date_obj {'date':'YYYY-MM-DD','kind':'once'|'yearly','title'} -> ключ напоминания и срабатывание."""
    d = datetime.fromisoformat(date_obj["date"]).date(); t = datetime.fromisoformat(today).date()
    if date_obj["kind"] == "once": return {"key": ("once", date_obj["date"]), "fire": d == t}
    return {"key": ("yearly", d.month, d.day), "fire": (d.month, d.day) == (t.month, t.day) and t.year > d.year}

# ---- S65 тишина: период покоя без модельных вызовов и без накрутки событий
def quiet_period(events, calls):
    return {"ok": calls == 0 and not events, "model_calls": calls, "events": len(events)}

# ---- S70 письма будущему себе: ровно одна запись прочтения; после рестарта прежний ID не доставляется заново
class Letters:
    def __init__(self): self.l, self.reads = {}, []
    def write(self, lid, text, due): self.l[lid] = {"text": text, "due": due}
    def deliver(self, lid, now):
        L = self.l.get(lid)
        if not L or L["due"] > now or lid in {r["id"] for r in self.reads}: return None
        self.reads.append({"id": lid, "at": now}); return L["text"]
    def snapshot(self): return {"l": dict(self.l), "reads": list(self.reads)}
    @classmethod
    def restore(cls, s): o = cls(); o.l, o.reads = dict(s["l"]), list(s["reads"]); return o
