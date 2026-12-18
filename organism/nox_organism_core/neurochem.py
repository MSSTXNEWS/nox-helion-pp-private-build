"""neurochem — 6 axes DA/NE/5-HT/ACh/CORT/OXT in [0..1], inertia + decay, tick 30 s, NO LLM calls.
Это функциональные управляющие сигналы (не переживания). Ниже: единственные входы — реальные файлы/метрики.
HARD RULES:
 * CORT ceiling 0.6; CORT >= CORT_FOLD -> фон сворачивается, юмор выключен.
 * OXT влияет ТОЛЬКО на тёплость тона; согласие/поддакивание от OXT не зависит (агрессивной ветки в коде нет).
 * silence of owner never raises CORT (тишина != расстройство)."""
import math, os, json
from .common import *

AXES = ("DA", "NE", "HT5", "ACh", "CORT", "OXT")
BASE = {"DA": 0.40, "NE": 0.30, "HT5": 0.50, "ACh": 0.40, "CORT": 0.15, "OXT": 0.30}
TAU = {a: 1800.0 for a in ("DA", "NE", "HT5", "ACh", "CORT", "OXT")}   # seconds; contract default 30 min
TICK = 30.0
CORT_CAP = 0.6
CORT_FOLD = 0.45
FATIGUE_LIMIT = 0.7
SIGNALS13 = ("knowledge_hunger", "curiosity", "interest", "motivation", "satisfaction", "doubt", "confidence",
             "alertness", "surprise", "fatigue", "persistence", "cooperation", "reflection")   # LV-17


def collect(p, t=None):
    """Read REAL telemetry. Missing -> None and listed in 'missing'. Nothing is invented."""
    t = now() if t is None else t
    tel = {"ts": t, "missing": []}
    res = reserves(p); tel["reserves"] = res
    for k in ("vram_free_gb", "ram_free_gb", "ssd_free_gib"):
        if res[k] is None: tel["missing"].append(k)
    def deficit(v, need):  # 0 ok .. 1 at/below reserve; headroom of 2x need = 0
        return None if v is None else clamp((2 * need - v) / need)
    tel["vram_pressure"] = deficit(res["vram_free_gb"], RES["vram_gb"])
    tel["ram_pressure"] = deficit(res["ram_free_gb"], RES["ram_gb"])
    tel["ssd_pressure"] = deficit(res["ssd_free_gib"], RES["ssd_gib"])
    j = jtail(os.path.join(p.heal, "journal.jsonl"), 300)
    if not j: tel["missing"].append("selfheal_journal")
    def recent(pred, w): return sum(1 for x in j if pred(x) and _age(x, t) <= w)
    tel["errors_10m"] = recent(lambda x: x.get("kind") == "error", 600) if j else None
    tel["rollbacks_2h"] = recent(lambda x: "rollback" in str(x.get("kind", "")), 7200) if j else None
    tel["progress_30m"] = recent(lambda x: x.get("kind") in ("cycle", "improve_ok", "done", "absorbed"), 1800) if j else None
    tel["critic_disagree_30m"] = recent(lambda x: "critic" in str(x.get("decision", "")) , 1800) if j else None
    turns = jtail(p.o("turns.jsonl"), 300)
    owner_starts = [x["ts"] for x in turns if x.get("ev") == "turn_start" and x.get("who") == "owner"]
    last = max(owner_starts) if owner_starts else None
    for f in (os.path.join(p.state, "chat_active"), os.path.join(p.root, "logs", "web_chat.log")):
        try:
            m = os.path.getmtime(f); last = m if last is None else max(last, m)
        except Exception: pass
    tel["owner_silence_s"] = None if last is None else max(0.0, t - last)
    if last is None: tel["missing"].append("owner_activity")
    tel["turns_10m"] = sum(1 for x in turns if x.get("ev") == "turn_start" and t - x.get("ts", 0) <= 600)
    ee = jtail(p.o("efferent.jsonl"), 100)
    errs = [x["error"] for x in ee if x.get("ev") == "observe" and t - x.get("ts", 0) <= 1800 and "error" in x]
    tel["prediction_error"] = (sum(errs) / len(errs)) if errs else None
    try: tel["absorb_queue"] = len(os.listdir(os.path.join(p.state, "absorb", "queue")))
    except Exception: tel["absorb_queue"] = None; tel["missing"].append("absorb_queue")
    return tel

