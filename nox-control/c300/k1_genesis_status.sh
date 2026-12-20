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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:genesis-ix-bus-parallel-1797808855','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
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
 if env.get('context')!='NOX_GENESIS_IX_BUS_PARALLEL_20261221' or env.get('recipient_public_sha256')!=sha(pub): raise RuntimeError('ENVELOPE_SCOPE')
 keys=openssl(['pkeyutl','-decrypt','-inkey',str(p),'-pkeyopt','rsa_padding_mode:oaep','-pkeyopt','rsa_oaep_md:sha256','-pkeyopt','rsa_mgf1_md:sha256'],base64.b64decode(env['encrypted_key_b64'],validate=True))
 if len(keys)!=80: raise RuntimeError('KEY_LENGTH')
 tag=hmac.new(keys[48:],canonical({k:v for k,v in env.items() if k!='hmac_sha256'}),hashlib.sha256).hexdigest()
 if not hmac.compare_digest(tag,env['hmac_sha256']): raise RuntimeError('HMAC')
 wire=openssl(['enc','-aes-256-cbc','-d','-nosalt','-K',keys[:32].hex(),'-iv',keys[32:48].hex()],base64.b64decode(env['ciphertext_b64'],validate=True))
 if len(wire)!=env['plaintext_bytes'] or sha(wire)!=env['plaintext_sha256'] or sha(wire)!='27f867ee5b6a86e79759e035ab5704c6782ce2453ef3ff28c9be27d8d4b081b5':raise RuntimeError('PACKAGE_PIN')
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

def native_install(root,env):
 data=unpack(env)
 if data.get('schema')!='nox.genesis.ix.stage.v2' or data.get('commit')!='4bdeca1f81bfcc3a92e56f718838f9b02eb26e61':raise RuntimeError('PACKAGE_SCHEMA')
 expected={'agent/nox_ops/nox_genesis_ix_parallel.py','services/nox_svc/bus.py'}
 files=data['files']
 if len(files)!=2 or {x['relative_path'] for x in files}!=expected:raise RuntimeError('SCOPE')
 rows={}
 for row in files:
  f=root/row['relative_path'];raw=base64.b64decode(row['content_b64'],validate=True)
  if sha(raw)!=row['sha256']:raise RuntimeError('FILE_PIN')
  ast.parse(raw);old=read_target(f)
  rows[row['relative_path']]=(f,raw,old)
 f,raw,old=rows['services/nox_svc/bus.py']
 if old is None or sha(old)!='8c02ef3736e3f99577f376a96105241538219b93c89a15ffbd7767c5939bcae5':
  raise RuntimeError('BUS_PREIMAGE')
 pf,pr,po=rows['agent/nox_ops/nox_genesis_ix_parallel.py']
 if po is not None and po!=pr:raise RuntimeError('PARALLEL_CONFLICT')
 before=subprocess.run(['supervisorctl','status','nox_svc_bus'],capture_output=True,text=True,timeout=10)
 if before.returncode or 'RUNNING' not in before.stdout:raise RuntimeError('BUS_NOT_RUNNING')
 if po is None:new_file(pf,pr)
 if read_target(pf)!=pr:raise RuntimeError('PARALLEL_READBACK')
 backup=root/'state/ops/genesis_ix_bus_8c02ef37.previous.py'
 if backup.parent.resolve(strict=True)!=backup.parent:raise RuntimeError('BACKUP_PATH')
 synced_replace(f,raw,old,backup)
 result={'parallel_sha256':sha(read_target(pf)),'bus_sha256':sha(read_target(f)),'restart_requested':True,'restart_rc':None}
 try:
  p=subprocess.run(['supervisorctl','restart','nox_svc_bus'],capture_output=True,text=True,timeout=60)
  result['restart_rc']=p.returncode
 except subprocess.TimeoutExpired:result['restart_unknown']=True
 post=subprocess.run(['supervisorctl','status','nox_svc_bus'],capture_output=True,text=True,timeout=10)
 result['bus_running']='RUNNING' in post.stdout and post.returncode==0
 return result
