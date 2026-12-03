# -*- coding: utf-8 -*-
"""brain_boot: авто-разводка мозга NOX. Только stdlib. Ничего не выдумывает: не ответило -> status=down.
Опрашивает swap (NOX_SWAP_URL, по умолчанию http://127.0.0.1:8200/v1/models), сканирует порты 8090-8200
(/v1/models, /health), строит state/nox_topology.json:
 {body_url, body, advisors:{opus,glm,coder,qwq,cascade,ctx}, svod_models, ports, swap, ts}
advisor = {status: up|down, url, model, via: direct|swap, kind: resident|swap, vram_gb, port, why}
razum_service/smart_chat/svod/council_bridge читают файл через common.topology() (env перекрывает)."""
import json, os, re, sys, time, urllib.request
import concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
OUT = os.environ.get("NOX_TOPOLOGY") or (ROOT + "/state/nox_topology.json")
HOST = os.environ.get("NOX_HOST", "127.0.0.1")
SWAP = os.environ.get("NOX_SWAP_URL", f"http://{HOST}:8200").rstrip("/")
SCAN = (int(os.environ.get("NOX_SCAN_FROM", 8090)), int(os.environ.get("NOX_SCAN_TO", 8200)))
ROLES = ("opus", "glm", "coder", "qwq", "cascade", "ctx")
DEFAULT_PORT = {"body": 8104, "opus": 8192, "glm": 8191, "coder": 8193, "cascade": 8194}
PAT = {  # роль по имени модели (нижний регистр)
    "opus": r"opus", "glm": r"glm", "qwq": r"qwq",
    "coder": r"coder|codestral|deepseek-coder", "cascade": r"cascade",
    "ctx": r"\bctx\b|long|128k|256k|1m\b|context",
    "body": r"\bnox\b|helion|body|тело",
}
SVOD_DIRS = {"skywork": "models/svod/Skywork-Reward", "nli": "models/svod/mDeBERTa-xnli", "bge": "models/svod/bge-m3",
             "reranker": "models/svod/bge-reranker", "genfuser": "models/svod/genfuser"}

def get(u, t=2.0):
    try:
        with urllib.request.urlopen(u, timeout=t) as r:
            raw = r.read(200000).decode("utf-8", "replace")
        try: return r.status, json.loads(raw)
        except Exception: return r.status, raw[:200]
    except Exception:
        return None, None

def model_list(base):
    """-> [ {id, size_gb|None} ] или None (не отвечает)."""
    st, j = get(base + "/v1/models")
    if st != 200 or not isinstance(j, dict): return None
    out = []
    for m in (j.get("data") or j.get("models") or []):
        mid = m.get("id") or m.get("model") or m.get("name")
        if not mid: continue
        sz = (m.get("meta") or {}).get("size") or m.get("size")
        out.append({"id": mid, "size_gb": round(sz / 1e9, 1) if isinstance(sz, (int, float)) and sz > 1e6 else None})
    return out

def guess_vram(mid, size_gb):
    """ГБ VRAM под модель: реальный размер файла (+15%) если сообщён, иначе оценка по «NNb» (~0.6 ГБ/млрд, Q4) — помечено est."""
    if size_gb: return round(size_gb * 1.15, 1), "meta"
    m = re.search(r"(\d+(?:\.\d+)?)\s*b\b", mid.lower())
    return (round(float(m.group(1)) * 0.6, 1), "est") if m else (None, "unknown")

def role_of(mid):
    low = mid.lower()
    for r in ROLES + ("body",):
        if re.search(PAT[r], low): return r
    return None

def probe_port(p):
    base = f"http://{HOST}:{p}"
    ml = model_list(base)
    st, _ = get(base + "/health", 1.5)
    if ml is None and st is None:
        return None
    return {"port": p, "health": st, "models": ml}

def build():
    t0 = time.time()
    ports = {}
    with cf.ThreadPoolExecutor(max_workers=64) as ex:
        for r in ex.map(probe_port, range(SCAN[0], SCAN[1] + 1)):
            if r: ports[str(r["port"])] = r
    swap_models = model_list(SWAP)
    swap_port = int(re.search(r":(\d+)$", SWAP).group(1)) if re.search(r":(\d+)$", SWAP) else 8200
    topo = {"ts": t0, "host": HOST,
            "swap": {"url": SWAP, "status": "up" if swap_models is not None else "down",
                     "models": [m["id"] for m in (swap_models or [])]},
            "ports": {k: {"health": v["health"], "models": [m["id"] for m in (v["models"] or [])]} for k, v in ports.items()},
            "advisors": {}, "body_url": None}
    # 1) резидентные (прямые порты, кроме swap)
    direct = {}  # role -> entry
    for k, v in sorted(ports.items(), key=lambda kv: int(kv[0])):
        p = int(k)
        if p == swap_port: continue
        for m in (v["models"] or [{"id": None, "size_gb": None}]):
            r = role_of(m["id"]) if m["id"] else None
            if r is None:  # безымянная/неопознанная -> только если порт дефолтный для роли
                r = next((n for n, dp in DEFAULT_PORT.items() if dp == p), None)
            if r and r not in direct:
                vr, src = guess_vram(m["id"] or "", m["size_gb"])
                direct[r] = {"status": "up", "url": f"http://{HOST}:{p}", "model": m["id"], "via": "direct", "kind": "resident",
                             "vram_gb": vr, "vram_src": src, "port": p, "why": "port-scan"}
    # 2) swap: что обслуживает по имени модели
    viaswap = {}
    for m in (swap_models or []):
        r = role_of(m["id"])
        if r and r not in viaswap:
            vr, src = guess_vram(m["id"], m["size_gb"])
            viaswap[r] = {"status": "up", "url": SWAP, "model": m["id"], "via": "swap", "kind": "swap",
                          "vram_gb": vr, "vram_src": src, "port": swap_port, "why": "swap /v1/models"}
    for r in ROLES:
        topo["advisors"][r] = direct.get(r) or viaswap.get(r) or {"status": "down", "why": "не найден ни на портах, ни в swap"}
    b = direct.get("body") or viaswap.get("body")
    if b:
        topo["body"] = b; topo["body_url"] = b["url"]
    else:
        topo["body"] = {"status": "down", "why": "тело не найдено"}
    # 3) модели свода (веса на диске)
    topo["svod_models"] = {}
    for k, rel in SVOD_DIRS.items():
        p = os.environ.get("NOX_SVOD_" + k.upper(), rel)
        p = p if os.path.isabs(p) else f"{ROOT}/{p}"
        topo["svod_models"][k] = {"path": p, "status": "up" if os.path.isdir(p) else "down"}
    topo["took_s"] = round(time.time() - t0, 2)
    return topo

def main():
    topo = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    json.dump(topo, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    up = [k for k, v in topo["advisors"].items() if v["status"] == "up"]
    print(f"brain_boot: body={'up' if topo['body_url'] else 'DOWN'} swap={topo['swap']['status']} advisors up={up} "
          f"down={[k for k in topo['advisors'] if k not in up]} ports={len(topo['ports'])} -> {OUT}")
    return topo

if __name__ == "__main__":
    main()