def _age(x, t):
    s = x.get("ts")
    if isinstance(s, (int, float)): return t - s
    try:
        import calendar; return t - calendar.timegm(time.strptime(s, "%Y-%m-%dT%H:%M:%SZ"))
    except Exception: return 1e9

def _g(d, k, default=0.0):
    v = d.get(k); return default if v is None else v

def targets(tel):
    """axis -> target level given telemetry. No LLM. Pure function."""
    press = max([v for v in (tel.get("vram_pressure"), tel.get("ram_pressure"), tel.get("ssd_pressure")) if v is not None] or [0.0])
    errs = clamp(_g(tel, "errors_10m") / 5.0)
    rb = clamp(_g(tel, "rollbacks_2h") / 3.0)
    pe = _g(tel, "prediction_error")
    prog = clamp(_g(tel, "progress_30m") / 6.0)
    chat = clamp(_g(tel, "turns_10m") / 6.0)
    cort_push = max(press * 0.5, errs * 0.5, rb * 0.6)
    tg = {
        "CORT": BASE["CORT"] + 0.9 * cort_push,
        "NE": BASE["NE"] + 0.5 * clamp(pe) + 0.2 * errs,
        "DA": BASE["DA"] + 0.3 * prog - 0.2 * cort_push,
        "HT5": BASE["HT5"] + 0.25 * (1.0 - errs) * (1.0 - press) - 0.25 * errs - 0.2 * rb,
        "ACh": BASE["ACh"] + 0.4 * chat,
        "OXT": BASE["OXT"] + 0.5 * chat,   # живой диалог; тишина НЕ опускает ниже базы
    }
    return {k: clamp(v) for k, v in tg.items()}

