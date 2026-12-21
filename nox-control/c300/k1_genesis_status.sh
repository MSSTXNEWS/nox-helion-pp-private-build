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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:v78-k1-edge-1797852609','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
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

DEADLINE=1797855009
REQUEST_ID='v78-k1-edge-1797852609'
import sqlite3,ast,collections
root=pathlib.Path('/workspace/nox')
if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=DEADLINE or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
out={'state':'OBSERVED','repair':'NONE','edge_candidates':{},'swarm':{},'owner':{}}
try:
 if (root/'channel/STOP').exists():raise RuntimeError('STOP_ACTIVE')
 con=sqlite3.connect((root/'state/memory/s03_unified_mind.sqlite').as_uri()+'?mode=ro',uri=True,timeout=3)
 n=con.execute('SELECT COUNT(*) FROM v132_typed_links').fetchone()[0];out['edge_rows']=n;out['supercode_rows']=con.execute('SELECT COUNT(*) FROM v132_supercode_tasks').fetchone()[0];out['edge_states']=dict(con.execute('SELECT link_status,COUNT(*) FROM v132_typed_links GROUP BY link_status'))
 for name, in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
  q='"'+name.replace('"','""')+'"';cols=[r[1] for r in con.execute('PRAGMA table_info('+q+')')]
  if ('source_id' in cols and 'target_id' in cols) or ('src' in cols and 'dst' in cols) or 'graph' in name.lower() or 'edge' in name.lower():
   out['edge_candidates'][name]={'n':con.execute('SELECT COUNT(*) FROM '+q).fetchone()[0],'cols':cols}
 con.close()
 f=root/'services/nox_core/nox_v78_grand_registry_and_live_activator.py';old=read_target(f)
 oldname=b'_tbl_count(con, "v132_edges_22620")';newname=b'_tbl_count(con, "v132_typed_links")'
 if old is not None and sha(old)=='813a007fa0eab10f51add5070fb9cddab860494411ffb6bfb38110ca0661250e' and n==22620 and old.count(oldname)==1:
  new=old.replace(oldname,newname,1);ast.parse(new)
  if (root/'channel/STOP').exists():raise RuntimeError('STOP_ACTIVE')
  synced_replace(f,new,old,root/'state/ops/v78_edge_813a007f.previous.py');out['repair']='V78_EDGE_TABLE_BOUND';out['sha256']=sha(read_target(f))
 elif old is not None and newname in old:out['repair']='ALREADY_BOUND'
 else:out['repair']='PREIMAGE_OR_ANCHOR_CHANGED';out['sha256']=sha(old) if old else None
 for name,keys in [('state/task_admin/status.json',['counts','native_accepted_count','recovery_observations','owner_epoch']),('state/swarm/channels_100_status.json',['worker_cap','workers_cap','rate_tasks_per_min','real_done_ok','done_total']),('state/task_admin/genesis.status.json',['availability','counts','reason'])]:
  try:
   data=json.loads((root/name).read_text()); out['owner'][name]={k:data.get(k) for k in keys if k!='recovery_observations'}
  except Exception as e:out['owner'][name]={'error':type(e).__name__}
 for svc in ('nox_task_admin','nox_self_integrate','nox_swarm_100ch','nox_svc_bus','nox_svc_selfimprove'):
  r=subprocess.run(['supervisorctl','status',svc],capture_output=True,text=True,timeout=5);out['swarm'][svc]=r.stdout.strip()[:250]
 out['state']='NATIVE_COMPLETE'
except Exception as e:out['state']='NATIVE_INCOMPLETE';out['error']=type(e).__name__;out['reason']=str(e)[:120] if isinstance(e,RuntimeError) else None
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':REQUEST_ID,'envelope':encrypt(zlib.compress(canonical(out)))},sort_keys=True,separators=(',',':')))
PYTHON
