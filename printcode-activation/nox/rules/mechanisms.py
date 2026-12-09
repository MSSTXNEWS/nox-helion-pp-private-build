"""WAVE-5: CAN-MECH — механики «как кнопки» как модули. Готовность: TL1 (клон; живые данные K1 — TODO).

SoftDeleteManifest (MECH-023/RULE-208) · HoldoutSplit (MECH-012/146) · semantic_diff (MECH-011) · ContentStore (MECH-203) · BlockerRegistry (MECH-207) ·
acceptance/maturity ladders (MECH-208) · ProvenanceDedup (MECH-123) · FactHypothesis (MECH-125) · RevocableCache (MECH-126) · RetrievalStats (MECH-127/128) ·
metamorphic (MECH-142) · two_counterarguments (MECH-143) · brier (MECH-148) · ToolRegistry (MECH-161/163/166) · source_vs_native (MECH-160).
"""
from __future__ import annotations
import ast, hashlib, json, os, shutil, time
from pathlib import Path
from typing import Callable, Optional
from ..common import Hold, sha256_text, now, atomic_write_json, read_json
from ..safety import secrets_guard


class SoftDeleteManifest:
    """«Удаление» = перенос в .trash + запись sha в журнал-манифест; restore сверяет sha. Физического удаления нет."""
    def __init__(self, root: Path):
        self.root = Path(root).resolve(); self.trash = self.root / ".trash"; self.trash.mkdir(parents=True, exist_ok=True); self.log = self.trash / "manifest.jsonl"
    def _inside(self, rel: str) -> Path:
        p = (self.root / rel).resolve()
        if self.root not in p.parents or self.trash in p.parents: raise Hold("SOFTDELETE_PATH")
        return p
    def delete(self, rel: str, reason: str) -> dict:
        p = self._inside(rel)
        if not p.is_file(): raise Hold("SOFTDELETE_NOT_FILE")
        sha = hashlib.sha256(p.read_bytes()).hexdigest(); dest = self.trash / f"{sha[:16]}_{p.name}"
        shutil.move(str(p), dest); rec = {"ts": now(), "rel": rel, "sha": sha, "trash": dest.name, "reason": reason[:200], "op": "delete"}
        with self.log.open("a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec
    def restore(self, rel: str) -> dict:
        recs = [json.loads(l) for l in self.log.read_text(encoding="utf-8").splitlines() if l.strip()] if self.log.exists() else []
        last = next((r for r in reversed(recs) if r["rel"] == rel and r["op"] == "delete"), None)
        if last is None: raise Hold("SOFTDELETE_NO_RECORD")
        src = self.trash / last["trash"]
        if not src.is_file() or hashlib.sha256(src.read_bytes()).hexdigest() != last["sha"]: raise Hold("SOFTDELETE_SHA_MISMATCH")
        dst = self._inside(rel)
        if dst.exists(): raise Hold("SOFTDELETE_TARGET_EXISTS")
        dst.parent.mkdir(parents=True, exist_ok=True); shutil.move(str(src), dst)
        with self.log.open("a", encoding="utf-8") as f: f.write(json.dumps({"ts": now(), "rel": rel, "sha": last["sha"], "op": "restore"}) + "\n")
        return {"rel": rel, "sha": last["sha"]}


class HoldoutSplit:
    """Закрытый holdout: детерминированное деление по хешу ID; обучение/подсказки не видят holdout; check_leak ловит попадание."""
    def __init__(self, salt: str, pct: int = 20):
        if not 1 <= pct <= 50: raise Hold("HOLDOUT_PCT")
        self.salt, self.pct = salt, pct
    def is_holdout(self, item_id: str) -> bool:
        return int(hashlib.sha256((self.salt + item_id).encode()).hexdigest()[:8], 16) % 100 < self.pct
    def check_leak(self, train_ids: list, train_texts: list = (), holdout_texts: list = ()) -> list:
        bad = [f"ID_LEAK:{i}" for i in train_ids if self.is_holdout(i)]
        ho = {sha256_text(t.strip().lower()) for t in holdout_texts}
        return bad + [f"TEXT_LEAK:{i}" for i, t in enumerate(train_texts) if sha256_text(t.strip().lower()) in ho]


def semantic_diff(old_src: str, new_src: str) -> dict:
    """MECH-011: семантический diff уровня определений (ast.dump без позиций): added/removed/changed функции и классы; пробелы/комментарии не считаются."""
    def defs(s):
        t = ast.parse(s); return {n.name: ast.dump(n, include_attributes=False) for n in t.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    a, b = defs(old_src), defs(new_src)
    return {"added": sorted(set(b) - set(a)), "removed": sorted(set(a) - set(b)), "changed": sorted(k for k in set(a) & set(b) if a[k] != b[k])}


class ContentStore:
    """MECH-203: content-addressed store по object_ref = sha256; запись идемпотентна, чтение проверяет хеш; секреты не принимаются."""
    def __init__(self, root: Path): self.root = Path(root); self.root.mkdir(parents=True, exist_ok=True)
    def put(self, data: str) -> str:
        secrets_guard.assert_clean(data, "content_store"); ref = sha256_text(data); p = self.root / ref[:2] / ref
        if not p.exists(): p.parent.mkdir(exist_ok=True); p.write_text(data, encoding="utf-8")
        return ref
    def get(self, ref: str) -> str:
        if not (len(ref) == 64 and all(c in "0123456789abcdef" for c in ref)): raise Hold("OBJECT_REF_INVALID")
        p = self.root / ref[:2] / ref
        if not p.exists(): raise Hold("OBJECT_NOT_FOUND")
        d = p.read_text(encoding="utf-8")
        if sha256_text(d) != ref: raise Hold("OBJECT_CORRUPT")
        return d


class BlockerRegistry:
    """MECH-207: реестр блокеров/GAP с owner, depends_on, due, effort, value + DAG (цикл = Hold); ready() — только с закрытыми зависимостями."""
    FIELDS = ("owner", "due", "effort", "value")
    def __init__(self): self.items: dict = {}
    def add(self, bid: str, **kw) -> None:
        miss = [f for f in self.FIELDS if kw.get(f) in (None, "")]
        if miss: raise Hold("BLOCKER_FIELDS:" + ",".join(miss))
        self.items[bid] = {"deps": list(kw.pop("depends_on", [])), "done": False, **kw}; self._acyclic()
    def _acyclic(self) -> None:
        st = {}
        def v(n):
            if st.get(n) == 1: raise Hold("BLOCKER_CYCLE:" + n)
            if st.get(n) == 2: return
            st[n] = 1; [v(d) for d in self.items.get(n, {}).get("deps", []) if d in self.items]; st[n] = 2
        for n in list(self.items): v(n)
    def close(self, bid: str) -> None: self.items[bid]["done"] = True
    def ready(self) -> list:
        r = [(k, i) for k, i in self.items.items() if not i["done"] and all(self.items.get(d, {}).get("done") for d in i["deps"])]
        return [k for k, i in sorted(r, key=lambda kv: (-kv[1]["value"] / max(kv[1]["effort"], 1e-9), kv[0]))]


ACCEPTANCE = ("L1", "L2", "L3", "L4"); MATURITY = ("L0", "L1", "L2", "L3", "L4", "L5", "L6")
def ladder_step(current: str, target: str, ladder: tuple) -> bool:
    """MECH-208: подъём по лестнице приёмки/зрелости только на одну ступень вверх; прыжки и неизвестные ступени запрещены."""
    if current not in ladder or target not in ladder: raise Hold("LADDER_UNKNOWN")
    return ladder.index(target) <= ladder.index(current) + 1


class ProvenanceDedup:
    """MECH-123: дедуп по происхождению: одинаковый текст из РАЗНЫХ источников = одно утверждение с несколькими источниками (не два голоса)."""
    def __init__(self): self.by: dict = {}
    def add(self, text: str, source: str) -> int:
        self.by.setdefault(sha256_text(" ".join(text.lower().split())), set()).add(source); return len(self.by)
    def independent_sources(self, text: str) -> int:
        return len(self.by.get(sha256_text(" ".join(text.lower().split())), ()))


class FactHypothesis:
    """MECH-125: разделение факта и гипотезы: гипотеза не становится фактом без источника и проверки."""
    def __init__(self): self.items: dict = {}
    def add(self, key: str, text: str, kind: str = "hypothesis", source: str = "") -> None:
        if kind == "fact" and not source: raise Hold("FACT_NEEDS_SOURCE")
        self.items[key] = {"text": text, "kind": kind, "source": source}
    def promote(self, key: str, source: str, verified: Optional[bool]) -> None:
        if verified is not True or not source: raise Hold("PROMOTE_NEEDS_VERIFICATION")
        self.items[key].update(kind="fact", source=source)


class RevocableCache:
    """MECH-126: инвалидирование кэша при отзыве источника: запись, зависящая от отозванного источника, исчезает немедленно."""
    def __init__(self): self.d: dict = {}
    def put(self, key: str, value, sources: list) -> None: self.d[key] = (value, set(sources))
    def get(self, key: str): return self.d.get(key, (None,))[0]
    def revoke(self, source: str) -> int:
        dead = [k for k, (_, s) in self.d.items() if source in s]
        for k in dead: del self.d[k]
        return len(dead)


class RetrievalStats:
    """MECH-127/128: полезность извлечения и карта неуспехов: какие запросы не нашли ничего / не помогли."""
    def __init__(self): self.q: dict = {}
    def record(self, query: str, hits: int, useful: Optional[bool]) -> None:
        s = self.q.setdefault(query, {"n": 0, "empty": 0, "useful": 0, "rated": 0}); s["n"] += 1; s["empty"] += hits == 0
        if useful is not None: s["rated"] += 1; s["useful"] += bool(useful)
    def failure_map(self, min_n: int = 2) -> list: return sorted(q for q, s in self.q.items() if s["n"] >= min_n and (s["empty"] / s["n"] > 0.5 or (s["rated"] and s["useful"] / s["rated"] < 0.5)))
    def utility(self, query: str) -> Optional[float]:
        s = self.q.get(query); return None if not s or not s["rated"] else s["useful"] / s["rated"]


def metamorphic_check(fn: Callable, base_input, transforms: list) -> list:
    """MECH-142: метаморфные тесты: transforms [(имя, преобразование входа, ожидаемое преобразование выхода)]; расхождение = нарушение."""
    out, bad = fn(base_input), []
    for name, tin, tout in transforms:
        try:
            if fn(tin(base_input)) != tout(out): bad.append("MR_VIOLATED:" + name)
        except Exception as e: bad.append(f"MR_ERROR:{name}:{type(e).__name__}")
    return bad


def two_counterarguments(args: list) -> bool:
    """MECH-143: два НЕЗАВИСИМЫХ контраргумента: от разных авторов и с разным текстом."""
    ok = {(a.get("author"), sha256_text(a.get("text", "").lower())) for a in args if a.get("author") and a.get("text")}
    return len({a for a, _ in ok}) >= 2 and len({t for _, t in ok}) >= 2


def brier(preds: list) -> Optional[float]:
    """MECH-148: калибровка самостоятельных прогнозов: Brier score по (p, исход 0/1); нет данных = None."""
    return None if not preds else sum((p - o) ** 2 for p, o in preds) / len(preds)


def source_vs_native(rec: dict) -> str:
    """MECH-160: SOURCE и NATIVE раздельно: код есть (source) != доказано на хосте (native)."""
    return "NATIVE" if rec.get("native_receipt") else ("SOURCE_ONLY" if rec.get("source_sha") else "UNKNOWN")


class ToolRegistry:
    """MECH-161/163/166: инструменты как capabilities: схема + права; вызов вне схемы/прав = Hold; fallback только на заранее объявленный контракт."""
    def __init__(self): self.t: dict = {}
    def register(self, name: str, schema: dict, rights: set, fallback: Optional[str] = None) -> None:
        if not schema or not isinstance(rights, set): raise Hold("TOOL_CONTRACT_INVALID")
        self.t[name] = {"schema": schema, "rights": rights, "fallback": fallback}
    def check_call(self, name: str, args: dict, caller_rights: set) -> None:
        t = self.t.get(name)
        if t is None: raise Hold("TOOL_UNKNOWN")
        if not t["rights"] <= caller_rights: raise Hold("TOOL_RIGHTS")
        if set(args) - set(t["schema"]) or any(k not in args for k, v in t["schema"].items() if v.get("required")): raise Hold("TOOL_ARGS")
        for k, v in args.items():
            if not isinstance(v, {"str": str, "int": int, "bool": bool, "float": (int, float)}[t["schema"][k]["type"]]): raise Hold("TOOL_ARG_TYPE:" + k)
    def fallback_for(self, name: str) -> str:
        fb = self.t.get(name, {}).get("fallback")
        if not fb or fb not in self.t: raise Hold("NO_CONTRACT_FALLBACK")
        return fb

MECH_CARRIERS = {
 "MECH-CAN-MECH-011": "nox/rules/mechanisms.py::semantic_diff", "MECH-CAN-MECH-012": "nox/rules/mechanisms.py::HoldoutSplit", "MECH-CAN-MECH-023": "nox/rules/mechanisms.py::SoftDeleteManifest",
 "MECH-CAN-MECH-029": "nox/safety/journal.py", "MECH-CAN-MECH-203": "nox/rules/mechanisms.py::ContentStore", "MECH-CAN-MECH-207": "nox/rules/mechanisms.py::BlockerRegistry",
 "MECH-CAN-MECH-208": "nox/rules/mechanisms.py::ladder_step", "MECH-CAN-MECH-123": "nox/rules/mechanisms.py::ProvenanceDedup", "MECH-CAN-MECH-125": "nox/rules/mechanisms.py::FactHypothesis",
 "MECH-CAN-MECH-126": "nox/rules/mechanisms.py::RevocableCache", "MECH-CAN-MECH-127": "nox/rules/mechanisms.py::RetrievalStats", "MECH-CAN-MECH-128": "nox/rules/mechanisms.py::RetrievalStats",
 "MECH-CAN-MECH-142": "nox/rules/mechanisms.py::metamorphic_check", "MECH-CAN-MECH-143": "nox/rules/mechanisms.py::two_counterarguments", "MECH-CAN-MECH-146": "nox/rules/mechanisms.py::HoldoutSplit",
 "MECH-CAN-MECH-148": "nox/rules/mechanisms.py::brier", "MECH-CAN-MECH-160": "nox/rules/mechanisms.py::source_vs_native", "MECH-CAN-MECH-161": "nox/rules/mechanisms.py::ToolRegistry",
 "MECH-CAN-MECH-163": "nox/rules/mechanisms.py::ToolRegistry", "MECH-CAN-MECH-166": "nox/rules/mechanisms.py::ToolRegistry", "MECH-CAN-MECH-153": "nox/rules/governance.py::fairness_ok",
 "MECH-CAN-MECH-155": "nox/rules/governance.py::GpuBroker",
}
