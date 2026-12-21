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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:v78-k1-bindings-1797810733','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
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

ENVELOPE={'schema': 'nox.aci.confidential-transport.v1', 'context': 'NOX_V78_READONLY_BINDING_AUDIT_20261221', 'recipient_public_sha256': '9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c', 'plaintext_sha256': 'b81f01d31bb8fb6897dd4745b6add5524cf186584e7b42c8d1fd8f99ebf49295', 'plaintext_bytes': 56, 'encrypted_key_b64': 'mNh+YEGmVt0nheb4gqa6KqnZX78aOi2xhp/iz0hvMBpYfgo5XoSHpcNJZEsT7Fto7TRf3fecNVfENaMkx6KxvkNV99cKOquZwcX1kUNnqkFV1hxAsgkRcdlpYNflrguVRYH8Iv3TnPvY8NZgSKmGd5zdGUIh27wRfaH1wVZxzCRhpIP6FpLrSBDXkDUQwljz8i2A/NigGboEfJuIr01WYNWYhVoBOEj/MrQFYHziFUeuhmO+8HA8qISsi6Ccoojf84S/vDiEwL1ONTrdmYkunzxqV5UhK6Z7DjIjk3OkvCoStX/5suh47p/PkEv6q+46Ta7xEp8KgBUmptdlTmbnj9oXzB2KLnPNueTtth2O8Cz3Q0QeOwoksRdu3wOwq+JwNsq13gY/WHONhD2ajVLEZJAoPllazie1DXym7lA727xe5oEgRx8HFFvyH7fJnV+5Ibx14fOnYyX3+giKrmGMorWQK32xnPXizTIaVRC6yVVNTUcdNpKKrAkvHUdgru3p', 'ciphertext_b64': '3IJnKOWpla+uOmYoM+2Elk2cmgR0zYvXSNKhLr2MCtg1Ig33qF39uqaINLnq2NqyOBojeanGZEhT8XpYKAoiNw==', 'hmac_sha256': '29209b9332fa8029502c0c8c4d151f751011d0dde687a341bd382b2eb5d338de'}
DEADLINE=1797813660

import sqlite3,collections
if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=DEADLINE or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6': raise RuntimeError('IDENTITY')
if pathlib.Path('/workspace/nox/channel/STOP').exists(): raise RuntimeError('STOP_ACTIVE')
root=pathlib.Path('/workspace/nox');out={'db':{},'files':{},'services':{},'taskadmin':{}}
try:
 db=root/'state/memory/s03_unified_mind.sqlite'; con=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=3)
 for name,sql in con.execute("select name,sql from sqlite_master where type='table' order by name"):
  low=name.lower()
  if any(k in low for k in ('super','edge','genesis','canon','require','combank','receipt','task')):
   q='"'+name.replace('"','""')+'"'; n=con.execute('select count(*) from '+q).fetchone()[0]
   cols=[r[1] for r in con.execute('pragma table_info('+q+')')]
   out['db'][name]={'n':n,'cols':cols[:40]}
 con.close()
except Exception as e:out['db_error']=type(e).__name__
for base in ('state','services','agent','organs','config'):
 b=root/base
 if not b.exists():continue
 for pat in ('*supercode*','*edgeir*','*genesis*contract*','*world_contracts*','*v78*'):
  try:
   for f in b.rglob(pat):
    if f.is_file() and not f.is_symlink() and f.stat().st_size<5_000_000:
     rel=str(f.relative_to(root));out['files'][rel]={'bytes':f.stat().st_size,'sha256':sha(f.read_bytes())}
     if len(out['files'])>120:break
  except Exception:pass
for svc in ('nox_task_admin','nox_self_integrate','nox_v7_api','nox_web_server','nox_swarm_100ch'):
 r=subprocess.run(['supervisorctl','status',svc],capture_output=True,text=True,timeout=5);out['services'][svc]=r.stdout.strip()[:400]
 if svc in ('nox_task_admin','nox_self_integrate'):
  pid=subprocess.run(['supervisorctl','pid',svc],capture_output=True,text=True).stdout.strip()
  if pid.isdigit():
   try:out['services'][svc+'_argv']=[os.fsdecode(x)[:250] for x in pathlib.Path('/proc/'+pid+'/cmdline').read_bytes().split(b'\\0') if x][:20]
   except Exception:pass
for n in ('state/task_admin/genesis.status.json','state/task_admin/status.json','state/task_admin/component_routes.v5.json','state/task_admin/admission_pause.v6.json'):
 try:out['taskadmin'][n]=json.loads((root/n).read_text())
 except Exception as e:out['taskadmin'][n]={'error':type(e).__name__}
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':'v78-k1-bindings-1797810733','envelope':encrypt(zlib.compress(canonical(out)))},sort_keys=True,separators=(',',':')))

PYTHON
