#!/bin/bash
set -eu
python3 -I -B - <<'PYTHON'
import os,hashlib,hmac,base64,json,subprocess,pathlib,time,socket,zlib,tempfile
def sha(x): return hashlib.sha256(x).hexdigest()
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def openssl(args,raw):
 p=subprocess.run(['openssl',*args],input=raw,capture_output=True,timeout=20)
 if p.returncode: raise RuntimeError('OPENSSL')
 return p.stdout
def encrypt(raw):
 public="-----BEGIN PUBLIC KEY-----\nMIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAwsFRopu5O0jGWB2VuN9o\nvbMVbF8hUu2xpVdMQpCjoFPfRO3Bq99AksGAuB3aDyJw6L1xquwFovkA4N4uyjdB\niIMoPxld668TLJq7prKBL7xrYORrWxdERxiuy2VY5gFDSueRBs7Snupdyd3XL0dS\n0S5mrxwZPkHlh/fA/EOKA2Dr09f7mq/kEi9cLZ4Kb1NvEhyPu7gCv9J17wW+r4Wh\nsjfwy9D/OFlnt+5FvEAeq5XWs9qSiJaUMyjrEbgeScnG7ODJqwMpqnXdc0gHOSje\nC/TocpFyr5stMhxs1aQ+6W0V9nktO3VjqFFuJfCZYWgRj3tP1I0mgrqM1yV3Jrkp\nswIDAQAB\n-----END PUBLIC KEY-----\n".encode('ascii')
 key,iv,mac=os.urandom(32),os.urandom(16),os.urandom(32)
 with tempfile.NamedTemporaryFile(mode='wb') as f:
  f.write(public);f.flush()
  wrapped=openssl(['pkeyutl','-encrypt','-pubin','-inkey',f.name,'-pkeyopt','rsa_padding_mode:oaep','-pkeyopt','rsa_oaep_md:sha256','-pkeyopt','rsa_mgf1_md:sha256'],key+iv+mac)
 cipher=openssl(['enc','-aes-256-cbc','-e','-nosalt','-K',key.hex(),'-iv',iv.hex()],raw)
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:k1-brain-diag-activation-1797855237','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
 env['hmac_sha256']=hmac.new(mac,canonical(env),hashlib.sha256).hexdigest()
 return env


DEADLINE=1797857037
REQUEST_ID='k1-brain-diag-activation-1797855237'

import shutil
root=pathlib.Path('/workspace/nox');f=root/'services/nox_svc/selfimprove.py';svc='nox_svc_selfimprove'
def stop():return any(pathlib.Path(x).exists() for x in ('/run/nox/STOP','/workspace/nox/STOP','/workspace/nox/STOP_ALL','/workspace/nox/channel/STOP'))
def cmd(a,t=15):return subprocess.run(a,capture_output=True,text=True,timeout=t)
def running():
 return cmd(['supervisorctl','status',svc]).stdout.split()[:2]==[svc,'RUNNING']
def process_binding():
 r=cmd(['supervisorctl','pid',svc]);pid=r.stdout.strip()
 if not pid.isdigit() or int(pid)<=1:return {'match':False}
 p=pathlib.Path('/proc')/pid;cwd=pathlib.Path(os.readlink(p/'cwd'));args=[os.fsdecode(x) for x in (p/'cmdline').read_bytes().split(b'\0') if x]
 for a in args:
  if a.endswith('selfimprove.py'):
   q=pathlib.Path(a);target=(q if q.is_absolute() else cwd/q).resolve()
   if target==f:return {'match':True,'mode':'file'}
 if '-m' in args:
  i=args.index('-m')
  if i+1<len(args) and args[i+1] in ('nox_svc.selfimprove','services.nox_svc.selfimprove'):
   module=args[i+1];relative=pathlib.Path(*module.split('.')).with_suffix('.py')
   # Current cwd or explicitly referenced source roots are valid local package layouts.
   for base in (cwd,root,root/'services'):
    if (base/relative).resolve()==f:
     return {'match':True,'mode':'module','module':module}
 return {'match':False,'mode':'unknown','exe':pathlib.Path(args[0]).name if args else None}
out={'restart':'NOT_RUN','diagnostics':None,'model_inventory':[]}
if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=DEADLINE or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
try:
 out['source_sha']=sha(f.read_bytes())
 pd=root/'state/selfimprove';pending=pd/'pending_eval.json';report=pd/'brain_diagnostics.json'
 out['pending_eval']=pending.exists();out['service_running']=running();out['binding']=process_binding()
 if stop() or out['source_sha']!='17cd11311f3431e6da446780eb07462b40463f99e7ebee5206bcd4c44eac7958' or out['pending_eval'] or not out['service_running'] or not out['binding']['match']:
  out['restart']='DEFERRED_GUARD'
 else:
  r=cmd(['supervisorctl','restart',svc],40);out['restart_rc']=r.returncode
  out['restart']='RUNNING' if r.returncode==0 and running() else 'UNCONFIRMED'
  for _ in range(12):
   time.sleep(1)
   if report.is_file() and time.time()-report.stat().st_mtime<20:
    d=json.loads(report.read_bytes())
    if d.get('schema')=='nox.brain.dual_diagnostics.v1':
     out['diagnostics']=d;break
except Exception as e:out['error']=type(e).__name__
# Read exact missing active model path(s). Do not download from unpinned URLs,
# load unknown code, remove a model or change the model registry.
try:
 d=json.loads((root/'config/canon_models_live_status.json').read_bytes())
 rows=d.get('models',[]);rows=list(rows.values()) if isinstance(rows,dict) else rows
 for row in rows:
  if not isinstance(row,dict):continue
  for k in ('path','local_path','file_path','target_path','dest','target'):
   v=row.get(k)
   if not isinstance(v,str) or not v or '://' in v:continue
   q=pathlib.Path(v);q=(q if q.is_absolute() else root/q).resolve(strict=False)
   if root/'models' not in q.parents:continue
   if q.exists():continue
   item={'path':str(q.relative_to(root)),'role':row.get('role'),'name':row.get('name'),'id':row.get('id'),'has_sha256':isinstance(row.get('sha256'),str) and len(row['sha256'])==64}
   # Search locally for same basename, without hashing all model weights.
   matches=[]
   for base,dirs,files in os.walk(root/'models',followlinks=False):
    if q.name in files:matches.append(str((pathlib.Path(base)/q.name).relative_to(root)))
    if len(matches)>=10:break
   item['basename_candidates']=matches;out['model_inventory'].append(item)
 out['disk_free_gib']=round(shutil.disk_usage(root).free/2**30,2)
except Exception as e:out['model_inventory_error']=type(e).__name__
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':REQUEST_ID,'envelope':encrypt(zlib.compress(canonical(out)))},sort_keys=True,separators=(',',':')))
PYTHON
