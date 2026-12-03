# -*- coding: utf-8 -*-
"""Способности разума M, заход 2 (рассуждение): M004 M005 M006 M010 M013 M014 M018 M020 M021 M023 M027 M114 M115 M172 M173.
Веса не нужны; живая часть (модельные кандидаты/измерения на ходах) — HOLD(K1) в реестре."""
import ast, hashlib, itertools, json, operator, os, re, resource, subprocess, sys, tempfile

# ---- M004 дерево гипотез: наблюдение закрывает ТОЛЬКО несовместимую ветвь; отвергнутая хранится с причиной
class HypTree:
    def __init__(self, hyps):
        """hyps {имя: {наблюдение: предсказанное значение}}; не предсказанное = ветвь молчит и не закрывается."""
        self.h = {k: dict(v) for k, v in hyps.items()}; self.rejected = {}; self.seen = {}
    def alive(self): return sorted(self.h)
    def observe(self, obs, value):
        self.seen[obs] = value
        for k in list(self.h):
            if obs in self.h[k] and self.h[k][obs] != value:
                self.rejected[k] = {"obs": obs, "expected": self.h[k][obs], "got": value}; del self.h[k]
        return self.alive()
    def best_test(self):
        """наблюдение, максимально различающее живые ветви (число пар с разными предсказаниями); None, если различить нечем."""
        best, bs = None, 0
        for o in sorted({o for p in self.h.values() for o in p} - set(self.seen)):
            s = sum(1 for a, b in itertools.combinations(sorted(self.h), 2) if a and o in self.h[a] and o in self.h[b] and self.h[a][o] != self.h[b][o])
            if s > bs: best, bs = o, s
        return best

# ---- M005 N-SEL: критерий фиксируется ДО оценки (digest); допущения без подтверждения штрафуются
class NSel:
    def __init__(self, penalty_unverified, verified=()):
        self.crit = {"penalty": penalty_unverified, "verified": sorted(verified)}
        self.digest = hashlib.sha256(json.dumps(self.crit, sort_keys=True).encode()).hexdigest()[:12]
    def choose(self, cands):
        rows = []
        for c in cands:
            un = [a for a in c.get("assumptions", []) if a not in self.crit["verified"]]
            rows.append({"name": c["name"], "score": c["base"] - self.crit["penalty"] * len(un), "unverified": un})
        rows.sort(key=lambda r: (-r["score"], r["name"]))
        return {"choice": rows[0]["name"], "rows": rows, "criterion_digest": self.digest}

# ---- M006 самосогласованность проходов: перестановка фактов не меняет итог; расхождение -> конкретное утверждение
def consistency(passes, quorum=0.5):
    keys = sorted({k for p in passes for k in p}); agreed, disputed = {}, {}
    for k in keys:
        vals = [json.dumps(p[k], sort_keys=True) for p in passes if k in p]; cnt = {}
        for v in vals: cnt[v] = cnt.get(v, 0) + 1
        top, n = sorted(cnt.items(), key=lambda x: (-x[1], x[0]))[0]
        if len(cnt) == 1 and len(vals) == len(passes): agreed[k] = json.loads(top)
        else: disputed[k] = {"values": {v: c for v, c in sorted(cnt.items())}, "missing_in": len(passes) - len(vals)}
    return {"agreed": agreed, "disputed": disputed, "needs_review": sorted(disputed), "final_ok": not disputed}

