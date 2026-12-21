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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:v78-k1-ops-1797853020','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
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
 if env.get('context')!='NOX_V78_BUS_ACK_REPAIR_20261221' or env.get('recipient_public_sha256')!=sha(pub): raise RuntimeError('ENVELOPE_SCOPE')
 keys=openssl(['pkeyutl','-decrypt','-inkey',str(p),'-pkeyopt','rsa_padding_mode:oaep','-pkeyopt','rsa_oaep_md:sha256','-pkeyopt','rsa_mgf1_md:sha256'],base64.b64decode(env['encrypted_key_b64'],validate=True))
 if len(keys)!=80: raise RuntimeError('KEY_LENGTH')
 tag=hmac.new(keys[48:],canonical({k:v for k,v in env.items() if k!='hmac_sha256'}),hashlib.sha256).hexdigest()
 if not hmac.compare_digest(tag,env['hmac_sha256']): raise RuntimeError('HMAC')
 wire=openssl(['enc','-aes-256-cbc','-d','-nosalt','-K',keys[:32].hex(),'-iv',keys[32:48].hex()],base64.b64decode(env['ciphertext_b64'],validate=True))
 if len(wire)!=env['plaintext_bytes'] or sha(wire)!=env['plaintext_sha256'] or sha(wire)!='bae9c7f745180addc00b8c72ec2cf9ff87d94f827410c85ada57420c4c597751':raise RuntimeError('PACKAGE_PIN')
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

DEADLINE=1797855420
REQUEST_ID='v78-k1-ops-1797853020'
import sqlite3,collections,shutil,re,sys
root=pathlib.Path('/workspace/nox')
if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=DEADLINE or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
out={'state':'OBSERVED','source':{},'files':{},'status':{},'cleanup':{'removed':0,'bytes':0}}
def statj(rel,keys):
 try:
  p=root/rel;d=json.loads(p.read_bytes());return {'age_s':round(time.time()-p.stat().st_mtime,1),'data':{k:d.get(k) for k in keys}}
 except Exception as e:return {'error':type(e).__name__}
def cmd(a,t=10):return subprocess.run(a,capture_output=True,text=True,timeout=t)
try:
 out['stop']=(root/'channel/STOP').exists() or any(pathlib.Path(p).exists() for p in ['/run/nox/STOP','/workspace/nox/STOP','/workspace/nox/STOP_ALL'])
 out['fs']={'free_gib':round(shutil.disk_usage(root).free/2**30,2),'total_gib':round(shutil.disk_usage(root).total/2**30,2)}
 out['gpu']=cmd(['nvidia-smi','--query-gpu=memory.free,memory.total,utilization.gpu,temperature.gpu','--format=csv,noheader,nounits']).stdout.strip()
 out['memory']={l.split(':')[0]:l.split(':')[1].strip() for l in pathlib.Path('/proc/meminfo').read_text().splitlines() if l.startswith(('MemAvailable:','MemTotal:'))}
 st=cmd(['supervisorctl','status']);out['services']={l.split()[0]:l.split()[1] for l in st.stdout.splitlines() if len(l.split())>=2}
 for rel,keys in [('state/swarm/channels_100_status.json',['workers_cap','active_channels','rate_tasks_per_min','real_done_ok','done_total','queue_total','reserves']),('state/swarm/swarm_247_status.json',['state','wave','reserves']),('state/task_admin/status.json',['counts','native_accepted_count','accepted_registry_rows','logical_count']),('state/task_admin/genesis.status.json',['availability','counts','reason']),('state/omni/governor_live.json',['chat_busy','cpu_pct','reserves_ok','stop_file','vram_free_gib']),('state/mind/v78_master_canon_registry.json',['version','ts','s03_summary']),('state/mind/living_mind_hb.json',['cycle','status','organs_ok','organs_total'])]:out['status'][rel]=statj(rel,keys)
 for rel in ['organs/swarm/swarm_100ch_fabric.py','services/nox_core/nox_v71_genesis_ix_cascade.py','agent/nox_ops/task_admin.py','bin/nox_self_integrate.py','services/nox_svc/selfimprove.py']:
  p=root/rel
  if p.is_file() and not p.is_symlink() and p.stat().st_size<1000000:
   raw=p.read_bytes();s=raw.decode(errors='replace');out['source'][rel]={'sha':sha(raw),'relevant':[l[:220] for l in s.splitlines() if re.search(r'def adaptive_workers|workers_cap|NOX_SWARM_100CH_WORKERS|min\(24|cpu_pct|chat_busy|def.*(?:admit|selfbuild|dispatch)|allow_deploy|def.*(?:cascade|route)',l,re.I)][:45]}
 for base in ('config','state/models','state/mind','services/nox_core','models','donors_ref'):
  b=root/base
  if b.is_dir():
   for p in sorted(b.iterdir()):
    if len(out['files'])>200:break
    if re.search(r'model|cascade|donor|v8[0-9]|registry|download|cleanup|governor',p.name,re.I) and not p.is_symlink():out['files'][str(p.relative_to(root))]={'bytes':p.stat().st_size,'dir':p.is_dir()}
 con=sqlite3.connect((root/'state/memory/s03_unified_mind.sqlite').as_uri()+'?mode=ro',uri=True,timeout=3);out['s03']={}
 for n in ('v132_task_packets','v132_action_ledger','v132_combank_receipts','v81_edge_attestations','v84_swarm_bridge_ledger','v80_cleanup_ledger'):
  try:out['s03'][n]=con.execute('SELECT COUNT(*) FROM '+n).fetchone()[0]
  except sqlite3.Error:out['s03'][n]=None
 con.close()
 # Only abandoned tempfiles created by our earlier atomic staging helper, not weights or live source.
 # No deletion of backups, cache trees or arbitrary files; skip if any active open descriptor.
 if not out['stop']:
  ops=root/'state/ops'; opened=set()
  for proc in pathlib.Path('/proc').glob('[0-9]*'):
   try:
    for fd in (proc/'fd').iterdir():
     try:opened.add(os.readlink(fd))
     except OSError:pass
   except OSError:pass
  for d in (root/'services/nox_core',root/'services/nox_svc',ops):
   if d.resolve()!=d or not d.is_dir():continue
   for p in d.glob('.genesis_ix_*'):
    try:
     st=p.lstat()
     if p.is_file() and not p.is_symlink() and st.st_nlink==1 and st.st_mtime<time.time()-172800 and str(p) not in opened and not (root/'channel/STOP').exists():
      p.unlink();out['cleanup']['removed']+=1;out['cleanup']['bytes']+=st.st_size
    except OSError:pass
 out['state']='NATIVE_COMPLETE'
except Exception as e:out['state']='NATIVE_INCOMPLETE';out['error']=type(e).__name__
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':REQUEST_ID,'envelope':encrypt(zlib.compress(canonical(out)))},sort_keys=True,separators=(',',':')))
PYTHON
