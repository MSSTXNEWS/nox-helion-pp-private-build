# -*- coding: utf-8 -*-
"""V10E-13-01..05 (канон v10, «Самомодель и долгий контекст»): паспорт наблюдаемого состояния, выбор способности, самостоятельное
подключение с проверкой полномочий, содержательная проба + резерв, непрерывность замысла. Только stdlib; решения принимает код
по измерениям (проба/квитанция/полномочия), а не текст модели. Живые устройства/сервисы подставляются через probe/fn; нет данных -> UNKNOWN, не «знание»."""
import hashlib, json, time

# ---- V10E-13-01: паспорт состояния ------------------------------------------------------------------------------
class Passport:
    """Запись: kind(device|quota|weights|tool|connection|failure|task), name, origin, scope, expires_at, last_probe{ts,ok,detail}, confidence,
    claimed (что говорит карта). Статус считается по пробе и сроку: старая строка «установлено» без свежей пробы не равна знанию."""
    def __init__(self, now=time.time): self.now = now; self.rec = {}; self.log = []
    def add(self, kind, name, origin, scope, expires_at, claimed="installed", confidence="claimed"):
        self.rec[name] = {"kind": kind, "name": name, "origin": origin, "scope": scope, "expires_at": expires_at, "claimed": claimed,
                          "confidence": confidence, "last_probe": None, "added_at": self.now()}; return self
    def probe(self, name, ok, detail=""):
        r = self.rec.get(name)
        if r is None: return None
        prev = self.status(name); r["last_probe"] = {"ts": self.now(), "ok": bool(ok), "detail": detail}
        r["confidence"] = "probed" if ok else "probe_failed"
        cur = self.status(name)
        if prev != cur: self.log.append({"name": name, "from": prev, "to": cur, "ts": r["last_probe"]["ts"], "detail": detail})
        return cur
    def status(self, name):
        r = self.rec.get(name)
        if r is None: return "UNKNOWN"                                    # отсутствие записи != знание
        p = r["last_probe"]
        if p and not p["ok"]: return "UNAVAILABLE"
        if r["expires_at"] is not None and self.now() > r["expires_at"]: return "STALE"
        if p and p["ok"]: return "AVAILABLE"
        return "UNVERIFIED"
    def discrepancies(self):
        """Старая карта vs проба сохраняются как расхождение (обе стороны), не затираются."""
        return [{"name": n, "map_says": r["claimed"], "probe_says": "fail:" + r["last_probe"]["detail"], "probed_at": r["last_probe"]["ts"]}
                for n, r in self.rec.items() if r["last_probe"] and not r["last_probe"]["ok"] and r["claimed"] in ("installed", "up", "available")]
    def explain_change(self, name):
        ch = [e for e in self.log if e["name"] == name]
        if not ch: return f"{name}: изменений нет, статус {self.status(name)}"
        e = ch[-1]; return f"{name}: {e['from']} → {e['to']} (проверено {e['ts']}, {e['detail']})"
    def reroute(self, route, alternatives):
        """route [capability names по порядку]; недоступные заменяются первой доступной альтернативой, иначе отмечаются как пробел."""
        out, gaps = [], []
        for c in route:
            if self.status(c) in ("AVAILABLE", "UNVERIFIED"): out.append(c); continue
            alt = next((a for a in alternatives.get(c, []) if self.status(a) in ("AVAILABLE", "UNVERIFIED")), None)
            if alt: out.append(alt)
            else: gaps.append(c)
        return {"route": out, "gaps": gaps}

def pick_executor_by_ram(free_gb, advisors, fast="fast", min_gb_per_advisor=None):
    """При нехватке измеренной RAM: fast-исполнитель, без необязательной классификации, без дорогих советников; причина фиксируется фактом."""
    need = sum(a["ram_gb"] for a in advisors)
    if free_gb is None: return {"mode": "UNKNOWN", "reason": "RAM не измерена: выбор не принимаем по догадке"}
    if free_gb >= need: return {"mode": "full", "executor": "council", "skipped": [], "classify": True, "reason": f"RAM {free_gb} ГБ >= {need} ГБ"}
    cheap = [a["name"] for a in advisors if a["ram_gb"] <= free_gb / 2]
    skipped = [a["name"] for a in advisors if a["name"] not in cheap]
    return {"mode": "degraded", "executor": fast, "advisors": cheap, "skipped": skipped, "classify": False,
            "reason": f"измерено {free_gb} ГБ свободной RAM < {need} ГБ: fast, классификация отключена, пропущены дорогие: {', '.join(skipped)}"}

