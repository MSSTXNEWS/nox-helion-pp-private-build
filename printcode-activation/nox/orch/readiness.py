"""ПРОВЕРКА ГОТОВНОСТИ перед стартом контура (read-only, ничего не пишет кроме отчёта в stdout). Готовность: TL2 в клоне; на K1 даёт TL4-доказательства.

Статусы проверок: OK (подтверждено ЭТИМ прогоном на этой машине) | FAIL | HOLD_UNKNOWN (нет нативного доказательства). PASS не выдаётся никогда.
Фазы: pre  — до флага владельца и мандата (конфиг, паспорт, модели, службы поднятых слоёв, независимость, sandbox);
      post — после флага+мандата (guard, манифест ядра, мандат, потолок ступени, метрики GPU, [--smoke] 1 реальный вызов на каждую модель).
READY = нет FAIL и нет HOLD_UNKNOWN среди обязательных проверок фазы. Лестница доверия: потолок автономии TL3; TL4 — только по OK-проверкам K1.
"""
from __future__ import annotations
import json, shutil, urllib.request
from pathlib import Path
from typing import Callable, Optional
from ..common import Hold, state_dir, read_json
from ..safety import guard, journal, mandate, refonly, stop, protected_core, net_allow
from . import wiring, resource_gate
from .loop import owner_step_cap
from ..passport import index as pindex


def _c(name: str, status: str, detail="", required: bool = True) -> dict:
    return {"check": name, "status": status, "detail": detail, "required": required}


def _json_get(url: str, timeout: float = 5.0, opener=None):
    net_allow.check_url(url)
    with (opener or urllib.request.urlopen)(url, timeout=timeout) as r:
        return json.loads(r.read(4 << 20))


def run(phase: str = "pre", smoke: bool = False, cfg_path: Optional[Path] = None, health: Callable = wiring.http_ok,
        json_get: Callable = _json_get, probe_factory: Callable = wiring.K1Probe, backend=None) -> dict:
    out: list = []
    add = out.append
    try:
        cfg = wiring.load_config(cfg_path)
        add(_c("config", "OK", "state/nox_config.json валиден, плейсхолдеров нет"))
    except Hold as h:
        add(_c("config", "FAIL", str(h)))
        return _finish(phase, out)
    # паспорт
    try:
        recs = pindex.load()
        disp = {k: sum(v.values()) for k, v in pindex.summary().items()}
        add(_c("passport_index", "OK", f"{len(recs)} ID, sha256 сошёлся; {json.dumps(disp, ensure_ascii=False)}"))
    except Exception as e:
        add(_c("passport_index", "FAIL", f"{type(e).__name__}:{e}"))
    # модели: все логические имена сопоставлены; независимость на серверном уровне
    req = wiring.required_model_names(core_only=True)
    mm = cfg["backend"]["model_map"]
    miss = [n for n in req if not mm.get(n)]
    add(_c("models_mapped", "FAIL" if miss else "OK", f"не сопоставлено: {miss}" if miss else f"{len(req)} обязательных логических моделей сопоставлены"))
    extra = [n for n in wiring.required_model_names() if n not in req and not mm.get(n)]
    add(_c("models_mapped_other_roles", "HOLD_UNKNOWN" if extra else "OK", f"роли паспорта без модели (запускать их нельзя): {extra}" if extra else "все роли паспорта сопоставлены", required=False))
    reg_names = {m["name"] for m in cfg.get("models", [])}
    nreg = [n for n in req if n not in reg_names]
    add(_c("models_registry", "FAIL" if nreg else "OK", f"нет в реестре models[]: {nreg}" if nreg else "реестр покрывает роли"))
    gaps = wiring.independence_gaps(cfg)
    add(_c("author_verifier_independence", "FAIL" if gaps else "OK", f"одна серверная модель у пары: {gaps}" if gaps else "автор и проверяющий — разные серверные модели"))
    unpinned = [m["name"] for m in cfg.get("models", []) if m.get("tier") in ("HOT", "WARM") and len(m.get("revision", "")) != 40]
    add(_c("model_pins", "HOLD_UNKNOWN" if unpinned else "OK", f"без SHA-ревизии: {unpinned[:10]}" if unpinned else "все HOT/WARM закреплены", required=False))
    # бэкенд: список моделей на сервере (read-only GET /models)
    try:
        d = json_get(cfg["backend"]["base_url"].rstrip("/") + "/models")
        served = {x.get("id") for x in d.get("data", [])}
        need = sorted(set(mm[n] for n in req if mm.get(n)))
        lack = [n for n in need if n not in served]
        add(_c("backend_models_listed", "FAIL" if lack else "OK", f"на сервере нет: {lack}" if lack else f"{len(need)} серверных моделей доступны (GET /models)"))
    except Exception as e:
        add(_c("backend_models_listed", "HOLD_UNKNOWN", f"/models не прочитан: {type(e).__name__} (нативно не подтверждено)"))
    # слои: body -> brain -> cascade -> web -> bridge (health)
    for lay in wiring.layers(cfg, health):
        try:
            ok = lay.health()
        except Hold as h:
            ok, _ = False, h
        add(_c(f"layer_{lay.name}", "OK" if ok else "FAIL", ",".join(lay.services) + (" health 2xx" if ok else " health не отвечает")))
    cfgl = set((cfg.get("layers") or {}))
    for n in ("body", "brain", "cascade"):
        if n not in cfgl: add(_c(f"layer_{n}", "FAIL", "слой не описан в конфиге"))
    # sandbox
    add(_c("sandbox_net_isolation", "OK" if shutil.which("unshare") else "FAIL", "unshare найден" if shutil.which("unshare") else "нет unshare: тесты в sandbox невозможны"))
    # журнал и «нет фиктивных PASS»
    add(_c("journal_chain", "OK" if journal.verify_chain() else "FAIL", "хеш-цепь цела"))
    add(_c("no_fictive_pass", *_fictive_pass()))
    # диск/inode (CAN-BLK-044), резервные копии состояния (CAN-BLK-029), сверка канона (CAN-BLK-049/GAP)
    from ..heal import storage_guard, backup
    roots = [state_dir()] + [Path(m["local_dir"]).parent for m in cfg.get("models", []) if m.get("local_dir", "").startswith("/")][:3]
    sg = storage_guard.check(roots)
    add(_c("storage_reserve", {"OK": "OK", "LOW": "HOLD_UNKNOWN", "UNKNOWN": "HOLD_UNKNOWN"}.get(sg["worst"], "FAIL"), json.dumps(sg["paths"], ensure_ascii=False)[:400]))
    gens = sorted((state_dir() / "backups").glob("gen_*")) if (state_dir() / "backups").is_dir() else []
    if gens:
        rc = backup.restore_check(gens[-1])
        add(_c("state_backup_restore", "OK" if rc.get("restore_ok") else "FAIL", f"{gens[-1].name}: restore_ok={rc.get('restore_ok')}", required=False))
    else:
        add(_c("state_backup_restore", "HOLD_UNKNOWN", "нет поколений state/backups: restore-тест не проводился (owner_tool backup)", required=False))
    try:
        cm = [r for r in recs.values() if r["type"] == "CAN" or r["disposition"] == "XREF"]
        add(_c("canon_crosswalk", "OK" if cm else "FAIL", f"{len(cm)} записей сверки канона в индексе" if cm else "в индексе нет сверки канона (tools/build_canon_map.py)"))
    except NameError:
        pass
    if phase == "post":
        d = guard.turn_check()
        add(_c("guard", "OK" if d.allow else "FAIL", f"{d.mode}:{d.reason}"))
        try:
            hm = json_get(cfg["layers"]["cascade"]["health"]).get("mode")
            add(_c("council_full_mode", "OK" if hm == "full" else "FAIL", f"mode={hm}" + ("" if hm == "full" else " (после флага владельца: supervisorctl restart nox_council)")))
        except Exception as e:
            add(_c("council_full_mode", "HOLD_UNKNOWN", f"health не прочитан: {type(e).__name__}"))
        add(_c("exec_flag", "OK" if refonly.exec_enabled() else "FAIL", "state/EXEC_ENABLED_BY_OWNER"))
        add(_c("stop_not_set", "FAIL" if stop.is_stopped() else "OK", "STOP отсутствует" if not stop.is_stopped() else "STOP стоит"))
        try:
            add(_c("mandate", "OK", f"остаток {mandate.remaining()}"))
        except Hold as h:
            add(_c("mandate", "FAIL", str(h)))
        add(_c("step_cap", "OK" if owner_step_cap() >= 1 else "FAIL", f"state/STEP_CAP={owner_step_cap()}"))
        try:
            m = probe_factory(cfg)()
            add(_c("resources_observed", "OK" if m.observed else "FAIL", f"vram_free={m.vram_free >> 20}MiB ram_free={m.ram_free >> 20}MiB temp={m.temp_c}C"))
            add(_c("admissible_step", "OK" if resource_gate.max_admissible_step(m) >= 1 else "FAIL", f"max_step={resource_gate.max_admissible_step(m)} (пороги STEP_REQ — кандидаты, откалибровать)"))
        except Hold as h:
            add(_c("resources_observed", "FAIL", str(h)))
        if smoke:
            add(_c("backend_smoke", *_smoke(cfg, mm, req, backend)))
        else:
            add(_c("backend_smoke", "HOLD_UNKNOWN", "не запрошен (--smoke): реальный инференс нативно не подтверждён"))
    return _finish(phase, out)


