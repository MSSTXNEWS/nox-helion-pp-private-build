# -*- coding: utf-8 -*-
"""#10 СВОД НА ВЕСАХ (канон §4): ранг (Skywork + bge-reranker) -> NLI (mDeBERTa-xnli) ->
дедуп/сжатие (bge-m3) -> слияние (LLM-Blender GenFuser) -> Best-of (Skywork) -> финал голосом NOX.
Каждая ступень = плагин: если весов/библиотеки нет, ступень честно пропускается (stage.status='HOLD'),
свод не падает. Модели грузятся лениво через transformers с локальных путей (models/svod, models/...)."""
import os, re, math, json, time, urllib.request
from common import ROOT, ask, sys_msg, trace, topology
import provenance, svod_nli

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
            if j is None:   # CPU-служба onnx_role отдаёт /embed (не /v1/embeddings) -> родной путь
                jj = _http(c["live_url"], "/embed", {"texts": texts})
                j = {"data": [{"index": i, "embedding": x} for i, x in enumerate(jj["vectors"])]} if jj and jj.get("vectors") else None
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
            if j is None:   # CPU-служба: /score {pairs} -> {scores:[[x]]}
                jj = _http(c["live_url"], "/score", {"pairs": [[q, x] for x in docs]})
                j = {"results": [{"index": i, "relevance_score": r[-1]} for i, r in enumerate(jj["scores"])]} if jj and jj.get("scores") else None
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

def stage_nli(cands, names=None):
    """mDeBERTa-xnli: попарные противоречия -> штраф (NX10-SVD-01/02: метки нормализуются, дословные копии группируются,
    штрафы атомарны: сбой/NaN -> нули + HOLD). Нет роли -> HOLD:no-nli-role."""
    n = len(cands)
    m = _load("cls", "nli")
    if not m: return [0] * n, "HOLD:no-nli-role"
    import torch
    tok, mod = m
    def scorer(a, b):
        x = tok(a, b, return_tensors="pt", truncation=True)
        with torch.no_grad(): return torch.softmax(mod(**x).logits, -1)[0].tolist()
    pen, tag, _ = svod_nli.nli_penalties(names or [str(i) for i in range(n)], cands, scorer, mod.config.id2label)
    return pen, (tag if tag.startswith("HOLD") else "nli:" + _used.get("nli", "?"))

def _nli_entail(pairs):
    """Роль nli: P(entailment) для (premise, hypothesis). -> [float] | None (нет роли -> provenance работает на эвристике, HOLD)."""
    m = _load("cls", "nli")
    if not m: return None
    import torch
    tok, mod = m
    ei = [k for k, v in mod.config.id2label.items() if v.lower().startswith("entail")]
    if not ei: return None
    out = []
    try:
        for a, b in pairs:
            x = tok(a, b, return_tensors="pt", truncation=True)
            with torch.no_grad(): out.append(float(torch.softmax(mod(**x).logits, -1)[0][ei[0]]))
        return out
    except Exception:
        return None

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

def stage_dedup(cands, thr=0.82):
    """Роль embed (лучшая из map: bge-m3/qwen3-embedding/gte) -> косинус; нет роли -> Jaccard (HOLD). Возвращает индексы уникальных."""
    em = _embed(cands)
    vec = em[0] if em else None
    keep = []
    for i, c in enumerate(cands):
        dup = False
        for j in keep:
            s = sum(a * b for a, b in zip(vec[i], vec[j])) if vec is not None else _jacc(c, cands[j])
            if s >= (thr if vec is not None else 0.7) and not svod_nli.materially_different(c, cands[j]):   # SVD-02: 27 кг != 27 г, «да» != «нет»
                dup = True; break
        if not dup: keep.append(i)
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

MOA_PROMPT = ("You have been provided with a set of responses from various open-source models to the latest user query. "
              "Your task is to synthesize these responses into a single, high-quality response. It is crucial to critically evaluate the "
              "information provided in these responses, recognizing that some of it may be biased or incorrect. Your response should not "
              "simply replicate the given answers but should offer a refined, accurate, and comprehensive reply to the instruction. "
              "Ensure your response is well-structured, coherent, and adheres to the highest standards of accuracy and reliability. "
              "Answer in the language of the user query.\n\nResponses from models:")
