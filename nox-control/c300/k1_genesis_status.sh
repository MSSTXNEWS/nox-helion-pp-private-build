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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:v24-k1-controller-1797853525','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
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

# encrypted package + existing K1 native key, no secret export
import stat,ast
def unpack(env):
 p=pathlib.Path('/workspace/nox/state/ops/aci-transport-20261210/k1-private.pem')
 if p.is_symlink() or not p.is_file(): raise RuntimeError('KEY_UNAVAILABLE')
 if stat.S_IMODE(p.stat().st_mode)&0o077: raise RuntimeError('KEY_MODE')
 pub=openssl(['pkey','-in',str(p),'-pubout'],None)
 if sha(pub)!='9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c': raise RuntimeError('KEY_PIN')
 if env.get('context')!='NOX_SWARM_V24_CONTROLLER_20261221' or env.get('recipient_public_sha256')!=sha(pub): raise RuntimeError('ENVELOPE_SCOPE')
 keys=openssl(['pkeyutl','-decrypt','-inkey',str(p),'-pkeyopt','rsa_padding_mode:oaep','-pkeyopt','rsa_oaep_md:sha256','-pkeyopt','rsa_mgf1_md:sha256'],base64.b64decode(env['encrypted_key_b64'],validate=True))
 if len(keys)!=80: raise RuntimeError('KEY_LENGTH')
 tag=hmac.new(keys[48:],canonical({k:v for k,v in env.items() if k!='hmac_sha256'}),hashlib.sha256).hexdigest()
 if not hmac.compare_digest(tag,env['hmac_sha256']): raise RuntimeError('HMAC')
 wire=openssl(['enc','-aes-256-cbc','-d','-nosalt','-K',keys[:32].hex(),'-iv',keys[32:48].hex()],base64.b64decode(env['ciphertext_b64'],validate=True))
 if len(wire)!=env['plaintext_bytes'] or sha(wire)!=env['plaintext_sha256'] or sha(wire)!='876aaebb3e0b0b2bc953b7153ad29125d0098d82422745aef145ffe2e4c75a8e':raise RuntimeError('PACKAGE_PIN')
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

ENVELOPE={'schema': 'nox.aci.confidential-transport.v1', 'context': 'NOX_SWARM_V24_CONTROLLER_20261221', 'recipient_public_sha256': '9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c', 'plaintext_sha256': '876aaebb3e0b0b2bc953b7153ad29125d0098d82422745aef145ffe2e4c75a8e', 'plaintext_bytes': 4373, 'encrypted_key_b64': 'ZWtGWo+boq0YKTKpGWfXb93H7ShVu4v6vYAN0Xt9peK+RVPVy3Uv1uqe2vOjerg3M+Npjr+6P856t9MJ8133Wpj6wnVn990XQukBG0paaeSusalnfgnh5pncaUrV3qMJzz+7vhZEGQJtW+lIEFYjLhhR3jrHZcsl8yi1Hw/tfwGOJppO3ZbN+beR/RHFGaLTj+ynwB3l7t1FptPmO0ra1egB1OL4F6n1OdAsprpWJezMP5YoJfp3K0CAIgD9fkAPXCk72TS/mJoHLgiF0kw97dNie16weg5PXh3I4g1l2XSEIxDi5Hc0iqtmmy54wBhZu1k/IyeTO4oNOhu5ZAAGaUvmnaMRq1lDfL7KUnyUP0ZthMTnA9OKIgd5z/9ulJdmcCVtwdhbGnt4Rmg95NfirbVU1HoXKEgMR7S3Q8n1uZ/iuzgPoCIo+JphnvzPkcRX+Xgx79XNyZt7oRLd5i/wcJ0fVhIbDOymYrnmSqGrSbLejkL41NZaIgWoagRdX1Ht', 'ciphertext_b64': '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', 'hmac_sha256': '21b6fbf434e07532aee5db67d673b94114b279e7701ef21bb9a7e61283294cdb'}
DEADLINE=1797855325
REQUEST_ID='v24-k1-controller-1797853525'
NEW_SHA='9ef74bf5fdf83c171ca983e68f757324143ccd99e204c753f9b1a9e931842008'

root=pathlib.Path('/workspace/nox')
file=root/'organs/swarm/swarm_100ch_fabric.py'
service='nox_swarm_100ch'
def cmd(a,t=15):return subprocess.run(a,capture_output=True,text=True,timeout=t)
def stopped():
 return any(pathlib.Path(x).exists() for x in ('/run/nox/STOP','/workspace/nox/STOP','/workspace/nox/STOP_ALL','/workspace/nox/channel/STOP'))
