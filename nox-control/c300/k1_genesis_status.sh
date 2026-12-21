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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:v24-k1-owner-read-1797853829','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
 env['hmac_sha256']=hmac.new(mac,canonical(env),hashlib.sha256).hexdigest()
 return env

DEADLINE=1797855629
REQUEST_ID='v24-k1-owner-read-1797853829'

import ast,collections,sqlite3,re
root=pathlib.Path('/workspace/nox')
out={'state':'OBSERVED','sources':{},'status':{},'registry':{},'services':{}}
if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=DEADLINE or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
def get(rel):
 p=root/rel
 if p.is_symlink() or p.stat().st_size>64*1024*1024:raise RuntimeError('FILE_SCOPE')
 return json.loads(p.read_bytes())
def short(v):
 if isinstance(v,str) and len(v)<120 and re.fullmatch(r'[\w .:/-]+',v):return v
 if isinstance(v,(int,float,bool,type(None))):return v
 return None
for rel,keys in [('state/task_admin/status.json',['counts','native_accepted_count','accepted_registry_rows','logical_count','resources','phase','running','ready']),('state/swarm/channels_100_status.json',['version','workers_cap','queue_total','done_total','pending_total','real_done_ok','rate_tasks_per_min']),('state/omni/governor_live.json',['chat_busy','cpu_pct','reserves_ok','stop_file','vram_free_gib']),('state/task_admin/admission_pause.v6.json',['expires_at','released_at','reason']),('state/mind/genesis_v83_selfwrite_state.json',['allow_deploy','selfwrite_staged','contract_waves']),('state/mind/genesis_v87_closure_state.json',['swarm_real_dispatched','contract_forge_closure']),('state/task_admin/genesis.status.json',['availability','counts','reason'])]:
 try: out['status'][rel]={'age':round(time.time()-(root/rel).stat().st_mtime,1),'data':{k:get(rel).get(k) for k in keys}}
 except Exception as e:out['status'][rel]={'error':type(e).__name__}
for rel in ('agent/nox_ops/task_admin.py','bin/nox_self_integrate.py','services/nox_svc/selfimprove.py'):
 try:
  p=root/rel;raw=p.read_bytes()
  if p.is_symlink() or len(raw)>1000000:continue
  t=raw.decode();tree=ast.parse(t)
  funcs={x.name:ast.get_source_segment(t,x) for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and (x.name in ('gate','deps_ok','scan','main','metrics','find_problems','apply_tunable','tick','swarm_ramp','cycle','reap','launch') or re.search('selfbuild|admit|dispatch|contract',x.name))}
  out['sources'][rel]={'sha':sha(raw),'functions':funcs,'constants':[l[:250] for l in t.splitlines() if re.match(r'^[A-Z_]{3,}\s*=',l)][:70]}
 except Exception as e:out['sources'][rel]={'error':type(e).__name__}
try:
 d=get('state/task_admin/registry.json');cnt=collections.Counter();fields=collections.Counter();reason=collections.Counter();by_src=collections.Counter();classes=collections.Counter()
 for k,v in d.items():
  if not isinstance(v,dict):continue
  state=str(v.get('status',v.get('state','NA')))[:80];cnt[state]+=1
  if state not in ('open','needs_contract','review_failed','needs_advisor','ready','queued','running'):continue
  fields.update(v.keys())
  for n in ('reason','why','blocked_reason','gate','last_error','last_reason'):
   x=short(v.get(n))
   if isinstance(x,str):reason[(state,n,x)]+=1
  by_src[(state,str(v.get('src',v.get('source','NA')))[:80])]+=1
  classes[(state,str(v.get('cls','NA'))[:80])]+=1
 out['registry']={'states':dict(cnt),'fields':dict(fields),'reasons':[[list(k),v] for k,v in reason.most_common(30)],'by_source':[[list(k),v] for k,v in by_src.most_common(30)],'classes':[[list(k),v] for k,v in classes.most_common(30)]}
except Exception as e:out['registry']={'error':type(e).__name__}
for l in subprocess.run(['supervisorctl','status'],capture_output=True,text=True,timeout=10).stdout.splitlines():
 a=l.split()
 if len(a)>1 and any(x in a[0] for x in ('task_admin','self','swarm','cascade','genesis')):out['services'][a[0]]=a[1]
out['state']='NATIVE_COMPLETE'
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':REQUEST_ID,'envelope':encrypt(zlib.compress(canonical(out)))},sort_keys=True,separators=(',',':')))
PYTHON