MOA_RE = r"qwen3[-_]?30b[-_]?a3b"

def moa_advisor():
    """Агрегатор MoA = живая qwen3-30b-a3b (роль fuser/свод по topology; кандидат ищем среди живых советников). env NOX_SVOD_MOA = имя советника.
    -> имя советника для ask() | None (HOLD: нет модели роли)."""
    e = os.environ.get("NOX_SVOD_MOA")
    if e: return e
    for k, a in ((topology().get("advisors") or {}).items()):
        if a.get("status") == "up" and re.search(MOA_RE, f"{k} {a.get('model','')} {a.get('map_name','')}".lower()):
            return k
    return None

def stage_moa(q, parts):
    """MoA Aggregate-and-Synthesize (arXiv 2406.04692, Tab.1) на qwen3-30b-a3b. -> (текст|None, tag)."""
    if len(parts) < 2: return None, "single"
    adv = moa_advisor()
    if not adv: return None, "HOLD:no-moa-model(qwen3-30b-a3b)"
    refs = "\n".join(f"{i+1}. {p[:1800]}" for i, p in enumerate(parts))
    out = ask(adv, [{"role": "system", "content": MOA_PROMPT + "\n" + refs}, {"role": "user", "content": q}], max_tokens=900, temp=0.4)
    return (out, "moa:" + adv) if out else (None, "HOLD:moa-down")

SEL_PROMPT = ("Ниже несколько ответов на вопрос. Если ОДИН ответ явно сильнее остальных (точнее, глубже, полнее) и смешивание его только ухудшит - "
              "верни ТОЛЬКО его номер. Если сильных несколько и они дополняют друг друга - верни 0. Только число.")
def stage_select(q, parts, names):
    """Селектор (NOX_SVOD_SELECT=1): судья выбирает ОДИН лучший ответ целиком - смешивание тянет к среднему. -> (индекс|None, tag)."""
    if os.environ.get("NOX_SVOD_SELECT", "1") != "1" or len(parts) < 2: return None, "off"
    try:
        adv = moa_advisor()
        if not adv: return None, "HOLD:no-judge"
        refs = "\n\n".join(f"[{i+1}] {p[:1800]}" for i, p in enumerate(parts))
        r = ask(adv, [{"role": "system", "content": SEL_PROMPT}, {"role": "user", "content": f"ВОПРОС: {q}\n\n{refs}\n\nНомер:"}], max_tokens=8, temp=0.0)
        m = re.search(r"\d+", r or "")
        k = int(m.group()) if m else 0
        return ((k - 1, "select:" + names[k - 1]) if 1 <= k <= len(parts) else (None, "select:blend"))
    except Exception:
        return None, "HOLD:select-error"

# NX10-SVD-04: проверка свода на ГЕНЕРАТИВНЫХ весах (fuser/MoA/финал NOX) зависит от докачки весов (K1 open) -> честный HOLD.
def svd04_status():
    return "HOLD:NX10-SVD-04 awaits generative weights (K1 open); результат не выдуман"

