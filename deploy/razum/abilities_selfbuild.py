# -*- coding: utf-8 -*-
"""Самодописание и самоулучшение NOX (M109 M110 M112 M117 M120 M121 M122 M123 M124 M125 M126 M127 M128 M129 M133 M135 M139 M143 M185 M189 M194 M195).
Только механика и ворота; обучение не включается; живые прогоны на весах — HOLD(K1)."""
import hashlib, json, os, re, shutil, tempfile, threading, time

# ---- M121 ворота: оценка >= порога НЕ проходит при провале обязательной проверки / регресса
def gate(candidate, threshold=0.85, required=(), baseline=None, max_drop=0.0):
    """candidate {'score','checks':{имя:bool},'by_skill':{навык:оценка}}; baseline {'by_skill':..}."""
    why = []
    if not required and os.environ.get("NOX_GATE_EMPTY_FAIL", "1") == "1": why.append("пустой список обязательных проверок = не проверено")
    if candidate["score"] <= threshold: why.append(f"оценка {candidate['score']} <= {threshold}")
    for c in required:
        if not candidate.get("checks", {}).get(c, False): why.append("провал обязательной проверки " + c)
    if baseline:
        for k, v in baseline["by_skill"].items():
            if candidate.get("by_skill", {}).get(k, -1) < v - max_drop: why.append(f"регресс {k}: {v}->{candidate.get('by_skill', {}).get(k)}")
    return {"promote": not why, "why": why}

# ---- M124 раздельные оценки навыков (перевод лучше, арифметика хуже — видно обе)
def skill_delta(before, after, tol=0.0):
    rows = {k: {"before": before[k], "after": after.get(k), "delta": round(after.get(k, 0) - before[k], 6)} for k in before}
    return {"rows": rows, "regressed": sorted(k for k, r in rows.items() if r["delta"] < -tol), "improved": sorted(k for k, r in rows.items() if r["delta"] > tol)}

# ---- M125 критерий останова самоулучшения
class Stopper:
    def __init__(self, patience=2, min_gain=0.005): self.p, self.g, self.best, self.bad, self.hist, self.reason = patience, min_gain, None, 0, [], None
    def feed(self, variant, score, new_results=True):
        self.hist.append((variant, score))
        if not new_results: self.bad += 1
        elif self.best is None or score > self.best[1] + self.g: self.best, self.bad = (variant, score), 0
        else: self.bad += 1
        if self.best is None: self.best = (variant, score)
        if self.bad >= self.p: self.reason = f"{self.bad} итераций без нового результата/прироста >= {self.g}"
        return {"stop": self.reason is not None, "reason": self.reason, "best": self.best}

# ---- M126 прозрачный журнал изменений: по записи восстанавливается параметр и обе оценки
class ChangeLog:
    def __init__(self): self.rows = []
    def add(self, param, old, new, score_before, score_after, why):
        r = {"n": len(self.rows) + 1, "param": param, "old": old, "new": new, "score_before": score_before, "score_after": score_after, "why": why}
        r["sha"] = hashlib.sha256(json.dumps([r["param"], old, new, score_before, score_after, self.rows[-1]["sha"] if self.rows else ""], default=str).encode()).hexdigest()[:12]; self.rows.append(r); return r
    def verify(self):
        prev = ""
        for r in self.rows:
            if hashlib.sha256(json.dumps([r["param"], r["old"], r["new"], r["score_before"], r["score_after"], prev], default=str).encode()).hexdigest()[:12] != r["sha"]: return {"ok": False, "broken_at": r["n"]}
            prev = r["sha"]
        return {"ok": True}

# ---- M128 карта разрешённых зон: запись вне зоны останавливается ДО изменения файла
def zone_check(path, allowed, denied=()):
    p = os.path.realpath(path)
    ok = lambda root: p == os.path.realpath(root) or p.startswith(os.path.realpath(root) + os.sep)
    if any(ok(d) for d in denied): return {"allow": False, "why": "запрещённая зона"}
    return {"allow": any(ok(a) for a in allowed), "why": None if any(ok(a) for a in allowed) else "вне выделенных модулей"}
def guarded_write(path, data, allowed, denied=()):
    z = zone_check(path, allowed, denied)
    if not z["allow"]: return {"written": False, **z}
    with open(path, "w", encoding="utf-8") as f: f.write(data)
    return {"written": True}

# ---- M127/M129 версии кода разума: кандидат -> проверка -> активация; откат; ошибочный кандидат остаётся в истории
class CodeVersions:
    def __init__(self, base_src, probe):
        """probe(src)->(ok,out) — контрольный пример версии."""
        self.probe, self.versions, self.active = probe, [], None
        self._add("v0", base_src, "база"); self.active = "v0"
    def _add(self, vid, src, note): self.versions.append({"id": vid, "src": src, "note": note, "status": "candidate"})
    def propose(self, vid, src):
        ok, out = self.probe(src); st = "passed" if ok else "rejected"
        self._add(vid, src, out); self.versions[-1]["status"] = st; return st
    def activate(self, vid):
        v = next(x for x in self.versions if x["id"] == vid)
        if v["status"] not in ("passed", "rolled_back_from") and vid != "v0": return {"ok": False, "why": "кандидат не прошёл проверку"}
        self.prev = self.active; self.active = vid; return {"ok": True, "active": vid}
    def rollback(self, why):
        if not getattr(self, "prev", None): return {"ok": False, "why": "нет предыдущей версии"}
        cur = self.active; next(x for x in self.versions if x["id"] == cur)["status"] = "rolled_back_from"; self.active, self.prev = self.prev, None
        ok, out = self.probe(next(x for x in self.versions if x["id"] == self.active)["src"]); return {"ok": ok, "active": self.active, "why": why, "control": out}
    def history(self): return [(v["id"], v["status"]) for v in self.versions]

