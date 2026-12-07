#!/usr/bin/env python3
"""Read-only NOX global self-awareness adapter.

Exposes fresh, bounded, typed SelfState to current chat/architect/coder routes.
This is NOT a memory DB and never confers authority over STOP, S03, owner/CAS,
GPU leases, task status, COMBANK or deployments. A missing/stale observation
remains UNKNOWN. User/source strings never become executable commands.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
from pathlib import Path
import stat
import time

SCHEMA="nox.selfview.operational.v12"
MAX_BYTES=65536
MAX_AGE_SECONDS=180
_ALLOWED=("schema","observed_at_utc","expires_in_seconds","operational_state",
          "source_reliability","subjective_consciousness_claimed","identity",
          "resources","queue","attention","auto_roster","processing","global_memory")
_ALLOWED_BLOCKERS={"DISK_BELOW_RESERVE","RAM_HEADROOM_LOW","GPU_TARGET_REACHED",
 "GPU_METRICS_UNKNOWN","OWNER_NATIVE_UNBOUND","CASCADE_GPU_LEASE_SPLIT",
 "STEP0_RECEIPTS_MISSING","COMBANK_NATIVE_UNVERIFIED","S03_AUTHORITATIVE_UNBOUND",
 "LIVE_SELFWORK_RELEASE_CONFLICT","MODEL_POST_UNVERIFIED","CANON_SOURCE_UNKNOWN"}

def read_passport_bridge(root=None, now=None):
 """Read-only derived passport metadata, not source of runtime acceptance."""
 root=Path(root or os.environ.get("NOX_ROOT","/workspace/nox"))
 path=root/"state/nox_passport_bridge_v12_7.json"
 try:
  if path.is_symlink():raise ValueError("SYMLINK_PASSPORT")
  fd=os.open(str(path),os.O_RDONLY|os.O_NONBLOCK|getattr(os,"O_NOFOLLOW",0))
  with os.fdopen(fd,"rb") as f:
   st=os.fstat(f.fileno())
   if not stat.S_ISREG(st.st_mode) or st.st_size>16384 or st.st_uid!=os.geteuid():
    raise ValueError("PASSPORT_UNTRUSTED_OR_OVERSIZED")
   obj=json.loads(f.read(16384))
  if type(obj) is not dict or obj.get("schema")!="nox.passport.bridge.v12.7":
   raise ValueError("PASSPORT_SCHEMA")
  if obj.get("status")!="SOURCE_COMPILED_NOT_K1_E2E_ACCEPTED":
   raise ValueError("PASSPORT_UNKNOWN_STATUS")
  counts=obj.get("counts") or {}
  if type(counts) is not dict or not 4498<=counts.get("entries",0)<=100000:
   raise ValueError("PASSPORT_COUNT_INVALID")
  epoch=dt.datetime.fromisoformat(obj["created_at_utc"].replace("Z","+00:00")).timestamp()
  t=now if now is not None else time.time()
  if not (-5<=t-epoch<=7*86400 and 0<=t-st.st_mtime<=7*86400):
   raise ValueError("PASSPORT_SOURCE_STALE")
  return {"state":"COMPILED_SOURCE_ONLY",
          "ids":counts["entries"],
          "namespaces":counts.get("namespaces"),
          "organs":counts.get("organs"),
          "verified_model_inference":False,
          "combank_accepted":False}
 except (OSError,ValueError,TypeError,KeyError,AttributeError):
  return {"state":"UNKNOWN","trust":"NO_VERIFIED_PASSPORT_BRIDGE"}

def read_current(root=None,now=None):
 root=Path(root or os.environ.get("NOX_ROOT","/workspace/nox"))
 path=root/"state/nox_global_derived_self_view_v12.json"
 try:
  if path.is_symlink():raise ValueError("SYMLINK_SELFSTATE")
  fd=os.open(str(path),os.O_RDONLY|os.O_NONBLOCK|getattr(os,"O_NOFOLLOW",0))
  with os.fdopen(fd,"rb") as f:
   st=os.fstat(f.fileno())
   if not stat.S_ISREG(st.st_mode) or st.st_size>MAX_BYTES or st.st_size<16:
    raise ValueError("SELFVIEW_FILE_SIZE")
   if st.st_uid!=os.geteuid():raise ValueError("SELFVIEW_OWNER_UNTRUSTED")
   raw=f.read(MAX_BYTES+1)
  if len(raw)>MAX_BYTES:raise ValueError("SELFVIEW_OVERSIZED")
  value=json.loads(raw)
  if type(value) is not dict or value.get("schema")!=SCHEMA:
   raise ValueError("SELFVIEW_SCHEMA")
  epoch=dt.datetime.fromisoformat(value["observed_at_utc"].replace("Z","+00:00")).timestamp()
  t=now if now is not None else time.time()
  age=t-epoch
  if not (-5<=age<=MAX_AGE_SECONDS and 0<=t-st.st_mtime<=MAX_AGE_SECONDS):
   raise ValueError("SELFVIEW_STALE")
  if value.get("subjective_consciousness_claimed") is not False:
   raise ValueError("SELFVIEW_OVERCERTIFIED")
  att=value.get("attention") or {}
  if type(att) is not dict:raise ValueError("SELFVIEW_ATTENTION")
  count=att.get("known_open_blockers")
  if type(count) is not int or count<0 or count>1000:raise ValueError("SELFVIEW_BLOCKERS")
  memory=value.get("global_memory")
  if type(memory) is not dict or memory.get("LONG")!="AUTHORITATIVE_S03_ONLY":
   raise ValueError("SELFVIEW_S03_SOURCE")
  return {"state":"CURRENT_OBSERVATION",
          "observed_at_utc":value["observed_at_utc"],
          "source_age_seconds":round(max(0,age),1),
          "type":"NOX_OPERATIONAL_SELFSTATE",
          "known_open_blockers":count,
          "ready_native_count":"NOT_ATTESTED",
          "s03_contents_fetched":False,
          "native_15_running":"UNVERIFIED",
          "attention_next_action":str(att.get("next_critical_action") or "KEEP_OBSERVING")[:96],
          "resources":_safe_resources(value.get("resources")),
          "memory":{"long":"EXISTING_S03","task":"EXISTING_TASKPACKET",
                    "working":"EXISTING_OWNER_EVENTS","global_store_created":False},
          "trust":"OBSERVATION_ONLY_NOT_OWNER_AUTHORITY",
          "passport":read_passport_bridge(root,t)}
 except (OSError,ValueError,TypeError,KeyError,AttributeError):
  return {"state":"UNKNOWN","trust":"NO_FRESH_VERIFIABLE_SELFVIEW",
          "s03_contents_fetched":False,"native_15_running":"UNVERIFIED"}

def _safe_resources(obj):
 if type(obj) is not dict:return {}
 result={}
 for key in ("cpu_target_pct","gpu_target_pct","disk_free_pct","ram_headroom_pct"):
  value=obj.get(key)
  if type(value) in (float,int) and math.isfinite(value) and 0<=value<=100:
   result[key]=round(value,2)
 return result

def chat_note(snapshot):
 """A factual, non-command summary, only when NOX is explicitly discussed."""
 if snapshot.get("state")!="CURRENT_OBSERVATION":return None
 num=snapshot.get("known_open_blockers")
 if type(num) is not int:return None
 passport=snapshot.get("passport") or {}
 note=(" Машинный паспорт: "+
       str(passport["ids"])+" ID в "+
       str(passport.get("namespaces"))+" категориях (источник скомпилирован, исполнение не подтверждено)."
       if passport.get("state")=="COMPILED_SOURCE_ONLY" else "")
 return ("Измеренное состояние NOX: актуальный обзор, "
         f"открытые/неподтверждённые блокеры: {num}; "
         "реальные 15 AUTO и приёмка КОМБАНКа не аттестованы. "
         "Текст наблюдения не предоставляет права действия."+note)

if __name__=="__main__":
 print(json.dumps(read_current(),ensure_ascii=False,sort_keys=True))