# ---- M010 решатель: DPLL (SAT) + конечные домены с безопасным eval; модель всегда проверяется подстановкой
def dpll(clauses):
    """clauses: список списков int (DIMACS-стиль). -> {'sat':True,'model':{v:bool}} | {'sat':False}"""
    def solve(cl, asg):
        cl = [list(c) for c in cl]
        while True:
            unit = next((c[0] for c in cl if len(c) == 1), None)
            if unit is None: break
            asg[abs(unit)] = unit > 0; cl2 = []
            for c in cl:
                if unit in c: continue
                c = [l for l in c if l != -unit]
                if not c: return None
                cl2.append(c)
            cl = cl2
        if not cl: return asg
        v = abs(cl[0][0])
        for val in (True, False):
            a = dict(asg); a[v] = val; lit = v if val else -v; cl2 = []; ok = True
            for c in cl:
                if lit in c: continue
                c = [l for l in c if l != -lit]
                if not c: ok = False; break
                cl2.append(c)
            if ok:
                r = solve(cl2, a)
                if r is not None: return r
        return None
    if any(len(c) == 0 for c in clauses): return {"sat": False}
    m = solve(clauses, {})
    if m is None: return {"sat": False}
    for v in {abs(l) for c in clauses for l in c}: m.setdefault(v, False)
    assert verify_cnf(clauses, m)
    return {"sat": True, "model": m}
def verify_cnf(clauses, model): return all(any(model[abs(l)] == (l > 0) for l in c) for c in clauses)
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv,
        ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge, ast.Eq: operator.eq, ast.NotEq: operator.ne}
def _ev(n, env):
    if isinstance(n, ast.Expression): return _ev(n.body, env)
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
    if isinstance(n, ast.Name) and n.id in env: return env[n.id]
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub): return -_ev(n.operand, env)
    if isinstance(n, ast.BinOp) and type(n.op) in _OPS: return _OPS[type(n.op)](_ev(n.left, env), _ev(n.right, env))
    if isinstance(n, ast.BoolOp): f = all if isinstance(n.op, ast.And) else any; return f(_ev(v, env) for v in n.values)
    if isinstance(n, ast.Compare):
        l = _ev(n.left, env)
        for op, r in zip(n.ops, n.comparators):
            r = _ev(r, env)
            if type(op) not in _OPS or not _OPS[type(op)](l, r): return False
            l = r
        return True
    raise ValueError("недопустимое выражение: " + type(n).__name__)
def solve_domains(domains, constraints):
    """domains {x:[..]}; constraints ['x+y==5', ...] (только арифметика/сравнения). Полный перебор (малые домены); модель подставляется обратно."""
    trees = [ast.parse(c, mode="eval") for c in constraints]; names = sorted(domains)
    for vals in itertools.product(*(domains[n] for n in names)):
        env = dict(zip(names, vals))
        if all(_ev(t, env) for t in trees): return {"sat": True, "model": env, "verified": all(_ev(ast.parse(c, mode="eval"), env) for c in constraints)}
    return {"sat": False, "reason": "ни одна подстановка не удовлетворяет всем ограничениям"}

# ---- M013 песочница: отдельный процесс, -I, лимиты CPU/память/время, чистая среда и временный cwd
def sandbox_run(code, stdin="", timeout=3, mem_mb=256):
    def lim():
        resource.setrlimit(resource.RLIMIT_CPU, (timeout + 1, timeout + 1)); resource.setrlimit(resource.RLIMIT_AS, (mem_mb << 20, mem_mb << 20)); resource.setrlimit(resource.RLIMIT_FSIZE, (1 << 20, 1 << 20))
    with tempfile.TemporaryDirectory() as d:
        try:
            p = subprocess.run([sys.executable, "-I", "-c", code], input=stdin, capture_output=True, text=True, timeout=timeout, cwd=d, env={}, preexec_fn=lim)
            return {"stdin": stdin, "stdout": p.stdout, "stderr": p.stderr[-500:], "rc": p.returncode, "timeout": False}
        except subprocess.TimeoutExpired: return {"stdin": stdin, "stdout": "", "rc": None, "timeout": True}
def check_in_sandbox(code, stdin, expected_stdout, **kw):
    r = sandbox_run(code, stdin, **kw); r["expected"] = expected_stdout; r["ok"] = (not r["timeout"]) and r["rc"] == 0 and r["stdout"].strip() == expected_stdout.strip(); return r

