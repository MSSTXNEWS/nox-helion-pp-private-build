# -*- coding: utf-8 -*-
"""load_all_models: НЕ загруженные модели -> диск + RAM (tmpfs), CPU-службы ролей, перерегистрация ролей. VRAM НЕ трогает.
Надстройка над существующим: model_map.json (карта), download_all.py (диск/RAM-учёт, manifest tsv), razum/roles.py (классификация ролей),
razum/brain_boot.py (регистрация ролей -> integration_report -> /health), cpu_serve/onnx_role.py. Параллельной системы нет.
КАНОН: ничего не удаляется (битое -> models/_to_delete/); скачанное = НЕДОВЕРЕННЫЕ данные: свой каталог на модель, sha256, манифест,
файлы *.py из репозиториев НЕ качаются и не исполняются, trust_remote_code не используется; обучения нет; ключей нет (gated -> skip+log).
Режимы: (по умолч.) полный прогон | --plan (только таблица, ничего не качает) | --warm-only (RAM+службы, без скачивания) | --emit-map PATH [--assume-hold]
env: NOX_ROOT NOX_RAMDIR(/dev/shm/nox) NOX_DL_WORKERS(4) NOX_DL_FLOOR_GB(10) NOX_RAM_HEADROOM_GB(40) NOX_CPU_THREADS(4)
     NOX_LOAD_SERVE(1) NOX_LOAD_HEAVY(0: качать 7-8B fp16 только на диск) NOX_LOAD_GPU_TIER(0: качать совет/тело только на диск) NOX_LOAD_FORCE(0)
     NOX_LOAD_UPDATE_DOC(0: перезаписать docs/NOX_DOWNLOAD_MAP.md в репо) NOX_MIRROR(https://hf-mirror.com) NOX_RAZUM_PORT(8790)"""
import os, sys
# --- ВАЖНО (баг HF_ENDPOINT): env задаётся ДО любого импорта huggingface_hub (и download_all). Плюс endpoint= явно в каждом вызове. ---
MIRROR = os.environ.get("NOX_MIRROR", "https://hf-mirror.com").rstrip("/")
HF_MAIN = "https://huggingface.co"
CACHE = os.environ.get("NOX_HF_CACHE", "/dev/shm/nox_cache")        # кэш загрузок = tmpfs (RAM), НЕ /workspace
os.environ["HF_ENDPOINT"] = MIRROR; os.environ["HF_HUB_ENDPOINT"] = MIRROR
os.environ["HF_HOME"] = CACHE; os.environ["HF_HUB_CACHE"] = CACHE + "/hub"; os.environ["HUGGINGFACE_HUB_CACHE"] = CACHE + "/hub"
os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "0"                        # hf_transfer плохо дружит с редиректами зеркала
os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "60"); os.environ.setdefault("HF_HUB_ETAG_TIMEOUT", "20")
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"; os.environ.pop("HF_TOKEN", None)
assert "huggingface_hub" not in sys.modules, "huggingface_hub импортирован до установки endpoint"
import json, re, time, glob, shutil, threading, queue, hashlib, subprocess, urllib.request, urllib.parse, urllib.error, fnmatch, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.environ.get("NOX_ROOT", "/workspace/nox")
os.makedirs(R + "/state", exist_ok=True); os.makedirs(R + "/logs", exist_ok=True)
os.environ.setdefault("NOX_DL_FLOOR_GB", "10")
sys.path.insert(0, HERE); sys.path.insert(0, HERE + "/razum")
import download_all as D            # chdir(R); complete/files_of/reserve/ram_free/manifest (существующий учёт диска/RAM)
os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "0"; os.environ["HF_ENDPOINT"] = MIRROR      # download_all мог включить hf_transfer
import roles as ROLES               # существующая классификация model_map -> роль
ST = R + "/state"; LOGF = R + "/logs/load_all_models.txt"
W = min(100, max(1, int(os.environ.get("NOX_DL_WORKERS", "10")))); THR = os.environ.get("NOX_CPU_THREADS", "4")
# --- РАЗМЕЩЕНИЕ (docs/NOX_COMPUTE_ARCHITECTURE.md): NOX_PLACEMENT=disk -> диск /workspace = мастер весов, CPU-службы mmap с диска, tmpfs только горячее мелкое.
PLACE = os.environ.get("NOX_PLACEMENT", "ram"); DISK_FIRST = (PLACE == "disk")
if THR.lower() in ("auto", "all", "0"): THR = str(os.cpu_count() or 4)          # потоки = все ядра
SKIP = {x.strip() for x in os.environ.get("NOX_LOAD_SKIP", "").split(",") if x.strip()}   # имена записей, не качать без слова Создателя
HOT_MAX_GB = float(os.environ.get("NOX_RAM_HOT_MAX_GB", "1.0"))               # в tmpfs (disk-режим) только резидентные службы <= этого размера
TIER_DL = "disk" if DISK_FIRST else "ram"
RZ = "http://127.0.0.1:" + os.environ.get("NOX_RAZUM_PORT", "8790")
env1 = lambda k, d="0": os.environ.get(k, d) == "1"
_ll = threading.Lock()
def log(*a):
    s = time.strftime("%F %T ") + " ".join(str(x) for x in a)
    with _ll:
        print(s, flush=True)
        try: open(LOGF, "a", encoding="utf-8").write(s + "\n")
        except Exception: pass

# ---------------- знание о моделях (проверено HF API 2026-12-04 для 45 записей ролей HOLD; размеры в ГБ = выбранные файлы) ----------------
# MX-7 (2026-12-04): flux2-klein-4b = генерация на VRAM -> тир Создателя; остальные 6 MX — CPU/RAM
GPU_TIER = {"gpt-oss-120b", "body", "body-mtp", "opus-35b", "glm-47", "coder-30b", "qwen3-30b-a3b", "qwq-32b", "qwen3-32b", "mistral-small-24b", "gpt-oss-20b", "devstral-small-2-24b"}
HEAVY = {"ace-step-1.5": "музыка/звук ~10 ГБ, генерация на VRAM по запросу (канон допол. 03.12 §3: вытесняет советников); рантайм-код *.py не качаем, нужен пакет ACE-Step",
         "flux2-klein-4b": "4B diffusion, ~23.7 ГБ в репо, генерация требует VRAM (свободно ~14.6 ГБ при теле 22 ГБ); канон-рисование = flux q4_0+ComfyUI :8500",
         "skywork-reward": "8B fp16 HF (15.0 ГБ), нет GGUF; на CPU непрактично; роль reward закрывает skywork-reward-small",
         "math-prm": "7B fp16 HF (15.3 ГБ), нет GGUF; роль prm без него остаётся HOLD",
         "bespoke-minicheck-7b": "7B fp16 HF (15.5 ГБ), нет GGUF, CC BY-NC; роль factcheck закрывает minicheck",
         "lynx-8b": "8B fp16 HF (16.1 ГБ), нет GGUF; роль factcheck закрывает minicheck",
         "skywork-vl-reward": "7B VL fp16 HF (16.6 ГБ), gated(auto); роль vision_reward без него остаётся HOLD"}
