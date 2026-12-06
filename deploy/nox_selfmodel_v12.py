#!/usr/bin/env python3
"""NOX SelfModelIR / Failure Predictor v12: stage-only observability & code proposals.
No production writes, model training, shell execution, privilege escalation, SSH or secret access.
watch mode requires explicit invocation. A staged code candidate IS NOT A DEPLOYMENT.
"""
from __future__ import annotations
import argparse
import ast
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

GI=1024**3
ROOT=Path("/workspace/nox")
SCHEMA="nox.self-model.v12"
SERVICES=("nox_control_poll","nox_bringup_watch")
HEALTH=(("brain",8790,"/health"),("private_web",8091,"/api/health"))
PORT_LISTEN=("127.0.0.1",)
BLOCKERS={"DISK_HARD":"HOLD_WRITE_HEAVY","DISK_LOW":"HOLD_LARGE_ARTIFACT",
          "RAM_LOW":"HOLD_NEW_WORK","SERVICE_BACKOFF":"HOLD_SERVICE",
          "HEALTH_DOWN":"HOLD_DEPENDENT_ROUTE","DISK_TREND":"HOLD_HEAVY_SOON",
          "OBSERVABILITY_UNKNOWN":"NO_FALSE_PASS"}
REPAIR_RULES={"PASS_EVIDENCE_TRUTHINESS":{"allowed_functions":("accept_lesson","_expected_ok"),
                                            "match":"return bool(evidence)",
                                            "replacement":"return type(evidence) is dict and evidence.get('passed') is True"}}

def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())

def jdump(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)

def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def atomic_text(path,text):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd,tmp=tempfile.mkstemp(prefix=".nox-stage-",dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as file:
            file.write(text)
            file.flush()
            os.fsync(file.fileno())
        os.chmod(tmp,0o600)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def load(path):
    try:
        p=Path(path)
        if p.is_symlink() or p.stat().st_size>100_000: return None
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError,ValueError,TypeError):
        return None

def observed_disk(path):
    st=os.statvfs(str(path))
    return {"free_bytes":st.f_bavail*st.f_frsize,
            "total_bytes":st.f_blocks*st.f_frsize,
            "used_bytes":(st.f_blocks-st.f_bfree)*st.f_frsize}

def observed_ram():
    ram={}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            key,_,value=line.partition(":")
            if key in ("MemAvailable","MemTotal"):
                ram[key+"_bytes"]=int(value.split()[0])*1024
    except (ValueError,OSError): pass
    return ram

def cgroup_mem():
    data={}
    for key,name in (("current","memory.current"),("max","memory.max"),("events","memory.events")):
        try:
            raw=(Path("/sys/fs/cgroup")/name).read_text().strip()
            if key=="events":
                data["oom_events"]=int(dict(line.split() for line in raw.splitlines()).get("oom",0))
            elif raw!="max": data[key+"_bytes"]=int(raw)
        except (OSError,ValueError): pass
    return data

def service_probe():
    try:
        p=subprocess.run(["supervisorctl","status"],text=True,capture_output=True,timeout=3)
        if p.returncode!=0: return {"observed":False,"reason":"supervisorctl_status_nonzero"}
        status={}
        for line in p.stdout.splitlines():
            fields=line.split()
            if len(fields)>1 and fields[0].startswith("nox_"):
                # Store only bounded service names and normalized state, never log arguments.
                status[fields[0][:80]]=fields[1][:32]
        return {"observed":True,"states":status}
    except (OSError,subprocess.TimeoutExpired): return {"observed":False,"reason":"supervisorctl_unavailable"}

def http_probe():
    result={}
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for label,port,path in HEALTH:
        try:
            with opener.open("http://127.0.0.1:%s%s"%(port,path),timeout=2) as response:
                raw=response.read(32769)
                if len(raw)>32768: raise ValueError("unbounded health")
                result[label]={"http_status":response.status,"healthy":response.status==200}
        except urllib.error.HTTPError as error:
            result[label]={"http_status":error.code,"healthy":False}
        except (OSError,ValueError) as error:
            result[label]={"healthy":False,"reason":type(error).__name__}
    return result

def snapshot(root):
    root=Path(root)
    root.mkdir(exist_ok=True,parents=True,mode=0o700)
    return {"schema":SCHEMA,"observed_at":utc(),"epoch_seconds":time.time(),
            "observations":{"disk":observed_disk(root),"ram":observed_ram(),
                            "cgroup":cgroup_mem(),"services":service_probe(),
                            "health":http_probe()},
            "auth":"NO_PRIVILEGE_CHANGES","production_write":False}

