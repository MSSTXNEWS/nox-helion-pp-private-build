# -*- coding: utf-8 -*-
"""roles: авто-сопоставление model_map.json -> функциональные роли мозга. Только stdlib. Ничего не выдумывает:
модель считается доступной ТОЛЬКО если реально есть на диске (полные веса) или отвечает в swap/на порту.
Новая запись в model_map + веса на диске -> роль подхватывается при следующем brain_boot без правки кода
(классификатор смотрит name+repo+role-текст карты; неопознанное -> роль 'advisor' если это LLM, иначе 'other')."""
import json, os, re

WEIGHT_EXT = (".gguf", ".safetensors", ".bin", ".onnx", ".pt", ".pth")
PARTIAL_EXT = (".incomplete", ".part", ".tmp", ".partial", ".aria2", ".crdownload")
LIVE_FIRST = {"advisor", "code", "body"}   # LLM-роли: сначала то, что уже живо в swap/на порту

# (роль, regex по "name | repo | role-текст", нижний регистр) — первый матч побеждает
RULES = [
    ("body", r"^body\b"),
    ("fuser", r"gen[_-]?fuser|свод/слиян"),
    ("pairrank", r"pairrm"),
    ("prm", r"\bprm\b|процесс-награда"),
    ("vision_reward", r"skywork-vl|судья графики"),
    ("reward", r"skywork-reward|критик|reward"),
    ("reranker", r"rerank|реранк"),
    ("embed", r"embed|bge-m3|gte-|эмбеддинг"),
    ("nli", r"xnli|\bnli\b|противореч"),
    ("factcheck", r"minicheck|lynx|факт-чек|галлюцин"),
    ("guard", r"guard|анти-джейлбрейк"),
    ("math", r"\bmath\b|math-|математик"),
    ("translation", r"opus-mt|nllb|mt-[a-z]{2}-[a-z]{2}|перевод"),
    ("stt", r"whisper|stt"),
    ("tts", r"kokoro|\btts\b"),
    ("vad", r"silero|\bvad\b"),
    ("emotion", r"emotion|эмоци"),
    ("ner", r"gliner|\bner\b"),
    ("vision", r"qwen-vl|зрение|\bvl\b"),
    ("draft", r"\bdraft\b|speculative"),
    ("classifier", r"zeroshot|zero-shot|rubert|классиф"),
    ("router", r"router|роутер"),
    ("code", r"coder|devstral|код-ревью|код старший|код лёгкий|код агентный|codestral"),
    ("advisor", r"совет|каскад|дивергент|разум|учител|альтернатив|контекст|советник|распорядител|nemotron|qwen3|gemma|mistral|gpt-oss|glm|qwq|lite|llama|phi|deepseek|opus|huihui"),
]
# приоритет внутри роли: раньше в списке = лучше (regex по name|repo). Не в списке -> по размеру (больше лучше).
PREF = {
    "reranker": [r"bge-reranker", r"qwen3-reranker"],
    "embed": [r"bge-m3", r"qwen3-embed", r"gte-"],
    "nli": [r"mdeberta"],
    "reward": [r"llama-3\.1|8b", r"1\.7b|small"],
    "fuser": [r"gen[_-]?fuser"],
    "factcheck": [r"bespoke", r"lynx", r"minicheck"],
    "math": [r"math-7b", r"math-1\.5b"],
    "guard": [r"qwen3guard", r"shieldgemma", r"llama-guard", r"prompt-guard"],
    "translation": [r"nllb", r"mt-"],
    "stt": [r"whisper"], "tts": [r"kokoro"], "vad": [r"silero"],
    "emotion": [r"cedr|go-emotions"],
    "code": [r"coder-30b", r"nemotron-code", r"coder-1\.5b"],
}

def classify(entry):
    """role-ключ по записи model_map. Явное поле 'fn_role'/'function' в записи (если разведчик задал) приоритетнее."""
    for k in ("fn_role", "function"):
        if entry.get(k):
            return str(entry[k]).lower()
    name = str(entry.get("name", "")).lower()
    hay = " | ".join([name, str(entry.get("repo", "")).lower(), str(entry.get("role", "")).lower()])
    for role, pat in RULES:
        target = name if role == "body" else hay
        if re.search(pat, target):
            return role
    return "other"

def size_b(entry):
    m = re.search(r"(\d+(?:\.\d+)?)\s*b(?![a-z])", (str(entry.get("name", "")) + " " + str(entry.get("repo", "")) + " " + str(entry.get("path", ""))).lower())
    return float(m.group(1)) if m else 0.0

def priority(role, entry):
    """меньше = лучше. -1: map_role содержит «ОСНОВН»; явное число entry['priority'] перекрывает; -0.5: запись объявляет fallback (значит она главная)."""
    if isinstance(entry.get("priority"), (int, float)):
        return float(entry["priority"])
    if "основн" in str(entry.get("role", "")).lower():
        return -1.0
    if "fallback" in str(entry.get("note", "")).lower():
        return -0.5
    hay = (str(entry.get("name", "")) + " | " + str(entry.get("repo", ""))).lower()
    for i, pat in enumerate(PREF.get(role, [])):
        if re.search(pat, hay):
            return float(i)
    return float(len(PREF.get(role, [])) + 1)

