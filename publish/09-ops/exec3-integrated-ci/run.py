#!/usr/bin/env python3
"""Public-repository fixture gate. No production, private queue input, or model weights."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

PKG = "publish/09-ops"
PINS_COUNT = 45

def run(cwd, args, env=None, timeout=45):
    p = subprocess.run(args,cwd=cwd,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1",**(env or {})},
                       check=False,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=timeout)
    if p.returncode:
        raise RuntimeError(f"{cwd.name}: exit {p.returncode}\n{p.stdout[-2500:]}")
    if re.search(r"skipped=[1-9]",p.stdout):
        raise RuntimeError(f"{cwd.name}: unexpected skipped test")
    return p.stdout

def py(cwd,*args,env=None):
    return run(cwd,[sys.executable,"-B",*args],env)

def safe_copy(src,dest,digest=None):
    if not src.is_file() or src.is_symlink() or src.stat().st_size>8*1024*1024:
        raise ValueError(f"unavailable pinned regular source: {src.name}")
    data=src.read_bytes()
    if digest and hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError(f"checksum mismatch: {src.name}")
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(data)

def stage_baseline(repo,work):
    text=(repo/"control/slot396.cmd").read_text()
    m=re.search(r"cat > pins <<'NOX_STAGE_396'\n(.*?)\nNOX_STAGE_396",text,re.S)
    if not m: raise ValueError("baseline pins not found")
    lines=m.group(1).splitlines()
    if len(lines)!=PINS_COUNT: raise ValueError("unexpected baseline input count")
    for line in lines:
        record=re.fullmatch(r"([0-9a-f]{64})  ([a-zA-Z0-9_./-]+)",line)
        if not record: raise ValueError("malformed baseline pin")
        digest,dest=record.groups()
        if dest.startswith("/") or ".." in Path(dest).parts:
            raise ValueError("unsafe pinned path")
        src={"baseline/razum_service.py":"deploy/razum/razum_service.py",
             "assemble_razum_exec3.py":f"{PKG}/exec3-integration/assemble_razum_exec3.py"}.get(dest,dest)
        safe_copy(repo/src,work/dest,digest)
    (work/"pins").write_text(m.group(1)+"\n")
    py(work,"assemble_razum_exec3.py",str(work))
    (work/"acceptance").write_text("VERIFIED_STAGING_ONLY\n")
    py(work,str(repo/PKG/"exec3-api-acceptance/verify_stage.py"),"--stage",str(work))

def baseline(repo,work):
    stage_baseline(repo,work)
    known=[
        ("publish/01-backend/backend-exec3",("-m","unittest","-q","test_backend_exec3")),
        ("publish/03-memory/life-exec3",("-m","unittest","discover","-q")),
        ("publish/04-cascade/cascade-exec3",("test_budget.py",)),
        ("publish/04-cascade/cascade-exec3",("test_holder_gate.py",)),
        ("publish/04-cascade/cascade-exec3",("test_shadow_admission.py",)),
        ("publish/08-tests/selfwork-exec3",("-m","unittest","discover","-q")),
        ("publish/09-ops/ops-exec3",("-m","unittest","discover","-q"))]
    for folder,args in known: py(work/folder,*args)
    if not shutil.which("node"): raise RuntimeError("Node is required")
    run(work/"publish/03-memory/life-exec3",["node","--test","test_brain.mjs"])
    run(work/"publish/04-cascade/cascade-exec3",["node","test_fx_controller.mjs"])
    return "10 baseline test suites + 52 integrity checks"

def git_patch(cwd,patch):
    cfg=["git","-c","core.hooksPath=/dev/null","apply","--whitespace=error"]
    run(cwd,cfg+["--check",str(patch)])
    run(cwd,cfg+[str(patch)])

def verify_hashfile(repo,sha):
    for line in sha.read_text().splitlines():
        m=re.fullmatch(r"([0-9a-f]{64})  ([a-zA-Z0-9_./-]+)",line)
        if not m: raise ValueError("bad integration pin")
        dg,path=m.groups()
        if path.startswith("/") or ".." in Path(path).parts: raise ValueError("bad pin path")
        if hashlib.sha256((repo/path).read_bytes()).hexdigest()!=dg:
            raise ValueError(f"integration pin changed: {path}")

def team_and_combank(repo,work):
    package=repo/PKG
    stage1=work/"selfwork"
    team=package/"exec3-team"
    fast=package/"nox-fast90"
    safe_copy(repo/"deploy/razum/selfwork.py",stage1/"deploy/razum/selfwork.py")
    verify_hashfile(stage1,fast/"runtime/selfwork_source.sha256")
    git_patch(stage1,fast/"runtime/selfwork_fast90.patch")
    verify_hashfile(stage1,team/"fast90_base.sha256")
    git_patch(stage1,team/"selfwork_team.patch")
    py(team,"-m","unittest","-q","test_nox_task_team")
    py(team,"test_selfwork_team_integration.py",str(stage1/"deploy/razum/selfwork.py"))
    stage2=work/"combank"; bank=package/"exec3-wave4/combank_integration"
    for filename in ("deploy/razum/self_reflect.py","deploy/nox_v4/capability.py"):
        safe_copy(repo/filename,stage2/filename)
    verify_hashfile(stage2,bank/"source.sha256")
    git_patch(stage2,bank/"combank_wiring.patch")
    py(bank,"test_combank_wire.py",str(stage2))
    return "Selfwork 7 tests + COMBANK paired-writer fixture"

def packages(repo,work):
    p=repo/PKG; w2=p/"exec3-wave2"; w3=p/"exec3-wave3"; w4=p/"exec3-wave4"; w5=p/"exec3-wave5"
    modules=[(w2,{},("test_selfwork_008","test_cascade_016_provenance","life_017_test","test_life_025")),
             (w2/"api_patch",{},("test_api_accept",))]
    for sub in ("cascade006","combank","receipt","stream","verifier"): modules.append((w3/sub,{},()))
    budget=repo/"publish/04-cascade/cascade-exec3"
    modules += [(w4/"cascade_integration",{"PYTHONPATH":str(w3/"cascade006")+os.pathsep+str(budget)},()),
                (w4/"stream_integration",{},()),
                (w4/"verifier_integration",{"NOX_VERIFIER_BOUNDARY":str(w3/"verifier/verifier_boundary.py")},()),
                (w4/"receipt_integration",{},())]
    for sub in ("harness","report_gate","model_config"): modules.append((w5/sub,{},()))
    n=0
    for folder,env,names in modules:
        result=py(folder,"-m","unittest","-q",*names,env=env)
        match=re.search(r"Ran ([0-9]+) tests?",result)
        if not match or int(match[1])<1: raise RuntimeError(f"{folder.name}: empty test discovery")
        n+=int(match[1])
    return f"{n} Wave2–5 unit tests"

def admission_and_intake(repo,work):
    p=repo/PKG; f=p/"nox-fast90"; t=p/"exec3-intake"; w3=p/"exec3-wave3"
    check=[(p/"exec3-release",{}), (f/"limit",{"PYTHONPATH":str(repo/"publish/04-cascade/cascade-exec3")}),
           (f/"intent",{"NOX_TASKPACKET_DIR":str(repo/"deploy/nox_v4"),"NOX_COMBANK_PATH":str(w3/"combank/combank.py")}),
           (f/"acceptance",{}),(f/"inventory",{}),(f/"queue_summary",{}),
           (f/"runtime",{"PYTHONPATH":str(f/"acceptance")+os.pathsep+str(f/"limit")}), (t,{})]
    n=0
    for folder,env in check:
        result=py(folder,"-m","unittest","-q",env=env)
        m=re.search(r"Ran ([0-9]+) tests?",result)
        if not m or int(m[1])<1: raise RuntimeError(f"{folder.name}: empty test discovery")
        n+=int(m[1])
    ids=json.loads((t/"approved_ids.json").read_text())
    ledger=json.loads((w3/"progress-107.json").read_text())
    if len(set(ids))!=107 or len(ids)!=107 or set(ids)!={x["id"] for x in ledger["tasks"]}:
        raise ValueError("queue scope does not match the integrated 107-ID roster")
    return f"{n} release/admission/intake tests + 107-ID scope consistency"

def exact_process(repo,work):
    package=repo/PKG
    stage=work/"stage"
    stage_baseline(repo,stage)
    pinned=package/"exec3-wave4/runtime_reuse"
    manifest=(pinned/"ready.sha256").read_text().splitlines()
    if len(manifest)!=64: raise ValueError("unexpected runtime dependency count")
    for line in manifest:
        m=re.fullmatch(r"([0-9a-f]{64})  ([a-z0-9_]+[.]py)",line)
        if not m: raise ValueError("invalid pinned runtime filename")
        digest,name=m.groups()
        safe_copy(repo/"deploy/razum"/name,work/"src"/name,digest)
    for name in ("razum_service.py","nox_owner_guard.py","nox_world_board.py","life_http.py","life_runtime.py"):
        safe_copy(stage/"candidate/deploy/razum"/name,work/"src"/name)
    safe_copy(pinned/"run_fixture.py",work/"run_fixture.py")
    py(work,"run_fixture.py")
    py(work,str(package/"exec3-wave5/full_stack_fixture/exact_runtime_test.py"),str(work/"src"))
    py(package/"exec3-wave6","-m","unittest","-q","test_live_probe",
       env={"TEST_NOX_STAGE":str(work/"src")})
    return "8 API checks + source-attested loopback stream + 2 bounded-model fixtures"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repository",type=Path)
    a=p.parse_args()
    repo=(a.repository or Path(__file__).resolve().parents[3]).resolve()
    suites=(baseline,team_and_combank,packages,admission_and_intake,exact_process)
    with tempfile.TemporaryDirectory(prefix="nox-integrated-ci-") as directory, ThreadPoolExecutor(4) as pool:
        jobs={fn.__name__:pool.submit(fn,repo,Path(directory)/fn.__name__) for fn in suites}
        for name,f in jobs.items():
            try: print(f"{name}: {f.result()}")
            except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as e:
                print(f"{name}: FAIL: {e}",file=sys.stderr)
                return 1
    print("NOX_OFFLINE_INTEGRATION_PASS; K1_NOT_RUN; NO_PRODUCTION_WRITES")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
