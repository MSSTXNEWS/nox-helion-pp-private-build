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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:genesis-ix-web-bind-1797808577','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
 env['hmac_sha256']=hmac.new(mac,canonical(env),hashlib.sha256).hexdigest()
 return env

import re,stat,ast
stage='identity'
root=pathlib.Path('/workspace/nox')
def read(f,limit=1000000):
 if f.resolve(strict=True)!=f or not f.is_file() or f.stat().st_size>limit:raise RuntimeError('SOURCE_PATH')
 return f.read_bytes()
def replace(f,raw,prior,backup):
 st=f.lstat()
 if read(f)!=prior:raise RuntimeError('STALE_PREIMAGE')
 fd=os.open(backup,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as stream:stream.write(prior);stream.flush();os.fsync(stream.fileno())
 fd,tmp=tempfile.mkstemp(prefix='.genesis_web_',dir=f.parent)
 try:
  with os.fdopen(fd,'wb') as stream:
   stream.write(raw);stream.flush();os.fsync(stream.fileno());os.fchown(stream.fileno(),st.st_uid,st.st_gid);os.fchmod(stream.fileno(),stat.S_IMODE(st.st_mode))
  if read(f)!=prior:raise RuntimeError('STALE_PREIMAGE')
  os.replace(tmp,f)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def web():
 f=root/'webserve/src/pages/section.js'
 raw=read(f)
 detail={'before_sha256':sha(raw),'web_bound':False}
 if sha(raw)!='dc5b28f6c22244ed5f745397f71be6629e9547cb2a8bb40f4e6778cdcb45d301':return dict(detail,reason='STALE_TARGET')
 if sha(read(root/'webserve/genesis/genesis_ix_panel.js'))!='aeb9a7ea7e161f7fb1271321f414937d40abbb7d003e215fe925ff9e01d129cc':return dict(detail,reason='PANEL_PIN')
 text=raw.decode()
 # The existing function, source feed, output node and paint loop are required.
 p=text.find('function mountExecutor(')
 q=text.find('/* ---- конфиг разделов',p)
 part=text[p:q] if p>=0 and q>p else ''
 detail['mount_excerpt']=part[:13000]
 lines=[l for l in part.splitlines() if re.search(r'output\.innerHTML\s*=\s*executorPanel\(',l)]
 if len(lines)!=1 or 'data?.merit?.executor' not in lines[0] or 'const output =' not in part or 'function paint()' not in part:
  return dict(detail,reason='PAINT_ANCHOR')
 imports=[l for l in text.splitlines() if l.startswith('import ') and "from '../../genesis/civic.js'" in l]
 if len(imports)!=1:return dict(detail,reason='IMPORT_ANCHOR')
 line=lines[0]
 if not line.rstrip().endswith(';'):return dict(detail,reason='PAINT_LINE')
 newpart=part.replace(line,line+'\n    output.append(genesisIxPanel(data?.merit?.genesis_ix, data?.ts));',1)
 ext="const expiries = [data?.ts, typeof observed==='number'?observed*1000:NaN]"
 if newpart.count(ext)==1:newpart=newpart.replace(ext,ext[:-1]+", typeof data?.merit?.genesis_ix?.observed_at==='number'?data.merit.genesis_ix.observed_at*1000:NaN]",1)
 text=text[:p]+newpart+text[q:]
 text=text.replace(imports[0], imports[0]+"\nimport { genesisIxPanel } from '../../genesis/genesis_ix_panel.js';",1)
 backup=root/'state/ops/genesis_ix_section_dc5b28f6.previous.js'
 if backup.parent.resolve(strict=True)!=backup.parent:raise RuntimeError('BACKUP_PATH')
 replace(f,text.encode(),raw,backup)
 if read(f)!=text.encode():raise RuntimeError('WEB_READBACK')
 detail.update(web_bound=True,after_sha256=sha(text.encode()),reason='INSTALLED',mount_excerpt=None)
 # Existing static HTTP frontend, readback only, no test inference.
 try:
  import urllib.request
  for rel,path in [('src/pages/section.js',f),('genesis/genesis_ix_panel.js',root/'webserve/genesis/genesis_ix_panel.js')]:
   with urllib.request.urlopen('http://127.0.0.1:8080/'+rel,timeout=4) as response:
    detail.setdefault('http_readback',{})[rel]={'status':response.status,'sha_match':sha(response.read(1000001))==sha(read(path))}
 except Exception as e:detail['http_error_type']=type(e).__name__
 return detail
def observe_services():
 out={}
 names=('nox_svc_bus','nox_svc_life','nox_svc_selfheal','nox_svc_selfimprove','nox_conscious_247','nox_living_mind','nox_self_integrate','nox_task_admin','nox_model_manager','nox_selfheal')
 for name in names:
  info={}
  try:
   p=subprocess.run(['supervisorctl','pid',name],capture_output=True,text=True,timeout=4);pid=p.stdout.strip()
   if pid.isdecimal() and int(pid)>1:
    cwd=pathlib.Path(os.readlink('/proc/'+pid+'/cwd'))
    args=pathlib.Path('/proc/'+pid+'/cmdline').read_bytes().split(b'\x00')
    files=[]
    for i,arg in enumerate(args):
     s=arg.decode(errors='ignore')
     candidates=[]
     if s.endswith(('.py','.sh','.mjs','.js')):candidates=[pathlib.Path(s)]
     if i and args[i-1]==b'-m' and re.fullmatch(r'[A-Za-z0-9_.]+',s):
      candidates=[cwd/(s.replace('.','/')+'.py'),root/'agent'/(s.replace('.','/')+'.py'),root/(s.replace('.','/')+'.py')]
     for a in candidates:
      f=(a if a.is_absolute() else cwd/a).resolve()
      if f.is_relative_to(root) and f.is_file() and f.stat().st_size<=500000:
       raw=f.read_bytes();files.append({'path':str(f.relative_to(root)),'sha256':sha(raw),'source':raw.decode(errors='replace') if name in ('nox_svc_bus','nox_svc_life','nox_svc_selfheal','nox_svc_selfimprove','nox_conscious_247','nox_living_mind') else None})
    info={'running':True,'files':files}
   else:info={'running':False}
  except Exception as e:info={'error_type':type(e).__name__}
  out[name]=info
 return out
try:
 if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=1797811277 or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
 stage='web'; detail={'web':web()}
 stage='services';detail['services']=observe_services()
 detail['state']='OBSERVED'
except Exception as e:detail={'state':'INCOMPLETE','stage':stage,'error_type':type(e).__name__,'reason':str(e)[:100] if isinstance(e,RuntimeError) else None}
envelope=encrypt(zlib.compress(canonical(detail)))
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':'genesis-ix-web-bind-1797808577','envelope':envelope},sort_keys=True,separators=(',',':')))
PYTHON
