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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:k1-v25-swarm-guard-1797891171','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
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
 if env.get('context')!='NOX_SWARM_V25_GUARD_20261221' or env.get('recipient_public_sha256')!=sha(pub): raise RuntimeError('ENVELOPE_SCOPE')
 keys=openssl(['pkeyutl','-decrypt','-inkey',str(p),'-pkeyopt','rsa_padding_mode:oaep','-pkeyopt','rsa_oaep_md:sha256','-pkeyopt','rsa_mgf1_md:sha256'],base64.b64decode(env['encrypted_key_b64'],validate=True))
 if len(keys)!=80: raise RuntimeError('KEY_LENGTH')
 tag=hmac.new(keys[48:],canonical({k:v for k,v in env.items() if k!='hmac_sha256'}),hashlib.sha256).hexdigest()
 if not hmac.compare_digest(tag,env['hmac_sha256']): raise RuntimeError('HMAC')
 wire=openssl(['enc','-aes-256-cbc','-d','-nosalt','-K',keys[:32].hex(),'-iv',keys[32:48].hex()],base64.b64decode(env['ciphertext_b64'],validate=True))
 if len(wire)!=env['plaintext_bytes'] or sha(wire)!=env['plaintext_sha256'] or sha(wire)!='acdf53c013300f4fb3f19514a1f677eef7ea02065375ac906aa88bc5e24dc064':raise RuntimeError('PACKAGE_PIN')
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

ENVELOPE={'schema': 'nox.aci.confidential-transport.v1', 'context': 'NOX_SWARM_V25_GUARD_20261221', 'recipient_public_sha256': '9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c', 'plaintext_sha256': 'acdf53c013300f4fb3f19514a1f677eef7ea02065375ac906aa88bc5e24dc064', 'plaintext_bytes': 4470, 'encrypted_key_b64': 'nyL944iiyXiPB+OwUCUSYZfYRnqLNgxc3sLiOEU+C/3yKcteRAung2zfwzzjxwlqMtDG4dUYUWOtuD/fDFycTaPHfVqFwvWlEQJExddJP/NEdhi1emziuQjD41ec5KOA3S0DxuxebXz9rqfsBpGG3f1H6lf1hxcFmzTVN91pPhNZadAmW6BsKQgFxQtK1k9An3WdhYdatrvcyB/7+B0I08VysoJyWa+n1PKK+TbBaDqdn0cmFl4Sz1kp4PYbpr7RerttkKy0jrX8SbHhkeg2z3B/vxIMKWUvnuxtBzq0PFp5LwZXGFnpzm6VfuTir/sV3RUjEIAnfNgFjgjts20Sdel9XVbkzIofPQD7OLB+BFq4ZXmZCP7kAOjKmYRF813coqYlTdFDwb89Frg4CrQz6yYdJelyxt5XcqdyjgPsMV47UncS4AfpWaQT1k29DAdJXunnmpeCRtZh1rcqfH/WH/OQvMtCVPt5ikDGiDVAFAq3YB3gQqAZqEaRXlYdGbtI', 'ciphertext_b64': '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', 'hmac_sha256': '1278329b29f612568fb892a2aa419e7ac77c3153679410a87ac7dc9e8574626e'}
DEADLINE=1797892371
REQUEST_ID='k1-v25-swarm-guard-1797891171'
NEW_SHA='fc9c15e9a3a98aa7ab8cdde911bd240a81faa9fc77a7f5c50991d157f91a7dfe'
root=pathlib.Path('/workspace/nox')
file=root/'organs/swarm/swarm_100ch_fabric.py'
service='nox_swarm_100ch'
def cmd(a,t=15):return subprocess.run(a,capture_output=True,text=True,timeout=t)
def stopped():
 return any(pathlib.Path(x).exists() for x in ('/run/nox/STOP','/workspace/nox/STOP','/workspace/nox/STOP_ALL','/workspace/nox/channel/STOP'))
