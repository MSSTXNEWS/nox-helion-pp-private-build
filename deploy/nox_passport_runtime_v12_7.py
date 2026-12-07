#!/usr/bin/env python3
"""NOX v12.7 -- executable, source-grounded typed passport.

Read-only runtime lookup of source canon, models, roles, tasks, 15 organs,
28 micro-roles, 20 governance checks, SuperCode numeric IDs and typed
consilium rules. The sole authoritative source remains code-owned GitHub
data + native owner/S03; this is a SMALL DERIVED BINARY INDEX ONLY.

No secrets are read. No task dispatch, model inference, training, network,
cleanup, installation of services, GPU leases or S03 writes are performed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import tempfile
import zlib

SCHEMA="nox.typed.passport.v12.7"
STATUS="SOURCE_COMPILED_NOT_K1_E2E_ACCEPTED"
MAGIC=b"NOXPAS7\x00"
MAX_SOURCE=4_000_000
MAX_RAW=12_000_000
MAX_COMPRESSED=8_000_000
EXPECTED_MIN=4498
MODEL_COUNT=91
ORGAN_COUNT=15
MIC_COUNT=28
LINK_COUNT=36
STOP_MARKERS=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP",
              "owner_stop.active")
FILES={
 "registry":"nox_supercode_v12_contract.json",
 "model_map":"model_map.json",
 "organism":"nox_organism_circulation_v12_6.json",
 "micro":"nox_micro_runtime_policy_v12_6.json",
 "global_policy":"nox_v12_global_policy.json",
 "printpatch":"nox_model_printpatch_manifest_v12_6.json",
 "boot":"nox_autonomic_full_boot_v12.json",
}
NAME_RE=re.compile(r"^[A-Z][A-Z0-9]{0,15}(?:-(?:[A-Z]{2,9}-)?[0-9]{2,10}|[0-9]{2,10})$")

def canon_json(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False).encode("utf-8")

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

def fnv32(value):
    h=2166136261
    for byte in value.encode("ascii"):
        h=((h^byte)*16777619)&0xffffffff
    return h

def code64(ns, entity_id, namespaces):
    if ns not in namespaces or not NAME_RE.fullmatch(entity_id):
        raise ValueError("ID_OR_NAMESPACE_INVALID")
    return "0x"+format((int(namespaces[ns])<<32)|fnv32(entity_id),"012x")

def read_regular(path, max_bytes=MAX_SOURCE):
    path=Path(path)
    fd=os.open(str(path),os.O_RDONLY|os.O_NONBLOCK|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size>max_bytes:
            raise ValueError("UNTRUSTED_OR_OVERSIZED_SOURCE")
        data=f.read(max_bytes+1)
    if len(data)>max_bytes:
        raise ValueError("SOURCE_READ_EXCEEDED_BUDGET")
    return data

def safe_load_json(raw):
    obj=json.loads(raw)
    if type(obj) not in (dict,list):
        raise ValueError("JSON_ROOT_UNEXPECTED")
    return obj

def load_sources(deploy_dir):
    deploy_dir=Path(deploy_dir)
    src, hashes={},{}
    for kind,name in FILES.items():
        raw=read_regular(deploy_dir/name)
        src[kind]=safe_load_json(raw)
        hashes[kind]=hashlib.sha256(raw).hexdigest()
    return src,hashes

def ensure(cond, label):
    if not cond: raise ValueError(label)

def build_index(src,sha):
    """Compile all machine-readable sources; never infer LIVE from schema."""
    reg=src["registry"]
    ensure(reg.get("schema")=="nox.supercode.registry.v12.4",
           "REGISTRY_SCHEMA_MISMATCH")
    namespaces=reg.get("namespace_codes")
    rows=reg.get("entries")
    ensure(type(namespaces) is dict and type(rows) is list,
           "INVALID_REGISTRY_OBJECTS")
    ensure(len(rows)>=EXPECTED_MIN, "REGISTRY_TRUNCATED")
    ensure(len(namespaces)>=74, "NAMESPACE_REGISTRY_TRUNCATED")
    nsvals=list(namespaces.values())
    ensure(all(type(v) is int and 0<v<65536 for v in nsvals),
           "INVALID_NAMESPACE_CODES")
    ensure(len(nsvals)==len(set(nsvals)),"DUPLICATE_NAMESPACE_CODES")
    counts={}
    entries={}
    by_numeric={}
    legacy={}
    for e in rows:
        ensure(type(e) is dict,"REGISTRY_ROW_NOT_OBJECT")
        ident=e.get("id")
        ns=e.get("ns")
        ensure(type(ident) is str and type(ns) is str and
               NAME_RE.fullmatch(ident) and ns in namespaces,
               "BAD_ENTITY_ID")
        derived=code64(ns,ident,namespaces)
        ensure(e.get("code64")==derived,"BAD_CODE64_"+ident)
        ensure(ident not in entries and derived not in by_numeric,
               "DUPLICATE_ENTITY_"+ident)
        entries[ident]=e
        by_numeric[derived]=ident
        counts[ns]=counts.get(ns,0)+1
        alias=e.get("original_source_id") or e.get("organism_original_id")
        if type(alias) is str:
            if alias in legacy and legacy[alias]!=ident:
                raise ValueError("AMBIGUOUS_HISTORICAL_ALIAS_"+alias[:45])
            legacy[alias]=ident
    ensure(counts==reg.get("counts"),"REGISTRY_SOURCE_COUNTS_MISMATCH")
    for ns,expected in {"MOD":91,"SVC":18,"M":202,"S":71,"I":89,
                        "F":250,"UC":530,"ORG":15,"MIC":28,
                        "LYM":29,"BLD":12,"BRH":12,"BDY":12,"OLK":36,
                        "PIR":12,"GOV":20,"DL":19,"DEL":13}.items():
        ensure(counts.get(ns)==expected,"COUNT_MISMATCH_"+ns)
    models=src["model_map"]
    micro=src["micro"]
    org=src["organism"]
    boot=src["boot"]
    policy=src["global_policy"]
    plan=src["printpatch"]
    ensure(type(models) is list and len(models)==MODEL_COUNT,"MODEL_MAP_INVALID")
    ensure(len({m["name"] for m in models})==MODEL_COUNT,"MODEL_NAME_COLLISION")
    for index,m in enumerate(models,1):
        idnum="MOD-"+str(index).zfill(3)
        ensure(idnum in entries and entries[idnum]["name"]==m["name"],
               "MODEL_MAP_ID_DRIFT_"+idnum)
    ensure(org.get("schema")=="nox.organism.integrated-links.v12.6" and
           len(org.get("organs",[]))==ORGAN_COUNT and
           len(org.get("links",[]))==LINK_COUNT,
           "ORGANISM_WIRING_INVALID")
    for e in org["organs"]:
        ensure(e["alias"] in entries and
               legacy.get(e["id"])==e["alias"],
               "ORGAN_ALIAS_MISMATCH_"+e["id"])
    org_keys={e["id"] for e in org["organs"]}
    for lnk in org["links"]:
        ensure(lnk["from"] in org_keys and lnk["to"] in org_keys,
               "ORGAN_LINK_UNKNOWN_COMPONENT")
        ensure(lnk["id"] in entries, "ORGAN_LINK_NOT_REGISTERED")
    ensure(micro.get("schema")=="nox.micro-runtime.policy.v12.6" and
           len(micro.get("roles",[]))==MIC_COUNT,
           "MICRO_PROFILE_INVALID")
    for role in micro["roles"]:
        ensure(role["id"] in entries,"MIC_ID_UNREGISTERED")
        ensure(all(mid in entries for mid in role.get("model_priority",[])),
               "MIC_MISSING_MODEL_REF")
    ensure(plan.get("schema")=="nox.model.placement.printpatch.v12.6" and
           len(plan.get("download_plan",[]))==19 and
           len(plan.get("retirement_plan",[]))==13,
           "PRINTPATCH_INPUT_INVALID")
    ensure(len(boot.get("services",[]))==18,"BOOT_SERVICE_COUNT_DRIFT")
    council=policy.get("council_intelligence_v12")
    ensure(type(council) is dict,"MISSING_COUNCIL_SOURCE")
    profiles=council.get("profiles")
    ensure(type(profiles) is dict and len(profiles)>=5,
           "COUNCIL_PROFILES_MISSING")
    for x in profiles.values():
        ensure(2<=x["advisors"]<=10 and 1<=x["max_waves"]<=20,
               "COUNCIL_RANGE_INVALID")
    ensure(reg["namespace_codes"]["PIR"]==74,
           "PASSPORT_SUPERCODE_NAMESPACE_DRIFT")
    ocount=len(rows)
    # Do NOT create shadow authorities: these packets describe capabilities
    # and state, never assert that the native S03/queue or models are ready.
    out={
      "schema":SCHEMA,"status":STATUS,
      "registry_source_version":reg.get("version"),
      "source_sha256":sha,
      "size":{"entries":ocount,"namespaces":len(namespaces),
              "models":len(models),"organs":len(org["organs"]),
              "micro_roles":len(micro["roles"]),
              "links":len(org["links"])},
      "namespace_codes":namespaces,
      "opcodes":reg.get("opcodes",{}),
      "counts":counts,
      "data_sources":reg.get("data_sources",{}),
      "entries":rows,
      "model_map":[dict(e,mod_id="MOD-"+str(i).zfill(3))
                   for i,e in enumerate(models,1)],
      "organism":org,
      "micro_roles":micro["roles"],
      "model_placement":plan,
      "service_manifest":boot,
      "council_policy":council,
      "circuit":{
        "flow":["STEP0","CONTEXT(LONG/WORKING/TASK)","ADVISORS",
                "WAVE_CRITIC","CONTRIBUTION_MERGE","NOX_SYNTHESIS",
                "INDEPENDENT_CRITIC","REVISION","FINAL_REVIEW",
                "PUBLICATION_IF_ACCEPTED"],
        "physical_advisor_slots":"ONLY_BROKER_ADMITTED",
        "role_researcher":"ROL-006",
        "role_opportunity_scout":"ROL-011",
        "final_answer":"SINGLE_NOX_VOICE_AFTER_CRITIC_REVISION_REVIEW",
        "completion_gate":"NO_FAKE_PASS_AND_NO_SIMILARITY_ONLY_STOP",
      },
      "authority":{
        "S03":"EXISTING_OWNER_ONLY",
        "queue":"EXISTING_SINGLE_OWNER_ONLY",
        "COMBANK":"INDEPENDENT_NATIVE_RECEIPT_REQUIRED",
        "STOP":"INCUMBENT_OWNER_FENCE",
        "gpu":"CHAT_FIRST_BROKER_LEASE",
        "cleanup":"ONE_NOX_LYMPH_TIER1_GUARDED",
        "model_download":"STAGED_ONLY_AFTER_SHA_LICENSE_AND_BUDGET",
        "subjective_consciousness_proven":False,
        "operational_observation_only":True,
      },
      "old_aliases":legacy,
    }
    # Keep index lookup maps out of packed payload: clients reconstruct them
    # deterministically and validate against the exact registry bytes.
    return out

def pack(data):
    raw=canon_json(data)
    if len(raw)>MAX_RAW:raise ValueError("PACKET_TOO_LARGE")
    payload=zlib.compress(raw,level=7)
    if len(payload)>MAX_COMPRESSED:raise ValueError("COMPRESSED_PACKET_TOO_LARGE")
    return MAGIC+struct.pack(">II",len(payload),len(raw))+hashlib.sha256(raw).digest()+payload

def unpack(packet):
    if not packet.startswith(MAGIC) or len(packet)<len(MAGIC)+40:
        raise ValueError("INVALID_PACKET_HEADER")
    n,rawlen=struct.unpack(">II",packet[len(MAGIC):len(MAGIC)+8])
    if not 0<n<=MAX_COMPRESSED or not 0<rawlen<=MAX_RAW:
        raise ValueError("PACKET_SIZE_LIMIT")
    head=len(MAGIC)+8+32
    if len(packet)!=head+n:raise ValueError("PACKET_TRUNCATED_OR_EXTRA")
    exp=packet[len(MAGIC)+8:head]
    decoder=zlib.decompressobj()
    raw=decoder.decompress(packet[head:],rawlen+1)
    if decoder.unconsumed_tail or not decoder.eof or decoder.unused_data or len(raw)!=rawlen:
        raise ValueError("COMPRESSED_PAYLOAD_INVALID")
    if hashlib.sha256(raw).digest()!=exp:
        raise ValueError("PACKET_SHA_MISMATCH")
    obj=json.loads(raw)
    if type(obj) is not dict or obj.get("schema")!=SCHEMA:
        raise ValueError("PASSPORT_BINARY_SCHEMA_MISMATCH")
    return obj

class Passport:
    """Typed API used by NOX, without side-effects or invented live state."""
    def __init__(self, compiled):
        if compiled.get("schema")!=SCHEMA or not isinstance(compiled.get("entries"),list):
            raise ValueError("PASSPORT_NOT_COMPILED")
        self.raw=compiled
        self.id_index={}
        self.code_index={}
        for item in compiled["entries"]:
            self.id_index[item["id"]]=item
            self.code_index[item["code64"]]=item
        self.old_aliases=compiled.get("old_aliases",{})
        self.model_index={m["mod_id"]:m for m in compiled["model_map"]}
        self.organ_index={o["id"]:o for o in compiled["organism"]["organs"]}
        self.role_index={r["id"]:r for r in compiled["micro_roles"]}
    def get(self, identity):
        identity=str(identity)
        if identity in self.old_aliases:
            identity=self.old_aliases[identity]
        if identity.startswith("0x"):
            return self.code_index.get(identity.lower())
        return self.id_index.get(identity)
    def model(self, identity):
        e=self.get(identity)
        if e and e["ns"]=="MOD":
            return self.model_index.get(e["id"])
        return None
    def organ(self, identity):
        e=self.get(identity)
        if e and e["ns"]=="ORG":
            return self.organ_index.get(e.get("original_source_id"))
        return None
    def plan(self, role_id):
        e=self.get(role_id)
        if e is None or e.get("ns")!="MIC":return None
        r=self.role_index.get(e["id"])
        if r is None:return None
        return {"role_id":r["id"],"function":r["name"],
                "candidates":list(r.get("model_priority",[])),
                "device":r["device"],"residency":r["residency"],
                "runtime_status":"UNVERIFIED",
                "may_execute":False,"owner_authority":"NOT_GRANTED"}
    def summary(self):
        return {"schema":SCHEMA,"status":STATUS,
                "counts":self.raw["size"],
                "native_s03_written":False,
                "native_model_inference_performed":False,
                "native_COMBANK_passed":False,
                "verified_source_only":True}

def atomic(path, content):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".nox-pass-v7-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(content);stream.flush();os.fsync(stream.fileno())
        os.chmod(tmp,0o600)
        os.replace(tmp,path)
        try:
            dfd=os.open(str(path.parent),os.O_RDONLY)
            try:os.fsync(dfd)
            finally:os.close(dfd)
        except OSError:pass
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def compile_sources(deploy):
    src,sha=load_sources(deploy)
    compiled=build_index(src,sha)
    packet=pack(compiled)
    replay=unpack(packet)
    if canon_json(replay)!=canon_json(compiled):
        raise ValueError("PACK_UNPACK_ROUNDTRIP_FAILED")
    p=Passport(replay)
    for check in ("MOD-001","MOD-091","S01","M202","UC-0530",
                  "ORG-BODY","ORG-0015","MIC-028","LYM-029",
                  "OLK-036","GOV-020","PIR-012","DL-019","DEL-013"):
        if p.get(check) is None:
            raise ValueError("PASSPORT_MISSING_ID_"+check)
    for check in ("MOD-001","S01","GOV-020","PIR-012"):
        e=p.get(check)
        if p.get(e["code64"])["id"]!=e["id"]:
            raise ValueError("CODE64_ROUNDTRIP_FAILED")
    return replay,packet

def install(deploy,root):
    deploy=Path(deploy).resolve()
    root=Path(root).resolve()
    if root!=Path("/workspace/nox") or deploy!=root/"control_repo/deploy":
        raise ValueError("K1_PATH_NOT_VERIFIED")
    if not (root/"control_repo/.git").is_dir():
        raise ValueError("NOT_TRUSTED_CONTROL_REPO")
    if not (root/"state").is_dir():
        raise ValueError("NO_OWNER_STATE")
    if any((root/"state"/name).exists() for name in STOP_MARKERS):
        raise ValueError("STOP_ACTIVE_HOLD")
    compiled,packet=compile_sources(deploy)
    lockpath=root/"state/nox_passport_compiler_v12_7.lock"
    with lockpath.open("a+") as lk:
        fcntl.flock(lk.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        dest=root/"state/nox_passport_derived_v12_7.bin"
        atomic(dest,packet)
        reread=unpack(read_regular(dest,MAX_COMPRESSED+48))
        if reread["source_sha256"]!=compiled["source_sha256"]:
            raise ValueError("PASSPORT_READBACK_FAILED")
        view={"schema":"nox.passport.bridge.v12.7","created_at_utc":utc(),
              "status":STATUS,
              "index_source_sha256":compiled["source_sha256"],
              "binary_sha256":hashlib.sha256(packet).hexdigest(),
              "counts":compiled["size"],
              "core_organ_ids":[x["id"] for x in compiled["organism"]["organs"]],
              "typed_supercode":True,
              "identity_aliases_preserved":True,
              "consilium":compiled["circuit"],
              "authority":compiled["authority"],
              "S03_modified":False,"runtime_tasks_dispatched":False,
              "model_weights_loaded":False,
              "K1_native_E2E_verified":False}
        atomic(root/"state/nox_passport_bridge_v12_7.json",canon_json(view)+b"\n")
        receipt=dict(view,
                     generated_bytes=len(packet),
                     native_install_receipt="COMPILED_AND_READBACK_NO_MODEL_RUN",
                     artifact_path="state/nox_passport_derived_v12_7.bin")
        atomic(root/"control_reports/NOX_PASSPORT_COMPILE_V12_7.json",
               canon_json(receipt)+b"\n")
        return receipt

def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument("--deploy",default=str(Path(__file__).resolve().parent))
    p.add_argument("--root",default=os.environ.get("NOX_ROOT","/workspace/nox"))
    p.add_argument("--verify",action="store_true")
    p.add_argument("--install",action="store_true")
    p.add_argument("--lookup",default=None)
    args=p.parse_args(argv)
    try:
        if args.install:
            report=install(args.deploy,args.root)
        else:
            compiled,packet=compile_sources(args.deploy)
            api=Passport(compiled)
            if args.lookup:
                target=api.get(args.lookup)
                report={"query":args.lookup,"found":target is not None,
                        "entity":target,"model_route":api.model(args.lookup),
                        "organ":api.organ(args.lookup),
                        "micro_plan":api.plan(args.lookup)}
            else:
                report=dict(api.summary(),binary_size_bytes=len(packet),
                            source_sha256=compiled["source_sha256"])
        print(json.dumps(report,ensure_ascii=False,sort_keys=True),flush=True)
        return 0
    except (OSError,ValueError,TypeError,json.JSONDecodeError,zlib.error) as exc:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD",
                          "reason":type(exc).__name__+":"+str(exc)[:160],
                          "no_source_modified":True},
                         ensure_ascii=False),flush=True)
        return 2

if __name__=="__main__":
    sys.exit(main())