def evaluate(current,previous=None):
    obs=current["observations"]
    disk=obs["disk"]["free_bytes"]
    ram=obs["ram"].get("MemAvailable_bytes")
    findings=[]
    def add(code,sev,why,signal,action):
        findings.append({"kind":code,"severity":sev,"reason":why,"observed":signal,
                         "action":action,"provenance":"metrics","assumption":"NO_PASS_UNLESS_TESTED"})
    if disk<=5*GI: add("DISK_HARD","critical","free disk <= 5 GiB",disk,BLOCKERS["DISK_HARD"])
    elif disk<=8*GI: add("DISK_LOW","high","free disk <= 8 GiB",disk,BLOCKERS["DISK_LOW"])
    elif disk<=20*GI: add("DISK_LOW","warning","free disk <= 20 GiB",disk,"WARN_PLAN_RECLAIM")
    if ram is None: add("OBSERVABILITY_UNKNOWN","warning","no MemAvailable observation",None,"HOLD_RAM_UNCERTAIN")
    elif ram<2*GI: add("RAM_LOW","critical","MemAvailable < 2GiB",ram,BLOCKERS["RAM_LOW"])
    cg=obs["cgroup"]
    if cg.get("max_bytes") and cg.get("current_bytes"):
        if cg["max_bytes"]-cg["current_bytes"] < 2*GI:
            add("RAM_LOW","critical","cgroup memory headroom < 2 GiB",
                cg["max_bytes"]-cg["current_bytes"],"HOLD_NEW_WORK")
    sv=obs["services"]
    if sv.get("observed"):
        for name,state in sv.get("states",{}).items():
            if state in ("BACKOFF","FATAL","EXITED"):
                add("SERVICE_BACKOFF","high","service not running: "+name,state,BLOCKERS["SERVICE_BACKOFF"])
    else:
        add("OBSERVABILITY_UNKNOWN","warning","supervisor unavailable",None,"NO_SERVICE_READY_CLAIM")
    for name,val in obs["health"].items():
        if not val.get("healthy"):
            add("HEALTH_DOWN","warning","health probe failed: "+name,
                val.get("http_status",val.get("reason")),"HOLD_DEPENDENT_ROUTE")
    if previous:
        elapsed=current["epoch_seconds"]-previous.get("epoch_seconds",0)
        prev_free=previous.get("observations",{}).get("disk",{}).get("free_bytes")
        if isinstance(prev_free,int) and elapsed>=10 and disk<prev_free:
            rate=(prev_free-disk)/elapsed
            threshold=8*GI
            if rate>0 and disk>threshold:
                seconds=(disk-threshold)/rate
                if 0<seconds<3600:
                    add("DISK_TREND","warning","projected approach to 8 GiB in <1h",
                        {"seconds_estimate":round(seconds),"bytes_per_second":round(rate)},
                        "HOLD_LARGE_ARTIFACT")
    return findings

def selfmodel(current,findings):
    """Machine-readable self-assessment: observed facts, unknowns, goals, risk and future checks."""
    status={"observed":"OBSERVED","uncertain":"UNKNOWN","not_ready":"HOLD"}
    return {"schema":"nox.self-model.v12","as_of":current["observed_at"],
            "goals":["preserve_user_chat","preserve_data","execute_only_verified_tasks",
                     "repair_reproducibly","measure_performance"],
            "can_do":["read_local_metrics","identify_some_failure_signals",
                      "predict_disk_threshold_from_slope",
                      "write_staging_findings","propose_fixed_ast_patch_for_one_signature"],
            "cannot_claim":["subjective_consciousness","production_task_acceptance",
                            "unverified_model_route","all_15_workers_operational"],
            "known_limits":["not connected to authoritative scheduler",
                            "no general-purpose autonomous coder",
                            "no production COMBANK integration",
                            "no authority to change access or delete"],
            "health_status":status["not_ready"] if any(f["severity"]=="critical" for f in findings)
                            else status["uncertain"],
            "observed_incidents":len(findings),
            "incidents":findings,"decisions":["NO_PRODUCTION_MUTATION"],
            "prediction_quality":"UNMEASURED_UNTIL_FUTURE_OUTCOME",
            "identity":{"type":"software_agent","no_subjective_claim":True}}