def idle():
 if stopped() or __import__('shutil').disk_usage(root).free < 22*2**30:return False
 try:
  f=root/'state/omni/governor_live.json';g=json.loads(f.read_bytes())
  return 0<=time.time()-f.stat().st_mtime<30 and g.get('chat_busy') is False and g.get('stop_file') is False and g.get('reserves_ok') is True and not g.get('draw_busy',False) and 0 <= float(g['cpu_pct']) < 85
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
 if sha(old)!='9ef74bf5fdf83c171ca983e68f757324143ccd99e204c753f9b1a9e931842008' or sha(replacement)!=NEW_SHA:raise RuntimeError('PREIMAGE_OR_PAYLOAD')
 out['before']=snapshot()
 d=out['before']['data']
 if out['before']['age']>60 or d['queue_total']!=d['done_total'] or not idle() or not exact_pid() or runstate()!=[service,'RUNNING']:raise RuntimeError('WAIT_FOR_IDLE_DRAIN')
 # Independently confirm the original ready batch contains no outstanding task.
 ledger=root/'state/swarm/swarm_100ch_ledger.jsonl';batch=root/'state/proposals/contracts/ready_safe_batch.jsonl'
 with ledger.open() as f:done={str(o['task_id']) for l in f if l.strip() for o in [json.loads(l)] if o.get('real') and 'task_id' in o}
 with batch.open() as f:pending=sum(1 for l in f if l.strip() for o in [json.loads(l)] if o.get('task_id') and str(o['task_id']) not in done and str(o.get('cls','')).lower()!='owner')
 out['pending_before']=pending
 if pending or not idle():raise RuntimeError('WAIT_FOR_IDLE_DRAIN')
 backup=root/'state/ops/swarm_fabric_v24_9ef74bf5.previous.py'
 synced_replace(file,replacement,old,backup)
 out['state']='SOURCE_REPLACED'
 if not idle():
  # Restore source without starting background work on a newly issued STOP.
  synced_replace(file,old,replacement,root/'state/ops/swarm_fabric_v25.deferred.py')
  out['state']='DEFERRED_ROLLED_BACK'
 else:
  r=cmd(['supervisorctl','restart',service],45);out['restart_rc']=r.returncode
  for _ in range(10):
   time.sleep(1)
   try:
    a=snapshot()
    if a['data']['version']=='SWARM_100CH_V25_FAIL_CLOSED' and a['age']<15:break
   except Exception:pass
  out['after']=snapshot();out['service']=runstate();out['source_sha']=sha(read_target(file))
  out['state']='RUNNING_READBACK' if r.returncode==0 and out['service']==[service,'RUNNING'] and out['after']['data']['version']=='SWARM_100CH_V25_FAIL_CLOSED' and exact_pid() else 'RESTART_OR_READBACK_UNCONFIRMED'
except Exception as e:out['error']=type(e).__name__;out['reason']=str(e)[:120] if isinstance(e,RuntimeError) else None

out['drive_checks']={}
for ident,rel in [('PRC-001','services/nox_svc/bus.py'),('ROY-001','organs/swarm/swarm_100ch_fabric.py'),('ORG-048','organs/life/nox_living_brain_tick.py'),('STEP0','services/nox_svc/selfimprove.py'),('OWNER_COMMIT','agent/nox_ops/task_admin_owner.py'),('V109','services/nox_core/nox_v109_genesis_xxxii_sovereign_ecosystem.py')]:
 try:
  f=root/rel;data=read_target(f)
  if data is None:raise FileNotFoundError(rel)
  ast.parse(data);out['drive_checks'][ident]={'source_present':True,'ast_valid':True,'sha256':sha(data)}
 except Exception as e:out['drive_checks'][ident]={'source_present':False,'error':type(e).__name__}

print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':REQUEST_ID,'envelope':encrypt(zlib.compress(canonical(out)))},sort_keys=True,separators=(',',':')))
PYTHON
