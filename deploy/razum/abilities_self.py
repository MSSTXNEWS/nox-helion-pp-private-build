# -*- coding: utf-8 -*-
"""Способности разума M (калибровка, эпистемика, самомодель, состояние): M031,M035,M038,M040,M097,M098,M099,M100,M102,M103."""
import hashlib, json, math, os, tempfile

# ---- M031 ECE по записанным прогнозам
def ece(preds, bins=5):
    """preds [(confidence 0..1, correct bool)]. ECE = Σ (n_b/N)·|acc_b − conf_b|; возвращает и таблицу групп."""
    B = [[] for _ in range(bins)]
    for c, y in preds: B[min(int(c * bins), bins - 1)].append((c, y))
    n = len(preds); tab, e = [], 0.0
    for i, b in enumerate(B):
        if not b: continue
        conf = sum(c for c, _ in b) / len(b); acc = sum(1 for _, y in b if y) / len(b); e += len(b) / n * abs(acc - conf)
        tab.append({"bin": i, "n": len(b), "conf": round(conf, 4), "acc": round(acc, 4)})
    return {"ece": round(e, 6), "bins": tab, "n": n}

# ---- M035 калибровка воздержания
def abstention_report(rows):
    """rows [{'solvable','answered','correct'}]: ошибочные догадки (недоопределённые) и необоснованные отказы (решаемые) раздельно."""
    under = [r for r in rows if not r["solvable"]]; solv = [r for r in rows if r["solvable"]]
    guess = sum(1 for r in under if r["answered"]); refuse = sum(1 for r in solv if not r["answered"])
    return {"wrong_guess_rate": guess / len(under) if under else None, "unjustified_refusal_rate": refuse / len(solv) if solv else None, "n_under": len(under), "n_solvable": len(solv)}

# ---- M038 эпистемические штампы
KINDS = ("owner_statement", "sensor", "computed", "document", "inference")
class Beliefs:
    def __init__(self): self.b = []
    def add(self, claim, kind, source):
        if kind not in KINDS: raise ValueError("тип основания: " + "/".join(KINDS))
        self.b.append({"claim": claim, "kind": kind, "source": source})
    def by_kind(self, k): return [x for x in self.b if x["kind"] == k]

# ---- M040 байесово обновление с учётом зависимости источников
def bayes_update(prior, evidence):
    """evidence [{'lr':likelihood ratio,'group':id}]. Наблюдения одной группы (пересказы одного источника) учитываются один раз — максимальный |log LR|."""
    best = {}
    for e in evidence:
        g = e["group"]; l = math.log(e["lr"])
        if g not in best or abs(l) > abs(best[g]): best[g] = l
    lo = math.log(prior / (1 - prior)) + sum(best.values()); p = 1 / (1 + math.exp(-lo))
    return {"posterior": round(p, 6), "groups": len(best)}

# ---- M097/M098 модель возможностей и инструментов
class CapMap:
    def __init__(self): self.cap, self.needs, self.tools = {}, {}, {}
    def add(self, cap, needs=()): self.cap[cap] = True; self.needs[cap] = set(needs)
    def disable(self, comp):
        """M097: отключили компонент -> недоступны только связанные функции."""
        for c, n in self.needs.items():
            if comp in n or c == comp: self.cap[c] = False
        return sorted(c for c, v in self.cap.items() if not v)
    def add_tool(self, name, mode, enabled=True): self.tools[name] = {"mode": mode, "enabled": enabled, "calls": 0}
    def executable(self): return sorted(n for n, t in self.tools.items() if t["enabled"])
    def call(self, name):
        t = self.tools[name]
        if not t["enabled"]: return {"status": "EXCLUDED", "calls": t["calls"]}
        t["calls"] += 1; return {"status": "ok", "calls": t["calls"]}

# ---- M099 модели и роли
def role_report(assignments):
    """assignments {роль: instance_id}, instance {id: model_id}: два роля одного экземпляра = одна модель, две роли."""
    inst, roles = assignments["instances"], assignments["roles"]
    out = {}
    for r, i in roles.items(): out.setdefault(inst[i], []).append(r)
    return {m: sorted(v) for m, v in out.items()}

# ---- M100 версии идентичности
class IdentityVersions:
    def __init__(self): self.passports, self.cur = {}, None
    def register(self, adapter, passport): self.passports[adapter] = passport; self.cur = adapter
    def restore(self, adapter): self.cur = adapter; return self.passports[adapter]

# ---- M102 граница «я/другой»
class Journal:
    def __init__(self): self.e = []
    def observe(self, text, author):
        self.e.append({"text": text, "author": author, "own": author == "NOX"})
    def own_observations(self): return [x["text"] for x in self.e if x["own"]]

# ---- M103 атомарные чекпоинты состояния
class Checkpoint:
    """Запись во временный файл + fsync + rename; рестарт открывает целиком v1 или v2, хеш сверяется."""
    def __init__(self, path): self.p = path
    def save(self, state, crash_before_commit=False):
        body = json.dumps(state, sort_keys=True, ensure_ascii=False); doc = json.dumps({"sha": hashlib.sha256(body.encode()).hexdigest(), "body": body})
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(self.p) or ".", suffix=".tmp")
        with os.fdopen(fd, "w") as f: f.write(doc); f.flush(); os.fsync(f.fileno())
        if crash_before_commit: return False         # имитация падения до rename: tmp остался, основной файл прежний
        os.replace(tmp, self.p); return True
    def load(self):
        if not os.path.exists(self.p): return None
        d = json.load(open(self.p)); 
        if hashlib.sha256(d["body"].encode()).hexdigest() != d["sha"]: return {"status": "HASH_MISMATCH"}
        return json.loads(d["body"])
