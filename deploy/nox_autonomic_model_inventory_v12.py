#!/usr/bin/env python3
"""NOX full-body cold-boot inventory, first-party read-only.

Maps *all* existing registered model roles to actual local files and source
references without downloading, starting GPU models, touching S03 or
overwriting any live Supervisor config. Produces a derived model/organ
activation report for the three tiny CPU controllers.
"""
from __future__ import annotations
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import urllib.parse

SCHEMA="nox.model-boot-inventory.v12"
MAX_MAP_BYTES=4*1024*1024
MAX_ENTRIES=250
MAX_CHILDREN=2000

def now():
 return datetime.datetime.now(datetime.timezone.utc).isoformat()

def read_regular(path,limit):
 try:
  fd=os.open(str(path),os.O_RDONLY|os.O_NONBLOCK|getattr(os,"O_NOFOLLOW",0))
  with os.fdopen(fd,"rb") as f:
   st=os.fstat(f.fileno())
   if not stat.S_ISREG(st.st_mode) or st.st_size>limit:return None
   b=f.read(limit+1)
  return b if len(b)<=limit else None
 except OSError:return None

def atomic(path,x):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix=".nox-model-boot-",dir=path.parent)
 try:
  with os.fdopen(fd,"w",encoding="utf-8") as f:
   json.dump(x,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
   f.write("\n");f.flush();os.fsync(f.fileno())
  os.chmod(tmp,0o600);os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)

def guarded_path(root,s):
 if type(s) is not str or len(s)>400 or ".." in Path(s).parts:return None
 rel=Path(s)
 if rel.is_absolute():return None
 p=root/rel
 try:
  resolved=p.resolve(strict=False)
  models=(root/"models").resolve(strict=False)
  if os.path.commonpath((str(models),str(resolved)))!=str(models):
   return None
 except (OSError,ValueError):return None
 return p

def inspect(root):
 root=Path(root)
 source=root/"control_repo/deploy/model_map.json"
 blob=read_regular(source,MAX_MAP_BYTES)
 if blob is None:return {"schema":SCHEMA,"state":"HOLD_MODEL_CATALOG_UNAVAILABLE","models":[]}
 try:
  rows=json.loads(blob)
  if type(rows) is not list or len(rows)>MAX_ENTRIES:raise ValueError("CATALOG_SCHEMA")
 except ValueError:
  return {"schema":SCHEMA,"state":"HOLD_MODEL_CATALOG_SCHEMA","models":[]}
 output=[]
 for row in rows:
  if type(row) is not dict:continue
  name=row.get("name")
  if type(name) is not str or not 1<=len(name)<=90:continue
  p=guarded_path(root,row.get("path"))
  existing=False;count=0
  if p is not None and not p.is_symlink() and p.is_dir():
   try:
    with os.scandir(p) as scan:
     for node in scan:
      count+=1
      if count>MAX_CHILDREN:break
      # Real file exists, but it may be a partial shard; not proof of usable model.
      if node.is_file(follow_symlinks=False) and not node.name.endswith((".part",".incomplete",".tmp")):
       existing=True
   except OSError:pass
  source_ref=row.get("sources") if isinstance(row.get("sources"),dict) else {}
  hf=source_ref.get("hf") or row.get("repo")
  hf_link=None
  if (type(hf) is str and "/" in hf and len(hf)<=150 and
      all(ch.isalnum() or ch in "/._-" for ch in hf)):
   hf_link="https://huggingface.co/"+hf
  output.append({
   "role":name,"fn_role":row.get("fn_role") or row.get("role"),
   "model_source_repo":hf,"model_source_url":hf_link,
   "modelscope_verified":source_ref.get("modelscope_verified",False),
   "catalog_path":row.get("path"),
   "include_glob":row.get("include"),
   "local_directory_has_files":existing,
   "local_file_sha256_verified":False,
   "model_id_post_verified":False,
   "native_inference_verified":False,
   "download_action":"HOLD_UNTIL_EXACT_FILE_PIN_SIZE_AND_DISK_RESERVE",
   "reason":"NO_LOCAL_FILES" if not existing else "LOCAL_CANDIDATE_UNVALIDATED",
   "catalog_count_partial":count>MAX_CHILDREN
  })
 report={"schema":SCHEMA,"observed_at_utc":now(),
  "state":"SOURCE_AND_DISK_INVENTORY_ONLY",
  "catalog_source_sha256":hashlib.sha256(blob).hexdigest(),
  "registered_entries":len(rows),"roles_inspected":len(output),
  "local_dirs_with_files":sum(x["local_directory_has_files"] for x in output),
  "models":output,"weights_downloaded":0,"files_deleted":0,
  "gpu_model_startup":0,"owner_claimed":False,
  "NOX_LIFE_organs":"REFER_TO_nox_organism_contracts_v12.json",
  "next":"CHECK_ACTUAL_K1_FILES_CHECKSUMS_AND_NATIVE_MODEL_ROUTE"}
 return report

def main():
 a=argparse.ArgumentParser()
 a.add_argument("--root",default="/workspace/nox")
 a.add_argument("--once",action="store_true")
 args=a.parse_args()
 if not args.once:a.error("--once required")
 root=Path(args.root)
 report=inspect(root)
 if (root/"control_reports").is_dir():
  atomic(root/"control_reports/nox_models_boot_inventory_v12.json",report)
 print(json.dumps({k:v for k,v in report.items() if k!="models"},
                  ensure_ascii=False,sort_keys=True))
if __name__=="__main__":
 main()
