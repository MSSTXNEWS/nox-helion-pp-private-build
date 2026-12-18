"""nox_swap_policy: HOT/WARM/COLD residency policy -> llama-swap config.yaml (generated, never applied automatically).
Managed instances use a SEPARATE port range (default 8300+) so live :8104-:8200 services are untouched.
sizes_gb are inputs (fill from nvidia-smi / file sizes) - the repo ships NO measured numbers.
"""
import re, yaml

LIVE_PORTS = set(range(8084, 8091)) | set(range(8104, 8116)) | {8200}
TIERS = ("HOT", "WARM", "COLD")

class PolicyError(ValueError): pass

def load(path):
    with open(path) as f: return yaml.safe_load(f)

def validate(p):
    g = p["gpu"]; budget = g["vram_gb"] - g["reserve_gb"]
    if budget <= 0: raise PolicyError("reserve >= vram")
    models = p["models"]; names = set()
    for m in models:
        n = m["name"]
        if n in names: raise PolicyError(f"dup model {n}")
        names.add(n)
        if m["tier"] not in TIERS: raise PolicyError(f"{n}: bad tier")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", n): raise PolicyError(f"{n}: bad name")
        if m["size_gb"] <= 0: raise PolicyError(f"{n}: size")
        if m["port"] in LIVE_PORTS or m["port"] < p.get("managed_port_base", 8300): raise PolicyError(f"{n}: port {m['port']} collides with live range")
        if m.get("path", "") and m["path"] in set(p.get("protected_weights", [])) and m.get("allow_unload", False):
            raise PolicyError(f"{n}: protected weight cannot be unloadable")
    hot = sum(m["size_gb"] for m in models if m["tier"] == "HOT")
    if hot > budget: raise PolicyError(f"HOT {hot}GB > budget {budget}GB")
    chat = [m for m in models if m.get("chat_priority")]
    if not chat: raise PolicyError("need >=1 chat_priority model")
    warm_max = max([m["size_gb"] for m in models if m["tier"] == "WARM"] or [0])
    if hot + warm_max > budget: raise PolicyError(f"HOT {hot} + largest WARM {warm_max} > budget {budget}")
    if p.get("moderation_always_on") is not True: raise PolicyError("moderation_always_on must be true")
    return {"budget_gb": budget, "hot_gb": hot, "largest_warm_gb": warm_max}

def to_llama_swap(p):
    validate(p)
    cfg = {"healthCheckTimeout": 300, "logLevel": "info", "models": {}, "groups": {}}
    for m in p["models"]:
        e = {"cmd": m["cmd"].replace("${PORT}", "${PORT}"), "proxy": f"http://127.0.0.1:{m['port']}"}
        if m["tier"] == "WARM": e["ttl"] = int(m.get("ttl_s", 600))
        if m.get("aliases"): e["aliases"] = list(m["aliases"])
        cfg["models"][m["name"]] = e
    by = lambda t: [m["name"] for m in p["models"] if m["tier"] == t]
    if by("HOT"): cfg["groups"]["hot"] = {"swap": False, "exclusive": False, "persistent": True, "members": by("HOT")}
    # WARM models swap among themselves (one resident at a time) beside HOT
    if by("WARM"): cfg["groups"]["warm"] = {"swap": True, "exclusive": False, "members": by("WARM")}
    if by("COLD"): cfg["groups"]["cold"] = {"swap": True, "exclusive": True, "members": by("COLD")}
    return cfg

def render(p): return yaml.safe_dump(to_llama_swap(p), sort_keys=False, allow_unicode=True)

def may_unload(p, model_name):
    """HOT never unloaded by policy; protected weights never touched."""
    for m in p["models"]:
        if m["name"] == model_name: return m["tier"] != "HOT" and not m.get("path", "") in set(p.get("protected_weights", []))
    raise PolicyError("unknown model")

def pick_victims(p, resident, need_gb, requester_chat=False):
    """Order of eviction among resident names: COLD, then WARM(non-chat), never HOT/protected."""
    byname = {m["name"]: m for m in p["models"]}
    cand = [byname[n] for n in resident if n in byname and may_unload(p, n)]
    cand.sort(key=lambda m: (0 if m["tier"] == "COLD" else 1, bool(m.get("chat_priority")), -m["size_gb"]))
    out, freed = [], 0.0
    for m in cand:
        if freed >= need_gb: break
        out.append(m["name"]); freed += m["size_gb"]
    if freed < need_gb: raise PolicyError("cannot free enough VRAM without touching HOT")
    return out
