#!/usr/bin/env python3
"""NOX v12.12 strictly scoped irreversible legacy retirement, NO backup.
Only excluded DeepSeek V4.1 Flash and GPT-OSS-120B model artifacts; never
silently purge whole quarantine, current model-map, S03, code or task queue.
Reuses existing fd-relative unlink, /proc, mount and Supervisor guards.
"""
from __future__ import annotations
import argparse, importlib.util, json, os, re, sys, tempfile
from pathlib import Path
ROOT=Path("/workspace/nox")
SOURCE=Path(__file__).with_name("nox_legacy_retire_v12_11.py")
OLD_RX=re.compile(r"(?:deepseek[-_. ]*v4[-_. ]*1[-_. ]*flash|gpt[-_. ]*oss[-_. ]*120b)", re.I)
def legacy_module():
    if SOURCE.is_symlink() or not SOURCE.is_file():raise RuntimeError("HOLD_LEGACY_SOURCE")
    spec=importlib.util.spec_from_file_location("nox_legacy_v1211",SOURCE)
    if not spec or not spec.loader:raise RuntimeError("HOLD_LEGACY_MODULE")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def strict_candidates(root,protected):
    original=legacy_module()
    rows=original.discover(root,protected,days=7)
    selected=[]
    for path,reason,isdir in rows:
        if reason not in ("EXCLUDED_LEGACY_MODEL_DIR","EXCLUDED_LEGACY_WEIGHT"):
            continue
        if not OLD_RX.search(path.name):continue
        if original.protected(path,protected):continue
        selected.append((path,reason,isdir))
    return selected
def run(root,apply):
    m=legacy_module()
    prev=m.discover
    def narrow(r,paths,days=7):
        rows=prev(r,paths,days=7)
        return [(p,w,d) for p,w,d in rows
                if w in ("EXCLUDED_LEGACY_MODEL_DIR","EXCLUDED_LEGACY_WEIGHT")
                and OLD_RX.search(p.name) and not m.protected(p,paths)]
    m.discover=narrow
    try:
        # Legacy module itself enforces K1 directory, STOP, /proc visibility,
        # exact exclusion from 91-model map, and fd-relative deletion.
        result=m.execute(root,apply=apply)
        result["release_scope"]="ONLY_UNREGISTERED_EXPLICIT_LEGACY_WEIGHTS"
        result["backup_created"]=False
        result["deletion_limit"]="NO_QUARANTINE_WILDCARD_NO_GENERIC_PARTIALS"
        if apply: m.save(root,result)
        return result
    finally:
        m.discover=prev
def selftest():
    with tempfile.TemporaryDirectory() as d:
        r=Path(d); (r/"state").mkdir(); (r/"models/_to_delete").mkdir(parents=True)
        for name in ("deepseek-v4.1-flash-archive","gpt-oss-120b-old","current"):
            p=r/"models"/name; p.mkdir();(p/"weight.gguf").write_bytes(b"fixture")
        (r/"models/_to_delete/old_backup").mkdir()
        (r/"models/_to_delete/old_backup/asset.gguf").write_bytes(b"preserve")
        protect={r/"models/current"}
        candidates=strict_candidates(r,protect)
        names={p.name for p,_,_ in candidates}
        assert names=={"deepseek-v4.1-flash-archive","gpt-oss-120b-old"},names
        m=legacy_module()
        for p,_,_ in candidates:m.erase(r,p,{"files":0,"bytes":0})
        assert (r/"models/current/weight.gguf").is_file()
        assert (r/"models/_to_delete/old_backup/asset.gguf").is_file()
        (r/"state/STOP").touch()
        try:m.gate(r)
        except m.Hold:pass
        else:raise AssertionError("STOP_BYPASSED")
    return {"selftest":"PASS_STRICT_LEGACY_SCOPE_LOCAL_ONLY","K1":"NOT_PROBED"}
if __name__=="__main__":
    arg=argparse.ArgumentParser()
    g=arg.add_mutually_exclusive_group(required=True)
    g.add_argument("--selftest",action="store_true")
    g.add_argument("--apply",action="store_true")
    g.add_argument("--plan",action="store_true")
    a=arg.parse_args()
    try:
        result=selftest() if a.selftest else run(ROOT,a.apply)
        print(json.dumps(result,ensure_ascii=False,sort_keys=True),flush=True)
        sys.exit(0 if not result.get("status","").startswith("HOLD") else 75)
    except Exception as e:
        print(json.dumps({"status":"HOLD","reason":type(e).__name__},ensure_ascii=False),flush=True)
        sys.exit(75)
