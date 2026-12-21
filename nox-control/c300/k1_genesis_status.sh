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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:k1-swarm-capacity-audit-1797890370','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
 env['hmac_sha256']=hmac.new(mac,canonical(env),hashlib.sha256).hexdigest()
 return env



# encrypted package + existing K1 native key, no secret export
import stat,ast
def unpack(env):
 p=pathlib.Path('/workspace/nox/state/ops/aci-transport-20261210/k1-private.pem')
 if p.is_symlink() or not p.is_file(): raise RuntimeError('KEY_UNAVAILABLE')
 if stat.S_IMODE(p.stat().st_mode)&0o077: raise RuntimeError('KEY_MODE')
 pub=openssl(['pkey','-in',str(p),'-pubout'],None)
 if sha(pub)!='9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c': raise RuntimeError('KEY_PIN')
 if env.get('context')!='NOX_STEP0_CARD_PREFLIGHT_20261221' or env.get('recipient_public_sha256')!=sha(pub): raise RuntimeError('ENVELOPE_SCOPE')
 keys=openssl(['pkeyutl','-decrypt','-inkey',str(p),'-pkeyopt','rsa_padding_mode:oaep','-pkeyopt','rsa_oaep_md:sha256','-pkeyopt','rsa_mgf1_md:sha256'],base64.b64decode(env['encrypted_key_b64'],validate=True))
 if len(keys)!=80: raise RuntimeError('KEY_LENGTH')
 tag=hmac.new(keys[48:],canonical({k:v for k,v in env.items() if k!='hmac_sha256'}),hashlib.sha256).hexdigest()
 if not hmac.compare_digest(tag,env['hmac_sha256']): raise RuntimeError('HMAC')
 wire=openssl(['enc','-aes-256-cbc','-d','-nosalt','-K',keys[:32].hex(),'-iv',keys[32:48].hex()],base64.b64decode(env['ciphertext_b64'],validate=True))
 if len(wire)!=env['plaintext_bytes'] or sha(wire)!=env['plaintext_sha256'] or sha(wire)!='7ea9b31bbc02fcfc78d2f1864ddc618fef4a4c5426f66e242e142b403a58decb':raise RuntimeError('PACKAGE_PIN')
 return json.loads(zlib.decompress(wire))
def read_target(f):
 if f.resolve(strict=False)!=f or f.is_symlink() or not f.parent.is_dir():raise RuntimeError('TARGET_PATH')
 if not f.exists():return None
 st=f.lstat()
 if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size>2_000_000:raise RuntimeError('TARGET_KIND')
 return f.read_bytes()
def new_file(f,raw,mode=0o644):
 # No overwrite; directory stable and same-filesystem atomic hard link.
 fd,tmp=tempfile.mkstemp(prefix='.genesis_ix_',dir=f.parent)
 try:
  with os.fdopen(fd,'wb') as stream:
   stream.write(raw);stream.flush();os.fsync(stream.fileno());os.fchmod(stream.fileno(),mode)
  os.link(tmp,f,follow_symlinks=False)
 finally:os.unlink(tmp)
def synced_replace(f,raw,old,backup):
 st=f.lstat()
 if read_target(f)!=old:raise RuntimeError('WEB_PREIMAGE_CHANGED')
 new_file(backup,old,0o600)
 fd,tmp=tempfile.mkstemp(prefix='.genesis_ix_',dir=f.parent)
 try:
  with os.fdopen(fd,'wb') as stream:
   stream.write(raw);stream.flush();os.fsync(stream.fileno())
   os.fchown(stream.fileno(),st.st_uid,st.st_gid);os.fchmod(stream.fileno(),stat.S_IMODE(st.st_mode))
  if read_target(f)!=old:raise RuntimeError('WEB_PREIMAGE_CHANGED')
  os.replace(tmp,f)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
 if read_target(f)!=raw:raise RuntimeError('WEB_READBACK')