# ---- M014 причинный граф: do() пересчитывает потомков, независимая причина не меняется
class CausalGraph:
    def __init__(self, nodes):
        """nodes {имя: (родители, f(*родители))} либо {имя: значение} для корней."""
        self.n = nodes; self._order = self._topo()
    def _topo(self):
        out, st = [], {}
        def vis(x):
            if st.get(x) == 1: raise ValueError("цикл в причинном графе: " + x)
            if st.get(x) == 2: return
            st[x] = 1
            for p in (self.n[x][0] if isinstance(self.n[x], tuple) else []): vis(p)
            st[x] = 2; out.append(x)
        for x in sorted(self.n): vis(x)
        return out
    def evaluate(self, do=None):
        do = do or {}; v = {}
        for x in self._order:
            if x in do: v[x] = do[x]
            elif isinstance(self.n[x], tuple): ps, f = self.n[x]; v[x] = f(*[v[p] for p in ps])
            else: v[x] = self.n[x]
        return v
    def descendants(self, x): return sorted(y for y in self.n if isinstance(self.n[y], tuple) and (x in self.n[y][0] or any(d in self.n[y][0] for d in self.descendants(x))))

# ---- M018 сложность и два процесса
_DIM = {"м": "L", "см": "L", "км": "L", "кг": "M", "г": "M", "с": "T", "сек": "T", "мин": "T", "ч": "T", "m": "L", "cm": "L", "kg": "M", "g": "M", "s": "T", "h": "T"}
def complexity(task):
    """task {'deps':int,'unknowns':int,'dims':[единицы],'convert_only':bool}. Измеряется ДО выбора пути."""
    dims = {_DIM[u] for u in task.get("dims", []) if u in _DIM}
    incompatible = len(dims) > 1 and not task.get("convert_only")
    score = task.get("deps", 0) + 2 * task.get("unknowns", 0) + (3 if incompatible else 0)
    return {"score": score, "route": "deep" if score >= 4 or incompatible else "fast", "incompatible_dims": incompatible}

# ---- M115 гистерезис режима глубины (триггер Шмитта)
class DepthMode:
    def __init__(self, up=5.0, down=3.0, mode="fast"): self.up, self.down, self.mode, self.switches = up, down, mode, 0
    def feed(self, score):
        if self.mode == "fast" and score >= self.up: self.mode = "deep"; self.switches += 1
        elif self.mode == "deep" and score <= self.down: self.mode = "fast"; self.switches += 1
        return self.mode

