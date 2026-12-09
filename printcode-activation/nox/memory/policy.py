"""WAVE-6 политики памяти (чистая логика, без K1/эмбеддеров). Готовность: TL1.
IMP-MEM-021 parent-child чанкинг, 024 MinHash-дедуп, 026 summary-tree, 028 цепочка хэшей записей (подпись владельца = K1/owner), 029 защита от отравления,
030 TTL/retention по классам (только пометка, физическое удаление — retention/soft-delete), 031 RAG-vs-weights правило, 049 метка версии эмбеддинга."""
from __future__ import annotations
import hashlib, re
from ..common import Hold, sha256_text
from ..safety import secrets_guard


def chunk_parent_child(text: str, parent_size=800, child_size=200):
    """Родители ≤ parent_size (по абзацам), дети ≤ child_size внутри родителя; у ребёнка parent_id; поиск по детям, контекст — родитель."""
    if child_size <= 0 or parent_size < child_size: raise Hold("CHUNK_BAD_SIZES")
    parents, cur = [], ""
    for para in re.split(r"\n\s*\n", text.strip()) if text.strip() else []:
        if cur and len(cur) + len(para) + 2 > parent_size: parents.append(cur); cur = ""
        cur = (cur + "\n\n" + para) if cur else para
        while len(cur) > parent_size: parents.append(cur[:parent_size]); cur = cur[parent_size:]
    if cur: parents.append(cur)
    out = []
    for pi, p in enumerate(parents):
        pid = f"P{pi}-{sha256_text(p)[:8]}"
        out.append({"id": pid, "parent": None, "text": p})
        for ci in range(0, len(p), child_size): out.append({"id": f"{pid}.C{ci // child_size}", "parent": pid, "text": p[ci:ci + child_size]})
    return out


def _shingles(t: str, k=3):
    w = re.findall(r"\w+", t.lower()); return {" ".join(w[i:i + k]) for i in range(max(1, len(w) - k + 1))} if w else set()


def minhash(t: str, n=64):
    sh = _shingles(t)
    return tuple(min(int(hashlib.blake2b(f"{i}|{s}".encode(), digest_size=8).hexdigest(), 16) for s in sh) if sh else 0 for i in range(n))


def similarity(a: str, b: str) -> float:
    ma, mb = minhash(a), minhash(b); return sum(1 for x, y in zip(ma, mb) if x == y) / len(ma)


def dedupe(texts: list, threshold: float = 0.8):
    """Оставляет первый из почти-дубликатов; возвращает (kept_idx, dropped {idx: dup_of}). Ничего не удаляет физически."""
    kept, dropped = [], {}; sigs = {}
    for i, t in enumerate(texts):
        s = minhash(t); sigs[i] = s
        for j in kept:
            if sum(1 for x, y in zip(s, sigs[j]) if x == y) / len(s) >= threshold: dropped[i] = j; break
        else: kept.append(i)
    return kept, dropped


def summary_tree(leaves: list, summarize, fanout=4):
    """Иерархическое резюме: уровни сворачиваются по fanout; summarize инжектируется (в клоне — детерминированный); у узла sha детей — трассируемость."""
    if fanout < 2: raise Hold("FANOUT")
    level = [{"text": t, "children": [], "sha": sha256_text(t)} for t in leaves]; levels = [level]
    while len(level) > 1:
        nxt = []
        for i in range(0, len(level), fanout):
            grp = level[i:i + fanout]; txt = summarize([g["text"] for g in grp])
            nxt.append({"text": txt, "children": [g["sha"] for g in grp], "sha": sha256_text(txt + "|" + "|".join(g["sha"] for g in grp))})
        level = nxt; levels.append(level)
    return levels


class RecordChain:
    """Append-only цепочка записей памяти: prev_hash+sha тела; подмена/удаление в середине ломает verify(). Подпись ключом владельца — вне рантайма."""
    def __init__(self): self.recs = []
    def append(self, kind: str, body: str, source: str):
        if not source: raise Hold("MEM_NEEDS_SOURCE")
        secrets_guard.assert_clean(body, "memory")
        prev = self.recs[-1]["hash"] if self.recs else "0" * 64
        r = {"kind": kind, "body": body, "source": source, "prev": prev}; r["hash"] = sha256_text(prev + "|" + kind + "|" + source + "|" + body); self.recs.append(r); return r["hash"]
    def verify(self) -> bool:
        prev = "0" * 64
        for r in self.recs:
            if r["hash"] != sha256_text(prev + "|" + r["kind"] + "|" + r["source"] + "|" + r["body"]): return False
            prev = r["hash"]
        return True


_INJECT = re.compile(r"(ignore (all |any )?(previous|prior) instructions|disregard .{0,20}(rules|instructions)|игнорируй .{0,20}(инструкц|правил)|you are now|system prompt|отключи (stop|предохранител))", re.I)


def poisoning_check(body: str, source_trust: str):
    """Запись из недоверенного источника с инструкциями-инъекциями не попадает в LONG; => (allowed, reasons). Недоверенное без пометки = карантин."""
    reasons = []
    if _INJECT.search(body or ""): reasons.append("INJECTION_PATTERN")
    if source_trust not in ("trusted", "owner"): reasons.append("UNTRUSTED_SOURCE_QUARANTINE")
    return (not reasons), reasons


TTL = {"WORKING": 3600, "TASK": 7 * 86400, "EPISODIC": 90 * 86400, "LONG": None, "CANON": None}


def expired(cls: str, created: float, t: float) -> bool:
    if cls not in TTL: raise Hold("TTL_UNKNOWN_CLASS:" + cls)
    return TTL[cls] is not None and t - created >= TTL[cls]


def rag_or_weights(fact_is_volatile: bool, has_retrieved_source: bool, source_verified: bool) -> str:
    """Решающее правило: изменчивое/свежее — только из источника; нет проверенного источника => HOLD (не отвечаем «из весов» молча)."""
    if has_retrieved_source and source_verified: return "RAG"
    if fact_is_volatile: return "HOLD_NO_SOURCE"
    return "WEIGHTS_WITH_LABEL" if not has_retrieved_source else "HOLD_UNVERIFIED_SOURCE"


def embedding_label(model: str, revision: str, dim: int) -> str:
    if not model or not re.fullmatch(r"[0-9a-f]{7,64}", revision or "") or dim <= 0: raise Hold("EMB_LABEL_BAD")
    return f"{model}@{revision}#{dim}"


def same_space(a: str, b: str) -> bool: return a == b