ENVELOPE={'schema': 'nox.aci.confidential-transport.v1', 'context': 'NOX_STEP0_CARD_PREFLIGHT_20261221', 'recipient_public_sha256': '9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c', 'plaintext_sha256': '7ea9b31bbc02fcfc78d2f1864ddc618fef4a4c5426f66e242e142b403a58decb', 'plaintext_bytes': 2234, 'encrypted_key_b64': 'EJ0JRowLlOfWOr8Uqo7ejBsMJkhH1Z9LFR7tgQUns7n5xAzb768FQZIN3r2llcLlVRtWm1sh4XKir3i+5//St9bybF/4zrP06yYf2/YcdOFDtVYzYNJhlCrUdGiCeCl+MDjv7/sOw9yQGcw5NY9fq+/6EaD7vxmYvzIxoDYUWgjiQrhqeCj6vKYHfAkEa718uQfrKuunG5lIcVU4uaZwd2WLmhqsweHrcbtxJ2ZgjOCKvjsrHzaR/SXh830NbwnEozOZpPKfVvuR27agsU8mqqY9752DfWXtCLad0Y42GpbcMfsT/h/H6XgcRO8Ylc7zv1fsORbAYNw4/BiZUu9D/1P3+cF1otvdC2vRihJDOgkXbMygYFKQz+0ckmeVnrVbBv3MMEjE+dfgS8DkYE6FdMmBTeibgcSulCL6pPU/vf9/C7c0bePFJHpnFMeVHK0xp7BvmxdbCyec/r5rR7pS00MRDVYMbCVE4iUUctKncHf7OrBy1MCArGEqWYBdI3ur', 'ciphertext_b64': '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', 'hmac_sha256': '1c388087850d375db99cdd3b0b1889b2a96a0d39e9db0e0d5c4a8ed89fc4933f'}

DEADLINE=1797891570
REQUEST_ID='k1-swarm-capacity-audit-1797890370'

import ast,collections,sqlite3,shutil
root=pathlib.Path('/workspace/nox')
if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=DEADLINE or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
out={'mode':'READ_ONLY_CANON_AUDIT','ts':int(time.time()),'stop':{},'resources':{},'services':{},'status':{},'sources':{},'edge':{},'registry':{},'native_acceptance':{'rechecked':False},'productive_100_test':'NOT_RUN','new_tasks':0,'model_calls':0}
for x in ('/run/nox/STOP','/workspace/nox/STOP','/workspace/nox/STOP_ALL','/workspace/nox/channel/STOP'):
 out['stop'][x]=pathlib.Path(x).exists()
d=shutil.disk_usage(root);out['resources']['ssd_free_gib']=round(d.free/2**30,3)
try:
 mem=dict((l.split(':',1)[0],int(l.split()[1])) for l in pathlib.Path('/proc/meminfo').read_text().splitlines() if l.startswith(('MemTotal:','MemAvailable:')))
 out['resources']['host_ram_available_gib']=round(mem['MemAvailable']/2**20,3)
except Exception as e:out['resources']['mem_error']=type(e).__name__
r=subprocess.run(['supervisorctl','status'],capture_output=True,text=True,timeout=10)
out['services']={l.split()[0]:l.split()[1] for l in r.stdout.splitlines() if len(l.split())>=2}
statuspaths={
'state/task_admin/status.json':['native_accepted_count','counts','owner_epoch','chat_busy','cpu_permitted','model_permitted','ts','running'],
'state/task_admin/genesis.status.json':['availability','counts','ts'],
'state/swarm/channels_100_status.json':['worker_hard_ceiling','workers_cap','pending_total','queue_total','done_total','rate_tasks_per_min','real_done_ok','live_io_ceiling','version','ts','running','peak_workers'],
'state/selfimprove/step0_card_preflight.json':['reviewed_cards','registry_records','canon_sha256','missing_counts','tasks_dispatched','tasks_accepted','ts'],
'state/selfimprove/brain_dual_diagnostics.json':['state','lane_b_live','observed_incidents','ts']}
for rel,keys in statuspaths.items():
 try:
  f=root/rel
  if f.is_symlink() or f.stat().st_size>8*2**20:raise ValueError('FILE')
  raw=f.read_bytes();data=json.loads(raw)
  out['status'][rel]={'age_sec':round(time.time()-f.stat().st_mtime,2),'sha256':sha(raw),'fields':{k:data.get(k) for k in keys}}
 except Exception as e:out['status'][rel]={'error':type(e).__name__}
