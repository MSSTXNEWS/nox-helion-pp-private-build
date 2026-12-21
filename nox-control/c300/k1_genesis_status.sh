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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:k1-step0-owner-inspect-1797855479','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
 env['hmac_sha256']=hmac.new(mac,canonical(env),hashlib.sha256).hexdigest()
 return env



DEADLINE=1797857279
REQUEST_ID='k1-step0-owner-inspect-1797855479'

import ast,re,collections
root=pathlib.Path('/workspace/nox')
out={'sources':{},'files':[],'registry':{},'stop':None}
if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=DEADLINE or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
out['stop']=any(pathlib.Path(x).exists() for x in ('/run/nox/STOP','/workspace/nox/STOP','/workspace/nox/STOP_ALL','/workspace/nox/channel/STOP'))
bases=('agent/nox_ops','services/nox_core','services/nox_svc','state/tasks','state/task_admin','config')
for b in bases:
 p=root/b
 if p.is_dir():
  for f in p.iterdir():
   if len(out['files'])>=100:break
   if re.search(r'step.?0|task_admin|task.?packet|card|contract|selfbuild|council',f.name,re.I) and not f.is_symlink():out['files'].append(str(f.relative_to(root)))
for rel in ('agent/nox_ops/task_admin_owner.py','agent/nox_ops/task_admin.py','agent/nox_ops/genesis_contracts.py','agent/nox_ops/nox_genesis_ix.py'):
 try:
  f=root/rel
  if f.is_symlink() or f.stat().st_size>1000000:continue
  raw=f.read_bytes();s=raw.decode();tree=ast.parse(s)
  funcs={}
  for n in ast.walk(tree):
   if isinstance(n,ast.FunctionDef):
    if re.search(r'step.?0|card|contract|scan|rank|score|plan|prepare|run_taskadmin|cycle|tick|admit|loop|dispatch|main|_commit',n.name,re.I):
     t=ast.get_source_segment(s,n)
     if t and len(t)<9000:funcs[n.name]=t
  out['sources'][rel]={'sha':sha(raw),'bytes':len(raw),'functions':funcs,'names':[n.name for n in ast.walk(tree) if isinstance(n,ast.FunctionDef)][:300],'constants':[l[:200] for l in s.splitlines() if re.match(r'^[A-Z_]{3,}\s*=',l)][:40]}
 except Exception as e:out['sources'][rel]={'error':type(e).__name__}
try:
 f=root/'state/task_admin/registry.json';d=json.loads(f.read_bytes());cnt=collections.Counter();fields=collections.Counter();missing=collections.Counter()
 for k,v in d.items():
  if not isinstance(v,dict):continue
  st=str(v.get('status','NA'));cnt[st]+=1
  if st not in ('open','needs_contract','needs_advisor','review_failed'):continue
  fields.update(v.keys())
  for n in ('title','id','dependencies','job_spec','criterion_state','source_review_sha256','plan_sha256','verify','code64','source_revision'):
   if not v.get(n):missing[(st,n)]+=1
 out['registry']={'counts':dict(cnt),'fields':dict(fields),'missing':[[list(k),v] for k,v in missing.most_common(100)]}
except Exception as e:out['registry']={'error':type(e).__name__}
r=subprocess.run(['supervisorctl','status','nox_task_admin'],capture_output=True,text=True,timeout=10)
out['service']=r.stdout.split()[:2]
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':REQUEST_ID,'envelope':encrypt(zlib.compress(canonical(out)))},sort_keys=True,separators=(',',':')))
PYTHON
