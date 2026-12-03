# -*- coding: utf-8 -*-
"""#10 СВОД НА ВЕСАХ (канон §4): ранг (Skywork + bge-reranker) -> NLI (mDeBERTa-xnli) ->
дедуп/сжатие (bge-m3) -> слияние (LLM-Blender GenFuser) -> Best-of (Skywork) -> финал голосом NOX.
Каждая ступень = плагин: если весов/библиотеки нет, ступень честно пропускается (stage.status='HOLD'),
свод не падает. Модели грузятся лениво через transformers с локальных путей (models/svod, models/...)."""
import os, re, math, json, time, urllib.request
from common import ROOT, ask, sys_msg, trace, topology

MODELS = {  # легаси-дефолты (последний фолбэк); env NOX_SVOD_<KEY> перекрывает. Основной путь — роль из topology.by_role
    "skywork": "models/svod/Skywork-Reward",
    "nli": "models/svod/mDeBERTa-xnli",
    "bge": "models/svod/bge-m3",
    "reranker": "models/svod/bge-reranker",
    "genfuser": "models/svod/genfuser",
}
STAGE_ROLE = {"skywork": "reward", "nli": "nli", "bge": "embed", "reranker": "reranker", "genfuser": "fuser"}
RETRY_S = 300   # неудачную загрузку пробуем снова через 5 мин (докачали/починили веса)
_used = {}      # key -> имя модели, реально отработавшей на последнем вызове

def _isdir(p):
    p = p if os.path.isabs(p) else f"{ROOT}/{p}"
    return p if os.path.isdir(p) else None

def _fmt(p):
    """'hf' (config + safetensors/bin: грузится transformers) | 'gguf' (нужен llama-server) | 'other'."""
    try:
        fs = [f.lower() for _, _, fn in os.walk(p) for f in fn]
    except Exception:
        return "other"
    if any(f.endswith((".safetensors", ".bin")) for f in fs) and "config.json" in fs:
        return "hf"
    return "gguf" if any(f.endswith(".gguf") for f in fs) else "other"

def candidates(key):
    """Кандидаты для ступени по РОЛИ (лучший первым): env -> topology.by_role[role].pool -> легаси svod_models -> MODELS.
    Появилась лучшая модель в model_map + на диске -> brain_boot кладёт её первой в pool -> ступень берёт её сама."""
    out, seen = [], set()
    def add(name, path, url=None, lid=None):
        p = _isdir(path) if path else None
        if (p or url) and (p or url) not in seen:
            seen.add(p or url); out.append({"name": name, "path": p, "live_url": url, "live_id": lid})
    e = os.environ.get("NOX_SVOD_" + key.upper())
    if e: add("env", e)
    t = topology()
    br = (t.get("by_role") or {}).get(STAGE_ROLE[key]) or {}
    for m in br.get("pool") or ([br] if br.get("name") else []):
        add(m["name"], m.get("path"), m.get("live_url") if m.get("live_id") else None, m.get("live_id"))
    sm = (t.get("svod_models") or {}).get(key) or {}
    if sm.get("status") == "up": add(sm.get("model") or "topology", sm.get("path"))
    add("legacy", MODELS[key])
    return out

def mpath(k):
    c = [x for x in candidates(k) if x["path"]]
    return c[0]["path"] if c else None

_cache = {}
def _load_path(kind, p):
    ent = _cache.get((kind, p))
    if ent and (ent[0] is not None or time.time() - ent[1] < RETRY_S):
        return ent[0]
    obj = None
    try:
        import torch  # noqa
        from transformers import AutoTokenizer, AutoModelForSequenceClassification, AutoModel, AutoModelForSeq2SeqLM, AutoModelForCausalLM
        tok = AutoTokenizer.from_pretrained(p)
        cls = {"cls": AutoModelForSequenceClassification, "emb": AutoModel, "s2s": AutoModelForSeq2SeqLM, "lm": AutoModelForCausalLM}[kind]
        obj = (tok, cls.from_pretrained(p, torch_dtype="auto").eval())
    except Exception:
        obj = None
    _cache[(kind, p)] = (obj, time.time())
    return obj

