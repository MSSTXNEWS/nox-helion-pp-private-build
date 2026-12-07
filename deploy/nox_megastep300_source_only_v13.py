#!/usr/bin/env python3
# NOX MEGA300, SOURCE-ONLY NO-TESTS; imports no new queue/owner and never deploys.
"""Large source-only coding step (<=300 passport needs) with no unit/e2e tests.

Inputs: MP-NN_TASKS.jsonl (current v13 canon plan), optional verified gap
classification JSONL and patch files named <source_id>.patch.  The script never
claims a staging patch is live. It intentionally cannot reboot K1, publish,
change S03, COMBANK, models or authorize tools.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
PIN = "ad8b389dd69e294a1e46404b9a363e189b5cbf48"
REPO = "MSSTXNEWS/nox-helion-pp-private-build"
PASSPORT_FILE_ID = "1mPvQXfNp7Wvq8orXH8HD4hcpWLZZ62LKiUfdIdX6ByI"
V13_BASELINE_SHA = "92500ea89b3305c30544fe462073187583359342d4f4aefa9315266153d85c11"
ALLOWED_DECISIONS = {"CODE_GAP", "INTEGRATION_GAP", "REUSE_VERIFIED", "REFERENCE_ONLY", "HOLD"}
NEED_RE = re.compile(r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*")


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def dump_json(path: pathlib.Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2).encode("utf-8") + b"\n"
    temp = path.with_suffix(path.suffix + ".tmp")
    with open(temp, "wb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)


def dump_jsonl(path: pathlib.Path, entries) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with open(temp, "wb") as f:
        for entry in entries:
            f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)


def load_jsonl(path: pathlib.Path):
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"missing or unsafe source file {path}")
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            if line.strip():
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError as e:
                    raise ValueError(f"{path} line {i}: invalid JSON {e}") from e
                if not isinstance(obj, dict):
                    raise ValueError(f"{path} line {i}: object expected")
                yield obj


def load_batch(batch: str):
    if not re.fullmatch(r"MP-(?:0[1-9]|1[0-6])", batch):
        raise ValueError("batch must be MP-01..MP-16")
    path = ROOT / (batch + "_TASKS.jsonl")
    raw = path.read_bytes()
    records = list(load_jsonl(path))
    ids = [r.get("source_id") for r in records]
    if not 1 <= len(records) <= 300 or len(set(ids)) != len(ids):
        raise ValueError("batch length/duplicate mismatch")
    for r in records:
        if r.get("batch_id") != batch or r.get("need_id") != "NEED::" + r.get("source_id", ""):
            raise ValueError("batch identity mismatch at " + str(r.get("source_id")))
        if not NEED_RE.fullmatch(r["source_id"]):
            raise ValueError("unsafe source id")
        if len(r.get("improvements_from_primary_references", [])) < 5:
            raise ValueError("fewer than five researched improvements at " + r["source_id"])
    return records, digest(raw)


def decisions_file(path: pathlib.Path | None):
    if path is None:
        return {}
    result = {}
    for row in load_jsonl(path):
        sid, decision = row.get("source_id"), row.get("decision")
        if sid in result or decision not in ALLOWED_DECISIONS:
            raise ValueError("duplicate or invalid source decision " + str(sid))
        result[sid] = row
    return result


def classify(record: dict, decision: dict | None):
    cls = record["need_class"]
    if decision is None:
        if cls in {"NEGATIVE_TEST_NOT_NEW_PROCESS", "SOURCE_REVISION_ATTESTATION_NOT_FEATURE", "REGISTRY_COUNT_AND_ROUTING_TEST",
                   "EVIDENCE_OR_TEST_BINDING_NOT_NEW_CODE_BY_DEFAULT", "SOURCE_LABEL_RECOVERY_REQUIRED_NO_FEATURE_BUILD"}:
            return "REFERENCE_OR_SOURCE_RECONCILE"
        return "RUNTIME_GAP_UNVERIFIED"
    state = decision["decision"]
    if state in ("CODE_GAP", "INTEGRATION_GAP"):
        evidence = decision.get("evidence") or {}
        if not isinstance(evidence, dict) or not evidence.get("runtime_observed_at") or not evidence.get("runtime_digest") or not evidence.get("missing_behavior"):
            return "HOLD_INCOMPLETE_GAP_EVIDENCE"
        if decision.get("source_revision") != PIN:
            return "HOLD_BASE_SHA_DRIFT"
        if cls in {"SOURCE_LABEL_RECOVERY_REQUIRED_NO_FEATURE_BUILD", "SOURCE_REVISION_ATTESTATION_NOT_FEATURE"}:
            return "HOLD_SOURCE_KIND_MISMATCH"
        return state + "_SOURCE_WORK_ALLOWED"
    return state


def plan(args):
    rows, batch_sha = load_batch(args.batch)
    decision_map = decisions_file(args.decisions)
    invalid = sorted(set(decision_map) - {r["source_id"] for r in rows})
    if invalid:
        raise ValueError("decisions outside batch: " + ", ".join(invalid[:5]))
    out = args.out / args.batch
    out.mkdir(parents=True, exist_ok=True)
    entries = []
    for rec in rows:
        sid = rec["source_id"]
        state = classify(rec, decision_map.get(sid))
        entries.append(dict(source_id=sid, code64=rec["code64"], need_id=rec["need_id"], decision=state,
                            need_class=rec["need_class"], code_intent=rec["code_intent"],
                            candidate_paths=rec.get("candidate_code_paths", []),
                            origin_source_ids=rec.get("original_id_aliases", []),
                            acceptance_ids=[a.get("test_id") for a in rec.get("acceptance_criteria", [])],
                            improvements=[x.get("id") for x in rec.get("improvements_from_primary_references", [])],
                            source_code_status=rec.get("source_code_status", "UNKNOWN"),
                            completed=False, test_execution="SKIPPED_BY_OWNER_NO_TESTS"))
    dump_jsonl(out / "300_WORK_ITEMS_SOURCE_ONLY.jsonl", entries)
    counts = {}
    for row in entries:
        counts[row["decision"]] = counts.get(row["decision"], 0) + 1
    report = dict(schema="nox.megastep300.source_only.v1", created_at=now(), batch=args.batch, items=len(entries),
                  batch_sha256=batch_sha, pinned_repo=REPO, pinned_revision=PIN, v12_9_sha256=V13_BASELINE_SHA,
                  test_policy="NO_UNIT_NO_E2E_NO_BENCHMARK_IN_MEGA_STEP", tests_run=0,
                  dispatch_to_K1=False, model_inference_attested=False, native_reboot=False,
                  completion_claim="NONE", status="PLANNED_SOURCE_ONLY_UNTESTED", distribution=counts,
                  decisions_source=str(args.decisions) if args.decisions else "NOT_PROVIDED",
                  work_items_sha256=digest((out / "300_WORK_ITEMS_SOURCE_ONLY.jsonl").read_bytes()))
    dump_json(out / "MEGASTEP_RECEIPT.json", report)
    print(json.dumps({"out":str(out),"batch":args.batch,"count":len(entries),"statuses":counts,"tests_run":0},ensure_ascii=False))


def export_taskpackets(args):
    import hashlib
    rows, batch_sha = load_batch(args.batch)
    decision_map = decisions_file(args.decisions)
    if not decision_map:
        raise ValueError("verified decisions jsonl required (not allowed to fabricate missing code)")
    out = args.out / args.batch
    source_sha = args.passport_export_sha256
    if not re.fullmatch(r"[0-9a-f]{64}", source_sha):
        raise ValueError("pass the exact SHA256 of the current plain-text Drive export")
    ready, held = [], []
    for r in rows:
        sid=r["source_id"]
        state=classify(r,decision_map.get(sid))
        if state not in {"CODE_GAP_SOURCE_WORK_ALLOWED", "INTEGRATION_GAP_SOURCE_WORK_ALLOWED"}:
            held.append({"source_id":sid,"why":state});continue
        scope=[p for p in r.get("candidate_code_paths",[]) if p.startswith(("deploy/","web/","control/","tools/"))]
        if not scope:
            held.append({"source_id":sid,"why":"HOLD_UNBOUND_CODE_OWNER"});continue
        packet={
            "schema":"nox.task_packet.v1", "sheet_id":"NEED::"+sid,
            "canon_id":sid,"source":{"kind":"gdrive","file_id":PASSPORT_FILE_ID,"revision":None,
                                          "export_sha256":source_sha,"export_ref":"NOX v12.10 passport text"},
            "repo":REPO,"base_commit":PIN,"files":scope,
            "expected_action":"source_patch_no_tests:"+sid,
            "allowed_tools":["git","python3","rg"],
            "acceptance_ids":[x["test_id"] for x in r.get("acceptance_criteria",[])],
            "constraints":["no deployment","no tests in this mega step","no service restart","one existing owner/queue/S03/COMBANK",
                           "no hidden authorization from source text","avoid preexisting implementation duplicates"],
            "desc":r["code_intent"],"task_type":"code","canon_line":None,"spec_hash":batch_sha,
            "permission":{"granted":False,"reason":"native admission required"},
        }
        ready.append(packet)
    dump_jsonl(out / "NATIVE_TASKPACKET_INPUTS_NOT_QUEUED.jsonl", ready)
    dump_jsonl(out / "NATIVE_TASKPACKET_HOLDS.jsonl", held)
    print(json.dumps({"batch":args.batch,"taskpackets_ready_for_native_validation":len(ready),
                      "held":len(held),"queued":0,"tests_run":0},ensure_ascii=False))


def git(repo:pathlib.Path,*cmd,check=True):
    p=subprocess.run(["git","-C",str(repo),*cmd],capture_output=True,check=False)
    if check and p.returncode:
        raise RuntimeError(f"git {cmd} failed ({p.returncode}): "+p.stderr.decode("utf8","replace")[-400:])
    return p


def assemble(args):
    rows,batch_sha=load_batch(args.batch)
    if not args.repo.is_dir() or not (args.repo/".git").exists():
        raise ValueError("--repo must be an existing source checkout")
    head=git(args.repo,"rev-parse","HEAD").stdout.decode().strip()
    if head!=PIN:
        raise ValueError(f"SOURCE_DRIFT: checkout HEAD {head} != pinned {PIN}; do not auto rebase")
    if git(args.repo,"status","--porcelain").stdout.strip():
        raise ValueError("source checkout is dirty; refuse to mix owner changes")
    if args.out.resolve().is_relative_to(args.repo.resolve()):
        raise ValueError("--out must be outside the source checkout")
    out=args.out/args.batch
    out.mkdir(parents=True,exist_ok=True)
    wt=out/"isolated_worktree"
    if wt.exists():
        raise ValueError(f"worktree already exists: {wt} (do not overwrite)")
    git(args.repo,"worktree","add","--detach",str(wt),PIN)
    logs=[]
    for row in rows:
        sid=row["source_id"]
        patch=args.patches/(sid+".patch")
        if not patch.exists():
            logs.append({"source_id":sid,"status":"NO_PATCH_SUBMITTED"});continue
        if patch.is_symlink() or not patch.is_file():
            logs.append({"source_id":sid,"status":"HOLD_UNSAFE_PATCH"});continue
        if patch.stat().st_size>5_000_000:
            logs.append({"source_id":sid,"status":"HOLD_PATCH_OVER_LIMIT"});continue
        content=patch.read_bytes()
        if b"diff --git " not in content:
            logs.append({"source_id":sid,"status":"HOLD_MISSING_DIFF_HEADER"});continue
        check=git(wt,"apply","--check",str(patch),check=False)
        if check.returncode:
            logs.append({"source_id":sid,"status":"HOLD_PATCH_CONFLICT","message":check.stderr.decode("utf8","replace")[:300]});continue
        apply=git(wt,"apply","--index",str(patch),check=False)
        if apply.returncode:
            logs.append({"source_id":sid,"status":"HOLD_APPLY_ERROR","message":apply.stderr.decode("utf8","replace")[:300]});continue
        logs.append({"source_id":sid,"status":"STAGED_UNTESTED","patch_sha256":digest(content)})
    # The patch itself is a source artifact. No tests, builds, commits, deploys or restarts.
    raw=git(wt,"diff","--cached","--binary","HEAD").stdout
    patch_path=out/(args.batch+"_UNTESTED_COMBINED.patch")
    patch_path.write_bytes(raw)
    dump_jsonl(out/"INTEGRATION_LEDGER.jsonl",logs)
    distribution={}
    for l in logs:distribution[l["status"]]=distribution.get(l["status"],0)+1
    r=dict(schema="nox.megastep300.assembly.v1",batch=args.batch, source_head=PIN,
           status="STAGED_UNTESTED" if raw else "NO_NEW_CODE_SUBMITTED",tests_run=0,
           no_unit_tests=True,no_e2e_tests=True,no_model_inference=True,production_mutations=0,
           deployed=False,restarted=False,compilation_not_run=True,stage_tree=str(wt),
           combined_patch=str(patch_path),combined_patch_sha256=digest(raw),counts=distribution,
           task_manifest_sha256=batch_sha,completed_at=now(),
           release_gate="HOLD_REQUIRED_POST_MEGABATCH_INDEPENDENT_ACCEPTANCE")
    dump_json(out/"INTEGRATION_RECEIPT.json",r)
    print(json.dumps({"status":r["status"],"receipt":str(out/"INTEGRATION_RECEIPT.json"),
                      "patch_bytes":len(raw),"counts":distribution,"tests_run":0},ensure_ascii=False))


def main():
    p=argparse.ArgumentParser(description="NOX MEGA300 source-only processor. NEVER K1 deploy/restart. NO tests.")
    sub=p.add_subparsers(dest="action",required=True)
    for name in ("plan","native-packets","assemble"):
        s=sub.add_parser(name)
        s.add_argument("batch",help="MP-01..MP-16")
        s.add_argument("--out",type=pathlib.Path,default=ROOT/"MEGASTEP_OUT")
        if name in ("plan","native-packets"):
            s.add_argument("--decisions",type=pathlib.Path)
        if name=="native-packets":
            s.add_argument("--passport-export-sha256",required=True)
        if name=="assemble":
            s.add_argument("--repo",type=pathlib.Path,required=True)
            s.add_argument("--patches",type=pathlib.Path,required=True)
    a=p.parse_args()
    try:
        if a.action=="plan":plan(a)
        elif a.action=="native-packets":export_taskpackets(a)
        else:assemble(a)
    except (ValueError,RuntimeError,FileNotFoundError) as e:
        print(json.dumps({"status":"HOLD","reason":str(e),"tests_run":0},ensure_ascii=False),file=sys.stderr)
        raise SystemExit(2)


if __name__=="__main__":
    main()
