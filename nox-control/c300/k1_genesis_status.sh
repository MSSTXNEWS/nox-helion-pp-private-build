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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:v88-k1-bounded-maintenance-1797854843','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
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
 if env.get('context')!='NOX_V88_BOUNDED_MAINTENANCE_20261221' or env.get('recipient_public_sha256')!=sha(pub): raise RuntimeError('ENVELOPE_SCOPE')
 keys=openssl(['pkeyutl','-decrypt','-inkey',str(p),'-pkeyopt','rsa_padding_mode:oaep','-pkeyopt','rsa_oaep_md:sha256','-pkeyopt','rsa_mgf1_md:sha256'],base64.b64decode(env['encrypted_key_b64'],validate=True))
 if len(keys)!=80: raise RuntimeError('KEY_LENGTH')
 tag=hmac.new(keys[48:],canonical({k:v for k,v in env.items() if k!='hmac_sha256'}),hashlib.sha256).hexdigest()
 if not hmac.compare_digest(tag,env['hmac_sha256']): raise RuntimeError('HMAC')
 wire=openssl(['enc','-aes-256-cbc','-d','-nosalt','-K',keys[:32].hex(),'-iv',keys[32:48].hex()],base64.b64decode(env['ciphertext_b64'],validate=True))
 if len(wire)!=env['plaintext_bytes'] or sha(wire)!=env['plaintext_sha256'] or sha(wire)!='3684cc64b4da53a1e5b15d3d549436613cd6cf4928cc4981eda4722950220712':raise RuntimeError('PACKAGE_PIN')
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

ENVELOPE={'schema': 'nox.aci.confidential-transport.v1', 'context': 'NOX_V88_BOUNDED_MAINTENANCE_20261221', 'recipient_public_sha256': '9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c', 'plaintext_sha256': '3684cc64b4da53a1e5b15d3d549436613cd6cf4928cc4981eda4722950220712', 'plaintext_bytes': 4617, 'encrypted_key_b64': 'ZSk5YDi45Y9U9UnNiwTP1RPINOGzOfpIIdZ6KmdDta97rnt/3bUQo6wiiy453kM+X0KD+Wsk6zh62Zy4/8X6PGR0tIAbWxA9Q+COP/Qg05oT5Tez3tqk+KwTJbmfwLCVZI0r2Xj01MwIPE8lU530RqtMU12V4PRZtA/q2pkmN/zReIHVypDIRNE6zjr7WPNb1jGSq3Hdh6yjfenqOO6LjAObDN9OQjlFDCGwvM7Koft8t9cK1lBwD/8l7/oodwbBc8ip/BiDFa8eVnezYhygtuEY4d0TRPWSmc1p+q0bJU1HSbcanuqKYdyyZNaAQG5+GbaquOYEm/p6QNdB3F1Vrf2cztF01NdmAMOagC04MyDMLWxOjIsrov5FYGEmUx7CPCtXTri8YrpD+dwXWwcKLolYCW0bto8eAckPaDWbmj+DueRB9jEPhsy5ZqoeEj/m5UPS5ik0AmbdevlQFT2QwK6jlAz/xagF2fTh8KqjVgZMoM9Gy9nmdiAObS9H3s1+', 'ciphertext_b64': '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', 'hmac_sha256': '689f16ff39ec0c0f749020729dd9933760839ad830debc0ca1d0de4aea2f7b48'}
DEADLINE=1797856643
REQUEST_ID='v88-k1-bounded-maintenance-1797854843'

import shutil, collections, re
root=pathlib.Path('/workspace/nox');f=root/'services/nox_core/nox_v88_deep_closer_e2e_dr_od16.py'
def stop():return any(pathlib.Path(x).exists() for x in ('/run/nox/STOP','/workspace/nox/STOP','/workspace/nox/STOP_ALL','/workspace/nox/channel/STOP'))
def cmd(a,t=15):return subprocess.run(a,capture_output=True,text=True,timeout=t)
def status(rel,keys):
 try:
  p=root/rel;d=json.loads(p.read_bytes())
  return {'age':round(time.time()-p.stat().st_mtime,1),'data':{k:d.get(k) for k in keys}}
 except Exception as e:return {'error':type(e).__name__}
def select(tree):
 cls=[x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='DeepRemainderCloserV88']
 if len(cls)!=1:raise RuntimeError('CLASS_MISMATCH')
 d={x.name:x for x in cls[0].body if isinstance(x,ast.FunctionDef)}
 d.update({x.name:x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='run_v88_isolated_selftest'})
 return d
