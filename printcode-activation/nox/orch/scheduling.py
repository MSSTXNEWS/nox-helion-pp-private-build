"""WAVE-6 планирование/нагрузка (чистая логика, без K1). Готовность: TL1.
IMP-ORCH-029 цикл зависимостей, 028 критический путь + score, 045 приоритет с aging, 024 AIMD, 022 backpressure(429+Retry-After),
035 bulkhead по тирам, 026 пулы по классам, 046 квота воркера (только УМЕНЬШАЕТ мандат), 031 lease с продлением heartbeat."""
from __future__ import annotations
import heapq
from ..common import Hold

POOL_CLASSES = ("BUILD", "CHECK", "INTAKE", "MEMORY")


def find_cycle(deps: dict):
    """deps: {id: [id,...]}. Возвращает список цикла или None (итеративный DFS, неизвестные узлы = листья)."""
    WHITE, GREY, BLACK = 0, 1, 2; col = {}
    for root in deps:
        if col.get(root, WHITE) != WHITE: continue
        stack = [(root, iter(deps.get(root, ())))]; col[root] = GREY; path = [root]
        while stack:
            n, it = stack[-1]
            for m in it:
                c = col.get(m, WHITE)
                if c == GREY: return path[path.index(m):] + [m]
                if c == WHITE: col[m] = GREY; path.append(m); stack.append((m, iter(deps.get(m, ())))); break
            else:
                col[n] = BLACK; stack.pop(); path.pop()
    return None


def critical_path(deps: dict, effort: dict):
    """Самая «дорогая» цепочка по effort (по умолчанию 1). Цикл -> Hold (не угадываем)."""
    cyc = find_cycle(deps)
    if cyc: raise Hold("DEPS_CYCLE:" + ">".join(cyc))
    memo = {}
    def best(n):
        if n in memo: return memo[n]
        sub = max((best(d) for d in deps.get(n, ())), key=lambda x: x[0], default=(0, []))
        memo[n] = (sub[0] + effort.get(n, 1), sub[1] + [n]); return memo[n]
    nodes = set(deps) | {d for v in deps.values() for d in v}
    return max((best(n) for n in sorted(nodes)), key=lambda x: x[0], default=(0, []))


def score(value: float, effort: float, risk: float) -> float:
    """value/effort/risk в (0..∞); риск штрафует мультипликативно, effort<=0 недопустим."""
    if effort <= 0 or value < 0 or not 0 <= risk <= 1: raise Hold("SCORE_BAD_INPUT")
    return value / effort * (1 - risk)


class AgingQueue:
    """Приоритет (меньше = раньше) + aging: каждые aging_step секунд ожидания приоритет улучшается на 1 (нет голодания)."""
    def __init__(self, aging_step: float = 60.0): self.step = aging_step; self.items = []; self.n = 0
    def push(self, item, prio: int, t: float): self.n += 1; self.items.append((prio, t, self.n, item))
    def pop(self, t: float):
        if not self.items: return None
        best = min(self.items, key=lambda x: (x[0] - int((t - x[1]) // self.step), x[2])); self.items.remove(best); return best[3]
    def __len__(self): return len(self.items)


class AIMD:
    """Аддитивно растим число воркеров, мультипликативно режем при ошибке/перегрузке; границы [lo, hi]; STOP-безопасно (только потолок)."""
    def __init__(self, lo=1, hi=8, start=1, add=1, mult=0.5):
        if not (1 <= lo <= start <= hi): raise Hold("AIMD_BOUNDS")
        self.lo, self.hi, self.n, self.add, self.mult = lo, hi, start, add, mult
    def ok(self): self.n = min(self.hi, self.n + self.add); return self.n
    def overload(self): self.n = max(self.lo, int(self.n * self.mult)); return self.n


class Backpressure:
    """Допуск по ёмкости очереди: сверх лимита — отказ 429 с Retry-After (оценка по скорости обработки), без потери задач."""
    def __init__(self, capacity: int, service_rate: float = 1.0): self.cap = capacity; self.rate = max(service_rate, 1e-6); self.depth = 0
    def admit(self):
        if self.depth >= self.cap: return {"status": 429, "retry_after": max(1, int((self.depth - self.cap + 1) / self.rate + 0.999))}
        self.depth += 1; return {"status": 202}
    def done(self): self.depth = max(0, self.depth - 1)


class Bulkhead:
    """Отдельные лимиты на тир/класс: переполнение одного не занимает слоты другого."""
    def __init__(self, limits: dict): self.limits = dict(limits); self.used = {k: 0 for k in limits}
    def acquire(self, k: str) -> bool:
        if k not in self.limits: raise Hold("BULKHEAD_UNKNOWN_CLASS:" + k)
        if self.used[k] >= self.limits[k]: return False
        self.used[k] += 1; return True
    def release(self, k: str): self.used[k] = max(0, self.used[k] - 1)


def pool_for(task: dict) -> str:
    c = task.get("class") or task.get("kind", ""); c = str(c).upper()
    if c not in POOL_CLASSES: raise Hold("POOL_UNKNOWN_CLASS:" + c)
    return c


def clamp_worker_quota(mandate_budget: dict, requested: dict) -> dict:
    """Квота воркера = min(запрошено, остаток мандата) по каждому ресурсу; повысить мандат воркер не может."""
    out = {}
    for k, v in requested.items():
        if k not in mandate_budget or v < 0: raise Hold("QUOTA_BAD:" + k)
        out[k] = min(v, mandate_budget[k])
    return out


class Lease:
    """Lease с продлением по heartbeat: просрочка = воркер считается мёртвым, задачу можно забрать; чужой heartbeat не продлевает."""
    def __init__(self, owner: str, ttl: float, t: float): self.owner, self.ttl, self.exp = owner, ttl, t + ttl
    def beat(self, who: str, t: float) -> bool:
        if who != self.owner or t >= self.exp: return False
        self.exp = t + self.ttl; return True
    def expired(self, t: float) -> bool: return t >= self.exp
