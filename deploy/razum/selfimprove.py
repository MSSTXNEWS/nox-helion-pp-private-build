# -*- coding: utf-8 -*-
"""Самоулучшение (ИНФРА, обучение НЕ включается). stdlib.
 state/distill/            дистилляты сна (M3/M5/M6) -> memory_m7.jsonl
 state/train_corpus/       DPO 👍/👎: dpo_feedback.jsonl {prompt, chosen, rejected, vote, src}
 MANIFEST.json в обеих     sha256 каждого файла + число строк (канон: ничего без sha)
Применение/тренировка — ТОЛЬКО под state/TRAIN_OK. Этот модуль его НЕ создаёт; absorb() без него -> GATED."""
import hashlib, json, os, time
from common import STATE, trace
DIRS = (STATE + "/distill", STATE + "/train_corpus")
GATE = STATE + "/TRAIN_OK"

def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def manifest(d):
    """Пишет d/MANIFEST.json (sha256, байты, строки по каждому файлу, кроме самого манифеста)."""
    os.makedirs(d, exist_ok=True)
    files = {}
    for fn in sorted(os.listdir(d)):
        p = os.path.join(d, fn)
        if fn == "MANIFEST.json" or not os.path.isfile(p): continue
        files[fn] = {"sha256": _sha(p), "bytes": os.path.getsize(p), "lines": sum(1 for _ in open(p, "rb"))}
    m = {"ts": time.time(), "files": files}
    json.dump(m, open(d + "/MANIFEST.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return m

def manifest_all():
    return {d: manifest(d) for d in DIRS}

def feedback(prompt, answer, vote, better=None, src="web"):
    """vote: 1/up/👍 или -1/down/👎. 👍: chosen=answer. 👎: rejected=answer (chosen=better если дан, иначе пара неполная -> pending)."""
    v = 1 if str(vote).lower() in ("1", "up", "+1", "like", "👍") else -1 if str(vote).lower() in ("-1", "down", "dislike", "👎") else 0
    if not v or not (prompt and answer): return {"ok": False, "why": "нужны prompt, answer, vote=±1"}
    rec = {"ts": time.time(), "prompt": prompt, "vote": v, "src": src,
           "chosen": answer if v > 0 else better, "rejected": None if v > 0 else answer}
    rec["complete"] = bool(rec["chosen"] and rec["rejected"])
    d = STATE + "/train_corpus"; os.makedirs(d, exist_ok=True)
    with open(d + "/dpo_feedback.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    manifest(d); trace("feedback", {"vote": v})
    return {"ok": True, "complete": rec["complete"]}

def absorb():
    """Ночное поглощение/применение. Без state/TRAIN_OK -> GATED (ничего не запускается). С ним — только отчёт 'открыто':
    сам запуск обучения делает deploy/night_absorb.py/конвейер владельца, не этот модуль."""
    man = manifest_all()
    if not os.path.exists(GATE):
        return {"status": "GATED", "why": "нет state/TRAIN_OK", "manifest": {k: len(v["files"]) for k, v in man.items()}}
    return {"status": "GATE_OPEN", "note": "запуск — night_absorb.py/конвейер; здесь не стартуем", "manifest": {k: len(v["files"]) for k, v in man.items()}}