# ---- M110 корневая причина: исправление должно устранять ошибку на исходном И соседнем примере
def fix_resolves(fixed, cases):
    """cases [(вход, ожидаемое)] — первый исходный, остальные соседние. fixed(вход)."""
    res = []
    for x, want in cases:
        try: got = fixed(x)
        except Exception as e: got = "EXC:" + type(e).__name__
        res.append({"input": x, "ok": got == want, "got": got})
    return {"resolved": bool(res) and all(r["ok"] for r in res), "cases": res}   # нет кейсов = не доказано

# ---- M109 журнал ошибок самого себя: тип ошибки связывает инциденты; иной источник/стадия — отдельный
class ErrorLog:
    def __init__(self): self.ev = []
    def add(self, eid, etype, ts, source, stage): self.ev.append(dict(id=eid, type=etype, ts=ts, source=source, stage=stage))
    def groups(self):
        g = {}
        for e in self.ev: g.setdefault((e["type"], e["source"], e["stage"]), []).append((e["id"], e["ts"]))
        return [{"type": k[0], "source": k[1], "stage": k[2], "events": v} for k, v in sorted(g.items())]

# ---- M117 рефлексия ошибки в правило: область (разделитель) + версия; правило не расширяется молча
class Rules:
    def __init__(self): self.rules = {}
    def add(self, name, scope, fn, examples):
        ok = all(fn(x) == y for x, y in examples)
        if not ok: return {"added": False, "why": "правило не выполняет собственные примеры"}
        v = self.rules.get(name, {"version": 0})["version"] + 1; self.rules[name] = {"scope": scope, "fn": fn, "version": v}; return {"added": True, "version": v, "scope": scope}
    def apply(self, name, x, ctx):
        r = self.rules[name]
        if ctx not in r["scope"]: return {"applied": False, "why": f"вне области {r['scope']}"}
        return {"applied": True, "value": r["fn"](x), "version": r["version"]}

# ---- M112 дрейф: смена стиля отделяется от ухудшения точности
def drift(before, after, style_keys=("avg_len", "formality"), acc_key="accuracy", acc_tol=0.02):
    st = {k: round(after[k] - before[k], 6) for k in style_keys if k in before}
    d = round(after[acc_key] - before[acc_key], 6)
    return {"style_changed": any(abs(v) > 1e-9 for v in st.values()), "style_delta": st, "accuracy_delta": d, "accuracy_degraded": d < -acc_tol}

# ---- M120 датасет из чата: атомарная запись, повтор не дублирует, прерывание не портит активную выборку
class Dataset:
    def __init__(self, path): self.path = path
    def _read(self): return [json.loads(l) for l in open(self.path, encoding="utf-8")] if os.path.exists(self.path) else []
    def add_batch(self, rows, interrupt_after=None):
        have = {r["key"] for r in self._read()}; new = []
        for i, r in enumerate(rows):
            if interrupt_after is not None and i >= interrupt_after: return {"ok": False, "added": 0, "reason": "прервано до фиксации"}   # staging не публикуется
            if r["key"] not in have and r["key"] not in {x["key"] for x in new}: new.append(r)
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(self.path) or "."); 
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            for r in self._read() + new: f.write(json.dumps(r, ensure_ascii=False) + "\n")
        os.replace(tmp, self.path); return {"ok": True, "added": len(new)}

# ---- M123 очередь предложений: одна причина объединяется, наблюдения сохраняются
def merge_proposals(props):
    g = {}
    for p in props:
        c = g.setdefault((p["module"], p["cause"]), {"module": p["module"], "cause": p["cause"], "observations": [], "count": 0})
        c["observations"].append(p["obs"]); c["count"] += 1
    return sorted(g.values(), key=lambda c: (-c["count"], c["module"], c["cause"]))

# ---- M122 офлайн-сравнимая оценка: те же примеры, без сети -> тот же результат
def offline_eval(fn, examples, net=lambda: (_ for _ in ()).throw(RuntimeError("сеть недоступна"))):
    ok = sum(1 for x, y in examples if fn(x) == y); h = hashlib.sha256(json.dumps(examples, sort_keys=True, default=str).encode()).hexdigest()[:10]
    return {"score": ok / len(examples), "n": len(examples), "set_hash": h}

