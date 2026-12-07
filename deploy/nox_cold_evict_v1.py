#!/usr/bin/env python3
"""NOX K1: irreversible COLD-weight eviction. No backup, never touch live weights.
Model IDs are from the pinned 91-entry model_map.json. Any uncertainty means HOLD.
"""
import argparse, datetime, fcntl, hashlib, json, os, pathlib, stat, tempfile, time
ROOT=pathlib.Path('/workspace/nox')
STATE=ROOT/'state'
REPORT=ROOT/'control_reports/NOX_COLD_EVICT_V1.json'
COLD=set([2,5,6,7,8,9,10,11,12,15,21,25,26,27,28,30,31,32,35,37,38,41,42,48,49,50,51,53,60,63,64,66,71,74,76,77,79,83,86,87,88,89,90,91])
STOP=('STOP','STOP_ALL','stop.active','stop_global','NOX_STOP','owner_stop.active')
SUFFIX={'.gguf','.safetensors','.bin','.onnx','.pt','.pth','.ckpt'}
EXCLUDED=('checkpoint','checkpoints','adapter','adapters','lora','training','s03','memory','queue')
class Hold(Exception): pass
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4<<20),b''): h.update(b)
 return h.hexdigest()
def stop():
 if any((STATE/x).exists() or (STATE/x).is_symlink() for x in STOP): raise Hold('HOLD_STOP')
def regular(p):
 if p.is_symlink() or not p.is_file(): raise Hold('HOLD_NOT_REGULAR:'+str(p))
 s=p.lstat()
 if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1: raise Hold('HOLD_LINKED_FILE')
 return s
def inroot(p,r):
 return p==r or r in p.parents
def proc_guard():
 if os.geteuid()!=0: raise Hold('HOLD_ROOT_REQUIRED')
 busy=set(); commands=[]
 for x in pathlib.Path('/proc').iterdir():
  if not x.name.isdecimal(): continue
  try:
   cmd=(x/'cmdline').read_bytes().decode('utf-8','replace')
   commands.append(cmd)
   for fd in (x/'fd').iterdir():
    try:
     name=os.readlink(fd)
     if name.startswith('/'): busy.add(pathlib.Path(name.removesuffix(' (deleted)')).resolve(strict=False))
    except FileNotFoundError: pass
   for line in (x/'maps').read_text(errors='replace').splitlines():
    a=line.find('/')
    if a>=0: busy.add(pathlib.Path(line[a:].strip().removesuffix(' (deleted)')).resolve(strict=False))
  except FileNotFoundError: continue
  except (OSError,PermissionError): raise Hold('HOLD_PROC_UNREADABLE')
 return busy,'\n'.join(commands)