def fallback_names(entries):
    """имена записей, которые чья-то note объявила fallback-ом (их понижаем)."""
    out = set()
    names = [str(e["name"]).lower() for e in entries]
    for e in entries:
        m = re.search(r"fallback:?\s*(.*)", str(e.get("note", "")), re.I)
        if m:
            low = m.group(1).lower()
            out |= {n for n in names if n != str(e["name"]).lower() and n in low}
    return out

def disk_state(path):
    """-> ('ready'|'partial'|'missing', n_files). ready = есть завершённые веса; partial = только .incomplete/неполные шарды."""
    if not path or not os.path.isdir(path):
        return "missing", 0
    good, partial, shards = 0, 0, {}
    for dp, dn, fn in os.walk(path):
        if dp[len(path):].count(os.sep) > 4:
            dn[:] = []; continue
        for f in fn:
            low = f.lower()
            fp = os.path.join(dp, f)
            if low.endswith(PARTIAL_EXT):
                partial += 1; continue
            if not low.endswith(WEIGHT_EXT):
                continue
            try:
                if os.path.getsize(fp) <= 0:
                    partial += 1; continue
            except OSError:
                continue
            m = re.search(r"-(\d+)-of-(\d+)\.", low)
            if m:
                key = (dp, re.sub(r"-\d+-of-\d+", "", low), int(m.group(2)))
                shards.setdefault(key, set()).add(int(m.group(1)))
            else:
                good += 1
    for (_, _, total), have in shards.items():
        if len(have) >= total: good += 1
        else: partial += 1
    return ("ready", good) if good else (("partial", partial) if partial else ("missing", 0))

def _norm(s):
    return re.sub(r"[^a-z0-9.]+", "", str(s).lower())

def live_match(entry, live_ids):
    """Какой live-id (swap/порт) соответствует записи карты (по имени/хвосту repo/папке пути). None = не обслуживается."""
    keys = {_norm(entry.get("name", ""))}
    repo = str(entry.get("repo", "")).split("/")[-1]
    keys.add(_norm(re.sub(r"(?i)-?gguf$", "", repo)))
    keys.add(_norm(os.path.basename(str(entry.get("path", "")).rstrip("/"))))
    keys = {k for k in keys if len(k) >= 5}
    for lid in live_ids:
        n = _norm(lid)
        if any(k in n or (len(n) >= 5 and n in k) for k in keys):
            return lid
    return None

def load_map(explicit=None, here=None):
    here = here or os.path.dirname(os.path.abspath(__file__))
    for p in [explicit, os.environ.get("NOX_MODEL_MAP"), os.path.join(here, "..", "model_map.json"),
              os.path.join(os.environ.get("NOX_ROOT", "/workspace/nox"), "control_repo/deploy/model_map.json")]:
        if p and os.path.isfile(p):
            try:
                d = json.load(open(p, encoding="utf-8"))
                if isinstance(d, dict): d = d.get("models") or d.get("map") or []
                return [e for e in d if isinstance(e, dict) and e.get("name")], os.path.abspath(p)
            except Exception:
                continue
    return [], None

def resolve(entries, root, live_ids=()):
    """-> (by_role, report_rows). by_role[role] = best доступная запись + alternates + pool; недоступные -> в rows (status missing/partial)."""
    rows = []
    fb = fallback_names(entries)
    live_url = live_ids if isinstance(live_ids, dict) else {}
    for e in entries:
        role = classify(e)
        path = e.get("path", "")
        ap = path if os.path.isabs(path) else os.path.join(root, path)
        ds, n = disk_state(ap)
        lid = live_match(e, live_ids)
        status = "live" if lid else ("disk" if ds == "ready" else ds)   # live | disk | partial | missing
        rows.append({"name": e["name"], "role": role, "status": status, "path": ap, "repo": e.get("repo"),
                     "live_id": lid, "live_url": live_url.get(lid), "size_b": size_b(e),
                     "prio": priority(role, e) + (10 if str(e["name"]).lower() in fb else 0), "map_role": e.get("role"),
                     "available": status in ("live", "disk")})
    by_role = {}
    for role in sorted({r["role"] for r in rows}):
        av = [r for r in rows if r["role"] == role and r["available"]]
        if not av: continue
        lf = role in LIVE_FIRST
        av.sort(key=lambda r: ((0 if r["status"] == "live" else 1) if lf else 0, r["prio"], -r["size_b"], r["name"]))
        b = av[0]
        by_role[role] = {"name": b["name"], "path": b["path"], "status": b["status"], "live_id": b["live_id"],
                         "repo": b["repo"], "alternates": [r["name"] for r in av[1:]],
                         "live_url": b["live_url"],
                         "pool": [{"name": r["name"], "path": r["path"], "status": r["status"], "live_id": r["live_id"], "live_url": r["live_url"]} for r in av]}
    if "stt" in by_role:   # voice = связка stt/tts/vad
        by_role["voice"] = dict(by_role["stt"], parts={k: by_role[k]["name"] for k in ("stt", "tts", "vad") if k in by_role})
    if "fuser" in by_role:  # алиас канона «свод»
        by_role["svod"] = dict(by_role["fuser"])
    return by_role, rows
