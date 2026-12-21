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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:v78-k1-models-1797853159','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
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

DEADLINE=1797855559
REQUEST_ID='v78-k1-models-1797853159'
import collections,sqlite3,re
root=pathlib.Path('/workspace/nox')
if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=DEADLINE or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
out={'files':{},'state':'NATIVE_COMPLETE','db':{}}
for rel in ['config/canon_models_live_status.json','config/download_catalog.v5.json','config/model_assets.v5.json','config/model_assets.delta_20261219.json','config/trained_download_wave38.json','config/trained_download_wave39.json','config/foreground_cascade.v1.json','state/mind/genesis_v71_cascade_state.json','state/mind/genesis_v81_cascade_state.json','state/mind/genesis_v83_selfwrite_state.json','state/mind/genesis_v87_closure_state.json']:
 try:
  p=root/rel;d=json.loads(p.read_bytes());r={'age':round(time.time()-p.stat().st_mtime,1),'keys':list(d)[:45] if isinstance(d,dict) else None};out['files'][rel]=r
  if isinstance(d,dict):
   r['scalars']={k:v for k,v in d.items() if isinstance(v,(int,float,bool,type(None))) or isinstance(v,str) and len(v)<120 and re.search(r'^(version|status|schema|state|mode)$',k)}
  allrows=[]
  def walk(v):
   if isinstance(v,dict):
    if any(k in v for k in ('status','state','download_status','availability','runtime_status','role','model_id')):
     allrows.append({k:x for k,x in v.items() if k in ('id','model_id','name','role','status','state','download_status','runtime_status','availability','size_bytes','bytes','present','exists','required') and isinstance(x,(str,int,float,bool,type(None))) and (not isinstance(x,str) or len(x)<180)})
    for x in v.values():
     if isinstance(x,(dict,list)):walk(x)
   elif isinstance(v,list):
    for x in v:walk(x)
  walk(d);r['rows']=allrows[:150];r['rows_total']=len(allrows);r['status_counts']=dict(collections.Counter(str(x.get('status',x.get('download_status',x.get('state',x.get('availability','NA'))))) for x in allrows))
  if rel.startswith('state/mind/') or rel.endswith('foreground_cascade.v1.json'):
   # small runtime status reports with no contents from prompts or user data
   r['counts']={k:v for k,v in d.items() if isinstance(v,dict) and len(v)<60 and all(isinstance(z,(int,float,bool,type(None))) for z in v.values())}
 except Exception as e:out['files'][rel]={'error':type(e).__name__}
try:
 con=sqlite3.connect((root/'state/memory/s03_unified_mind.sqlite').as_uri()+'?mode=ro',uri=True,timeout=3)
 for n, in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND (name LIKE 'v87_%' OR name LIKE 'v83_%' OR name LIKE 'v84_%')"):
  q='"'+n.replace('"','""')+'"';out['db'][n]=con.execute('SELECT COUNT(*) FROM '+q).fetchone()[0]
 con.close()
except Exception as e:out['db_error']=type(e).__name__
# Read bounded source excerpts from existing controller.
out['controller']={}
for rel in ('organs/swarm/swarm_100ch_fabric.py','agent/nox_ops/task_admin.py','bin/nox_self_integrate.py','services/nox_svc/selfimprove.py'):
 try:
  f=root/rel;raw=f.read_bytes()
  if f.is_symlink() or len(raw)>1000000:continue
  t=raw.decode()
  if rel.endswith('swarm_100ch_fabric.py'):
   out['controller'][rel]={'sha':sha(raw),'source':t}
  else:
   out['controller'][rel]={'sha':sha(raw),'functions':[l.strip()[:200] for l in t.splitlines() if re.match(r'^\s*(async )?def ',l)][:100]}
 except Exception as e:out['controller'][rel]={'error':type(e).__name__}
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':REQUEST_ID,'envelope':encrypt(zlib.compress(canonical(out)))},sort_keys=True,separators=(',',':')))
PYTHON