def receipt(doc):
 if REPORT.is_symlink() or not REPORT.parent.is_dir() or REPORT.parent.is_symlink(): raise Hold('HOLD_REPORT_PATH')
 fd,tmp=tempfile.mkstemp(prefix='.cold-evict-',dir=str(REPORT.parent))
 try:
  with os.fdopen(fd,'w') as f:
   json.dump(doc,f,sort_keys=True,ensure_ascii=False);f.write('\n');f.flush();os.fsync(f.fileno())
  os.chmod(tmp,0o600);os.replace(tmp,REPORT)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def run(apply):
 if ROOT.resolve()!=ROOT or not STATE.is_dir() or STATE.is_symlink(): raise Hold('HOLD_NATIVE_ROOT')
 if not (ROOT/'control_repo/.git').is_dir(): raise Hold('HOLD_NO_EXISTING_REPO')
 stop()
 binding=STATE/'nox_owner_auto15_binding.json'
 regular(binding)
 if binding.stat().st_size>128000: raise Hold('HOLD_OWNER_OVERSIZE')
 mapfile=ROOT/'control_repo/deploy/model_map.json'
 regular(mapfile)
 import subprocess
 expected='f45b6bed31d3008762f4539ae68acc06b62f465f'
 for cmd in (['git','-C',str(ROOT/'control_repo'),'rev-parse','--verify','HEAD:deploy/model_map.json'],['git','-C',str(ROOT/'control_repo'),'hash-object','--no-filters',str(mapfile)]):
  z=subprocess.run(cmd,capture_output=True,text=True,timeout=12,check=True)
  if z.stdout.strip()!=expected: raise Hold('HOLD_MODEL_MAP_DRIFT')
 rows=json.loads(mapfile.read_text())
 if len(rows)!=91 or len(COLD)!=44: raise Hold('HOLD_CATALOG_COUNT')
 base=(ROOT/'models').resolve(strict=True)
 busy,cmd=proc_guard()
 # Conservative lease and runtime proof: if an unknown lease is present, refuse eviction.
 for key in ('lease','active_model','model_loading','download'):
  for p in STATE.rglob('*'+key+'*'):
   if p.is_file() and not p.is_symlink() and p.stat().st_size and time.time()-p.stat().st_mtime<3600:
    raise Hold('HOLD_RECENT_STATE:'+p.name)
 targets=[]
 for index in sorted(COLD):
  row=rows[index-1]
  path=row.get('path')
  if not isinstance(path,str) or not path.startswith('models/'):raise Hold('HOLD_BAD_MAP_PATH')
  folder=(ROOT/path).resolve(strict=False)
  if not inroot(folder,base):raise Hold('HOLD_ESCAPE')
  if not folder.exists():continue
  if folder.is_symlink() or not folder.is_dir():raise Hold('HOLD_DIR_NOT_REGULAR')
  # If same directory is used by a HOT/WARM entry, refuse.
  for j,other in enumerate(rows,1):
   if j not in COLD:
    q=other.get('path','')
    if isinstance(q,str) and q.startswith('models/'):
     keep=(ROOT/q).resolve(strict=False)
     if inroot(folder,keep) or inroot(keep,folder):raise Hold('HOLD_SHARED_MODEL_TREE')
  for d,sub,files in os.walk(folder,followlinks=False):
   sub[:]=[n for n in sub if not (pathlib.Path(d)/n).is_symlink()]
   for name in files:
    p=pathlib.Path(d)/name
    if p.suffix.lower() not in SUFFIX:continue
    if any(v in (part.lower() for part in p.parts) for v in EXCLUDED):raise Hold('HOLD_PROTECTED_SUBTREE')
    s=regular(p)
    if p.resolve() in busy or str(p) in cmd or str(folder) in cmd or row.get('name','!') in cmd:raise Hold('HOLD_ACTIVE_MODEL:'+str(index))
    if time.time()-s.st_mtime<7200:raise Hold('HOLD_RECENT_FILE')
    if not row.get('repo') or not row.get('sources',{}).get('hf'):raise Hold('HOLD_NO_REMOTE_REPO')
    targets.append((index,p,s.st_size,s.st_mtime_ns,sha(p)))
 if len(targets)>8000:raise Hold('HOLD_TOO_MANY_TARGETS')
 seen=set()
 for _,p,_,_,_ in targets:
  if p in seen:raise Hold('HOLD_DUPLICATE_TARGET')
  seen.add(p)
 before=os.statvfs(str(ROOT)); free_before=before.f_bavail*before.f_frsize
 report=dict(schema='nox.cold.evict.v1',mode='APPLY' if apply else 'PLAN',
   observed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
   status='PLANNED_NOT_EXECUTED',cold_model_ids=sorted(COLD),
   candidate_count=len(targets),candidate_bytes=sum(t[2] for t in targets),
   deleted_files=0,deleted_bytes=0,backup_created=False,
   free_bytes_before=free_before,owner_binding_sha256=sha(binding),
   source_map_sha256=sha(mapfile), candidates=[dict(id=i,path=str(p),bytes=size,sha256=h) for i,p,size,_,h in targets])
 if apply:
  # Stronger safety: nothing is deleted without the exact user-requested invocation.
  for i,p,size,mtime,h in targets:
   stop()
   s=regular(p)
   if s.st_size!=size or s.st_mtime_ns!=mtime or sha(p)!=h:raise Hold('HOLD_TARGET_CHANGED')
   busy2,cmd2=proc_guard()
   if p.resolve() in busy2 or str(p) in cmd2 or str(p.parent) in cmd2:raise Hold('HOLD_NEW_CONSUMER')
   p.unlink()
   report['deleted_files']+=1;report['deleted_bytes']+=size
  report['status']='SCOPED_COLD_EVICTION_EXECUTED'
 after=os.statvfs(str(ROOT))
 report['free_bytes_after']=after.f_bavail*after.f_frsize
 receipt(report)
 print(json.dumps({k:report[k] for k in ('status','candidate_count','candidate_bytes','deleted_files','deleted_bytes','free_bytes_before','free_bytes_after')},ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 group=p.add_mutually_exclusive_group(required=True)
 group.add_argument('--plan',action='store_true');group.add_argument('--apply',action='store_true')
 a=p.parse_args()
 try:
  lock=STATE/'nox_cold_evict_v1.lock'
  if lock.is_symlink():raise Hold('HOLD_LOCK_SYMLINK')
  with lock.open('a+') as f:
   fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
   run(a.apply)
 except (Hold,OSError,ValueError,subprocess.CalledProcessError) as e:
  print(json.dumps({'status':'HOLD','reason':str(e)[:250],'deleted_files':'UNKNOWN_IF_PARTIAL'},ensure_ascii=False))
  raise SystemExit(75)
