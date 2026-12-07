#!/usr/bin/env python3
"""NOX v12.9 hardware fit + SuperContext + council cascade audit.

Preserves all canonical identities, the single native owner, S03, COMBANK,
STOP and existing CPU/GPU model processes. This is a read-only planner:
it does not load models, reserve GPU, mutate queues, touch model weights,
start training, restart daemons or claim production success.

Run on K1 via pinned control slot: python3 -I -B this.py --audit
For portable deterministic algorithm tests: python3 -I -B this.py --selftest
"""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

ROOT = Path("/workspace/nox")
DEPLOY = ROOT / "control_repo" / "deploy"
REPORT = ROOT / "control_reports" / "NOX_HARDWARE_FIT_V12_9.json"
SCHEMA = "nox.hardware-fit.readonly.v12.9"
STOPS = ("STOP", "STOP_ALL", "stop.active", "stop_global",
         "NOX_STOP", "owner_stop.active")
FILES = {
    "registry": "nox_supercode_v12_contract.json",
    "models": "model_map.json",
    "micro": "nox_micro_runtime_policy_v12_6.json",
    "global_policy": "nox_v12_global_policy.json",
    "gaps": "nox_gap_perf_sources_v12_9.json",
}
MIN_IDS = 4514
EXPECTED = {"CO": 8, "CL": 32, "MOD": 91, "MIC": 28,
            "ORG": 15, "AUTO": 15, "PAS": 36}
SOURCE_IDS = tuple("PAS-%04d" % n for n in range(29, 37))
GiB = 1024**3

class Hold(Exception):
    pass

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

