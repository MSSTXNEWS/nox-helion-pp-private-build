# -*- coding: utf-8 -*-
"""Память/долгий контекст (C10G-A5KFT3VDPG7G-*, C10G-OAGOK963NWNM-*, C10G-R47H3AXZU3GC-*, C10G-KTWMZ2MI35EN-*):
кэш воспоминаний с TTL/отзывом, кэш извлечений по (проект,версия,диапазон,эпоха), карта чтения задачи, ёмкость вызова,
дневной цикл обещаний, версия прогноза до события, архив эпизодов, ответ-первой-фразой. stdlib."""
import hashlib, re

class MemCache:
    """YQGAR5: срок актуальности + отзыв + исправление факта; 1LQZSGR: ключ — проект, версия источника, диапазон, эпоха доступа."""
    def __init__(self, clock, ttl): self.clock, self.ttl, self.d, self.revoked, self.epoch = clock, ttl, {}, set(), {}
    def key(self, project, src, ver, rng): return (project, src, ver, tuple(rng), self.epoch.get(project, 0))
    def put(self, project, src, ver, rng, value, ref): self.d[self.key(project, src, ver, rng)] = (self.clock(), value, ref, src)
    def get(self, project, src, ver, rng):
        e = self.d.get(self.key(project, src, ver, rng))
        if not e: return {"hit": False, "why": "нет записи (версия/диапазон/эпоха/проект иные)"}
        t, v, ref, s = e
        if self.clock() - t > self.ttl: return {"hit": False, "why": "устарело"}
        if ref in self.revoked: return {"hit": False, "why": "отозвано"}
        return {"hit": True, "value": v, "ref": ref}
    def revoke(self, ref): self.revoked.add(ref)
    def correct(self, project, src, ver, rng, new_value, ref): self.put(project, src, ver, rng, new_value, ref)
    def bump_access(self, project): self.epoch[project] = self.epoch.get(project, 0) + 1     # смена прав -> старые попадания не читаются

class ReadMap:
    """17TO93G/53W5J0: карта прочитанных диапазонов по версиям оригиналов; пересчитываем только изменившееся; ёмкость вызова."""
    def __init__(self, task): self.task, self.read, self.vers = task, {}, {}
    def mark(self, doc, ver, a, b): self.read.setdefault(doc, []).append((ver, a, b)); self.vers[doc] = ver
    def todo(self, doc, ver, a, b):
        """Диапазоны [a,b) текущей версии, ещё не прочитанные."""
        have = sorted((x, y) for v, x, y in self.read.get(doc, []) if v == ver); out = []; cur = a
        for x, y in have:
            if y <= cur: continue
            if x >= b: break
            if x > cur: out.append((cur, min(x, b)))
            cur = max(cur, y)
        if cur < b: out.append((cur, b))
        return out
    def export(self): return {"task": self.task, "read": self.read, "vers": self.vers}
    @classmethod
    def load(cls, d, rights_ok):
        """Второй исполнитель: заново проверяет права; без права диапазон не восстанавливается."""
        m = cls(d["task"]); m.vers = dict(d["vers"])
        for doc, rs in d["read"].items():
            if rights_ok(doc): m.read[doc] = [tuple(r) for r in rs]
        return m
def call_capacity(window, service, request, reserve): return max(0, window - service - request - reserve)

def day_cycle(state, now_ts, event):
    """1DRK2RX: обещания/пробелы с идентификатором задачи; часы через полночь; закрытие до отправки; повтор id после рестарта — без дубля."""
    pr = state.setdefault("promises", {})
    if event["type"] == "promise": pr.setdefault(event["id"], dict(task=event["task"], text=event["text"], open=True, day=int(now_ts // 86400)))
    elif event["type"] == "close":
        if event["id"] in pr: pr[event["id"]]["open"] = False
    return sorted(i for i, p in pr.items() if p["open"])

class ForecastMemory:
    """101VC3C/IT6N2B/1405R1M: версии прогноза с датой; «ты это предвидел?» -> версия до события; поправка — новая запись с причиной."""
    def __init__(self): self.v = []
    def publish(self, topic, p, t, reason=None, episode=None): self.v.append(dict(topic=topic, p=p, t=t, reason=reason, episode=episode, n=len([x for x in self.v if x["topic"] == topic]) + 1))
    def foreseen(self, topic, event_t):
        before = [x for x in self.v if x["topic"] == topic and x["t"] < event_t]
        if not before: return {"answer": "нет версии до события", "foreseen": None}
        x = max(before, key=lambda z: z["t"]); return {"foreseen": x["p"], "version": x["n"], "t": x["t"], "episode": x["episode"], "reason": x["reason"]}
    def later(self, topic, event_t): return [x for x in self.v if x["topic"] == topic and x["t"] >= event_t]    # поздние не подменяют

class Episodes:
    """1EC7AVL: возврат к любому сохранённому и доступному эпизоду независимо от числа последующих; нет права -> отказ, нет записи -> пробел."""
    def __init__(self): self.e = {}
    def save(self, eid, project, text): self.e[eid] = (project, text)
    def open(self, eid, can_read):
        if eid not in self.e: return {"status": "GAP"}
        return {"status": "OK", "text": self.e[eid][1]} if can_read(self.e[eid][0]) else {"status": "DENIED"}

def short_answer(decision, changed_data, original_ref, open_condition, own_action):
    """Y1X5PQ: решение в первой фразе; по запросу раскрываются четыре вещи."""
    return {"text": decision, "expand": {"данные изменившие решение": changed_data, "оригинал": original_ref, "открытое условие": open_condition, "действие NOX": own_action}}
def status_reply(snapshot):
    """QRO3GR: «Что ты сейчас делаешь?» — только из реального снимка, без выдумки."""
    if not snapshot: return "Нет данных о текущем занятии: снимок недоступен."
    return "Сейчас: %s (шаг %s, снимок %s)." % (snapshot["task"], snapshot["step"], snapshot["id"])