for rel in ('agent/nox_ops/task_admin_owner.py','agent/nox_ops/task_admin.py','services/nox_svc/selfimprove.py','services/nox_core/nox_v78_grand_registry_and_live_activator.py'):
 try:
  f=root/rel
  if f.is_symlink() or f.stat().st_size>2*2**20:raise ValueError('FILE')
  raw=f.read_bytes();tree=ast.parse(raw)
  fun=[n.name for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
  out['sources'][rel]={'sha256':sha(raw),'function_count':len(fun),'markers':[n for n in fun if n in ('_commit','attest_edgeir_left_join_batch','_step0_card_preflight','run_v88_full_closure') or 'attest' in n or 'preflight' in n or 'commit' in n][:30]}
 except Exception as e:out['sources'][rel]={'error':type(e).__name__}
try:
 f=root/'state/task_admin/registry.json'
 if f.is_symlink() or f.stat().st_size>180*2**20:raise ValueError('FILE')
 raw=f.read_bytes();data=json.loads(raw)
 out['registry']={'sha256':sha(raw),'count':len(data),'statuses':dict(collections.Counter(str(v.get('status')) for v in data.values() if isinstance(v,dict)))}
except Exception as e:out['registry']={'error':type(e).__name__}
try:
 f=root/'state/memory/s03_unified_mind.sqlite'
 con=sqlite3.connect(f.as_uri()+'?mode=ro',uri=True,timeout=2)
 out['edge']={'supercode':con.execute('SELECT COUNT(*) FROM v132_supercode_tasks').fetchone()[0],'typed_links':con.execute('SELECT COUNT(*) FROM v132_typed_links').fetchone()[0],'status_counts':dict(con.execute('SELECT link_status,COUNT(*) FROM v132_typed_links GROUP BY link_status'))}
 con.close()
except Exception as e:out['edge']={'error':type(e).__name__}

# Read-only verification of the currently deployed files; never import their code.
out['v109_files']={}
for rel in ('services/nox_core/nox_v109_genesis_xxxii_sovereign_ecosystem.py','services/nox_core/nox_v72_unified_mind_orchestrator.py','config/policies/genesis_xxxii_runtime.yaml'):
 f=root/rel
 try:
  if f.is_symlink() or f.stat().st_size>2*2**20:raise ValueError('FILE')
  raw=f.read_bytes()
  out['v109_files'][rel]={'present':True,'sha256':sha(raw),'v109_ref':b'nox_v109_genesis_xxxii_sovereign_ecosystem' in raw}
 except Exception as e:out['v109_files'][rel]={'present':False,'error':type(e).__name__}
out['governor']={}
try:
 f=root/'state/omni/governor_live.json'
 g=json.loads(f.read_text())
 out['governor']={k:g.get(k) for k in ('cpu_pct','stop_file','chat_busy','draw_busy','reserves_ok')}
 out['governor']['age_sec']=round(time.time()-f.stat().st_mtime,2)
except Exception as e:out['governor']={'error':type(e).__name__}
out['package_metadata']={}
import importlib.metadata
for name in ('docling','pymc','river','jsonschema'):
 try:out['package_metadata'][name]=importlib.metadata.version(name)
 except importlib.metadata.PackageNotFoundError:out['package_metadata'][name]=None
out['affinity_cpu_count']=len(os.sched_getaffinity(0))
try:out['cpu_max']=pathlib.Path('/sys/fs/cgroup/cpu.max').read_text().strip()
except OSError:pass

# No productive load is admitted by this audit. Actual Owner lease/permit must be established separately.
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':REQUEST_ID,'envelope':encrypt(zlib.compress(canonical(out)))},sort_keys=True,separators=(',',':')))
PYTHON