def stage_code_patch(root,source_text,func="accept_lesson",rule="PASS_EVIDENCE_TRUTHINESS"):
    """Generate an exact-match patch in staging; AST validates function scope.
    NEVER modify the supplied source file or execute candidate.
    """
    if rule not in REPAIR_RULES: raise ValueError("unrecognized rewrite rule")
    spec=REPAIR_RULES[rule]
    if func not in spec["allowed_functions"]: raise ValueError("target not allowed")
    tree=ast.parse(source_text)
    matches=[]
    for node in ast.walk(tree):
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and node.name==func:
            for stmt in ast.walk(node):
                if isinstance(stmt,ast.Return) and isinstance(stmt.value,ast.Call):
                    if (isinstance(stmt.value.func,ast.Name) and stmt.value.func.id=="bool" and
                        len(stmt.value.args)==1 and isinstance(stmt.value.args[0],ast.Name) and
                        stmt.value.args[0].id=="evidence"):
                        matches.append(stmt)
    if len(matches)!=1: raise ValueError("not exactly one proven AST match")
    lines=source_text.splitlines(keepends=True)
    match=matches[0]
    before=lines[match.lineno-1]
    if before.strip()!=spec["match"]: raise ValueError("source changed or mixed code")
    indent=before[:len(before)-len(before.lstrip())]
    lines[match.lineno-1]=indent+spec["replacement"]+("\n" if before.endswith("\n") else "")
    patched="".join(lines)
    ast.parse(patched)
    # Property check for the exact generated policy (does not run modified user code).
    predicate=lambda v: type(v) is dict and v.get("passed") is True
    assert predicate({"passed":False}) is False
    assert predicate({"passed":True}) is True
    assert predicate({"passed":"true"}) is False
    assert predicate({}) is False
    patch_id=digest(source_text+"|"+func+"|"+rule)[:24]
    target=Path(root)/"code_candidates"/patch_id
    target.mkdir(mode=0o700,parents=True,exist_ok=True)
    atomic_text(target/"candidate.py",patched)
    diff="".join(difflib.unified_diff(source_text.splitlines(True),patched.splitlines(True),
                                      fromfile="source.py",tofile="candidate.py"))
    atomic_text(target/"candidate.diff",diff)
    manifest={"schema":"nox.patch-proposal.v12","rule":rule,"func":func,
              "base_sha":digest(source_text),"candidate_sha":digest(patched),
              "status":"STAGED_REQUIRES_INDEPENDENT_REVIEW","auto_deploy":False,
              "tests":["AST_PARSE","NEGATIVE_FALSE_EVIDENCE"],"created":utc()}
    atomic_text(target/"manifest.json",jdump(manifest)+"\n")
    return manifest

def one_pass(root,previous=None,read_metrics=True):
    path=Path(root)
    cur=snapshot(path) if read_metrics else previous
    previous=load(path/"latest.json")
    findings=evaluate(cur,previous)
    sm=selfmodel(cur,findings)
    atomic_text(path/"latest.json",jdump(cur)+"\n")
    atomic_text(path/"selfmodel.json",jdump(sm)+"\n")
    return sm

def selftest():
    with tempfile.TemporaryDirectory(prefix="nox-selfmodel-test-") as root:
        base=Path(root)
        mock={"schema":SCHEMA,"observed_at":"2026-12-07T00:00:00Z",
              "epoch_seconds":100.0,
              "observations":{"disk":{"free_bytes":6*GI},
                              "ram":{"MemAvailable_bytes":4*GI},
                              "cgroup":{},"services":{"observed":True,"states":{"nox_coder":"BACKOFF"}},
                              "health":{"brain":{"healthy":True}}}}
        found=evaluate(mock)
        assert any(f["kind"]=="DISK_LOW" for f in found)
        assert any(f["kind"]=="SERVICE_BACKOFF" for f in found)
        mock2=json.loads(jdump(mock))
        mock2["epoch_seconds"]=160.0
        mock2["observations"]["disk"]["free_bytes"]=10*GI
        mock["observations"]["disk"]["free_bytes"]=11*GI
        mock3=evaluate(mock2,mock)
        assert any(f["kind"]=="DISK_TREND" for f in mock3)
        sm=selfmodel(mock2,[])
        assert "subjective_consciousness" in sm["cannot_claim"]
        source="def accept_lesson(evidence):\n    return bool(evidence)\n"
        patch=stage_code_patch(base,source)
        assert patch["status"]=="STAGED_REQUIRES_INDEPENDENT_REVIEW"
        assert "get('passed') is True" in (base/"code_candidates"/(digest(source+"|accept_lesson|PASS_EVIDENCE_TRUTHINESS")[:24])/"candidate.py").read_text()
        try:
            stage_code_patch(base,"def accept_lesson(x):\n    return bool(x)\n")
            raise AssertionError("unmatched patch should fail")
        except ValueError: pass
        try:
            stage_code_patch(base,source,func="anything")
            raise AssertionError("unallowlisted rewrite should fail")
        except ValueError: pass
        assert load(base/"latest.json") is None
        return {"schema":SCHEMA,"selftest":"PASS","tests":"synthetic_only",
                "production":"NOT_DEPLOYED","auto_rewrite":"STAGING_ONLY"}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("command",choices=["selftest","once","watch","propose-guard"])
    parser.add_argument("--root",default="/workspace/nox/state/nox_selfmodel_v12")
    parser.add_argument("--interval",type=int,default=45)
    parser.add_argument("--source",help="local source to read for propose-guard; never modified")
    args=parser.parse_args()
    if args.command=="selftest":
        print(jdump(selftest()));return
    if args.command=="propose-guard":
        if not args.source: raise SystemExit("--source required")
        p=Path(args.source).resolve()
        if p.is_symlink() or not p.is_file() or p.stat().st_size>100000:
            raise SystemExit("source must be a regular file <=100KB")
        print(jdump(stage_code_patch(args.root,p.read_text(encoding="utf-8"))))
        return
    if args.command=="watch" and not 15<=args.interval<=3600:
        raise SystemExit("interval must be 15..3600 seconds")
    while True:
        result=one_pass(args.root)
        print(jdump({"as_of":result["as_of"],"risk":result["health_status"],
                     "findings":result["observed_incidents"],
                     "production_write":False}),flush=True)
        if args.command=="once": return
        time.sleep(args.interval)
if __name__=="__main__":
    main()