def _fictive_pass() -> tuple:
    bad = []
    jp = state_dir() / "journal.jsonl"
    if jp.exists():
        for line in jp.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("kind") == "LOOP_TURN" and r.get("message") == "PASS" and int(r.get("fields", {}).get("tl", 0)) < 4:
                bad.append(r.get("fields", {}).get("task_id", "?"))
    pd = state_dir() / "proposals"
    if pd.is_dir():
        for f in pd.glob("*.json"):
            p = read_json(f, default={}) or {}
            if p.get("verdict") == "PASS" and p.get("tests_ran_natively") is not True:
                bad.append(f.name)
    return ("FAIL", f"PASS без нативного доказательства: {bad[:10]}") if bad else ("OK", "фиктивных PASS нет (журнал и proposals)")


def _smoke(cfg, mm, req, backend) -> tuple:
    try:
        port = wiring.build_port(cfg, backend)
        done = set(); fails = []
        for n in req:
            if mm[n] in done: continue
            done.add(mm[n])
            try:
                if not port.call(n, "Ответь одним словом: ok", max_tokens=8).strip():
                    fails.append(n)
            except Hold as h:
                fails.append(f"{n}:{h}")
        return ("FAIL", f"сбой инференса: {fails}") if fails else ("OK", f"{len(done)} серверных моделей ответили нативно")
    except Hold as h:
        return "FAIL", str(h)


def _finish(phase: str, out: list) -> dict:
    fails = [c for c in out if c["status"] == "FAIL"]
    unk = [c for c in out if c["status"] == "HOLD_UNKNOWN" and c["required"]]
    native_ok = sum(1 for c in out if c["status"] == "OK")
    return {"phase": phase, "ready": not fails and not unk, "fail": len(fails), "hold_unknown": len(unk), "ok": native_ok,
            "trust_ladder": {"autonomous_cap": "TL3", "tl4_requires": "все OK фазы post + --smoke на K1 + квитанция владельца", "no_PASS_without_native": True},
            "checks": out}