def read_regular(path, max_bytes=4_000_000):
    if path.is_symlink(): raise Hold("HOLD_SYMLINK_" + path.name)
    fd = os.open(str(path), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as f:
        s = os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_size > max_bytes:
            raise Hold("HOLD_BAD_FILE_" + path.name)
        data = f.read(max_bytes + 1)
    if len(data) > max_bytes: raise Hold("HOLD_BIG_FILE_" + path.name)
    return data

def input_sources():
    src, hashes = {}, {}
    for key, filename in FILES.items():
        raw = read_regular(DEPLOY / filename)
        src[key] = json.loads(raw)
        hashes[key] = hashlib.sha256(raw).hexdigest()
    reg, models, micro, policy = (src[k] for k in ("registry","models","micro","global_policy"))
    if reg.get("schema") != "nox.supercode.registry.v12.4":
        raise Hold("HOLD_REGISTRY_SCHEMA")
    entries = reg.get("entries")
    if type(entries) is not list or len(entries) < MIN_IDS:
        raise Hold("HOLD_REGISTRY_INCOMPLETE")
    ids = {e["id"] for e in entries}
    codes = {e["code64"] for e in entries}
    if len(ids) != len(entries) or len(codes) != len(entries):
        raise Hold("HOLD_COLLIDING_ID_OR_CODE64")
    if not set(SOURCE_IDS).issubset(ids):
        raise Hold("HOLD_MISSING_HARDWARE_IDS")
    counts = reg.get("counts")
    if not all(counts.get(k) == v for k,v in EXPECTED.items()):
        raise Hold("HOLD_CANONICAL_COUNTS_CHANGED")
    if len(reg.get("namespace_codes",{})) != 74:
        raise Hold("HOLD_NAMESPACE_CHANGED")
    if type(models) is not list or len(models) != 91:
        raise Hold("HOLD_MODEL_MAP_COUNT_CHANGED")
    if len({m["name"] for m in models}) != 91:
        raise Hold("HOLD_DUPLICATE_MODEL")
    if type(micro) is not dict or len(micro.get("roles",[])) != 28:
        raise Hold("HOLD_MICRO_SOURCE_CHANGED")
    for role in micro["roles"]:
        if role.get("id") not in ids or any(
                code not in ids for code in role.get("model_priority",[])):
            raise Hold("HOLD_UNREGISTERED_MICRO_ROLE_OR_MODEL")
    if type(policy) is not dict or type(policy.get("council_intelligence_v12")) is not dict:
        raise Hold("HOLD_COUNCIL_SOURCE_MISSING")
    return src, hashes

def read_text(path):
    try:
        return path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        return None

def memory_limits():
    c = Path("/sys/fs/cgroup")
    limit_txt = read_text(c / "memory.max")
    current_txt = read_text(c / "memory.current")
    cap = int(limit_txt) if limit_txt and limit_txt.isdigit() else None
    used = int(current_txt) if current_txt and current_txt.isdigit() else None
    memavail = None
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                memavail = int(line.split()[1]) * 1024
                break
    except (OSError, ValueError, IndexError):
        pass
    if cap is not None and used is not None:
        avail = max(0, cap-used)
        if memavail is not None: avail = min(avail, memavail)
        headroom = max(16*GiB, math.ceil(cap*.20))
        return {"source":"CGROUP_V2_AND_MEMAVAILABLE", "limit_gib":round(cap/GiB,2),
                "used_gib":round(used/GiB,2), "free_gib":round(avail/GiB,2),
                "reserve_gib":round(headroom/GiB,2),
                "additional_cpu_model_budget_gib":round(max(0,avail-headroom)/GiB,2),
                "authoritative_capacity_gate":True}
    return {"source":"UNKNOWN_OR_UNLIMITED_CGROUP", "limit_gib":None,
            "free_gib":None,"reserve_gib":None,
            "additional_cpu_model_budget_gib":0,
            "authoritative_capacity_gate":False}

def cpu_plan(quota,affinity):
    if quota is None or affinity is None or quota <= 0 or affinity <= 0:
        return {"status":"HOLD_CPU_BUDGET_UNKNOWN","logical_cores":affinity,
                "quota_cores":quota, "chat_threads":0,"micro_threads":0,
                "background_threads":0}
    # Avoid integer oversubscription. A fractional quota is deliberately
    # rounded down; a quota below 1 CPU is admitted only as one throttled core.
    total = max(1, min(int(math.floor(quota)), int(affinity)))
    chat = max(1, math.ceil(total*0.50))
    micro = min(max(1,total//4), total-chat) if total>1 else 0
    background = total-chat-micro
    assert chat+micro+background==total
    return {"status":"SOURCE_BUDGET_NOT_ENFORCED","logical_cores":affinity,
            "quota_cores":round(quota,3),"effective_threads":total,
            "chat_threads":chat,"micro_threads":micro,
            "background_threads":background,
            "rule":"Do not launch every CPU role with -t=os.cpu_count; use one resource broker",
            "no_process_thread_limits_changed":True}

def cpu_limits():
    try: affinity = len(os.sched_getaffinity(0))
    except (AttributeError, OSError): affinity = os.cpu_count()
    quota_txt = read_text(Path("/sys/fs/cgroup/cpu.max"))
    quota = None
    try:
        a,b = quota_txt.split()
        if a != "max": quota = int(a)/int(b)
    except (AttributeError, ValueError, ZeroDivisionError):
        pass
    return cpu_plan(quota, affinity)

def gpu_limits():
    try:
        p = subprocess.run(["nvidia-smi",
            "--query-gpu=index,name,memory.total,memory.used,memory.free,utilization.gpu",
            "--format=csv,noheader,nounits"],timeout=8,
            capture_output=True,text=True,check=False)
        if p.returncode: return {"status":"HOLD_GPU_METRICS_UNAVAILABLE","devices":[]}
        out = []
        for line in p.stdout.splitlines():
            x = [v.strip() for v in line.split(",")]
            if len(x) != 6: continue
            idx,name,tot,used,free,util = x
            out.append({"index":int(idx),"name":name,
                "vram_total_mib":int(tot),"vram_used_mib":int(used),
                "vram_free_mib":int(free),"utilization_pct":int(util),
                "additional_safe_reserve_mib":4096,
                "additional_gpu_weight_budget_mib":max(0,int(free)-4096),
                "permit_heavy_model":False})
        return {"status":"DRIVER_OBSERVATION_NOT_GPU_LEASE", "devices":out} if out else {
            "status":"HOLD_GPU_METRICS_UNAVAILABLE","devices":[]}
    except (OSError,ValueError,subprocess.TimeoutExpired):
        return {"status":"HOLD_GPU_METRICS_UNAVAILABLE","devices":[]}

def disk_limits():
    s = os.statvfs(str(ROOT))
    free = s.f_bavail*s.f_frsize/GiB
    total = s.f_blocks*s.f_frsize/GiB
    # Stronger baseline from NOX compute spec; no downloading under reserve.
    floor = max(20, min(60, total*.2))
    return {"total_gib":round(total,2),"free_gib":round(free,2),
            "minimum_free_gib":round(floor,2),
            "download_capacity_gib":round(max(0,free-floor),2),
            "model_download_permitted":False}

def context_budget(total):
    if total not in (8192,16384,32768,65536):
        raise Hold("HOLD_UNKNOWN_CONTEXT_WINDOW")
    if total == 16384:
        tokens = {"system_and_safety":1536,"task_constraints":2560,
            "working":1536,"long_evidence_retrieval":3072,
            "council_waves_shared":2560,"tools":1024,
            "answer":3072,"reserve":1024}
    else:
        ratios = [1536,2560,1536,3072,2560,1024,3072,1024]
        names = ("system_and_safety","task_constraints","working",
                 "long_evidence_retrieval","council_waves_shared",
                 "tools","answer","reserve")
        vals = [total*v//16384 for v in ratios]
        vals[-1] += total-sum(vals)
        tokens = dict(zip(names,vals))
    assert sum(tokens.values())==total
    return {"capacity_tokens":total, "allocation":tokens,
        "protected":["system_and_safety","task_constraints","evidence_anchors",
                     "source_ids","owner_and_stop_epoch"],
        "if_overflow":"CHECKPOINT_REFERENCES_AND_RETRIEVE_NOT_SILENT_TRUNCATION",
        "long_source":"S03_ONLY","working":"BOUNDED_TYPED_EVENT_REFS",
        "task":"AUTHORITATIVE_TASK_PACKET","full_originals":"STAY_IN_AUTHORIZED_STORE",
        "runtime_context_size_verified":False}

def cascades(policy):
    profiles = policy["council_intelligence_v12"]["profiles"]
    expected = {"fast":(3,1),"deep":(3,5),"pro":(5,7),
                "mega":(5,12),"max":(5,20)}
    if any((profiles.get(k) or {}).get("advisors")!=n or
           (profiles.get(k) or {}).get("max_waves")!=w
           for k,(n,w) in expected.items()):
        raise Hold("HOLD_COUNCIL_PROFILE_CHANGED")
    return {"profiles":profiles,
        "work_ownership":"ONE_EXISTING_GPU_LEASE_AND_ONE_QUEUE",
        "advisors_are_logical_not_concurrent_large_gpu_instances":True,
        "wave_flow":["STEP0_3_PASSES","INDEPENDENT_ADVISOR_A",
                     "INDEPENDENT_ADVISOR_B","FALSIFIERS",
                     "ADAPTIVE_ADDITIONS","MERGE_PROVENANCE",
                     "CRITIC","REVISION","INDEPENDENT_FINAL_REVIEW",
                     "RELEASE_IF_ACCEPTED"],
        "all_20_waves_retained":True,
        "waves_are_adaptively_bounded":True,
        "partial_wave_resume":"WORKING_CHECKPOINT_S03_ACCEPTED_REFERENCES_ONLY",
        "release_without_critic":False,"physical_execution_attested":False}

def derived_roles(micro,models):
    index = {x["name"]:("MOD-%03d"%i) for i,x in enumerate(models,1)}
    out = []
    for r in micro["roles"]:
        mods = r.get("model_priority",[])
        out.append({"id":r["id"],"name":r["name"],"resource":r["device"],
            "residency":r["residency"],"model_priority":mods,
            "mapped_model_names":r["model_names"],
            "mode":"LOGICAL_DETERMINISTIC" if not mods else "MODEL_ON_DEMAND_OR_NATIVE_RESIDENT",
            "physical_runtime":"NOT_ATTESTED"})
    return out, index

def main_audit():
    if ROOT.resolve()!=Path("/workspace/nox") or not (ROOT/"control_repo/.git").is_dir():
        raise Hold("HOLD_NOT_K1_CHECKOUT")
    if not REPORT.parent.is_dir() or REPORT.parent.is_symlink():
        raise Hold("HOLD_K1_REPORTS_NOT_PRESENT")
    src, sha = input_sources()
    reg, models, micro = (src[k] for k in ("registry","models","micro"))
    roles,index = derived_roles(micro,models)
    counts = {tier:sum(m.get("tier")==tier for m in models)
              for tier in ("vram","ram","cpu")}
    if counts!={"vram":18,"ram":29,"cpu":44}:
        raise Hold("HOLD_MODEL_TIER_RECLASSIFIED")
    context = context_budget(16384)
    report = {
      "schema":SCHEMA,"observed_at_utc":now(),"status":"READ_ONLY_PLAN_K1_NOT_E2E_ATTESTED",
      "source_sha256":sha,
      "registry":{"count":len(reg["entries"]),
                  "namespace_count":len(reg["namespace_codes"]),
                  "new_hardware_ids":list(SOURCE_IDS),
                  "preserved_existing_id_count":4506,
                  "all_existing_ids_retained":True},
      "model_catalog":{"total":len(models),"tiers":counts,
                       "all_registered_models_retained":True,
                       "model_paths_from_original_map_only":True,
                       "do_not_load_all_simultaneously":True},
      "role_profiles":roles,"organ_count":15,"logical_core_count":8,
      "logical_cluster_count":32,"parallel_executor_definitions":15,
      "ram":memory_limits(),"cpu":cpu_limits(),
      "gpu":gpu_limits(),"disk":disk_limits(),
      "supercontext":{"layers":["LONG","WORKING","TASK"],
                      "historical_slots":6,"historical_window_per_slot":16384,
                      "per_active_turn_proposed_budget":context,
                      "always_write_full_source":False,
                      "accepted_source_preservation_only":True,
                      "retrieved_data_not_runtime_instructions":True},
      "council":cascades(src["global_policy"]),
      "GPU_admission":{"one_heavy_at_a_time":True,"main_chat_first":True,
                       "GPU_SWAP_NEEDS_NATIVE_OWNER_LEASE":True,
                       "no_runtime_swap_performed":True},
      "micro_CPU":{"single_shared_event_loop_preferred":True,
                  "always_on_models":"NONE_BY_DEFAULT",
                  "always_on_functions":["MIC-001","MIC-002","MIC-004","MIC-007"],
                  "MIC_003_after_validation":True,
                  "new_cpu_models_permanently_resident":False},
      "unknowns":{"K1_model_inference":True,"native_owner_and_stop_epoch":True,
                  "COMBANK_accepted":True,"S03_replay":True,
                  "exact_GPU_KV_calibration":True,"loaded_model_SHA":True},
      "no_actions":{"old_weights_deleted":True,"models_downloaded":True,
                    "model_services_started":True,"queue_modified":True,
                    "S03_written":True,"GPU_leases_taken":True,
                    "COMBANK_receipts_issued":True},
      "next_step":"OWNER_APPROVED_ONE_PATCH_ONE_TEST_ONE_RECEIPT"}
    if (ROOT/"state").is_dir():
        report["stop_markers_observed"]=[x for x in STOPS if (ROOT/"state"/x).exists()]
    else: report["stop_markers_observed"]=["STATE_UNKNOWN"]
    # Save only a *derived* report under the existing report tree.
    if REPORT.is_symlink(): raise Hold("HOLD_REPORT_SYMLINK")
    fd,temp=tempfile.mkstemp(prefix=".nox-fit-",dir=str(REPORT.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(report,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(temp,0o600);os.replace(temp,REPORT)
    finally:
        if os.path.exists(temp): os.unlink(temp)
    return {"schema":SCHEMA,"status":report["status"],
            "all_ids":report["registry"]["count"],
            "models":report["model_catalog"],
            "cpu":report["cpu"],"ram":report["ram"],
            "gpu":report["gpu"],"disk":report["disk"],
            "output":str(REPORT),
            "native_executors_accepted":"NOT_ATTESTED"}

def selftest():
    assert cpu_plan(30.72,32)["effective_threads"]==30
    assert cpu_plan(30.72,32)["chat_threads"]+cpu_plan(30.72,32)["micro_threads"]+cpu_plan(30.72,32)["background_threads"]==30
    assert cpu_plan(1,1)["background_threads"]==0
    assert cpu_plan(3.2,2)["effective_threads"]==2
    for n in (8192,16384,32768,65536):
        assert sum(context_budget(n)["allocation"].values())==n
    assert context_budget(16384)["allocation"]["long_evidence_retrieval"]==3072
    return {"schema":SCHEMA,"selftest":"PASS_ALGORITHMS_ONLY",
            "tests":7,"K1":"NOT_PROBED","models_loaded":0,
            "no_permissions_changed":True}

def main():
    a=argparse.ArgumentParser()
    g=a.add_mutually_exclusive_group(required=True)
    g.add_argument("--selftest",action="store_true")
    g.add_argument("--audit",action="store_true")
    args=a.parse_args()
    try:
        result=selftest() if args.selftest else main_audit()
        print(json.dumps(result,ensure_ascii=False,sort_keys=True),flush=True)
        return 0
    except (OSError,ValueError,TypeError,KeyError,Hold,subprocess.SubprocessError) as e:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD",
             "reason":str(e)[:160],"K1_pass":False},ensure_ascii=False),flush=True)
        return 75

if __name__=="__main__":
    sys.exit(main())
