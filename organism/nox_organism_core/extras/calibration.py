"""calibration — ставка ДО шага, Brier/latency ПОСЛЕ. Только реальные пары; метрики пишутся в state/mind/calibration_metrics.json.
Начальная вероятность: сглаженная частота прошлых успехов этого действия (Laplace), не константа."""
import os, json
from ..common import *
MIN_N = 10   # меньше — t5_pass=None (недостаточно данных), не «PASS»

class PredictionCalibrator:
    def __init__(self, p):
        self.p = p; self.dir = os.path.join(p.state, "mind"); self.f = os.path.join(self.dir, "mind_predictions.jsonl"); self._migrate(os.path.join(self.dir, "predictions.jsonl"))   # predictions.jsonl на K1 — старый файл другой системы
        self.out = os.path.join(self.dir, "calibration_metrics.json")
    def _migrate(self, old):
        """Одноразово: перенести только наши записи (ev=bet/resolve) из старого общего имени; чужие строки не трогаем."""
        if os.path.exists(self.f) or not os.path.exists(old): return
        mine = [r for r in jtail(old, 5000) if r.get("ev") in ("bet", "resolve") and "action" in r or r.get("ev") == "resolve"]
        for r in mine: jappend(self.f, r)
    def suggest_p(self, action, m=10):
        """Иерархическое сжатие: частота действия тянется к общей частоте успехов с весом m (при малом n действия оценка не шумит).
        Без данных вообще -> 0.5. Brier ниже константы только если действие реально отличается от среднего."""
        allr = [r for r in jtail(self.f, 1000) if r.get("ev") == "resolve"]
        hist = [r for r in allr if r.get("action") == action]
        base = (sum(1 for r in allr if r["ok"]) + 1) / (len(allr) + 2)
        k = sum(1 for r in hist if r["ok"])
        return round((k + m * base) / (len(hist) + m), 4), len(hist)
    def bet(self, action, prob_ok=None, expected_ms=None):
        """Записать ставку до действия. prob_ok=None -> suggest_p. Возвращает id."""
        if prob_ok is None: prob_ok = self.suggest_p(action)[0]
        prob_ok = clamp(prob_ok, 0.01, 0.99)
        if expected_ms is None:
            ms = [r["ms"] for r in jtail(self.f, 1000) if r.get("ev") == "resolve" and r.get("action") == action]
            expected_ms = int(sorted(ms)[len(ms) // 2]) if ms else 15000
        pid = sha256(f"{now()}:{action}:{os.getpid()}")[:10]
        jappend(self.f, {"ev": "bet", "id": pid, "action": action, "p": prob_ok, "exp_ms": int(expected_ms), "ts": now()})
        return pid
    def resolve(self, pid, ok, ms):
        bet = next((r for r in reversed(jtail(self.f, 1000)) if r.get("ev") == "bet" and r.get("id") == pid), None)
        if bet is None: return None
        if any(r.get("ev") == "resolve" and r.get("id") == pid for r in jtail(self.f, 1000)): return None   # один раз
        rec = {"ev": "resolve", "id": pid, "action": bet["action"], "p": bet["p"], "ok": bool(ok), "ms": int(ms), "exp_ms": bet["exp_ms"],
               "brier": round((bet["p"] - (1 if ok else 0)) ** 2, 5), "ts": now()}
        jappend(self.f, rec); return rec
    def metrics(self, window=200):
        rs = [r for r in jtail(self.f, 4000) if r.get("ev") == "resolve"][-window:]
        n = len(rs); m = {"ts": iso(), "resolved": n, "min_n": MIN_N}
        if n == 0:
            m.update(brier=None, accuracy=None, latency_mae_ms=None, brier_baseline=None, t5_pass=None, note="no_resolved_pairs")
        else:
            base = sum(r["ok"] for r in rs) / n
            m["brier"] = round(sum(r["brier"] for r in rs) / n, 4)
            m["brier_baseline"] = round(sum((base - r["ok"]) ** 2 for r in rs) / n, 4)   # константа = частота успехов; Brier лучше — только если ниже
            m["accuracy"] = round(sum((r["p"] >= 0.5) == r["ok"] for r in rs) / n, 4)
            m["latency_mae_ms"] = round(sum(abs(r["ms"] - r["exp_ms"]) for r in rs) / n, 1)
            m["success_rate"] = round(base, 4)
            m["beats_baseline"] = None if n < MIN_N else (m["brier"] < m["brier_baseline"])   # честный критерий: калибровка лучше константы
            m["t5_pass"] = None if n < MIN_N else (m["accuracy"] >= 0.70 and m["beats_baseline"])
            m["note"] = "insufficient_n" if n < MIN_N else "ok"
        atomic_write(self.out, json.dumps(m, ensure_ascii=False, indent=1)); return m
