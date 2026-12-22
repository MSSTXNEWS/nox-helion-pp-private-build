#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""selfloop_bus v1 — шина самодописания NOX (только staging; stdlib).
1) publish(): каждое решение selfloop -> staging/bus/selfloop.jsonl (+ staging/bus/latest.json).
2) leader_bus_summary(): ЧТЕНИЕ state/bus лидера (без записи); флаг OFF уважается и не снимается.
3) components_registry(): собирает готовые компоненты из квитанций fetch_integrate + venv_ant
   -> staging/state/components.json (кто PASS, кто HOLD/QUARANTINE, что установлено) — контекст для proposals.
Никаких записей вне staging. Любая ошибка = тихий пропуск (цикл selfloop не падает)."""
import json, os, time, glob, subprocess

def _w(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp%d" % os.getpid()
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(data)
    os.replace(tmp, path)

def publish(cfg, kind, ident, decision, extra=None):
    try:
        row = {"ts": time.time(), "src": "selfloop", "kind": kind, "id": str(ident)[:120], "decision": decision}
        if extra:
            for k in ("reason", "model_meta"):
                if k in extra: row[k] = str(extra[k])[:200]
        p = os.path.join(cfg.staging, "bus", "selfloop.jsonl")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.exists(p) and os.path.getsize(p) > 5_000_000:
            os.replace(p, p + ".1")
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        _w(os.path.join(cfg.staging, "bus", "latest.json"), json.dumps(row, ensure_ascii=False))
    except Exception:
        pass

def leader_bus_summary(cfg):
    out = {"ts": time.time()}
    try:
        d = os.path.join(cfg.root, "state", "bus")
        out["off_flag"] = os.path.exists(os.path.join(d, "OFF"))
        newest = 0.0; n = 0
        for p in glob.glob(os.path.join(d, "*")):
            try: newest = max(newest, os.path.getmtime(p)); n += 1
            except OSError: pass
        out["files"] = n
        out["newest_age_s"] = round(time.time() - newest, 1) if newest else None
        out["note"] = "read-only; OFF не снимается — решение лидера"
    except Exception as e:
        out["error"] = repr(e)[:120]
    return out

def components_registry(cfg):
    reg = {"ts": time.time(), "fetch_integrate": {}, "venv_ant": [], "summary": {}}
    try:
        for p in sorted(glob.glob(os.path.join(cfg.staging, "receipts", "*fetch_integrate*.json")) +
                        glob.glob(os.path.join(cfg.staging, "receipts", "FI-*.json")))[-400:]:
            try: j = json.load(open(p, encoding="utf-8"))
            except Exception: continue
            name = j.get("name") or j.get("id") or os.path.basename(p)
            reg["fetch_integrate"][str(name)] = {"decision": j.get("decision") or j.get("status"),
                                                 "reason": str(j.get("reason", ""))[:100]}
        c = {}
        for v in reg["fetch_integrate"].values():
            c[str(v["decision"])] = c.get(str(v["decision"]), 0) + 1
        reg["summary"] = c
        vp = os.path.join(cfg.staging, "venv_ant", "bin", "pip")
        if os.path.exists(vp):
            r = subprocess.run([vp, "list", "--format=freeze"], capture_output=True, text=True, timeout=60)
            reg["venv_ant"] = [x for x in r.stdout.split() if x][:200]
    except Exception as e:
        reg["error"] = repr(e)[:120]
    try: _w(os.path.join(cfg.staging, "state", "components.json"), json.dumps(reg, ensure_ascii=False, indent=1))
    except Exception: pass
    return reg

def cycle_hook(cfg):
    """Вызывается раз за цикл: шина лидера (чтение) + реестр компонентов -> bus/latest_cycle.json"""
    s = {"leader_bus": leader_bus_summary(cfg), "components": components_registry(cfg).get("summary")}
    try: _w(os.path.join(cfg.staging, "bus", "latest_cycle.json"), json.dumps(s, ensure_ascii=False))
    except Exception: pass
    return s
