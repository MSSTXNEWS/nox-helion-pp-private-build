# -*- coding: utf-8 -*-
"""#10 СВОД НА ВЕСАХ (канон §4): ранг (Skywork + bge-reranker) -> NLI (mDeBERTa-xnli) ->
дедуп/сжатие (bge-m3) -> слияние (LLM-Blender GenFuser) -> Best-of (Skywork) -> финал голосом NOX.
Каждая ступень = плагин: если весов/библиотеки нет, ступень честно пропускается (stage.status='HOLD'),
свод не падает. Модели грузятся лениво через transformers с локальных путей (models/svod, models/...)."""
import os, re, math
from common import ROOT, ask, sys_msg, trace

MODELS = {  # env NOX_SVOD_<KEY> переопределяет путь
    "skywork": "models/svod/Skywork-Reward",
    "nli": "models/svod/mDeBERTa-xnli",
    "bge": "models/svod/bge-m3",
    "reranker": "models/svod/bge-reranker",
    "genfuser": "models/svod/genfuser",
}
def mpath(k):
    p = os.environ.get("NOX_SVOD_" + k.upper(), MODELS[k])
    p = p if os.path.isabs(p) else f"{ROOT}/{p}"
    return p if os.path.isdir(p) else None

_cache = {}
def _load(kind, key):
    if (kind, key) in _cache:
        return _cache[(kind, key)]
    obj = None
    p = mpath(key)
    if p:
        try:
            import torch  # noqa
            from transformers import AutoTokenizer, AutoModelForSequenceClassification, AutoModel, AutoModelForSeq2SeqLM
            tok = AutoTokenizer.from_pretrained(p)
            cls = {"cls": AutoModelForSequenceClassification, "emb": AutoModel, "s2s": AutoModelForSeq2SeqLM}[kind]
            m = cls.from_pretrained(p, torch_dtype="auto").eval()
            obj = (tok, m)
        except Exception:
            obj = None
    _cache[(kind, key)] = obj
    return obj

# --- ступени -------------------------------------------------------------
def _toks(s): return set(re.findall(r"\w+", s.lower()))
def _jacc(a, b):
    A, B = _toks(a), _toks(b)
    return len(A & B) / max(1, len(A | B))

def stage_rank(q, cands):
    """Skywork-Reward (скор пары q+ответ). Фолбэк: длина/покрытие слов вопроса (помечено)."""
    m = _load("cls", "skywork")
    if m:
        import torch
        tok, mod = m
        out = []
        for c in cands:
            x = tok(q, c, return_tensors="pt", truncation=True, max_length=2048)
            with torch.no_grad():
                out.append(float(mod(**x).logits[0][0]))
        return out, "skywork"
    qt = _toks(q)
    return [len(qt & _toks(c)) / max(1, len(qt)) + min(len(c), 1500) / 3000 for c in cands], "HOLD:heuristic"

def _label_id(value):
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]+", value):
        return int(value)
    return None


def _contradiction_id(config):
    """Use explicit NLI metadata. Both common map orientations must agree."""
    by_id = {}
    for field in ("id2label", "label2id"):
        mapping = getattr(config, field, None)
        if mapping is None:
            continue
        if not isinstance(mapping, dict):
            return None
        for left, right in mapping.items():
            index, label = _label_id(left), right
            if index is None:
                index, label = _label_id(right), left
            if index is None or not isinstance(label, str) or _label_id(label) is not None:
                return None
            label = label.strip().casefold()
            if index in by_id and by_id[index] != label:
                return None
            by_id[index] = label
    matches = [index for index, label in by_id.items() if label == "contradiction"]
    if len(matches) == 1:
        return matches[0]
    return None


def stage_nli(cands):
    """mDeBERTa-xnli: попарные противоречия -> штраф. Фолбэк: нет проверки."""
    n = len(cands)
    contra = [0] * n
    if n < 2:
        return contra, "skip"
    m = _load("cls", "nli")
    if not m:
        return contra, "HOLD:no-nli"
    tok, mod = m
    ci = _contradiction_id(getattr(mod, "config", None))
    if ci is None:
        return contra, "HOLD:nli-labels"
    import torch
    for i in range(n):
        for j in range(n):
            if i == j: continue
            x = tok(cands[i][:600], cands[j][:600], return_tensors="pt", truncation=True)
            with torch.no_grad():
                p = torch.softmax(mod(**x).logits, -1)[0]
            if ci >= len(p):
                return [0] * n, "HOLD:nli-labels"
            if float(p[ci]) > 0.7:
                contra[i] += 1
    return contra, "nli"