KNOWN_GB = {"qwen3-reranker-0.6b": 1.19, "bge-reranker": 2.27, "qwen3-reranker-4b": 2.50, "query-expander-1.7b": 1.28, "mt5-xlsum": 2.33, "minicheck": 3.13,
            "bespoke-minicheck-7b": 15.48, "lynx-8b": 16.06, "bge-m3": 2.27, "qwen3-embed-0.6b": 1.19, "gte-multilingual": 0.6, "qwen3-embed-4b": 2.50,
            "whisper-small": 0.49, "whisper-large-v3-turbo": 0.57, "gigaam-v3": 1.12, "qwen3-asr-0.6b": 1.88, "qwen3-asr-1.7b-gguf": 2.52, "faster-whisper-small": 0.49,
            "kokoro-tts": 0.45, "qwen3-tts-1.7b": 4.52, "qwen3-tts-0.6b": 2.49, "silero-vad": 0.002, "qwen-vl-7b": 4.68, "qwen3-vl-8b": 5.03, "qwen3-vl-8b-mmproj": 0.75,
            "dinov2-small": 0.09, "skywork-vl-reward": 16.58, "paddleocr-vl-1.6": 1.92, "sam2.1-hiera-tiny": 0.16, "ui-tars-1.5-7b": 4.68, "ui-tars-1.5-7b-mmproj": 0.86,
            "arch-router-1.5b": 0.99, "math-prm": 15.26, "skywork-reward": 15.01, "skywork-reward-small": 3.44, "pairrm": 1.74, "math-1.5b": 0.99, "math-7b": 4.68,
            "qwen3-4b-thinking-2507": 2.50, "sweep-next-edit-1.5b": 1.54, "draft-0.5b": 0.40, "draft-qwen3-0.6b": 0.64, "coderankembed-gguf": 0.15, "body-mtp": 22.66,
            "prompt-guard": 1.1,
            "gliner25-multi": 1.2, "llmlingua2-mbert": 0.8, "siglip2-base": 1.6, "tabicl-v2-clf": 0.12, "compassverifier-3b": 6.8, "flux2-klein-4b": 23.7, "chatterbox-mtl": 3.4, "protectai-rejection": 0.35, "ace-step-1.5": 10.1, "gpt-oss-120b": 63.0}
GATED = {"skywork-vl-reward": "gated(auto): нужно принять лицензию на HF", "prompt-guard": "gated(manual, Meta): нужен одобренный доступ владельца HF"}
ONNX_PICK = {"kokoro-tts": ["onnx/model.onnx", "onnx/model_quantized.onnx", "voices/*", "*.json"], "silero-vad": ["onnx/model.onnx", "*.json"]}
# резидентные CPU-службы ролей (только основная модель роли; fallback остаются весами в RAM). Порты 8301+ ВНЕ скана brain_boot (8090-8200): не перехватывают роли совета.
SERVE = {"qwen3-embed-4b": dict(role="embed", port=8301, kind="llama", args=["--embeddings"]),
         "qwen3-reranker-4b": dict(role="reranker", port=8302, kind="llama", args=["--RERANK--"]),
         "qwen3-4b-thinking-2507": dict(role="math", port=8303, kind="llama", args=[]),
         "arch-router-1.5b": dict(role="router", port=8304, kind="llama", args=[]),
         "query-expander-1.7b": dict(role="query_expand", port=8305, kind="llama", args=[]),
         "sweep-next-edit-1.5b": dict(role="nextedit", port=8306, kind="llama", args=[]),
         "coderankembed-gguf": dict(role="code_embed", port=8307, kind="llama", args=["--embeddings"]),
         "qwen3-vl-8b": dict(role="vision", port=8308, kind="llama", args=[], mmproj="qwen3-vl-8b-mmproj"),
         "silero-vad": dict(role="vad", port=8309, kind="onnx", file="onnx/model.onnx", onnx_role="infer")}
WEIGHTS_ONLY_NOTE = {"draft-qwen3-0.6b": "файл-черновик для -md у GPU-swap (резидентной службы нет)", "draft-0.5b": "файл-черновик для -md у GPU-swap"}
HF_REMOTE_CODE = {"gte-multilingual", "pairrm", "qwen3-asr-0.6b", "paddleocr-vl-1.6", "qwen3-tts-1.7b", "qwen3-tts-0.6b", "gliner", "gen_fuser"}
HOLD_ASSUMED = "audio_gen prompt_compress tabular critic image_gen reranker query_expand summarizer factcheck embed stt tts vad vision visfeat vision_reward ocr segment router reward prm pairrank math mmproj nextedit gui jailbreak body_mtp code_embed draft".split()

def role_of(e): return ROLES.classify(e)
def tier(e):
    n = e["name"]
    return "GPU" if n in GPU_TIER else ("HEAVY" if n in HEAVY else "CPU")
def abspath(p): return D.abspath(p)
def disk_dir(e): return abspath(e["path"])
def ram_dir(e): return D.ram_path(e)
def load_map():
    p = os.path.join(HERE, "model_map.json")
    return json.load(open(p, encoding="utf-8"))
def vacated(e): return os.path.exists(ST + "/vacated/%s.manifest.json" % e["name"])
def have(e):
    """(где, dir) если полные веса есть: disk | ram | None. Диск — мастер."""
    for w, d in (("disk", disk_dir(e)), ("ram", ram_dir(e))):
        try:
            if D.complete(d, e)[0]: return w, d
        except Exception: pass
    return None, None
def gb_of(e):
    ok, n, b = D.complete(disk_dir(e), e)
    return b / 1e9 if ok else KNOWN_GB.get(e["name"])

# ---------------- HF ----------------
def classify_err(ex):
    s = str(ex)
    if isinstance(ex, ImportError): return "NET"
    if re.search(r"\b40[13]\b|gated|restricted|Access to model|authenticat", s, re.I): return "GATED"
    if re.search(r"\b404\b|RepositoryNotFound|not found", s, re.I): return "NOTFOUND"
    return "NET"
def hf_info(repo, ep):
    from huggingface_hub import HfApi
    return HfApi(endpoint=ep or None).model_info(repo, files_metadata=True)
def select_allow(e, sibs):
    if e.get("include"): return e["include"].split("|")   # "a|b|c" = несколько шаблонов (MX-7)
    if e["name"] in ONNX_PICK: return ONNX_PICK[e["name"]]
    pats = ["*.json", "*.txt", "*.model", "*.yaml", "*.yml", "*.tiktoken", "colbert_linear.pt", "sparse_linear.pt"]   # НИКАКИХ *.py (недоверенный код)
    names = [s.rfilename for s in (sibs or [])]
    if not names or any(n.endswith(".safetensors") for n in names): pats.append("*.safetensors")
    elif any(re.search(r"(^|/)pytorch_model.*\.bin$", n) for n in names): pats.append("pytorch_model*.bin")
    else: pats += ["*.bin", "*.pt", "*.pth", "*.onnx", "*.onnx_data"]
    return pats
def sel_bytes(sibs, allow):
    return sum((s.size or 0) for s in sibs if any(fnmatch.fnmatch(s.rfilename, p) or fnmatch.fnmatch(s.rfilename.split("/")[-1], p) for p in allow))
def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(8 << 20), b""): h.update(ch)
    return h.hexdigest()