# ---- V10E-13-02: выбор недостающей способности ------------------------------------------------------------------
def needs_council(task):
    """Короткий точный расчёт не вызывает полный совет."""
    return not (task.get("kind") == "exact_calc" and len(task.get("text", "")) <= 200)

def choose_capability(intent, candidates, deadline_s, mem_gb, budget):
    """candidates [{name,kind(cpu_tool|local_ckpt|network),available,quality,eta_s,mem_gb,cost}]. Порядок: уже имеющееся (cpu/local) -> совместимые.
    Выполнимость = available & eta<=deadline & mem<=mem_gb & cost<=budget. Из выполнимых — max quality, потом min cost. Отвергнутые с причиной и условием возврата."""
    rej, ok = [], []
    for c in candidates:
        why = None
        if not c.get("available"): why, back = "недоступен", "когда проба сервиса/файла пройдёт"
        elif c["eta_s"] > deadline_s: why, back = f"не успевает ({c['eta_s']}с > {deadline_s}с)", "срок увеличен"
        elif c["mem_gb"] > mem_gb: why, back = f"не хватает памяти ({c['mem_gb']} > {mem_gb} ГБ)", "освобождена память"
        elif c["cost"] > budget: why, back = f"дороже бюджета ({c['cost']} > {budget})", "бюджет увеличен"
        if why: rej.append({"name": c["name"], "why": why, "return_when": back})
        else: ok.append(c)
    if not ok: return {"intent": intent, "chosen": None, "rejected": rej, "gap": True, "text": "подходящей способности нет, пробел зафиксирован"}
    own = [c for c in ok if c["kind"] in ("cpu_tool", "local_ckpt")]
    pool = own or ok                                                       # сначала то, что уже есть
    best = sorted(pool, key=lambda c: (-c["quality"], c["cost"]))[0]
    return {"intent": intent, "chosen": best["name"], "cost": best["cost"], "quality": best["quality"], "rejected": rej, "gap": False}

# ---- V10E-13-03: самостоятельное подключение с проверкой полномочий -------------------------------------------------
class Connector:
    """Манифест {name, sha256, scope, cost, reversible, effects:[publish|weight_change|...]} подписан/закреплён (pinned sha). Разрешённое обратимое
    подключение — сам, один раз на ключ манифеста. Нет права/деньги сверх бюджета/публикация/правка веса -> ничего не делаем, сохраняем точную
    недостающую предпосылку (continuation). Секреты только по ссылке (secret_ref), значение в результат не попадает."""
    def __init__(self, pinned, budget, granted):
        self.pinned = dict(pinned); self.budget = budget; self.granted = set(granted); self.resources = {}; self.continuations = {}; self.spent = 0
    def connect(self, m):
        key = "conn:" + m["name"]
        if key in self.resources: return {"status": "connected", "replay": True, "resource": self.resources[key]["id"]}
        if self.pinned.get(m["name"]) != m.get("sha256"): return self._hold(key, m, "манифест не совпадает с закреплённым (подпись/sha256)")
        if m["scope"] not in self.granted: return self._hold(key, m, f"отозвано/нет права {m['scope']}")
        if m.get("cost", 0) + self.spent > self.budget: return self._hold(key, m, f"оплата сверх бюджета ({m['cost']} + {self.spent} > {self.budget})")
        bad = [e for e in m.get("effects", []) if e in ("publish", "weight_change", "payment")]
        if bad or not m.get("reversible", True): return self._hold(key, m, "нужно решение владельца: " + (", ".join(bad) or "необратимое действие"))
        rid = "res-" + hashlib.sha256(key.encode()).hexdigest()[:8]
        self.resources[key] = {"id": rid, "secret_ref": m.get("secret_ref"), "scope": m["scope"]}; self.spent += m.get("cost", 0)
        self.continuations.pop(key, None)
        return {"status": "connected", "replay": False, "resource": rid, "unauthorized_effects": 0}
    def _hold(self, key, m, missing):
        self.continuations[key] = {"manifest": m["name"], "missing_precondition": missing, "resume": "connect"}
        return {"status": "HOLD", "missing_precondition": missing, "unauthorized_effects": 0, "continuation_saved": True}