def _load(kind, key, want=None):
    """Первая рабочая модель роли среди кандидатов (HF-веса). gguf пропускаем (их обслуживает llama-server, см. _http_*). -> (tok, mod) | None"""
    for c in candidates(key):
        if not c["path"] or _fmt(c["path"]) != "hf":
            continue
        if want and not want(c["name"]):
            continue
        m = _load_path(kind, c["path"])
        if m:
            _used[key] = c["name"]; return m
    return None

def _http(url, path, payload, timeout=60):
    try:
        req = urllib.request.Request(url.rstrip("/") + path, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return None

def _http_embed(key, texts):
    """Живая embedding-модель роли (llama-server --embeddings / swap): POST /v1/embeddings. -> (vectors, name) | None"""
    for c in candidates(key):
        if c["live_url"] and c["live_id"]:
            j = _http(c["live_url"], "/v1/embeddings", {"model": c["live_id"], "input": texts})
            try:
                v = [d["embedding"] for d in sorted(j["data"], key=lambda d: d.get("index", 0))]
                if len(v) == len(texts): return v, c["name"]
            except Exception:
                pass
    return None

def _http_rerank(key, q, docs):
    """Живой reranker (llama-server --reranking): POST /v1/rerank. -> (scores, name) | None"""
    for c in candidates(key):
        if c["live_url"] and c["live_id"]:
            j = _http(c["live_url"], "/v1/rerank", {"model": c["live_id"], "query": q, "documents": docs})
            try:
                sc = [0.0] * len(docs)
                for r in j["results"]: sc[r["index"]] = float(r["relevance_score"])
                return sc, c["name"]
            except Exception:
                pass
    return None

# --- ступени -------------------------------------------------------------
def _toks(s): return set(re.findall(r"\w+", s.lower()))
def _jacc(a, b):
    A, B = _toks(a), _toks(b)
    return len(A & B) / max(1, len(A | B))

def _z(v):
    m = sum(v) / len(v); sd = (sum((x - m) ** 2 for x in v) / len(v)) ** 0.5 or 1.0
    return [(x - m) / sd for x in v]

def stage_rerank(q, cands):
    """Роль reranker (bge-reranker / qwen3-reranker — что лучшее в model_map и на диске/в swap). -> (scores|None, tag)."""
    r = _http_rerank("reranker", q, cands)
    if r: return r[0], "reranker:" + r[1]
    for want, kind in ((lambda n: "qwen3-rerank" not in n.lower(), "cls"), (lambda n: "qwen3-rerank" in n.lower(), "lm")):
        m = _load(kind, "reranker", want)
        if not m: continue
        import torch
        tok, mod = m
        out = []
        try:
            if kind == "cls":
                for c in cands:
                    x = tok(q, c, return_tensors="pt", truncation=True, max_length=1024)
                    with torch.no_grad(): out.append(float(mod(**x).logits.reshape(-1)[0]))
            else:   # Qwen3-Reranker: p(yes) vs p(no) на последнем токене
                yes, no = tok.convert_tokens_to_ids("yes"), tok.convert_tokens_to_ids("no")
                for c in cands:
                    p = ("<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. "
                         "Note that the answer can only be \"yes\" or \"no\".<|im_end|>\n<|im_start|>user\n<Instruct>: Given a question, judge if the document answers it\n"
                         f"<Query>: {q}\n<Document>: {c[:3000]}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n")
                    x = tok(p, return_tensors="pt", truncation=True, max_length=2048)
                    with torch.no_grad(): lg = mod(**x).logits[0, -1]
                    out.append(float(torch.log_softmax(lg[[no, yes]], -1)[1]))
            return out, "reranker:" + _used["reranker"]
        except Exception:
            continue
    return None, "HOLD:no-reranker-role"

def stage_rank(q, cands):
    """Роль reward (Skywork-Reward: v2-8b, иначе small) + роль reranker. z-нормализация и сумма. Нет ролей -> эвристика (помечено HOLD)."""
    parts, tags = [], []
    m = _load("cls", "skywork")
    if m:
        import torch
        tok, mod = m
        try:
            out = []
            for c in cands:
                x = tok(q, c, return_tensors="pt", truncation=True, max_length=2048)
                with torch.no_grad():
                    out.append(float(mod(**x).logits.reshape(-1)[0]))
            parts.append(out); tags.append("reward:" + _used["skywork"])
        except Exception:
            pass
    rr, rt = stage_rerank(q, cands)
    if rr is not None:
        parts.append(rr); tags.append(rt)
    if len(parts) == 1:
        return parts[0], tags[0]
    if parts:
        zs = [_z(p) for p in parts]
        return [sum(z[i] for z in zs) for i in range(len(cands))], "+".join(tags)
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
    """Count directional contradictions only when the complete NLI comparison succeeds."""
    n = len(cands)
    if n < 2:
        return [0] * n, "skip"
    m = _load("cls", "nli")
    if not m:
        return [0] * n, "HOLD:no-nli-role"

    tok, mod = m
    ci = _contradiction_id(getattr(mod, "config", None))
    if ci is None:
        return [0] * n, "HOLD:nli-labels"

    import torch
    contra = [0] * n
    try:
        with torch.no_grad():
            for i, left in enumerate(cands):
                for j, right in enumerate(cands):
                    if i == j:
                        continue
                    inputs = tok(left[:600], right[:600], return_tensors="pt", truncation=True)
                    probabilities = torch.softmax(mod(**inputs).logits, -1)[0]
                    if ci >= len(probabilities):
                        return [0] * n, "HOLD:nli-labels"
                    probability = float(probabilities[ci])
                    if not math.isfinite(probability):
                        return [0] * n, "HOLD:nli-inference"
                    if probability > 0.7:
                        contra[i] += 1
    except (AttributeError, IndexError, KeyError, RuntimeError, TypeError, ValueError, OverflowError):
        return [0] * n, "HOLD:nli-inference"
    return contra, "nli:" + _used.get("nli", "?")


def _embed(texts):
    """Роль embed: live (llama-server) -> HF-модель (bge-m3: CLS; qwen3-embedding: last-token). -> (vectors[list]|tensor, name) | None"""
    r = _http_embed("bge", texts)
    if r:
        import math as _m
        v = [[x / (_m.sqrt(sum(y * y for y in e)) or 1.0) for x in e] for e in r[0]]
        return v, r[1]
    m = _load("emb", "bge")
    if not m: return None
    import torch
    tok, mod = m
    try:
        x = tok(texts, padding=True, truncation=True, max_length=512, return_tensors="pt")
        with torch.no_grad():
            h = mod(**x).last_hidden_state
        if "qwen3" in _used["bge"].lower():
            if getattr(tok, "padding_side", "right") == "left":
                e = h[:, -1]
            else:
                e = h[torch.arange(h.shape[0]), x["attention_mask"].sum(1) - 1]
        else:
            e = h[:, 0]
        return torch.nn.functional.normalize(e, dim=-1).tolist(), _used["bge"]
    except Exception:
        return None

_NUMERAL = re.compile(r"\d")
_NEGATION = re.compile(
    r"\b(?:не|нет|ни|без|нельзя|никогда|no|ni|sin|nunca|jamás|not|never|without)\b|n['’]t\b",
    re.IGNORECASE,
)


def stage_dedup(cands, thr=0.82, protected=()):
    """Deduplicate similar answers while retaining distinct numerals and explicit negations."""
    em = _embed(cands)
    vec = em[0] if em else None
    has_number = [bool(_NUMERAL.search(text)) for text in cands]
    negated = [bool(_NEGATION.search(text)) for text in cands]
    keep = []
    for i, c in enumerate(cands):
        for j in keep:
            if c == cands[j]:
                break
            if i in protected or j in protected or has_number[i] or has_number[j] or negated[i] or negated[j]:
                continue
            similarity = sum(a * b for a, b in zip(vec[i], vec[j])) if vec is not None else _jacc(c, cands[j])
            if similarity >= (thr if vec is not None else 0.7):
                break
        else:
            keep.append(i)
    return keep, ("embed:" + em[1] if em else "HOLD:jaccard")


def stage_fuse(q, parts):
    """GenFuser (seq2seq) -> черновик слияния. Фолбэк: None (слияние сделает финал NOX)."""
    m = _load("s2s", "genfuser")
    if not m or len(parts) < 2:
        return None, ("HOLD:no-fuser-role" if not m else "single")
    tok, mod = m
    import torch
    src = "\n".join(f"<cand{i}> {p[:1200]}" for i, p in enumerate(parts))
    x = tok(f"Instruction: {q}\n{src}", return_tensors="pt", truncation=True, max_length=1024)
    with torch.no_grad():
        o = mod.generate(**x, max_new_tokens=400, num_beams=3)
    return tok.decode(o[0], skip_special_tokens=True), "fuser:" + _used.get("genfuser", "?")

def svod(q, cands, final_port="body", persona=""):
    """cands: {имя: текст}. Возвращает dict(final, stages, ranking). Финал — голосом NOX (тело)."""
    cands = {k: v for k, v in cands.items() if v and v.strip()}
    sources = {}
    for name, text in cands.items():
        sources.setdefault(text, []).append(name)
    texts = list(sources)
    stages = {}
    if not texts:
        return {"final": None, "stages": {"all": "HOLD:no-candidates"}, "ranking": []}
    sc, stages["rank"] = stage_rank(q, texts)
    ct, stages["nli"] = stage_nli(texts) if len(texts) > 1 else ([0], "skip")
    spread = (max(sc) - min(sc)) or 1.0
    adj = [s - 0.3 * spread * min(c, 2) for s, c in zip(sc, ct)]
    order = sorted(range(len(texts)), key=lambda i: -adj[i])
    protected = {position for position, i in enumerate(order) if ct[i]}
    keep, stages["dedup"] = stage_dedup([texts[i] for i in order], protected=protected)
    retained = [order[k] for k in keep]
    top = retained[:10]
    fused, stages["fuse"] = stage_fuse(q, [texts[i] for i in top[:4]])
    best = texts[top[0]]
    # Keep the normal ten-advisor limit and share the original four × 1800 character budget.
    per_material = min(1800, 7200 // len(top))
    materials = [texts[i][:per_material] for i in top]
    mat = "\n\n".join(f"[Материал {n}]\n{text}" for n, text in enumerate(materials, 1))
    omitted = len(retained) - len(top)
    if omitted:
        mat += f"\n\nЗа пределами бюджета остались материалы: {omitted}."
    flagged = [str(pos) for pos, i in enumerate(top, 1) if ct[i]]
    if flagged:
        note = ("Проверка выявила расхождения. Материалы: " + ", ".join(flagged) +
                ". Сверь основания. Если спор не разрешён, обозначь неопределённость.")
    elif stages["nli"].startswith("HOLD"):
        note = "Автоматическая проверка противоречий недоступна. Отметь расхождения, если их нельзя разрешить."
    else:
        note = ""
    final_input = mat + (f"\n\n[Черновик слияния]\n{fused}" if fused else "")
    final = ask(final_port, [sys_msg(persona),
        {"role": "user", "content": f"Вопрос: {q}\n\n{final_input}\n\nСведи в ОДИН ответ своим голосом. {note}"}],
        max_tokens=900)
    stages["final"] = "nox" if final else "HOLD:body-down->best-of"
    if not final and len(retained) > 1:
        sensitive = any(_NUMERAL.search(texts[i]) or _NEGATION.search(texts[i]) for i in retained)
        if any(ct) or (sensitive and stages["nli"].startswith("HOLD")):
            final = "Пока не удалось подтвердить единый ответ. Проверки требуют несколько версий."
            stages["final"] = "HOLD:body-down->unresolved"
    res = {"final": final or best, "stages": stages,
           "ranking": [{"src": name, "score": round(adj[i], 4), "contra": ct[i]}
                       for i in order for name in sources[texts[i]]]}
    trace("svod", {"q": q, "cands": cands, **res})
    return res
