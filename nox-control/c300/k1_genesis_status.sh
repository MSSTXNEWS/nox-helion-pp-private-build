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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:genesis-ix-audit-1797809143','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
 env['hmac_sha256']=hmac.new(mac,canonical(env),hashlib.sha256).hexdigest()
 return env
from collections import Counter
root=pathlib.Path('/workspace/nox')
def read(name, full=False):
 p=root/name
 try:
  if p.is_symlink() or p.stat().st_size>64*1024*1024:return {'state':'SKIPPED'}
  obj=json.loads(p.read_bytes())
  out={'age':round(time.time()-p.stat().st_mtime,1),'keys':list(obj)[:100] if isinstance(obj,dict) else None,'size':p.stat().st_size}
  if full:
   out['data']=obj
  else:
   out['scalars']={k:v for k,v in obj.items() if isinstance(v,(int,float,bool,type(None)))} if isinstance(obj,dict) else {}
   for k,v in (obj.items() if isinstance(obj,dict) else [('root',obj)]):
    if isinstance(v,(list,dict)):
     vals=list(v.values()) if isinstance(v,dict) else v
     out[k]={'n':len(vals),'fields':list(vals[0])[:50] if vals and isinstance(vals[0],dict) else None, 'status':dict(Counter(str(t.get('status',t.get('state',t.get('phase','UNKNOWN'))))[:80] for t in vals if isinstance(t,dict)))}
  return out
 except Exception as e:return {'error':type(e).__name__}
def jsonl(name):
 p=root/name
 try:
  counts=Counter(); fields=set(); n=0
  with p.open('r') as f:
   for line in f:
    try:
     o=json.loads(line); n+=1; fields.update(o); counts[str(o.get('status',o.get('state',o.get('event',o.get('kind','UNKNOWN')))))[:100]]+=1
    except Exception: pass
  return {'n':n,'fields':sorted(fields),'status':dict(counts),'age':round(time.time()-p.stat().st_mtime,1)}
 except Exception as e:return {'error':type(e).__name__}
detail={}
try:
 if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=1797811843 or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
 detail['status']={n:read(n,True) for n in ['state/swarm/channels_100_status.json','state/swarm/swarm_247_status.json','state/mind/living_mind_hb.json','state/task_admin/genesis.status.json','state/task_admin/admission_pause.v6.json','state/task_admin/status.json']}
 detail['registry']={n:read(n) for n in ['state/task_admin/registry.json','state/task_admin/claims.json','state/mind/requirement_graph_6035_state.json','state/mind/canon_remaining_audit.json','state/mind/genesis_v76_omnigenesis_state.json','state/mind/canon_gap_report_v16.json']}
 detail['journal']={n:jsonl(n) for n in ['state/task_admin/outcomes.jsonl','state/task_admin/owner.events.jsonl','state/swarm/swarm_100ch_ledger.jsonl']}
 detail['files']={}
 for n in ['agent/nox_ops/nox_genesis_ix.py','agent/nox_ops/nox_genesis_ix_parallel.py','agent/nox_ops/GENESIS_IX_BINDINGS_130.json','agent/nox_ops/GENESIS_IX_IDEAS_730.jsonl','agent/nox_ops/GENESIS_IX_DONORS_80.json','webserve/genesis/genesis_ix_panel.js','webserve/src/pages/section.js','services/nox_svc/bus.py']:
  p=root/n
  detail['files'][n]=sha(p.read_bytes()) if p.is_file() and not p.is_symlink() else None
 detail['receipts_count']=sum(1 for p in (root/'state/task_admin/receipts-v1').rglob('*') if p.is_file() and not p.is_symlink())
 detail['stop']=(root/'channel/STOP').exists()
 r=subprocess.run(['supervisorctl','status'],capture_output=True,text=True,timeout=12); detail['services']={l.split()[0]:l.split()[1] for l in r.stdout.splitlines() if len(l.split())>=2}
 pid=subprocess.run(['supervisorctl','pid','nox_svc_bus'],capture_output=True,text=True,timeout=8).stdout.strip()
 if pid.isdigit() and int(pid)>0:
  try:
   argv=pathlib.Path('/proc/'+pid+'/cmdline').read_bytes().split(b'\0'); exe=os.fsdecode(argv[0])
   if not os.path.isabs(exe):exe=os.readlink('/proc/'+pid+'/exe')
   code="import sys,json; sys.path.insert(0,'/workspace/nox/accel'); from nox_codec import codec,bus; r=bus.call('nox_bus',codec.make('PING',{},src='service:health'),timeout=3); print(json.dumps(r['body']))"
   pr=subprocess.run([exe,'-B','-c',code],capture_output=True,text=True,timeout=10)
   detail['bus_probe']={'rc':pr.returncode,'body':json.loads(pr.stdout) if pr.returncode==0 else None,'error':pr.stderr.splitlines()[-1][:200] if pr.stderr else None}
  except Exception as e:detail['bus_probe']={'error':type(e).__name__}
 detail['state']='NATIVE_AUDIT_COMPLETE'
except Exception as e:detail['state']='AUDIT_INCOMPLETE';detail['error']=type(e).__name__
envelope=encrypt(zlib.compress(canonical(detail)))
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':'genesis-ix-audit-1797809143','envelope':envelope},sort_keys=True,separators=(',',':')))
PYTHON