def native_facts(root):
 detail={'status_files':{},'sources':{},'state_entries':{}}
 for rel in ('state/swarm','state/task_admin','state/canon','state/mind'):
  p=root/rel
  if p.is_dir():
   detail['state_entries'][rel]=[f.name for f in sorted(p.iterdir()) if not f.name.startswith('.')][:150]
 for rel in ('state/soznanie.json','state/mind/living_mind_hb.json','state/swarm/swarm_247_status.json','state/swarm/swarm_100ch_status.json','state/swarm/promoter_status.json'):
  f=root/rel
  if f.is_file() and not f.is_symlink() and f.stat().st_size<2000000:
   d=json.loads(f.read_bytes())
   safe={}
   for k,v in d.items():
    if type(v) in (int,float,bool) or k in ('status','mode','version'):
     safe[k]=v
    elif isinstance(v,dict) and k in ('wave','swarm','interoception','counts','resources','pred_ledger'):
     safe[k]={x:y for x,y in v.items() if type(y) in (int,float,bool)}
   detail['status_files'][rel]={'age_seconds':max(0,time.time()-f.stat().st_mtime),'data':safe}
 for rel in ('organs/canon/canon_self_assembler.py','organs/canon/canon_gap_contracts_feeder.py','accel/nox_codec/bus.py','accel/nox_codec/codec.py','webserve/src/pages/section.js'):
  f=root/rel
  if f.is_file() and not f.is_symlink() and f.stat().st_size<200000:
   raw=f.read_bytes();detail['sources'][rel]={'sha256':sha(raw),'source':raw.decode(errors='replace')}
 for name in ('nox_swarm_100ch','nox_swarm_247','nox_subagents_scaler','nox_model_manager','nox_svc_selfimprove','nox_svc_selfheal'):
  try:
   p=subprocess.run(['supervisorctl','pid',name],capture_output=True,text=True,timeout=4)
   if p.stdout.strip().isdecimal() and int(p.stdout.strip())>1:
    pid=p.stdout.strip();cwd=pathlib.Path(os.readlink('/proc/'+pid+'/cwd'))
    args=pathlib.Path('/proc/'+pid+'/cmdline').read_bytes().split(b'\x00')
    for i,a in enumerate(args):
     s=a.decode(errors='ignore');paths=[]
     if s.endswith(('.py','.sh','.js','.mjs')):paths=[pathlib.Path(s)]
     if i and args[i-1]==b'-m' and __import__('re').fullmatch(r'[A-Za-z0-9_.]+',s):paths=[cwd/(s.replace('.','/')+'.py'),root/'agent'/(s.replace('.','/')+'.py'),root/(s.replace('.','/')+'.py')]
     for path in paths:
      f=(path if path.is_absolute() else cwd/path).resolve()
      if f.is_relative_to(root) and f.is_file() and f.stat().st_size<200000:
       raw=f.read_bytes();detail['sources'][str(f.relative_to(root))]={'sha256':sha(raw),'source':raw.decode(errors='replace')}
  except Exception:pass
 return detail
ENV=json.loads("{\"ciphertext_b64\":\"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\",\"context\":\"NOX_GENESIS_IX_BUS_PARALLEL_20261221\",\"encrypted_key_b64\":\"eF5w9KgSjwsIE3UH3dNz3NP4Rcpy5ur4PpIrZm9w+7SKr5hB3WdNJf1Uw0X8SO7CmL/dzckwQ5NP7d3dYN9MtFHzk8tItzNrO56KDlxuAuAJqNa9kNJZfo3YnG2OYZ/4MVysM7Z9rlXOewZEAQmAI0dZha9OoSu3/5Psaqq3UtMJUy2BsPif8O5g2tkCDXKSGQddYQhPlABbp5cPMN466HWb3ap40leA1ia0daeadFFm6qX9UnrEti2jv6S4m7OErRmTRfqbWnicu4kYJMKMF/xqtHqJ9HUDztvv09geAMrjgAl5X46k6Wrb3jzG08U3dtm8ccdY46Y1q95KFcARl0/03qnIr2In7o1wbV60wquk4S5aOgLMvMgRYpVC0u0FGhXcIHsVh88ZrXhPzoiS91LeNFAXjFsYi8CG3q2gtruxY/cKQBGs8l3FxgS/y/PwqXm9nnVPWTnNlqv2kIVhzYHUoqb95+onFY5o+/rLwhPiYbawEgrun7F3ZmnvvO0Z\",\"hmac_sha256\":\"e708a83c72217677a92892a57bc603a2c5890360681b033284130e428053c023\",\"plaintext_bytes\":5095,\"plaintext_sha256\":\"27f867ee5b6a86e79759e035ab5704c6782ce2453ef3ff28c9be27d8d4b081b5\",\"recipient_public_sha256\":\"9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c\",\"schema\":\"nox.aci.confidential-transport.v1\"}")
stage='identity';root=pathlib.Path('/workspace/nox')
try:
 if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=1797811555 or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
 stage='install';detail={'install':native_install(root,ENV)}
 detail['state']='NATIVE_STAGE_COMPLETE'
except Exception as e:detail={'state':'STAGE_INCOMPLETE','stage':stage,'error_type':type(e).__name__,'reason':str(e)[:100] if isinstance(e,RuntimeError) else None}
if stage=='install':
 try:detail['facts']=native_facts(root)
 except Exception as e:detail['facts_error']=type(e).__name__
envelope=encrypt(zlib.compress(canonical(detail)))
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':'genesis-ix-bus-parallel-1797808855','envelope':envelope},sort_keys=True,separators=(',',':')))
PYTHON
