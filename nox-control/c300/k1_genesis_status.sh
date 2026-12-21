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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:k1-brain-dual-diagnostics-1797855076','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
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
 if env.get('context')!='NOX_BRAIN_DIAG_READ_ONLY_20261221' or env.get('recipient_public_sha256')!=sha(pub): raise RuntimeError('ENVELOPE_SCOPE')
 keys=openssl(['pkeyutl','-decrypt','-inkey',str(p),'-pkeyopt','rsa_padding_mode:oaep','-pkeyopt','rsa_oaep_md:sha256','-pkeyopt','rsa_mgf1_md:sha256'],base64.b64decode(env['encrypted_key_b64'],validate=True))
 if len(keys)!=80: raise RuntimeError('KEY_LENGTH')
 tag=hmac.new(keys[48:],canonical({k:v for k,v in env.items() if k!='hmac_sha256'}),hashlib.sha256).hexdigest()
 if not hmac.compare_digest(tag,env['hmac_sha256']): raise RuntimeError('HMAC')
 wire=openssl(['enc','-aes-256-cbc','-d','-nosalt','-K',keys[:32].hex(),'-iv',keys[32:48].hex()],base64.b64decode(env['ciphertext_b64'],validate=True))
 if len(wire)!=env['plaintext_bytes'] or sha(wire)!=env['plaintext_sha256'] or sha(wire)!='78614f34f8c234a5eaa0a9fef0c1bf54697084e3156d752cc3f210a3690eebb6':raise RuntimeError('PACKAGE_PIN')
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

ENVELOPE={'schema': 'nox.aci.confidential-transport.v1', 'context': 'NOX_BRAIN_DIAG_READ_ONLY_20261221', 'recipient_public_sha256': '9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c', 'plaintext_sha256': '78614f34f8c234a5eaa0a9fef0c1bf54697084e3156d752cc3f210a3690eebb6', 'plaintext_bytes': 1650, 'encrypted_key_b64': 'BcpZkkA5CDjBfEgQ/cYR/40rxnRNI1sYvXdgD9v445DbL282b+MVV0r32YsJUs2nFwey3rQu6wfomo0m26wHSgy2HkbcgCvIBNyWj+v6dDqb/MEj/J60SVDuE8D67nRN/WebhAm5h3RuV4fboHZ42mhuNgT50VHF66htIZClGxfnlGI19YvPKSQWgFju1yhFmvK5uBfCPOkoYzx1JDpCCXIVsOBMjKoP+wwST9HDe4qd1S7ZOaJgefPr5v3/GkfIgcViZExzmrc8wQZczGTk5jnfgYh8p3K41PXv0t5Q5AY4E9VjZxDH9pczSo33D52jv9ZlYDqeTk++5w82qRJyrgfs/7RQiZ7mBWCuOzN8WUxkpx6Wa75oh9HKpqoJRZKC2ZPiO7agFKOkJkLG5u9dyVybgCHUINbjg7z3U5ztkXUYjVL7bZh07DG3iDMc2SfEVGKSwDHd480r7BGV5zFUJ/NIf4LfB44YN8BzHVGrTWr+bTMdZWonv/jNfMgqrcfy', 'ciphertext_b64': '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', 'hmac_sha256': '42f810149b0e68079dc5d07795c3b735bb705c30ddd427e811737093831d9cdb'}
DEADLINE=1797856876
REQUEST_ID='k1-brain-dual-diagnostics-1797855076'

root=pathlib.Path('/workspace/nox');f=root/'services/nox_svc/selfimprove.py';svc='nox_svc_selfimprove'
def stop():return any(pathlib.Path(x).exists() for x in ('/run/nox/STOP','/workspace/nox/STOP','/workspace/nox/STOP_ALL','/workspace/nox/channel/STOP'))
def cmd(a,t=15):return subprocess.run(a,capture_output=True,text=True,timeout=t)
def running():
 r=cmd(['supervisorctl','status',svc]);return r.stdout.split()[:2]==[svc,'RUNNING']
def exact_pid():
 r=cmd(['supervisorctl','pid',svc]);pid=r.stdout.strip()
 if not pid.isdigit() or int(pid)<=1:return False
 p=pathlib.Path('/proc')/pid;cwd=pathlib.Path(os.readlink(p/'cwd'))
 for a in (p/'cmdline').read_bytes().split(b'\0'):
  if a.endswith(b'selfimprove.py'):
   x=pathlib.Path(os.fsdecode(a));return (x if x.is_absolute() else cwd/x).resolve()==f
 return False
out={'patch':'NO_CHANGE','restart':'NOT_RUN','diagnostics':None}
if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=DEADLINE or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
try:
 if stop():raise RuntimeError('STOP_ACTIVE')
 old=read_target(f)
 if not old or sha(old)!='b1f6051e32524e6b9d68e9e836b8478fa05a5c31c3a2e967e5f0e3c24e2114b0':raise RuntimeError('LIVE_REVISION_CHANGED')
 out['source_before']=sha(old);data=unpack(ENVELOPE);source=old.decode()
 if source.count(data['anchor'])!=1 or '_brain_diagnostics' in source:raise RuntimeError('ANCHOR_MISMATCH')
 replacement=source.replace(data['anchor'],data['function']+data['replacement'],1).encode()
 compile(replacement,str(f),'exec')
 if stop():raise RuntimeError('STOP_ACTIVE')
 synced_replace(f,replacement,old,root/'state/ops/selfimprove_b1f6051e.previous.py')
 out['patch']='SOURCE_REPLACED_READBACK';out['source_after']=sha(read_target(f))
 # Repair is still entirely owned by existing service. Restart only its own
 # dedicated supervisor entry and only when no pending tuning evaluation.
 pd=root/'state/selfimprove';pending=pd/'pending_eval.json';report=pd/'brain_diagnostics.json'
 if stop() or pending.exists() or not running() or not exact_pid():
  out['restart']='DEFERRED_ACTIVE_STATE_OR_PENDING_EVAL'
 else:
  r=cmd(['supervisorctl','restart',svc],40);out['restart_rc']=r.returncode
  out['restart']='RUNNING' if r.returncode==0 and running() else 'UNCONFIRMED'
  for _ in range(10):
   time.sleep(1)
   if report.is_file() and time.time()-report.stat().st_mtime<20:
    d=json.loads(report.read_bytes())
    if d.get('schema')=='nox.brain.dual_diagnostics.v1':
     out['diagnostics']=d;break
except Exception as e:out['error']=type(e).__name__;out['reason']=str(e)[:150] if isinstance(e,RuntimeError) else None
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':REQUEST_ID,'envelope':encrypt(zlib.compress(canonical(out)))},sort_keys=True,separators=(',',':')))
PYTHON