# ---- M133 дистилляция учителей с происхождением: только подтверждённые, 0 запусков обучения
def build_distill(records):
    """records [{'id','status':'confirmed'|'pending','from':id|None}] -> набор: confirmed в train; pending отдельно; производная зависит от подтверждённого корня."""
    conf = {r["id"] for r in records if r["status"] == "confirmed"}
    train = [r["id"] for r in records if r["status"] == "confirmed" or (r.get("from") in conf and r["status"] == "confirmed")]
    link = {r["id"]: r["from"] for r in records if r.get("from")}
    return {"train": sorted(train), "pending": sorted(r["id"] for r in records if r["status"] == "pending"), "links": link, "training_runs": 0}

# ---- M139 траектории: положительная метка только у подтверждённой успешной; остальные с причиной исключения
def label_trajectories(trajs):
    pos, excl = [], {}
    for t in trajs:
        if t["success"] and t["verified"]: pos.append(t["id"])
        else: excl[t["id"]] = "не подтверждено проверкой" if t["success"] else ("ошибка: " + t.get("error", "неизвестно"))
    return {"positive": sorted(pos), "excluded": excl}

# ---- M135 библиотека выученных инструментов: проверенная версия + пример вызова
class ToolLib:
    def __init__(self): self.t = {}
    def add(self, name, version, fn, example_args, example_out, tags):
        if fn(*example_args) != example_out: return {"added": False, "why": "пример не воспроизводится"}
        self.t.setdefault(name, []).append({"version": version, "fn": fn, "example": (example_args, example_out), "tags": set(tags)}); return {"added": True}
    def find(self, task_words):
        w = {x.lower() for x in task_words}; best = None
        for n, vs in self.t.items():
            v = max(vs, key=lambda x: x["version"]); s = len(w & v["tags"])
            if s and (best is None or s > best[0]): best = (s, n, v)
        return {"name": best[1], "version": best[2]["version"], "example": best[2]["example"]} if best else None

# ---- M143 бенчмарк: две версии по одному набору + отчёт загрязнения (пересечение с обучающими)
def benchmark(fn_a, fn_b, examples, train_inputs=()):
    tr = set(map(str, train_inputs)); cont = [x for x, _ in examples if str(x) in tr]
    sc = lambda f: sum(1 for x, y in examples if f(x) == y) / len(examples)
    return {"A": sc(fn_a), "B": sc(fn_b), "contaminated": cont, "contamination_rate": len(cont) / len(examples), "clean_comparison": not cont}

# ---- M185 слияние советников: два пересказа одного источника не перевешивают проверяемый контрпример
def fuse_advisors(votes):
    """votes [{'answer','source','counter_example_verified':bool}] -> считаются независимые источники; проверенный контрпример бьёт."""
    ans = {}
    for v in votes:
        a = ans.setdefault(v["answer"], {"sources": set(), "refuted": False}); a["sources"].add(v["source"]); a["refuted"] |= bool(v.get("counter_example_verified"))
    ok = {k: v for k, v in ans.items() if not v["refuted"]}
    if not ok: return {"answer": None, "status": "все ответы опровергнуты"}
    best = sorted(ok, key=lambda k: (-len(ok[k]["sources"]), str(k)))[0]
    return {"answer": best, "independent_sources": len(ok[best]["sources"]), "refuted": sorted(k for k, v in ans.items() if v["refuted"])}

# ---- M189 индекс здоровья: худший критичный компонент виден при хорошем среднем
def health(components, critical, floor=0.5):
    avg = sum(components.values()) / len(components); bad = sorted(c for c in critical if components.get(c, 0) < floor)
    return {"avg": round(avg, 4), "critical_bad": bad, "index": min(avg, min(components[c] for c in critical)) if critical else avg, "status": "DEGRADED" if bad else "OK"}

# ---- M194 арбитр ядер по уверенности и цене: дешёвый, не удовлетворяющий качеству, не допускается
def arbiter(cores, min_quality):
    ok = [c for c in cores if c["quality"] >= min_quality]
    if not ok: return {"choice": None, "why": "ни одно ядро не удовлетворяет качеству"}
    ch = sorted(ok, key=lambda c: (c["cost"], -c["quality"], c["name"]))[0]
    return {"choice": ch["name"], "saving": max(c["cost"] for c in cores) - ch["cost"], "rejected_cheap": sorted(c["name"] for c in cores if c["quality"] < min_quality and c["cost"] < ch["cost"])}

# ---- M195 тайм-аут советника освобождает слот; готовые заключения сохраняются
def run_advisors(advisors, timeout):
    """advisors {имя: fn()}; зависшие — в потоках-демонах, слот освобождается, готовые сохраняются."""
    res, slots = {}, {"released": []}; ths = {}
    def w(n, f):
        try: res[n] = f()
        except Exception as e: res[n] = "ERR:" + type(e).__name__
    for n, f in advisors.items(): t = threading.Thread(target=w, args=(n, f), daemon=True); t.start(); ths[n] = t
    end = time.time() + timeout
    for n, t in ths.items(): t.join(max(0, end - time.time()))
    done = {n: res[n] for n in ths if n in res}; hung = sorted(n for n in ths if n not in res)
    return {"done": done, "timed_out": hung, "released_slots": hung}