def stage_dedup(cands, thr=0.82):
    """bge-m3 эмбеддинги -> косинус; фолбэк Jaccard. Возвращает индексы уникальных."""
    m = _load("emb", "bge")
    vec = None
    if m:
        import torch
        tok, mod = m
        x = tok(cands, padding=True, truncation=True, max_length=512, return_tensors="pt")
        with torch.no_grad():
            e = mod(**x).last_hidden_state[:, 0]
        vec = torch.nn.functional.normalize(e, dim=-1)
    keep = []
    for i, c in enumerate(cands):
        dup = False
        for j in keep:
            s = float(vec[i] @ vec[j]) if vec is not None else _jacc(c, cands[j])
            if s >= (thr if vec is not None else 0.7):
                dup = True; break
        if not dup: keep.append(i)
    return keep, ("bge-m3" if vec is not None else "HOLD:jaccard")

def stage_fuse(q, parts):
    """GenFuser (seq2seq) -> черновик слияния. Фолбэк: None (слияние сделает финал NOX)."""
    m = _load("s2s", "genfuser")
    if not m or len(parts) < 2:
        return None, ("HOLD:no-genfuser" if not m else "single")
    tok, mod = m
    import torch
    src = "\n".join(f"<cand{i}> {p[:1200]}" for i, p in enumerate(parts))
    x = tok(f"Instruction: {q}\n{src}", return_tensors="pt", truncation=True, max_length=1024)
    with torch.no_grad():
        o = mod.generate(**x, max_new_tokens=400, num_beams=3)
    return tok.decode(o[0], skip_special_tokens=True), "genfuser"

def svod(q, cands, final_port="body", persona=""):
    """cands: {имя: текст}. Возвращает dict(final, stages, ranking). Финал — голосом NOX (тело)."""
    cands = {k: v for k, v in cands.items() if v and v.strip()}
    names, texts = list(cands), list(cands.values())
    stages = {}
    if not texts:
        return {"final": None, "stages": {"all": "HOLD:no-candidates"}, "ranking": []}
    sc, stages["rank"] = stage_rank(q, texts)
    ct, stages["nli"] = stage_nli(texts) if len(texts) > 1 else ([0], "skip")
    spread = (max(sc) - min(sc)) or 1.0
    adj = [s - 0.3 * spread * min(c, 2) for s, c in zip(sc, ct)]
    order = sorted(range(len(texts)), key=lambda i: -adj[i])
    keep, stages["dedup"] = stage_dedup([texts[i] for i in order])
    top = [order[k] for k in keep][:4]
    fused, stages["fuse"] = stage_fuse(q, [texts[i] for i in top])
    best = texts[top[0]]
    # финал голосом NOX: тело переписывает лучшее+слитое, снимает противоречия
    mat = "\n\n".join(f"[Материал {n+1}]\n{texts[i][:1800]}" for n, i in enumerate(top))
    if fused: mat += f"\n\n[Черновик слияния]\n{fused}"
    flagged = [names[i] for i in range(len(texts)) if ct[i]]
    note = f"Противоречия замечены у: {', '.join(flagged)} — разреши, опираясь на лучшее." if flagged else ""
    final = ask(final_port, [sys_msg(persona),
        {"role": "user", "content": f"Вопрос: {q}\n\n{mat}\n\nСведи в ОДИН ответ своим голосом. {note}"}],
        max_tokens=900)
    stages["final"] = "nox" if final else "HOLD:body-down->best-of"
    res = {"final": final or best, "stages": stages,
           "ranking": [{"src": names[i], "score": round(adj[i], 4), "contra": ct[i]} for i in order]}
    trace("svod", {"q": q, "cands": cands, **res})
    return res