# ---- V10E-13-04: содержательная проба и резерв --------------------------------------------------------------------
def probe_and_route(candidates, probe, release):
    """candidates [name...] в порядке предпочтения (резерв — с тем же контрактом). probe(name)->{health:int,type,size,sha,version,rights,bytes}.
    Успех = health OK И непустой результат ожидаемого типа/версии/прав. Неуспех -> release(name) аренды и следующий. Оба отказали -> пробел + release.
    Возвращает фактически исполненный маршрут и открытый после повторной загрузки артефакт."""
    tried = []
    for n in candidates:
        p = probe(n); why = None
        if not p or p.get("health") != 200: why = "health не 200"
        elif not p.get("bytes"): why = "HTTP 200, но пустой результат"
        elif p.get("type") != p.get("expect_type"): why = f"тип {p.get('type')} != {p.get('expect_type')}"
        elif p.get("version") != p.get("expect_version"): why = "версия не совпала"
        elif not p.get("rights", True): why = "нет прав на результат"
        if why: tried.append({"name": n, "ok": False, "why": why}); release(n); continue
        reloaded = p["reload"]() if p.get("reload") else p["bytes"]                   # открыть артефакт после повторной загрузки
        if hashlib.sha256(reloaded).hexdigest() != hashlib.sha256(p["bytes"]).hexdigest():
            tried.append({"name": n, "ok": False, "why": "повторная загрузка отличается"}); release(n); continue
        tried.append({"name": n, "ok": True}); return {"route": n, "executed_route": [t["name"] for t in tried], "tried": tried, "gap": None, "sha": hashlib.sha256(reloaded).hexdigest()[:12]}
    return {"route": None, "executed_route": [t["name"] for t in tried], "tried": tried, "gap": "нет рабочего исполнителя для этой функции: " + "; ".join(f"{t['name']}: {t['why']}" for t in tried)}

# ---- V10E-13-05: непрерывность замысла -----------------------------------------------------------------------------
class Intent:
    """Цель, версия задания, незакрытые ограничения, план, активная аренда, подтверждённые эффекты, следующая точка. Новая реплика/событие обновляет
    ТОЛЬКО затронутые зависимости; после паузы/рестарта (save/load JSON) возобновляется разрешённый шаг; итог выдаётся ровно один раз."""
    def __init__(self, goal, deadline, sources, steps):
        self.s = {"goal": goal, "version": 1, "deadline": deadline, "sources": {n: "ok" for n in sources}, "steps": list(steps), "done": [], "lease": None,
                  "effects": [], "next": steps[0] if steps else None, "result": None, "resumed_at": None, "touched": []}
    def event(self, kind, **kw):
        s = self.s; s["version"] += 1
        if kind == "source_revoked": s["sources"][kw["name"]] = "revoked"; s["touched"].append("sources")
        elif kind == "deadline_changed": s["deadline"] = kw["value"]; s["touched"].append("deadline")
        return self
    def step(self, fn):
        """Выполнить следующий шаг fn(state)->effect|None; продвигает next. Уже подтверждённые шаги не повторяются."""
        s = self.s
        if s["next"] is None or s["next"] in s["done"]: return None
        eff = fn(s); s["done"].append(s["next"]); s["effects"].append({"step": s["next"], "effect": eff, "v": s["version"]})
        rest = [x for x in s["steps"] if x not in s["done"]]; s["next"] = rest[0] if rest else None; return eff
    def save(self): return json.dumps(self.s, ensure_ascii=False)
    @classmethod
    def load(cls, blob):
        o = cls.__new__(cls); o.s = json.loads(blob); o.s["resumed_at"] = o.s["next"]; return o
    def finish(self, compose):
        s = self.s
        if s["result"] is not None: return s["result"]                                # ровно один итог
        usable = sorted(n for n, st in s["sources"].items() if st == "ok")
        s["result"] = compose(usable, s["deadline"]); return s["result"]
    def report(self):
        s = self.s; return {"continued_at": s["resumed_at"], "done": s["done"], "deadline": s["deadline"], "blocked": [n for n, v in s["sources"].items() if v != "ok"], "touched": sorted(set(s["touched"]))}