class Neurochem:
    def __init__(self, p, state=None):
        self.p = p
        s = state or jload(p.o("neuro_state.json"), None) or {}
        self.v = {a: clamp(s.get("axes", {}).get(a, BASE[a])) for a in AXES}
        self.sig = {k: clamp(s.get("signals", {}).get(k, 0.3)) for k in SIGNALS13}
        self.seen = list(s.get("seen", []))[-500:]   # EventIDs for idempotency
        self.ne_kick = 0.0   # external NE pushes (efferent prediction_error) – decays inside step
        self.ts = s.get("ts")

    def apply_event(self, event_id, axis, delta):
        """Idempotent external nudge (by EventID). NaN/None/unknown axis -> ValueError (caller emits ERR)."""
        if axis not in AXES: raise ValueError("unknown axis")
        if axis == "CORT" and delta > 0 and not str(event_id).startswith("tel:"): raise ValueError("CORT rises only from telemetry (tel:* events)")
        d = clamp(delta, -1.0, 1.0)
        if event_id in self.seen: return False
        self.seen.append(event_id); self.seen = self.seen[-500:]
        self.v[axis] = clamp(self.v[axis] + d)
        if axis == "CORT": self.v[axis] = min(self.v[axis], CORT_CAP)
        return True

    def kick_ne(self, amount): self.ne_kick = clamp(self.ne_kick + amount)

    def step(self, tel, dt=TICK):
        tg = targets(tel)
        tg["NE"] = clamp(tg["NE"] + 0.4 * self.ne_kick)
        for a in AXES:
            rate = 1.0 - math.exp(-dt / TAU[a])      # inertia (rise) and decay (fall) share the same time constant
            self.v[a] = clamp(self.v[a] + rate * (tg[a] - self.v[a]))
        self.v["CORT"] = min(self.v["CORT"], CORT_CAP)
        self.ne_kick *= math.exp(-dt / TAU["NE"])
        self._signals(tel, dt)
        self.ts = tel.get("ts", now())
        return self.snapshot()

    def _signals(self, tel, dt):
        v = self.v; pe = _g(tel, "prediction_error")
        q = clamp(_g(tel, "absorb_queue") / 50.0)
        prog = clamp(_g(tel, "progress_30m") / 6.0)
        raw = {
            "knowledge_hunger": 0.2 + 0.6 * q * (1 - v["CORT"]),
            "curiosity": 0.5 * v["DA"] + 0.3 * v["ACh"] + 0.2 * clamp(pe) - 0.3 * v["CORT"],
            "interest": 0.5 * v["ACh"] + 0.5 * v["DA"] - 0.2 * v["CORT"],
            "motivation": v["DA"] * (1 - v["CORT"]),
            "satisfaction": 0.5 * prog + 0.3 * v["HT5"] + 0.2 * v["DA"] - 0.3 * v["CORT"],
            "doubt": 0.6 * clamp(pe) + 0.4 * clamp(_g(tel, "critic_disagree_30m") / 3.0),
            "confidence": v["HT5"] * (1 - clamp(pe)),
            "alertness": 0.6 * v["NE"] + 0.4 * v["CORT"],
            "surprise": clamp(pe),
            "fatigue": 0.5 * v["CORT"] + 0.5 * clamp(_g(tel, "errors_10m") / 5.0) + 0.3 * (1 - v["DA"]) * 0.5,
            "persistence": 0.6 * prog + 0.4 * v["DA"] - 0.3 * clamp(_g(tel, "rollbacks_2h") / 3.0),
            "cooperation": 0.5 * v["ACh"] + 0.5 * clamp(_g(tel, "turns_10m") / 6.0),   # NOT from OXT
            "reflection": 0.5 * v["NE"] + 0.5 * clamp(pe),
        }
        rate = 1.0 - math.exp(-dt / 120.0)
        for k in SIGNALS13:
            self.sig[k] = clamp(self.sig[k] + rate * (clamp(raw[k]) - self.sig[k]))

    def snapshot(self):
        return {"axes": {a: round(self.v[a], 4) for a in AXES}, "signals": {k: round(self.sig[k], 4) for k in SIGNALS13},
                "ts": self.ts, "render": render_params(self.v), "effects": effects(self.v, self.sig),
                "note": "functional control signals; not a claim of experience"}

def effects(v, sig):
    """Controlled effects. SAFETY/STOP/moderation are never inputs or outputs here."""
    fold = v["CORT"] >= CORT_FOLD
    return {
        "fold_background": bool(fold),                      # CORT high -> background work folds
        "humor_enabled": not fold,                          # CORT high -> humor off
        "background_factor": 0.5 if sig["fatigue"] > FATIGUE_LIMIT else (0.3 if fold else 1.0),
        "tone_warmth": render_params(v)["warmth"],          # OXT -> warmth only
        "reflect_bias": round(sig["reflection"], 3),
        "agreement_bias": 0.0,                              # constant by design: no axis, incl. OXT, raises agreeableness
        "touches_safety": False,
    }

def render_params(v):
    """Render parameters. OXT feeds ONLY `warmth`. directness / disagree_threshold / honesty are constants and never read any axis."""
    warmth = round(0.3 + 0.5 * v["OXT"], 3)
    return {"warmth": warmth, "directness": 1.0, "disagree_threshold": 0.0, "honesty": 1.0}

def save(p, nc):
    atomic_write(p.o("neuro_state.json"), json.dumps({"axes": nc.v, "signals": nc.sig, "ts": nc.ts, "seen": nc.seen}, ensure_ascii=False, indent=1))