def idle():
 if stopped():return False
 try:
  f=root/'state/omni/governor_live.json';g=json.loads(f.read_bytes())
  return 0<=time.time()-f.stat().st_mtime<30 and g.get('chat_busy') is False and g.get('stop_file') is False and g.get('reserves_ok') is True and not g.get('draw_busy',False)
 except Exception:return False
def snapshot():
 f=root/'state/swarm/channels_100_status.json';d=json.loads(f.read_bytes())
 return {'age':round(time.time()-f.stat().st_mtime,1),'data':{k:d.get(k) for k in ('version','workers_cap','worker_hard_ceiling','live_io_ceiling','pending_total','queue_total','done_total','real_done_ok','rate_tasks_per_min')}}
def runstate():
 return cmd(['supervisorctl','status',service]).stdout.split()[:2]
def exact_pid():
 r=cmd(['supervisorctl','pid',service]);pid=r.stdout.strip()
 if not pid.isdigit() or int(pid)<=1:return False
 p=pathlib.Path('/proc')/pid;cwd=pathlib.Path(os.readlink(p/'cwd'))
 for a in (p/'cmdline').read_bytes().split(b'\0'):
  if a.endswith(b'swarm_100ch_fabric.py'):
   x=pathlib.Path(os.fsdecode(a));return (x if x.is_absolute() else cwd/x).resolve()==file
 return False
out={'state':'NO_CHANGE'}
try:
 if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=DEADLINE or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
 old=read_target(file);replacement=unpack(ENVELOPE)['content'].encode()
 ast.parse(replacement)
 if sha(old)!='f5eacb764d4049ebb2377380f540a86bee3e597a062181945c8722993755e96c' or sha(replacement)!=NEW_SHA:raise RuntimeError('PREIMAGE_OR_PAYLOAD')
 out['before']=snapshot()
 d=out['before']['data']
 if out['before']['age']>60 or d['queue_total']!=d['done_total'] or not idle() or not exact_pid() or runstate()!=[service,'RUNNING']:raise RuntimeError('WAIT_FOR_IDLE_DRAIN')
 # Independently confirm the original ready batch contains no outstanding task.
 ledger=root/'state/swarm/swarm_100ch_ledger.jsonl';batch=root/'state/proposals/contracts/ready_safe_batch.jsonl'
 with ledger.open() as f:done={str(o['task_id']) for l in f if l.strip() for o in [json.loads(l)] if o.get('real') and 'task_id' in o}
 with batch.open() as f:pending=sum(1 for l in f if l.strip() for o in [json.loads(l)] if o.get('task_id') and str(o['task_id']) not in done and str(o.get('cls','')).lower()!='owner')
 out['pending_before']=pending
 if pending or not idle():raise RuntimeError('WAIT_FOR_IDLE_DRAIN')
 backup=root/'state/ops/swarm_fabric_f5eacb76.previous.py'
 synced_replace(file,replacement,old,backup)
 out['state']='SOURCE_REPLACED'
 if not idle():
  # Restore source without starting background work on a newly issued STOP.
  synced_replace(file,old,replacement,root/'state/ops/swarm_fabric_v24.deferred.py')
  out['state']='DEFERRED_ROLLED_BACK'
 else:
  r=cmd(['supervisorctl','restart',service],45);out['restart_rc']=r.returncode
  for _ in range(10):
   time.sleep(1)
   try:
    a=snapshot()
    if a['data']['version']=='SWARM_100CH_V24_RESOURCE_BOUNDED' and a['age']<15:break
   except Exception:pass
  out['after']=snapshot();out['service']=runstate();out['source_sha']=sha(read_target(file))
  out['state']='RUNNING_READBACK' if r.returncode==0 and out['service']==[service,'RUNNING'] and out['after']['data']['version']=='SWARM_100CH_V24_RESOURCE_BOUNDED' and exact_pid() else 'RESTART_OR_READBACK_UNCONFIRMED'
except Exception as e:out['error']=type(e).__name__;out['reason']=str(e)[:120] if isinstance(e,RuntimeError) else None
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':REQUEST_ID,'envelope':encrypt(zlib.compress(canonical(out)))},sort_keys=True,separators=(',',':')))
PYTHON
