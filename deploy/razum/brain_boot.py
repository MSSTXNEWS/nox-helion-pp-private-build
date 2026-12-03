# -*- coding: utf-8 -*-
"""brain_boot: авто-разводка мозга NOX. Только stdlib. Ничего не выдумывает: не ответило -> status=down.
Опрашивает swap (NOX_SWAP_URL, по умолчанию http://127.0.0.1:8200/v1/models), сканирует порты 8090-8200
(/v1/models, /health), строит state/nox_topology.json:
 {body_url, body, advisors:{opus,glm,coder,qwq,cascade,ctx,+<имя из model_map>}, by_role, svod_models, ports, swap, ts}
by_role: функциональные роли из deploy/model_map.json (roles.py) -> лучшая ДОСТУПНАЯ модель (на диске/в swap). + state/integration_report.json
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
import roles as R
REPORT = os.environ.get("NOX_INTEGRATION_REPORT") or (ROOT + "/state/integration_report.json")
# ступени свода -> роль (what stage needs); svod_models остаётся для обратной совместимости (ключи старые)
STAGE_ROLE = {"skywork": "reward", "nli": "nli", "bge": "embed", "reranker": "reranker", "genfuser": "fuser"}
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
    # 3) model_map.json -> роли (by_role): лучшая ДОСТУПНАЯ модель на роль; live = swap/порты, disk = полные веса на диске
    entries, map_path = R.load_map()
    live_ids = {}   # id модели -> url (прямые порты первыми, swap — если нет прямого)
    for k, v in sorted(ports.items(), key=lambda kv: int(kv[0])):
        for m in (v["models"] or []):
            if m.get("id") and int(k) != swap_port: live_ids.setdefault(m["id"], f"http://{HOST}:{k}")
    for m in (swap_models or []): live_ids.setdefault(m["id"], SWAP)
    # A 7B ctx and the chosen 14B holder can coexist; the generic role's discovery order is irrelevant.
    holder_url = live_ids.get("ctx-14b-1m")
    if holder_url:
        via = "swap" if holder_url == SWAP else "direct"
        holder = {"model":"ctx-14b-1m", "status":"up", "url":holder_url, "via":via,
                  "evidence":"listed_in_route"}
        if via == "direct":
            status, props = get(holder_url + "/props", 2)
            if status == 200 and isinstance(props,dict):
                settings = props.get("default_generation_settings") or {}
                count = settings.get("n_ctx") if isinstance(settings,dict) else None
                port = holder_url.rsplit(":", 1)[-1]
                listed = {m["id"] for m in ports[port]["models"]}
                props_model = props.get("model")
                belongs_to_holder = (props_model == holder["model"] or
                                     (props_model is None and listed == {holder["model"]}))
                if belongs_to_holder and type(count) is int and count > 0:
                    holder["n_ctx"] = count
        topo["context_holder"] = holder
    by_role, rows = R.resolve(entries, ROOT, live_ids)
    topo["by_role"] = by_role
    topo["model_map"] = {"path": map_path, "n": len(entries)}
    # 3a) живые советники из карты, которых нет среди фиксированных ролей -> advisors[<имя из карты>] (совет подхватит сам)
    used = {(a.get("model"), a.get("port")) for a in topo["advisors"].values() if a.get("status") == "up"}
    HINT = dict(PAT, cascade=PAT["cascade"] + r"|qwen3-30b-a3b", ctx=r"^ctx", coder=r"^coder-\d+b|^coder-30b|nemotron-code")
    for r in sorted(rows, key=lambda r: -r["size_b"]):
        if r["role"] not in ("advisor", "code") or not r["live_id"] or r["name"] in topo["advisors"]:
            continue
        ent = None
        for k, v in sorted(ports.items(), key=lambda kv: int(kv[0])):
            if int(k) != swap_port and any(m["id"] == r["live_id"] for m in (v["models"] or [])):
                ms = next(m for m in v["models"] if m["id"] == r["live_id"])
                vr, src = guess_vram(ms["id"], ms["size_gb"])
                ent = {"status": "up", "url": f"http://{HOST}:{k}", "model": ms["id"], "via": "direct", "kind": "resident", "vram_gb": vr, "vram_src": src, "port": int(k), "why": "model_map"}
                break
        if ent is None:
            ms = next((m for m in (swap_models or []) if m["id"] == r["live_id"]), None)
            if ms:
                vr, src = guess_vram(ms["id"], ms["size_gb"])
                if src != "meta" and r["size_b"]: vr, src = round(r["size_b"] * 0.6, 1), "est"
                ent = {"status": "up", "url": SWAP, "model": ms["id"], "via": "swap", "kind": "swap", "vram_gb": vr, "vram_src": src, "port": swap_port, "why": "model_map"}
        if ent and (ent["model"], ent["port"]) not in used:
            ent["map_name"] = r["name"]; ent["size_b"] = r["size_b"]
            fixed = next((fr for fr in ROLES if topo["advisors"][fr].get("status") != "up" and re.search(HINT[fr], r["name"].lower())), None)
            if fixed:   # карта знает, что эта живая модель = фиксированная роль, а по имени в swap роль не опознали
                ent["why"] = "model_map->" + fixed; topo["advisors"][fixed] = ent
            else:
                topo["advisors"][r["name"]] = ent
            used.add((ent["model"], ent["port"]))
    topo["extra_advisors"] = sorted((k for k, v in topo["advisors"].items() if k not in ROLES and v.get("status") == "up"),
                                    key=lambda k: -float(topo["advisors"][k].get("size_b") or 0))
    # 3b) модели свода: ступень -> роль -> путь (веса на диске). Нет роли -> status down (HOLD в svod)
    topo["svod_models"] = {}
    for k, rel in SVOD_DIRS.items():
        b = by_role.get(STAGE_ROLE[k])
        p = os.environ.get("NOX_SVOD_" + k.upper()) or (b["path"] if b else rel)
        p = p if os.path.isabs(p) else f"{ROOT}/{p}"
        topo["svod_models"][k] = {"path": p, "status": "up" if os.path.isdir(p) else "down", "role": STAGE_ROLE[k],
                                  "model": b["name"] if b else None}
    topo["_rows"] = rows
    topo["took_s"] = round(time.time() - t0, 2)
    return topo

def integration_report(topo):
    """state/integration_report.json: какие роли закрыты какой моделью и что ждёт докачки/запуска."""
    rows = topo.get("_rows") or []
    by = topo.get("by_role") or {}
    allroles = sorted({r["role"] for r in rows})
    closed = {k: {"model": v["name"], "status": v["status"], "alternates": v["alternates"]} for k, v in by.items() if k not in ("voice", "svod")}
    missing_roles = [r for r in allroles if r not in by]
    waiting = [{"name": r["name"], "role": r["role"], "status": r["status"], "path": r["path"]} for r in rows if not r["available"]]
    stages = {}
    for st, role in (("rank", "reward"), ("rerank", "reranker"), ("nli", "nli"), ("dedup", "embed"), ("fuse", "fuser")):
        stages[st] = {"role": role, "model": (by.get(role) or {}).get("name"), "state": "ACTIVE" if role in by else "HOLD:нет модели роли (ждёт докачки)"}
    adv = {k: {"model": v.get("model"), "via": v.get("via"), "map_name": v.get("map_name")} for k, v in topo["advisors"].items() if v.get("status") == "up"}
    return {"ts": time.time(), "model_map": topo.get("model_map"), "swap": topo["swap"]["status"], "body": "up" if topo.get("body_url") else "down",
            "roles_closed": closed, "roles_missing": missing_roles, "waiting_for_download": waiting, "svod_stages": stages,
            "council_advisors_live": adv, "extra_advisors_from_map": topo.get("extra_advisors", []),
            "counts": {"map": len(rows), "available": sum(1 for r in rows if r["available"]), "waiting": len(waiting)}}

def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    json.dump(obj, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, path)

def main():
    topo = build()
    rep = integration_report(topo)
    topo.pop("_rows", None)
    write_json(OUT, topo)
    write_json(REPORT, rep)
    up = [k for k, v in topo["advisors"].items() if v["status"] == "up"]
    print(f"brain_boot: body={'up' if topo['body_url'] else 'DOWN'} swap={topo['swap']['status']} advisors up={up} "
          f"down={[k for k in topo['advisors'] if k not in up]} ports={len(topo['ports'])} -> {OUT}")
    print(f"integration: roles closed={len(rep['roles_closed'])} missing={rep['roles_missing']} waiting={rep['counts']['waiting']} -> {REPORT}")
    return topo

if __name__ == "__main__":
    main()