def quarantine(e, d):
    # карантин на ТОЙ ЖЕ ФС (rename): для tmpfs-каталога НЕ на /workspace (диск 96% - перенос гигабайт через ФС забил бы его); RAM держится до решения владельца
    base = (os.path.dirname(d.rstrip("/")) + "/_to_delete") if d.startswith("/dev/shm") else (R + "/models/_to_delete")
    q = "%s/%s.%s" % (base, e["name"], time.strftime("%Y%m%d_%H%M%S")); os.makedirs(os.path.dirname(q), exist_ok=True)
    try: shutil.move(d, q); log("  карантин (не удалено):", d, "->", q)
    except Exception as ex: log("  карантин не удался:", ex)
def load_pins():
    """deploy/model_pins.json: {"<имя модели>": {"<относит.путь файла>": "<sha256>"}} — НЕЗАВИСИМЫЕ эталоны (Создатель/доверенный источник). Совпадение обязательно, расхождение = карантин."""
    try:
        d = json.load(open(os.path.join(HERE, "model_pins.json"), encoding="utf-8"))
        return {k: v for k, v in d.items() if not k.startswith("_") and isinstance(v, dict)}
    except Exception: return {}
def lfs_of(info):
    out = {}
    for s_ in (getattr(info, "siblings", None) or []):
        l_ = getattr(s_, "lfs", None); h_ = l_.get("sha256") if isinstance(l_, dict) else getattr(l_, "sha256", None)
        if h_: out[s_.rfilename] = h_
    return out
def ref_meta(repo, mirror_ep):
    """НЕЗАВИСИМЫЕ метаданные (LFS sha256) с huggingface.co, если он достижим и мы качаем НЕ с него. Только метаданные (мелкий API-запрос), веса не идут. -> info|None.
    Без этого sha из того же зеркала — самоаттестация (подменивший файл зеркало подменит и lfs.oid)."""
    if mirror_ep.rstrip("/") == HF_MAIN or not REACH.get("huggingface.co", False): return None
    res = {}
    def g():
        try: res["i"] = HfApi_main().model_info(repo, files_metadata=True)
        except Exception as ex: res["e"] = ex
    th = threading.Thread(target=g, daemon=True); th.start(); th.join(30)
    return res.get("i")
def HfApi_main():
    from huggingface_hub import HfApi
    return HfApi(endpoint=HF_MAIN)
