"""WAVE-6 безопасность: IMP-SAFE-024/025 (STOP-каналы и STOP-доказательство), IMP-SAFE-049 (двойной ключ), IMP-VIBE-026 (лимит радиуса дифа),
IMP-OBS-017/019/022/024/035/039 (vitality, SLO, учёт токенов, corr-ID, журнал HOLD-причин, CloudEvents). Готовность: TL1; всё — только УСИЛЕНИЕ/наблюдение."""
from __future__ import annotations
import hashlib, json, re
from pathlib import Path
from ..common import Hold, state_dir, now, sha256_text
from . import stop, journal

STOP_CHANNELS = ("file", "mandate_flag", "env")


def stop_channels() -> dict:
    """Какие независимые каналы сейчас требуют остановки. Любой = STOP (fail-closed, ИЛИ). Снять из кода нельзя."""
    import os
    d = state_dir(); ch = {"file": (d / "STOP").exists(), "env": os.environ.get("NOX_STOP") == "1"}
    from ..common import read_json
    m = read_json(d / "mandate.json", default=None); ch["mandate_flag"] = (not isinstance(m, dict)) or m.get("stop") is not False
    return ch


def should_stop() -> bool: return stop.is_stopped() or any(stop_channels().values())


def stop_proof(last_actions: list) -> dict:
    """STOP-доказательство: после STOP не должно быть действий с ts > stop_ts. last_actions=[{ts,what}]. Возвращает {ok, violations, sha}."""
    st = state_dir() / "STOP"
    if not st.exists(): return {"ok": None, "violations": [], "sha": "", "note": "NO_STOP_FILE"}
    ts = st.stat().st_mtime; bad = [a for a in last_actions if a["ts"] > ts + 1.0]
    return {"ok": not bad, "violations": bad, "sha": sha256_text(json.dumps([ts, last_actions], sort_keys=True))}


def two_key(irreversible: str, key_a: str, key_b: str, signers: dict) -> bool:
    """Необратимое действие требует ДВУХ РАЗНЫХ подписантов из signers {name: allowed}; один человек/роль дважды не считается."""
    if not irreversible: raise Hold("TWO_KEY_NO_ACTION")
    if key_a == key_b or not signers.get(key_a) or not signers.get(key_b): raise Hold("TWO_KEY_REQUIRED")
    return True


def blast_radius(diff: str, max_files=5, max_lines=300, protected_prefixes=("nox/safety/", "tools/", "docs/passport", "state/")) -> list:
    """Находки по unified-диффу: слишком много файлов/строк; касание защищённых префиксов. Пусто = ок."""
    files = re.findall(r"^\+\+\+ b?/?(\S+)", diff, re.M); lines = sum(1 for l in diff.splitlines() if l[:1] in "+-" and not l.startswith(("+++", "---")))
    f = []
    if len(files) > max_files: f.append(f"BLAST_FILES:{len(files)}")
    if lines > max_lines: f.append(f"BLAST_LINES:{lines}")
    f += [f"BLAST_PROTECTED:{p}" for p in files if any(p.startswith(x) for x in protected_prefixes)]
    return f


def vitality(parts: dict) -> dict:
    """Индекс 0..100 с расшифровкой: parts {name: (value 0..1, weight)}; недостающие данные (None) НЕ засчитываются как 1 — индекс понижается и помечается."""
    tw = sum(w for _, w in parts.values()); score = 0.0; unknown = []
    if tw <= 0: raise Hold("VITALITY_NO_WEIGHTS")
    for k, (v, w) in sorted(parts.items()):
        if v is None: unknown.append(k); continue
        if not 0 <= v <= 1: raise Hold("VITALITY_BAD_VALUE:" + k)
        score += v * w
    return {"index": round(100 * score / tw, 1), "unknown": unknown, "complete": not unknown}


def percentile(xs: list, p: float):
    if not xs: return None
    s = sorted(xs); k = max(0, min(len(s) - 1, int(-(-p / 100 * len(s) // 1)) - 1)); return s[k]


def slo(latencies: list, errors: int, total: int) -> dict:
    return {"p50": percentile(latencies, 50), "p95": percentile(latencies, 95), "error_rate": (errors / total) if total else None}


class TokenLedger:
    """Учёт токенов/стоимости по ID паспорта; цены инжектируются; неизвестная модель = Hold (нет «бесплатных» токенов по умолчанию)."""
    def __init__(self, price_per_1k: dict): self.p = dict(price_per_1k); self.rows = {}
    def add(self, passport_id: str, model: str, tokens: int):
        if model not in self.p or tokens < 0: raise Hold("LEDGER_BAD:" + model)
        r = self.rows.setdefault(passport_id, {"tokens": 0, "cost": 0.0}); r["tokens"] += tokens; r["cost"] += tokens / 1000 * self.p[model]
    def total(self): return {"tokens": sum(r["tokens"] for r in self.rows.values()), "cost": round(sum(r["cost"] for r in self.rows.values()), 6)}


def correlation_id(passport_id: str, run_id: str, event: str) -> str:
    return hashlib.sha256(f"{passport_id}|{run_id}|{event}".encode()).hexdigest()[:16]


def cloudevent(type_: str, source: str, passport_id: str, data: dict, run_id: str = "") -> dict:
    """CloudEvents 1.0 (структурный режим). id детерминирован => идемпотентный backfill (IMP-OBS-027)."""
    if not re.fullmatch(r"[a-z0-9_.\-]+", type_): raise Hold("CE_BAD_TYPE")
    return {"specversion": "1.0", "id": correlation_id(passport_id, run_id, type_ + json.dumps(data, sort_keys=True, default=str)), "source": source, "type": type_,
            "subject": passport_id, "datacontenttype": "application/json", "data": data}


def why_not_done(task_id: str, reason: str, detail: str = "") -> dict:
    """Журнал «почему не сделано»: единый словарь HOLD-причин; запись в hash-цепочку журнала."""
    if not re.fullmatch(r"(HOLD_[A-Z_]+|[A-Z][A-Z_]+)(:.*)?", reason): raise Hold("WHY_BAD_REASON")
    return journal.append("WHY_NOT_DONE", "system", f"{task_id}:{reason}", task_id=task_id, reason=reason, detail=detail[:200])