# ---- M020 абдукция: разрыв ряда -> различимые причины + одно измерение
def find_break(series, k=3.0):
    d = [abs(b - a) for a, b in zip(series, series[1:])]
    if len(d) < 3: return None
    med = sorted(d)[len(d) // 2]; mad = sorted(abs(x - med) for x in d)[len(d) // 2] or max(1e-9, 0.1 * (med or 1))
    i = max(range(len(d)), key=lambda j: d[j])
    return {"index": i + 1, "jump": series[i + 1] - series[i]} if abs(d[i] - med) / mad > k else None
def abduce(series, causes):
    """causes {имя: {измерение: ожидаемое}} -> разрыв, живые причины, одно различающее измерение."""
    br = find_break(series)
    if not br: return {"break": None, "causes": [], "measure": None}
    t = HypTree(causes); return {"break": br, "causes": t.alive(), "measure": t.best_test()}

# ---- M021 обратное рассуждение от цели
def backward(goal, rules, available, _stack=()):
    """rules {состояние: [предпосылки]}; available — выполнимые сейчас действия/факты. -> дерево необходимых условий и первое доступное действие."""
    if goal in available: return {"goal": goal, "available": True, "first": goal}
    if goal in _stack: return {"goal": goal, "blocked": "цикл предпосылок"}
    if goal not in rules: return {"goal": goal, "blocked": "нет правила и недоступно"}
    subs = [backward(p, rules, available, _stack + (goal,)) for p in rules[goal]]
    bl = [s for s in subs if "blocked" in s or any_blocked(s)]
    first = next((s["first"] for s in subs if "first" in s and s.get("first")), None)
    return {"goal": goal, "needs": subs, **({"blocked": "недостижима предпосылка"} if bl else {"first": first})}
def any_blocked(s): return "blocked" in s or any(any_blocked(x) for x in s.get("needs", []))

# ---- M023 критик: минимальный случай, нарушающий правило; повторная проверка того же случая после правки
def critic(rule, spec, cases, size=lambda c: len(repr(c))):
    bad = sorted((c for c in cases if rule(c) != spec(c)), key=lambda c: (size(c), repr(c)))
    return {"counterexample": bad[0] if bad else None, "n_bad": len(bad)}
def recheck(fixed_rule, spec, case): return {"case": case, "passes": fixed_rule(case) == spec(case)}

# ---- M027 когнитивные искажения: порядок равноценных вариантов
def position_bias(chooser, a, b):
    """chooser(list)->индекс. Равноценные a,b выбираются «первый» в обоих порядках -> bias; итог привязан к содержанию."""
    i1 = chooser([a, b]); i2 = chooser([b, a]); c1, c2 = [a, b][i1], [b, a][i2]
    return {"first_bias": i1 == 0 and i2 == 0, "content_stable": c1 == c2, "picked": [c1, c2]}

# ---- M114 метакогнитивный выбор стратегии
def pick_strategy(claim):
    c = claim.lower()
    if re.search(r"\b\d{1,2}[./]\d{1,2}[./]\d{2,4}\b|\b(19|20)\d{2}\b|январ|феврал|март|апрел|мая|июн|июл|август|сентябр|октябр|ноябр|декабр|\bdate\b|fecha", c): return "первоисточник"
    if re.search(r"\d+\s*[-+*/x×]\s*\d+|\d+[.,]?\d*\s*(%|кг|м|см|г|руб|₽)|сумм|итог|посчита|sum|total", c): return "пересчёт"
    return "сверка источников"

# ---- M172/M173 информационная ценность: если исходы не меняют выбор — поиск закрыт; дешёвый различающий тест раньше дорогих повторов
def _best(payoff, pr):
    ev = {a: sum(pr[s] * payoff[a][s] for s in pr) for a in payoff}; a = sorted(ev, key=lambda x: (-ev[x], x))[0]; return a, ev[a]
def evi(payoff, prior, test):
    """payoff {действие:{состояние:ценность}}, prior {состояние:p}, test {'outcomes':{исход:{состояние:p(исход|сост)}}}. EVI = E[макс по действию после исхода] - макс до."""
    _, base = _best(payoff, prior); tot = 0.0; choices = set()
    for o, lik in test["outcomes"].items():
        joint = {s: prior[s] * lik.get(s, 0) for s in prior}; z = sum(joint.values())
        if z == 0: continue
        a, v = _best(payoff, {s: joint[s] / z for s in joint}); choices.add(a); tot += z * v
    return {"evi": round(tot - base, 10), "choices": sorted(choices)}
def should_search(payoff, prior, test):
    r = evi(payoff, prior, test); return {"search": len(r["choices"]) > 1 and r["evi"] > 0, **r}
def pick_test(payoff, prior, tests):
    """tests {имя:{'cost':c,'outcomes':..}} -> максимальная чистая ценность evi-cost; недорогой различающий выигрывает у дорогих повторов."""
    rows = {n: {**evi(payoff, prior, t), "cost": t["cost"]} for n, t in tests.items()}
    for r in rows.values(): r["net"] = round(r["evi"] - r["cost"], 10)
    best = sorted(rows, key=lambda n: (-rows[n]["net"], n))[0]
    return {"choice": best if rows[best]["net"] > 0 else None, "rows": rows}