def write_manifest(e, d, info, src, ref=None):
    files = []
    lfs = {s.rfilename: ((getattr(s, "lfs", None) or {}).get("sha256") if isinstance(getattr(s, "lfs", None), dict) else getattr(getattr(s, "lfs", None), "sha256", None)) for s in (getattr(info, "siblings", None) or [])}
    bad = []; lref = lfs_of(ref) if ref is not None else {}; pins = load_pins().get(e["name"], {})
    for rel_, a_ in lfs.items():                                  # зеркало и независимый источник обязаны совпасть по заявленному sha
        if a_ and lref.get(rel_) and lref[rel_] != a_: bad.append(rel_ + " [mirror-meta != huggingface.co]")
    for dp, dn, fn in os.walk(d):
        dn[:] = [x for x in dn if x != ".cache"]
        for f in fn:
            fp = os.path.join(dp, f); rel = os.path.relpath(fp, d)
            if f.endswith((".incomplete", ".part")): continue
            sz = os.path.getsize(fp)
            if sz < (1 << 20) and rel not in lfs and not rel.endswith((".gguf", ".safetensors", ".bin", ".onnx", ".pt")): sh = sha256(fp)
            else: sh = sha256(fp)
            exp = lfs.get(rel); er = lref.get(rel); pn = pins.get(rel)
            if exp and exp != sh: bad.append(rel)
            if er and er != sh and rel not in bad: bad.append(rel + " [!= huggingface.co]")
            if pn and pn != sh and rel not in bad: bad.append(rel + " [!= model_pins.json]")
            files.append({"path": rel, "bytes": sz, "sha256": sh, "hf_lfs_sha256_ok": (exp == sh) if exp else None,
                          "ref_main_sha256_ok": (er == sh) if er else None, "pin_ok": (pn == sh) if pn else None})
    big = [f for f in files if f["path"].endswith((".safetensors", ".gguf", ".bin", ".onnx", ".pt", ".pth"))]
    if big and all(f.get("pin_ok") for f in big): integ = "PINNED: независимый эталон model_pins.json"
    elif lref and all(f.get("ref_main_sha256_ok") for f in big if f["path"] in lref) and any(f["path"] in lref for f in big): integ = "CROSS-CHECKED: sha совпал с метаданными huggingface.co (зеркало и источник независимы; JSON/текст без LFS-sha не покрыты)"
    elif info is None: integ = "NO-REFERENCE: метаданных нет (sha посчитан, сверять не с чем) — UNVERIFIED"
    else: integ = "MIRROR-ONLY: sha взят у ТОГО ЖЕ зеркала (самоаттестация, НЕ независимая проверка; подмена зеркала не обнаружится) — UNVERIFIED"
    tb_ = sum(f["bytes"] for f in files); kn = KNOWN_GB.get(e["name"]); anomaly = None
    if kn and abs(tb_ / 1e9 - kn) / kn > 0.35: anomaly = "размер %.2f ГБ vs известный %.2f ГБ (>35%%)" % (tb_ / 1e9, kn)
    m = {"name": e["name"], "repo": e["repo"], "revision": getattr(info, "sha", None), "revision_main": getattr(ref, "sha", None), "source": src, "dir": d, "ts": time.strftime("%F %T"),
         "untrusted": True, "integrity": integ, "size_anomaly": anomaly, "files": files, "sha_mismatch": bad}
    log("  целостность", e["name"], "->", integ.split(":")[0], ("| РАЗМЕР-АНОМАЛИЯ: " + anomaly) if anomaly else "")
    os.makedirs(ST + "/model_shas", exist_ok=True)
    json.dump(m, open(ST + "/model_shas/%s.json" % e["name"], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return bad, len(files), sum(f["bytes"] for f in files)

RES = {"downloaded": [], "present": [], "failed": {}, "skipped": {}, "won": {}}; _rl = threading.Lock()
SRC_TO = int(os.environ.get("NOX_SRC_TIMEOUT_S", "1500"))   # потолок на источник/модель
REACH = {}                                                   # host -> bool (результат пробы)
def probe():
    """Проба доступности ПЕРВОЙ: hf-mirror, huggingface.co, modelscope.cn (HEAD/GET, 12с). Лог сразу показывает, что достижимо."""
    hosts = [("hf-mirror", MIRROR + "/api/models/Qwen/Qwen3-Reranker-0.6B"), ("huggingface.co", HF_MAIN + "/api/models/Qwen/Qwen3-Reranker-0.6B"),
             ("modelscope.cn", "https://modelscope.cn/api/v1/models/Qwen/Qwen3-Reranker-0.6B/repo/files?Revision=master&Recursive=True")]
    for nm, u in hosts:
        t0 = time.time()
        try:
            rq = urllib.request.Request(u, headers={"User-Agent": "nox-loader/1"})
            with urllib.request.urlopen(rq, timeout=12) as r: REACH[nm] = True; log("PROBE %-15s OK   http=%s %.1fс %s" % (nm, r.status, time.time() - t0, u.split("/")[2]))
        except urllib.error.HTTPError as ex:
            REACH[nm] = ex.code < 500 and ex.code not in (403, 407); log("PROBE %-15s %s http=%s %.1fс" % (nm, "OK(отвечает)" if REACH[nm] else "BLOCKED", ex.code, time.time() - t0))
        except Exception as ex: REACH[nm] = False; log("PROBE %-15s FAIL %s: %s" % (nm, type(ex).__name__, str(ex)[:90]))
    log("PROBE итог: " + ", ".join("%s=%s" % (k, "да" if v else "НЕТ") for k, v in REACH.items()))
    if not any(REACH.get(k) for k in ("hf-mirror", "huggingface.co")): log("!!! НИ ОДИН HF-совместимый источник недоступен с сервера: код тут не поможет — нужен исходящий путь (прокси) или side-load (deploy/ingest_local_models.sh)")
    return REACH
def sources_for(e):
    """Список (имя, kind, endpoint/id) в порядке попыток. hf-mirror ПЕРВЫЙ; huggingface.co — запасной; modelscope — ВЫКЛ (DNS-блок), включить NOX_USE_MODELSCOPE=1."""
    s = e.get("sources") or {}; out = []
    out.append(("hf-mirror", "hf", MIRROR, e["repo"]))
    if env1("NOX_TRY_HF_MAIN", "1") and REACH.get("huggingface.co", True): out.append(("huggingface.co", "hf", HF_MAIN, e["repo"]))
    for i, ex_ in enumerate([x for x in os.environ.get("NOX_EXTRA_HF_MIRRORS", "").split(",") if x.strip()]): out.append(("extra%d" % i, "hf", ex_.strip().rstrip("/"), e["repo"]))
    if s.get("direct"): out.append(("direct", "url", s["direct"], None))
    if env1("NOX_USE_MODELSCOPE") and s.get("modelscope") and REACH.get("modelscope.cn", False): out.append(("modelscope", "ms", "https://modelscope.cn", s["modelscope"]))
    if not REACH.get("hf-mirror", True) and not env1("NOX_LOAD_FORCE"): out = [x for x in out if x[0] != "hf-mirror"] or out[:1]
    return out
def ms_download(mid, allow, dest):
    base = "https://modelscope.cn/api/v1/models/" + mid
    with urllib.request.urlopen(base + "/repo/files?Revision=master&Recursive=True", timeout=30) as r: files = json.loads(r.read())["Data"]["Files"]
    for f in files:
        if f.get("Type") == "tree" or not any(fnmatch.fnmatch(f["Path"], p) or fnmatch.fnmatch(f["Path"].split("/")[-1], p) for p in allow): continue
        t = os.path.join(dest, f["Path"]); os.makedirs(os.path.dirname(t), exist_ok=True)
        if os.path.exists(t) and os.path.getsize(t) == f["Size"]: continue
        u = base + "/repo?Revision=master&FilePath=" + urllib.parse.quote(f["Path"]); h = hashlib.sha256()
        with urllib.request.urlopen(u, timeout=60) as r, open(t + ".part", "wb") as o:
            for ch in iter(lambda: r.read(8 << 20), b""): o.write(ch); h.update(ch)
        if f.get("Sha256") and h.hexdigest() != f["Sha256"]: os.replace(t + ".part", t + ".BAD_SHA"); raise RuntimeError("sha256 mismatch " + f["Path"])
        os.replace(t + ".part", t)
def prune_cache(d=None):
    """auto-prune: чистим ТОЛЬКО свой tmpfs-кэш загрузок (и служебный .cache внутри local_dir). Веса не трогаем."""
    for p in [CACHE + "/hub", CACHE + "/xet", CACHE + "/assets"] + ([d + "/.cache"] if d else []):
        try: shutil.rmtree(p, ignore_errors=True)
        except Exception: pass
def fetch_one(e):
    from huggingface_hub import snapshot_download, HfApi
    n = e["name"]; d = disk_dir(e) if DISK_FIRST else ram_dir(e)      # назначение: disk-режим = /workspace (мастер), иначе tmpfs
    if not DISK_FIRST and not d.startswith("/dev/shm"): log("SKIP", n, "- RAMDIR вне /dev/shm:", d); RES["skipped"][n] = "RAMDIR не tmpfs"; return
    info = None; allow = None; err = None; srcs = sources_for(e); tried = []
    for nm, kind, ep, rid in srcs:                      # 1) метаданные (размер/sha) — у первого, кто ответил
        if kind != "hf": continue
        try: info = HfApi(endpoint=ep).model_info(rid, files_metadata=True); allow = select_allow(e, info.siblings); break
        except Exception as ex:
            err = ex; tried.append("%s:%s" % (nm, classify_err(ex))); log("  meta", n, nm, classify_err(ex), str(ex)[:90])
            if classify_err(ex) in ("GATED", "NOTFOUND") and nm == "hf-mirror" and len(srcs) == 1: break
    if allow is None: allow = e.get("include", "").split("|") if e.get("include") else ["*.json", "*.safetensors", "*.gguf", "*.bin", "*.onnx", "*.model", "*.txt"]
    est = (sel_bytes(info.siblings, allow) / 1e9 if info else 0) or KNOWN_GB.get(n, 1.0)
    if n in GATED and info is None: why = GATED[n]; RES["failed"][n] = why; log("FAIL", n, "-", why); return
    if not D.reserve(TIER_DL, est):
        why = ("нет места на диске: ~%.1f ГБ, свободно %.1f ГБ (пол %.0f)" % (est, D.disk_free(), D.FLOOR)) if DISK_FIRST else ("too big for RAM budget: ~%.1f ГБ, RAM-бюджет %.1f ГБ (диск не используем)" % (est, D.ram_free()))
        RES["skipped"][n] = why; log("SKIP", n, "-", why); return
    try:
        os.makedirs(d, exist_ok=True); ok = False; src = None
        for nm, kind, ep, rid in srcs:
            for att in (1, 2):
                t0 = time.time()
                try:
                    log("КАЧАЮ", n, "src=%s try=%d" % (nm, att), (rid or ep), "~%.2f ГБ" % est, "->", d)
                    if kind == "hf":
                        # Run synchronously inside the bounded model worker.
                        # The former daemon-thread timeout left orphaned writes
                        # and released disk reservations while a download ran.
                        # Global DL100 worker supervises the native loader process.
                        snapshot_download(repo_id=rid, allow_patterns=allow,
                                          local_dir=d, cache_dir=CACHE + "/hub",
                                          endpoint=ep, max_workers=D.PER)
                    elif kind == "ms": ms_download(rid, allow, d)
                    else:
                        t = os.path.join(d, os.path.basename(ep.split("?")[0]))
                        with urllib.request.urlopen(ep, timeout=60) as r, open(t + ".part", "wb") as o: shutil.copyfileobj(r, o, 8 << 20)
                        os.replace(t + ".part", t)
                    if D.complete(d, e)[0]: ok = True; src = nm; break
                    log("  src", nm, "не дал полный набор файлов (verify)")
                except Exception as ex:
                    k = classify_err(ex); log("  FAILSRC", n, nm, "try%d" % att, k, "%.0fс" % (time.time() - t0), str(ex)[:110]); tried.append("%s:%s" % (nm, k))
                    if k in ("GATED", "NOTFOUND"): break
            if ok: break
        if not ok: raise RuntimeError("все источники исчерпаны [%s]" % ", ".join(tried[-6:]))
        c, nf, b = D.complete(d, e)
        ref = ref_meta(e["repo"], next((ep_ for nm_, k_, ep_, r_ in srcs if nm_ == src), MIRROR)) if info is not None else None
        bad, nfile, tb = write_manifest(e, d, info, src, ref)      # ВСЕГДА (раньше при info=None манифест sha не писался вовсе)
        if bad:
            log("SHA-MISMATCH", n, bad[:3]); quarantine(e, d); RES["failed"][n] = "sha256 не совпал (%s) -> карантин _to_delete (tmpfs)" % ",".join(bad[:2]); return
        D.manifest(e, TIER_DL, d, nf, b, "ok"); RES["won"][n] = src
        log("ГОТОВО", n, "источник=%s %.2f ГБ, %d файл. в RAM %s" % (src, tb / 1e9, nfile, d))
        with _rl: RES["downloaded"].append(n)
    except Exception as ex:
        k = classify_err(ex); why = (GATED.get(n) or "gated: нужен доступ HF") if k == "GATED" else str(ex)[:160]
        D.manifest(e, TIER_DL, d, 0, 0, "fail"); log("FAIL", n, "-", why)
        with _rl: RES["failed"][n] = why
        if not DISK_FIRST and not D.complete(d, e)[0]: shutil.rmtree(d, ignore_errors=True)    # неполное в tmpfs — наш собственный мусор (RAM), не данные
    finally: D.release(TIER_DL, est)  # shared cache pruned after all workers join, never mid-download

def download_phase(todo):
    Q = queue.Queue(); [Q.put(e) for e in todo]
    def w():
        while True:
            try: e = Q.get_nowait()
            except queue.Empty: return
            try: fetch_one(e)
            except Exception as ex: log("worker err", e["name"], ex); RES["failed"][e["name"]] = str(ex)[:100]
    ts = [threading.Thread(target=w) for _ in range(max(1, W))]; [t.start() for t in ts]; [t.join() for t in ts]
    prune_cache()

# ---------------- RAM ----------------
def warm_phase(ents):
    os.makedirs(D.RAMDIR, exist_ok=True); done, nofit, miss = [], [], []
    for e in ents:
        w, d = have(e)
        if w == "ram": done.append(e["name"]); continue
        if w != "disk": miss.append(e["name"]); continue
        if DISK_FIRST and not (e["name"] in SERVE and KNOWN_GB.get(e["name"], 99) <= HOT_MAX_GB): continue    # disk-режим: в tmpfs только мелкое резидентное
        c, nf, b = D.complete(d, e); gb = b / 1e9
        if not D.reserve("ram", gb): nofit.append(e["name"]); log("NOFIT RAM", e["name"], "%.2f ГБ, RAM-бюджет %.1f ГБ" % (gb, D.ram_free())); continue
        try:
            dst = ram_dir(e)
            for dp, dn, fn in os.walk(d):
                dn[:] = [x for x in dn if x != ".cache"]
                for f in fn:
                    if f.endswith((".incomplete", ".part")): continue
                    s = os.path.join(dp, f); t = os.path.join(dst, os.path.relpath(s, d)); os.makedirs(os.path.dirname(t), exist_ok=True)
                    if os.path.exists(t) and os.path.getsize(t) == os.path.getsize(s): continue
                    shutil.copyfile(s, t + ".part"); os.replace(t + ".part", t)
            done.append(e["name"]); log("RAM <- диск", e["name"], "%.2f ГБ" % gb)
        except Exception as ex: log("RAM err", e["name"], ex); miss.append(e["name"])
        finally: D.release("ram", gb)
    json.dump({"ts": time.strftime("%F %T"), "ramdir": D.RAMDIR, "in_ram": done, "nofit": nofit, "no_weights": miss}, open(ST + "/ram_warm.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return done, nofit, miss

# ---------------- CPU-службы ----------------
def pick_file(e, rel=None, exclude=("mmproj",)):
    alt = ram_dir(e) if DISK_FIRST else disk_dir(e)                       # запасной путь (второй в паре)
    for d in ((disk_dir(e), ram_dir(e)) if DISK_FIRST else (ram_dir(e), disk_dir(e))):
        if rel and os.path.isfile(os.path.join(d, rel)): return os.path.join(d, rel), os.path.join(alt, rel)
        fs = [f for f in D.files_of(d, e.get("include")) if not any(x in os.path.basename(f).lower() for x in exclude)] if not rel else []
        if fs: return fs[0], os.path.join(alt, os.path.relpath(fs[0], d))
    return None, None
def sh(c, t=60):
    try: return subprocess.run(["bash", "-lc", c], capture_output=True, text=True, timeout=t).stdout.strip()
    except Exception as ex: return str(ex)
def http_ok(u, t=2.0):
    try:
        with urllib.request.urlopen(u, timeout=t) as r: return r.status == 200
    except Exception: return False
def serve_phase(byname):
    out = {}; binp = R + "/bin/llama-server"
    if not os.access(binp, os.X_OK): binp = sh("command -v llama-server")
    hlp = sh("%s --help 2>&1" % binp) if binp else ""
    rer = "--reranking" if "--reranking" in hlp else ("--rerank" if "--rerank" in hlp else None)
    conf = os.path.dirname(sh("grep -rl nox_llama_swap /etc/supervisor* 2>/dev/null | grep -E '\\.conf$' | head -1") or "") or "/etc/supervisor/conf.d"
    sup = bool(sh("command -v supervisorctl")) and os.path.isdir(conf)
    ops = R + "/ops/cpu_serve"; os.makedirs(ops, exist_ok=True)
    try: shutil.copyfile(HERE + "/cpu_serve/onnx_role.py", ops + "/onnx_role.py")
    except Exception: pass
    py = R + "/venv/bin/python" if os.access(R + "/venv/bin/python", os.X_OK) else "python3"
    os.makedirs(R + "/agent/out", exist_ok=True)
    for name, sp in SERVE.items():
        e = byname.get(name); role = sp["role"]; rec = {"role": role, "model": name, "port": sp["port"], "device": "cpu", "url": "http://127.0.0.1:%d" % sp["port"]}
        if not e or not have(e)[0]: rec.update(status="no_weights", why="весов нет на диске/в RAM"); out[role] = rec; continue
        if sp["kind"] == "llama":
            if not binp: rec.update(status="skip", why="нет llama-server"); out[role] = rec; continue
            a = [x if x != "--RERANK--" else rer for x in sp["args"]]
            if None in a: rec.update(status="skip", why="этот llama-server без --reranking/--rerank"); out[role] = rec; continue
            rp, dp_ = pick_file(e)
            if not rp: rec.update(status="no_weights", why="нет .gguf"); out[role] = rec; continue
            mm = ""
            if sp.get("mmproj"):
                me = byname.get(sp["mmproj"]); mp_r, mp_d = pick_file(me, exclude=()) if me else (None, None)
                if mp_r: mm = ' --mmproj "$MP"; '
                else: rec.update(status="skip", why="нет mmproj"); out[role] = rec; continue
            cmd = 'M="%s"; [ -f "$M" ] || M="%s"; ' % (rp, dp_)
            if sp.get("mmproj"): cmd += 'MP="%s"; [ -f "$MP" ] || MP="%s"; ' % (mp_r, mp_d)
            cmd += 'CUDA_VISIBLE_DEVICES="" exec nice -n 10 %s -m "$M"%s --host 127.0.0.1 --port %d -ngl 0 -t %s -c 4096 --parallel 1 %s' % (binp, (" --mmproj \"$MP\"" if sp.get("mmproj") else ""), sp["port"], THR, " ".join(a))
        else:
            rp, dp_ = pick_file(e, sp["file"])
            if not rp: rec.update(status="no_weights", why="нет " + sp["file"]); out[role] = rec; continue
            cmd = 'M="%s"; [ -f "$M" ] || M="%s"; CUDA_VISIBLE_DEVICES="" exec nice -n 10 %s %s/onnx_role.py --role %s --model "$M" --port %d --threads 2' % (rp, dp_, py, ops, sp["onnx_role"], sp["port"])
        if http_ok(rec["url"] + "/health") and not env1("NOX_LOAD_FORCE"): rec.update(status="up", why="уже отвечает (не трогаю)"); out[role] = rec; continue
        pg = "nox_cpu_" + role
        if not sup: rec.update(status="skip", why="нет supervisor: запуск вручную: " + cmd[:160]); out[role] = rec; continue
        body = "[program:%s]\ncommand=/bin/bash -lc '%s'\nenvironment=CUDA_VISIBLE_DEVICES=\"\"\ndirectory=%s\nautostart=true\nautorestart=true\nstdout_logfile=%s/agent/out/%s.log\nstderr_logfile=%s/agent/out/%s.err\n" % (pg, cmd.replace("'", "'\\''"), R, R, pg, R, pg)
        cf = "%s/%s.conf" % (conf, pg); old = open(cf).read() if os.path.exists(cf) else None
        if old != body:
            open(cf, "w").write(body); sh("supervisorctl reread >/dev/null 2>&1")
            sh("supervisorctl %s %s 2>&1" % ("restart" if old is not None else "add", pg))   # ТОЛЬКО свой процесс; swap/тело/guard не трогаем
        else: sh("supervisorctl start %s >/dev/null 2>&1" % pg)
        for _ in range(40):
            if http_ok(rec["url"] + "/health"): break
            time.sleep(2)
        up = http_ok(rec["url"] + "/health"); rec.update(status="up" if up else "down", why="" if up else "не поднялся за 80с, см. agent/out/%s.err" % pg); out[role] = rec
        log("СЛУЖБА", role, name, ":%d" % sp["port"], rec["status"], rec["why"])
    json.dump({"ts": time.strftime("%F %T"), "device": "cpu", "roles": out}, open(ST + "/cpu_roles.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out

# ---------------- /health, VRAM ----------------
def health_roles():
    try:
        with urllib.request.urlopen(RZ + "/health", timeout=6) as r: b = json.loads(r.read()).get("brain") or {}
        return b.get("roles") or {}, b
    except Exception:
        try:
            rep = json.load(open(ST + "/integration_report.json", encoding="utf-8")); rr = {k: "ACTIVE" for k in rep.get("roles_closed") or {}}; rr.update({k: "HOLD" for k in rep.get("roles_missing") or []})
            return rr, {"src": "integration_report.json"}
        except Exception: return None, {}
def other_dl():
    me = {os.getpid(), os.getppid()}; out = []
    for p in glob.glob("/proc/[0-9]*/cmdline"):
        try:
            pid = int(p.split("/")[2]); c = open(p, "rb").read().replace(b"\0", b" ").decode("utf-8", "replace")
        except Exception: continue
        if pid in me: continue
        if re.search(r"python\S*\s+(\S*/)?(dl_daemon|download_all)\.py", c): out.append(str(pid))
    return ",".join(out)
def vram():
    o = sh("nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits 2>/dev/null | head -1")
    try: return int(o)
    except Exception: return None

# ---------------- карта загрузок ----------------
def status_of(e, role, assume_hold, live):
    n = e["name"]; t = tier(e)
    if live:
        w, _ = have(e)
        if w: return "LOADED (%s%s)" % ("диск" if w == "disk" else "RAM", "+RAM" if os.path.isdir(ram_dir(e)) and w == "disk" and D.complete(ram_dir(e), e)[0] else "")
        return "MISSING"
    if role in assume_hold: return "MISSING"
    return "present*" if n in ("body", "opus-35b", "glm-47", "qwq-32b", "qwen3-30b-a3b", "coder-30b", "gen_fuser") else "role ACTIVE; запись не проверена"
def emit_map(path, assume_hold=None, live=False):
    mp = load_map(); rows = []; miss_gb = 0.0; heavy_gb = 0.0; gpu = []
    for i, e in enumerate(mp, 1):
        role = role_of(e); st = status_of(e, role, assume_hold or [], live); t = tier(e); n = e["name"]
        gb = KNOWN_GB.get(n)
        if live:
            g = gb_of(e); gb = g if g is not None else gb
        if t == "GPU": run = "GPU/swap (существующий; не трогаем)"; mode = "-"
        elif t == "HEAVY": run = "VRAM требуется (компромисс, одобрение Создателя)"; mode = "-"
        elif n in SERVE: run = "CPU/RAM"; mode = "резидент llama-server -ngl 0 :%d" % SERVE[n]["port"] if SERVE[n]["kind"] == "llama" else "резидент onnx_role.py :%d" % SERVE[n]["port"]
        else: run = "CPU/RAM"; mode = WEIGHTS_ONLY_NOTE.get(n, "веса на диске+RAM, загрузка по вызову (CPU)")
        if n in HF_REMOTE_CODE and t == "CPU": mode += "; без *.py (remote-code не качаем)"
        if n in GATED: mode += "; " + GATED[n]
        sc = e.get("sources") or {}
        won = RES["won"].get(n) or ((json.load(open(ST + "/load_all_models_report.json")).get("won") or {}).get(n) if live and os.path.exists(ST + "/load_all_models_report.json") else None)
        src = ("%s; " % ("победил: " + won if won else "")) + "hf-mirror -> HF `%s`" % e["repo"] + (" `%s`" % e["include"] if e.get("include") else "") + (" -> ModelScope `%s`%s [выкл]" % (sc["modelscope"], "" if sc.get("modelscope_verified") else " UNVERIFIED") if sc.get("modelscope") else "") if (st == "MISSING" or won) else "-"
        ver = "HF API 2026-12-04" if (role in HOLD_ASSUMED and role_of(e) in HOLD_ASSUMED) else "карта V12 2026-12-03"
        sz = ("%.2f" % gb) if gb is not None else "n/v"
        rows.append((i, n, role, e["repo"], sz, run, mode, st, src, ver))
        if st == "MISSING":
            if t == "CPU": miss_gb += gb or 0
            elif t == "HEAVY": heavy_gb += gb or 0
            if t != "CPU": gpu.append((n, role, gb, HEAVY.get(n, "GPU-тир (совет/тело, обслуживает swap)")))
    L = ["# NOX HELION — КАРТА ЗАГРУЗОК (docs/NOX_DOWNLOAD_MAP.md)", "",
         "Источник истины: `deploy/model_map.json` (+ роли `deploy/razum/roles.py`). Эта таблица генерируется `deploy/load_all_models.py --emit-map` (тот же код, что грузит модели).",
         "Снимок: %s. Статус %s." % (time.strftime("%F"), "ЖИВОЙ (по диску сервера)" if live else "по /health: 10 ролей ACTIVE, 25 HOLD (HOLD-роль => все её записи MISSING). Записи ролей ACTIVE помечены *: хотя бы одна запись роли на диске, какая именно — проверит скрипт на сервере."), ""]
    ms = [r for r in rows if r[7] == "MISSING"]; cpu = [r for r in ms if not r[5].startswith(("GPU", "VRAM"))]
    L += ["## Политика: " + ("диск-мастер + CPU (NOX_PLACEMENT=disk, см. docs/NOX_COMPUTE_ARCHITECTURE.md)" if DISK_FIRST else "RAM-only, диск скуден (режим по умолчанию; диск-мастер: NOX_PLACEMENT=disk, docs/NOX_COMPUTE_ARCHITECTURE.md)"), "",
          ("- Загрузка идёт в `/workspace/nox/<path из карты>` (диск = мастер, CPU-службы читают mmap с диска); в tmpfs только резидентное мелкое (<= NOX_RAM_HOT_MAX_GB). Пол свободного диска NOX_DL_FLOOR_GB." if DISK_FIRST else "- Загрузка идёт сразу в tmpfs `/dev/shm/nox/<имя>` (кэш `/dev/shm/nox_cache`, чистится после каждой модели). Веса на `/workspace` НЕ пишутся (диск 96%%). Не влезло в RAM-бюджет (min(свободно tmpfs, MemAvailable-%s ГБ)) -> `SKIP too big for RAM budget`." % os.environ.get("NOX_RAM_HEADROOM_GB", "40")),
          "- Источники по порядку: **hf-mirror.com** (основной; задан ДО импорта huggingface_hub и явным `endpoint=`) -> huggingface.co (запасной) -> direct/extra mirrors -> ModelScope (в карте, но ВЫКЛ в цикле: с сервера DNS-блок; `NOX_USE_MODELSCOPE=1`). Проба достижимости идёт первой строкой лога.",
          "- **HOT-набор на диске** = тело (body, GGUF на :8104) + веса ролей, которые сейчас ACTIVE (state/integration_report.json / /health) + то, что держит открытым запущенный сервис. Всё остальное, что докачивается заново, на диске не хранится: `deploy/disk_cleanup.sh --plan`.",
          "- Нет источника на зеркале -> side-load: `deploy/ingest_local_models.sh <папка>` (файлы владельца -> RAM-дерево/роли без докачки).", ""]
    L += ["## Итог", "", "- Записей в карте: %d; MISSING: **%d**; из них в авто-прогон (CPU/RAM): **%d**, нужно диска **%.1f ГБ** (в RAM-тир ложатся все, что влезают в бюджет RAM)." % (len(rows), len(ms), len(cpu), miss_gb),
          "- Требуют VRAM / не в авто-прогоне: %d записей MISSING, +%.1f ГБ диска если качать только на диск (`NOX_LOAD_HEAVY=1`)." % (len(ms) - len(cpu), heavy_gb), ""]
    L += ["## Требуют VRAM (компромисс, одобрение Создателя) — НЕ в авто-прогоне", "", "| модель | роль | ГБ | причина |", "|---|---|---|---|"]
    L += ["| %s | %s | %s | %s |" % (n, r, ("%.1f" % g) if g else "n/v", w) for n, r, g, w in gpu] or ["| - | - | - | - |"]
    L += ["", "## Все модели", "", "| # | модель | роль | repo | ГБ на диске | где работает | режим | статус | источник докачки | repo проверен |", "|---|---|---|---|---|---|---|---|---|---|"]
    L += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    L += ["", "## Примечания", "",
          "- ГБ = только выбранные файлы (не весь репозиторий): GGUF по `include`; HF-репозитории — один формат весов (safetensors, иначе pytorch_model*.bin, иначе onnx) + конфиги/токенайзер; `*.py` из репозиториев не качаются (недоверенный код). `n/v` = не измерялось (роль ACTIVE).",
          "- Скачанное недоверенно: каталог на модель (`models/...`), sha256 каждого файла в `state/model_shas/<имя>.json`, строка в `state/downloaded_manifest.tsv`. Битое -> `models/_to_delete/` (не удаляется).",
          "- RAM-тир: копия в tmpfs `%s/<имя>` (диск остаётся мастером). Резидентные CPU-службы на портах 8301-8309 (вне скана brain_boot 8090-8200, чтобы не перехватывать роли совета); конфиг supervisor `nox_cpu_<роль>`; реестр `state/cpu_roles.json`." % "/dev/shm/nox",
          "- GATED: skywork-vl-reward (auto-лицензия), prompt-guard (ручное одобрение Meta) — без HF-доступа владельца скрипт пропускает с причиной; ключи не используются.",
          "- Рантайм не проверен на сервере (нет доступа): llama-server `--reranking` для Qwen3-Reranker GGUF и CPU-инференс Qwen3-VL-8B/Qwen3-TTS/PaddleOCR-VL — UNVERIFIED до первого запуска; скрипт честно помечает службу down и роль остаётся ACTIVE по весам.",
          "- stt/tts/ocr/segment/visfeat/summarizer/pairrank/jailbreak/factcheck: резидентной службы в этой задаче нет (нужны библиотеки onnx-asr / whisper.cpp-server / transformers) — веса на диске+RAM, роль ACTIVE по весам (так считает brain_boot).",
          "- Побочное наблюдение: `download_all.py`/`dl_daemon.py` переключают зеркало через `os.environ['HF_ENDPOINT']` во время работы, а huggingface_hub читает его при импорте — зеркало, вероятно, не срабатывало; `load_all_models.py` передаёт `endpoint=` явно."]
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")
    return len(rows), len(ms), miss_gb, heavy_gb

# ---------------- main ----------------
def start_body_guard():
    """сторож тела :8104: каждые 5 с смотрим запас cgroup; опасно мало -> убираем СВОИ недокачанные файлы в tmpfs (RAM-мусор загрузчика) и выходим. Тело и чужие процессы не трогаем."""
    import ram_budget as RB
    def g():
        while True:
            time.sleep(5)
            try:
                if RB.critical():
                    log("!!! СТОРОЖ ТЕЛА: запас cgroup-памяти ниже безопасного — аварийная остановка загрузчика (тело :8104 не трогаем)")
                    for dp, dn, fn in os.walk(D.RAMDIR):
                        for f in fn:
                            if f.endswith((".incomplete", ".part")):
                                try: os.unlink(os.path.join(dp, f))
                                except OSError: pass
                    for dp, dn, fn in os.walk(CACHE):
                        for f in fn:
                            try: os.unlink(os.path.join(dp, f))
                            except OSError: pass
                    os._exit(3)
            except Exception: pass
    threading.Thread(target=g, daemon=True).start()
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--plan", action="store_true"); ap.add_argument("--warm-only", action="store_true")
    ap.add_argument("--emit-map"); ap.add_argument("--assume-hold", action="store_true")
    ap.add_argument("--only", action="append", metavar="MODEL_NAME", default=[],
                    help="Load only exact model name(s) from model_map.json, never whole 91-model pool")
    a = ap.parse_args()
    if a.emit_map: print(emit_map(a.emit_map, HOLD_ASSUMED if a.assume_hold else [], live=not a.assume_hold)); return 0
    log("=== load_all_models start root=%s ramdir=%s workers=%d ===" % (R, D.RAMDIR, W))
    import ram_budget as RB; _bj = RB.compute(D.RAMDIR); log("RAM-бюджет (cgroup):", json.dumps(_bj, ensure_ascii=False)); [log(w_) for w_ in _bj["warnings"]]
    if not a.plan: start_body_guard()
    v0 = vram(); r0, b0 = health_roles(); a0 = sorted(k for k, v in (r0 or {}).items() if v == "ACTIVE")
    log("до: /health roles ACTIVE=%s HOLD=%s | VRAM занято МБ=%s | диск своб %.1f ГБ | RAM-бюджет %.1f ГБ" % (len(a0) if r0 else "?", len([1 for v in (r0 or {}).values() if v != "ACTIVE"]) if r0 else "?", v0, D.disk_free(), D.ram_free()))
    probe()                                   # ПЕРВЫМ делом: что достижимо с сервера (hf-mirror -> huggingface.co -> modelscope)
    mp = load_map(); byname = {e["name"]: e for e in mp}
    if len(byname) != len(mp):
        log("HOLD_MODEL_MAP_DUPLICATE_NAMES"); return 2
    if a.only:
        requested = set(a.only)
        missing = requested - set(byname)
        if missing:
            log("HOLD_UNKNOWN_MODEL_NAME", ",".join(sorted(missing))); return 2
        mp = [e for e in mp if e["name"] in requested]
        byname = {e["name"]: e for e in mp}
        log("EXACT_MODEL_SELECTION", ",".join(sorted(requested)))
    plan = []; excl = {}
    for e in mp:
        if vacated(e): excl[e["name"]] = "вытеснен vacate.py (restore вручную)"; continue
        if e["name"] in SKIP: excl[e["name"]] = "NOX_LOAD_SKIP: только по слову Создателя"; continue
        w, _ = have(e)
        if w: RES["present"].append(e["name"]); continue
        t = tier(e)
        if t == "GPU" and not env1("NOX_LOAD_GPU_TIER"): excl[e["name"]] = "GPU-тир (совет/тело, обслуживает swap): требует VRAM — вне авто-прогона (NOX_LOAD_GPU_TIER=1 = только диск)"; continue
        if t == "HEAVY" and not env1("NOX_LOAD_HEAVY"): excl[e["name"]] = "VRAM (компромисс, одобрение Создателя): " + HEAVY[e["name"]]; continue
        plan.append(e)
    plan.sort(key=lambda e: (e.get("load_rank", 100), KNOWN_GB.get(e["name"], 5.0), e["name"]))
    log("ПЛАН: в карте %d | уже есть %d | к загрузке %d (~%.1f ГБ) | вне авто-прогона %d" % (len(mp), len(RES["present"]), len(plan), sum(KNOWN_GB.get(e["name"], 0) for e in plan), len(excl)))
    for e in plan: log("  MISSING %-26s %-12s ~%s ГБ" % (e["name"], role_of(e), KNOWN_GB.get(e["name"], "?")))
    for n, w in excl.items(): log("  ИСКЛЮЧЕНО %-24s %s" % (n, w))
    if a.plan: return 0
    busy = other_dl()
    if not a.warm_only:
        if busy and not env1("NOX_LOAD_FORCE"): log("ПРОПУСК скачивания: уже идёт dl_daemon/download_all (pid %s) и качает ту же карту; не мешаю. NOX_LOAD_FORCE=1 чтобы качать параллельно, либо повторите запуск позже." % busy)
        else: download_phase(plan)
    # --- RAM: сначала резидентные основные, потом по размеру; совет (GPU-тир) в RAM не кладём
    cand = [e for e in mp if tier(e) == "CPU" and not vacated(e) and have(e)[0]]
    cand.sort(key=lambda e: (0 if e["name"] in SERVE or e["name"] in [s.get("mmproj") for s in SERVE.values()] else 1, KNOWN_GB.get(e["name"], 5.0)))
    ram_done, nofit, nowt = warm_phase(cand) if env1("NOX_LOAD_WARM", "1") else ([], [], [])
    # --- службы
    svc = serve_phase(byname) if env1("NOX_LOAD_SERVE", "1") else {}
    # --- перерегистрация ролей (brain_boot: топология + integration_report -> /health)
    if env1("NOX_LOAD_SERVE", "1"):
        log("brain_boot:", sh("python3 -I %s/razum/brain_boot.py 2>&1 | tail -2" % HERE, 120).replace("\n", " | "))
    else:
        log("brain_boot: SKIP_DOWNLOAD_ONLY")
    # --- самопроверка
    time.sleep(1); r1, b1 = health_roles(); a1 = sorted(k for k, v in (r1 or {}).items() if v == "ACTIVE"); h1 = sorted(k for k, v in (r1 or {}).items() if v != "ACTIVE")
    v1 = vram(); new = sorted(set(a1) - set(a0)); still = {}
    for r in h1:
        names = [e["name"] for e in mp if role_of(e) == r]
        still[r] = {n: (RES["failed"].get(n) or RES["skipped"].get(n) or excl.get(n) or ("скачивание отложено (dl_daemon)" if busy else "нет весов")) for n in names}
    log("=== САМОПРОВЕРКА ===")
    if r1 is None: log("/health (%s) не отвечает: роли не перепроверены; смотрите state/integration_report.json" % RZ)
    else:
        log("роли ACTIVE: %d -> %d; стали ACTIVE: %s" % (len(a0), len(a1), ", ".join(new) or "нет"))
        for r, m in still.items(): log("  ещё HOLD %-14s %s" % (r, "; ".join("%s: %s" % kv for kv in m.items())[:300]))
    log("CPU-службы:", ", ".join("%s:%s" % (k, v["status"]) for k, v in svc.items()) or "не запускались")
    log("VRAM занято МБ: до=%s после=%s (%s)" % (v0, v1, "не изменилось" if v0 == v1 else ("ИЗМЕНИЛОСЬ на %s МБ — проверьте (тело/swap могли двигаться сами)" % (None if v0 is None or v1 is None else v1 - v0))))
    log("итог загрузки: скачано %d | было %d | не скачано %d | нет места %d | в RAM %d | не влезло в RAM %d" % (len(RES["downloaded"]), len(RES["present"]), len(RES["failed"]), len(RES["skipped"]), len(ram_done), len(nofit)))
    for n, w in RES["failed"].items(): log("  FAIL", n, "-", w)
    json.dump({"ts": time.strftime("%F %T"), **RES, "excluded": excl, "in_ram": ram_done, "ram_nofit": nofit, "services": svc, "active_before": a0, "active_after": a1,
               "newly_active": new, "still_hold": still, "vram_mb": [v0, v1]}, open(ST + "/load_all_models_report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    live = ST + "/NOX_DOWNLOAD_MAP.live.md"; emit_map(live, [], live=True); log("живая карта загрузок:", live)
    if env1("NOX_LOAD_UPDATE_DOC"):
        t = os.path.join(HERE, "..", "docs", "NOX_DOWNLOAD_MAP.md")
        try: shutil.copyfile(live, t); log("обновлён", os.path.abspath(t), "(появится diff в git — закоммитьте или `git checkout`)")
        except Exception as ex: log("не обновил docs:", ex)
    log("=== load_all_models end; лог:", LOGF, "===")
    return 0
if __name__ == "__main__": sys.exit(main())