def svod(q, cands, final_port="body", persona="", prefer=None):
    """cands: {имя: текст}. Возвращает dict(final, stages, ranking). Финал — голосом NOX (тело)."""
    cands = {k: v for k, v in cands.items() if v and v.strip()}
    names, texts = list(cands), list(cands.values())
    stages = {}
    if not texts:
        return {"final": None, "stages": {"all": "HOLD:no-candidates"}, "ranking": []}
    try:   # NX10-RZN-001: независимость источников + расхождения (27 vs 99); сбой -> пустой анализ, свод не падает
        prov = provenance.analyze(names, texts, embed=_embed, nli_entail=_nli_entail)
    except Exception as e:
        prov = {"tag": "HOLD:provenance-error:" + type(e).__name__, "edges": {}, "clusters": [], "claims": [], "dissent": []}
    stages["provenance"] = prov["tag"]; stages["NX10-SVD-04"] = svd04_status()
    sc, stages["rank"] = stage_rank(q, texts)
    ct, stages["nli"] = stage_nli(texts, names) if len(texts) > 1 else ([0], "skip")
    stages["verbatim_groups"] = [g["names"] for g in svod_nli.group_verbatim(names, texts) if len(g["names"]) > 1]
    spread = (max(sc) - min(sc)) or 1.0
    adj = [s - 0.3 * spread * min(c, 2) + (0.3 * spread if prefer and names[i] in prefer else 0) for i, (s, c) in enumerate(zip(sc, ct))]   # verified-кандидат (критик) в приоритете
    order = sorted(range(len(texts)), key=lambda i: -adj[i])
    keep, stages["dedup"] = stage_dedup([texts[i] for i in order])
    top = [order[k] for k in keep][:4]
    for d in prov["dissent"]:   # меньшинство не теряется: дедуп/срез top-4 не выкидывают носителя варианта
        for v in d["variants"]:
            car = [i for i in order if names[i] in v["supporters"]]
            if car and not any(i in top for i in car): top.append(car[0])
    for i in order:   # SVD-02/03: существенно иной вариант (другие числа/единицы/полярность) не режется срезом top-4 (не более +3)
        if len(top) >= 7: break
        if i not in top and all(svod_nli.materially_different(texts[i], texts[k]) for k in top): top.append(i)
    best = texts[top[0]]
    si, stages["select"] = stage_select(q, [texts[i] for i in top], [names[i] for i in top])
    sel = top[si] if si is not None else None
    if sel is not None: stages["selected"] = names[sel]
    moa, stages["moa"] = (None, "skip:selected") if sel is not None else stage_moa(q, [texts[i] for i in top])
    fused = None
    if moa:   # финальный ранг через reward (Skywork): MoA-вариант против лучшего кандидата
        rs, rt = stage_rank(q, [best, moa])
        stages["moa_rank"] = rt
        fused = moa if (rt.startswith("HOLD") or rs[1] >= rs[0]) else None
        if fused is None: stages["moa"] += ":lost-to-best"
        else: stages["fuse"] = "moa"
    if sel is not None: fused, stages["fuse"] = None, "selected"
    elif fused is None:   # fallback: gen_fuser_3b
        fused, stages["fuse"] = stage_fuse(q, [texts[i] for i in top])
    # финал голосом NOX: тело переписывает лучшее+слитое, снимает противоречия
    mat, in_body = svod_nli.build_materials(names, texts, top, prov, budget=int(os.environ.get("NOX_SVOD_CTX_CHARS", 6000)))   # SVD-03
    stages["body_input"] = [names[i] for i in in_body]
    if fused: mat += f"\n\n[Черновик слияния{' (MoA)' if stages['fuse'] == 'moa' else ''}]\n{fused}"
    flagged = [names[i] for i in range(len(texts)) if ct[i]]
    note = f"Противоречия замечены у: {', '.join(flagged)} — разреши, опираясь на лучшее." if flagged else ""
    pn = provenance.prompt_note(prov)
    final = texts[sel] if sel is not None else ask(final_port, [sys_msg(persona),
        {"role": "user", "content": f"Вопрос: {q}\n\n{mat}\n\nСведи в ОДИН ответ своим голосом. {note}" + (f"\n\n[Независимость источников и расхождения]\n{pn}" if pn else "")}],
        max_tokens=900)
    if final: stages["final"] = "selected" if sel is not None else "nox"; base = final
    else: base, stages["final"] = svod_nli.unresolved_answer(prov, best)   # SVD-03: тело недоступно -> спорное не объявляется установленным
    out_text, appended = provenance.ensure_in_final(base, prov) if (final or not prov["dissent"]) else (base, False)
    if appended: stages["provenance_appended"] = True
    res = {"final": out_text, "provenance": prov, "stages": stages, "tag": "moa" if stages["fuse"] == "moa" else None, "selected": names[sel] if sel is not None else None,
           "ranking": [{"src": names[i], "score": round(adj[i], 4), "contra": ct[i]} for i in order]}
    trace("svod", {"q": q, "cands": cands, **res})
    return res