out={'patch':'NO_CHANGE','cleanup':{'removed':0,'bytes':0},'downloads':0,'service_restarts':0,'status':{}}
if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=DEADLINE or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
if not stop():
 try:
  old=read_target(f)
  if not old or sha(old)!='72c15b65691cc8911a26829a40ae1d9232d24126f7fa36a90cdc72fa7fec0a86':raise RuntimeError('LIVE_REVISION_CHANGED')
  out['before_sha']=sha(old);data=unpack(ENVELOPE);source=old.decode();tree=ast.parse(source);nodes=select(tree)
  lines=source.splitlines(keepends=True)
  edits=[]
  for name,v in data.items():
   n=nodes[name];segment=ast.get_source_segment(source,n)
   if sha(segment.encode())!=v['old_sha']:raise RuntimeError('METHOD_CHANGED:'+name)
   new=v['new']
   # The live segment's subsequent lines already contain their absolute
   # indentation; only prefix the first line with the class indentation.
   edits.append((n.lineno-1,n.end_lineno,' '*n.col_offset+new.rstrip('\n')+'\n',name))
  for a,b,raw,name in sorted(edits,reverse=True):lines[a:b]=[raw]
  replacement=''.join(lines)
  # Compile without importing, executing, evaluating tests or starting jobs.
  compile(replacement,str(f),'exec');after=select(ast.parse(replacement))
  for name,v in data.items():
   if ast.get_source_segment(replacement,after[name]).strip()!=v['new'].strip():raise RuntimeError('TEXT_VERIFY:'+name)
  if stop():raise RuntimeError('STOP_ACTIVE')
  synced_replace(f,replacement.encode(),old,root/'state/ops/v88_72c15b65_maintenance.previous.py')
  out['patch']='SOURCE_REPLACED_READBACK';out['after_sha']=sha(read_target(f));out['methods']=list(data)
 except Exception as e:out['patch_error']=type(e).__name__;out['patch_reason']=str(e)[:150] if isinstance(e,RuntimeError) else None
else:out['patch']='STOP_ACTIVE'
# Inventory existing models; never infer absent weights from a registry-only entry.
out['disk']={'free_gib':round(shutil.disk_usage(root).free/2**30,2),'total_gib':round(shutil.disk_usage(root).total/2**30,2)}
out['models']={}
for rel in ('config/canon_models_live_status.json','config/model_assets.delta_20261219.json','config/model_assets.v5.json'):
 try:
  d=json.loads((root/rel).read_bytes()); rows=d.get('items',d.get('models',[]));rows=list(rows.values()) if isinstance(rows,dict) else rows
  considered=set();present=set();missing=set()
  for row in rows:
   if not isinstance(row,dict):continue
   for k in ('path','local_path','file_path','target_path','dest','target'):
    v=row.get(k)
    if not isinstance(v,str) or not v or '://' in v:continue
    q=pathlib.Path(v);q=(q if q.is_absolute() else root/q).resolve(strict=False)
    if q!=root/'models' and (root/'models') not in q.parents:continue
    considered.add(str(q));(present if q.exists() else missing).add(str(q))
  out['models'][rel]={'registry_count':len(rows),'explicit_model_paths':len(considered),'present':len(present),'missing':len(missing),'ready_reported':d.get('open_models_ready')}
 except Exception as e:out['models'][rel]={'error':type(e).__name__}
# Only stale temp files created by our own atomic staging helper.
if not stop():
 opened=set()
 for proc in pathlib.Path('/proc').glob('[0-9]*'):
  try:
   for fd in (proc/'fd').iterdir():
    try:opened.add(os.readlink(fd))
    except OSError:continue
  except OSError:continue
 for d in (root/'services/nox_core',root/'services/nox_svc',root/'state/ops'):
  if d.resolve()!=d or not d.is_dir():continue
  for q in d.glob('.genesis_ix_*'):
   try:
    st=q.lstat()
    if stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_mtime<time.time()-172800 and str(q) not in opened and not stop():
     q.unlink();out['cleanup']['removed']+=1;out['cleanup']['bytes']+=st.st_size
   except OSError:continue
out['disk']['after_free_gib']=round(shutil.disk_usage(root).free/2**30,2)
for rel,keys in [('state/swarm/channels_100_status.json',['version','workers_cap','queue_total','done_total','pending_total','real_done_ok']),('state/task_admin/status.json',['counts','native_accepted_count','logical_count','resources']),('state/mind/genesis_v83_selfwrite_state.json',['allow_deploy','selfwrite_staged']),('state/omni/governor_live.json',['chat_busy','cpu_pct','reserves_ok','stop_file','vram_free_gib'])]:
 out['status'][rel]=status(rel,keys)
r=cmd(['supervisorctl','status']);sv={l.split()[0]:l.split()[1] for l in r.stdout.splitlines() if len(l.split())>=2}
out['services']={'counts':dict(collections.Counter(sv.values())),'key':{k:sv.get(k) for k in ('nox_swarm_100ch','nox_swarm_247','nox_task_admin','nox_svc_bus','nox_svc_selfheal','nox_svc_selfimprove','nox_self_integrate','nox_v7_api')}}
out['stop']=stop()
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':REQUEST_ID,'envelope':encrypt(zlib.compress(canonical(out)))},sort_keys=True,separators=(',',':')))
PYTHON
