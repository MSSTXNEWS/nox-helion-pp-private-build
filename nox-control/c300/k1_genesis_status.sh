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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:genesis-ix-status2-1797808118','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
 env['hmac_sha256']=hmac.new(mac,canonical(env),hashlib.sha256).hexdigest()
 return env
stage='identity'
try:
 if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time() >= 1797810518: raise RuntimeError('IDENTITY')
 root=pathlib.Path('/workspace/nox')
 if not root.is_dir() or root.is_symlink(): raise RuntimeError('ROOT')
 stage='supervisor'
 p=subprocess.run(['supervisorctl','status'],stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=12)
 services=[]
 for line in p.stdout.splitlines():
  a=line.split()
  if len(a)>=2 and a[1] in ('RUNNING','STOPPED','STARTING','BACKOFF','FATAL','EXITED','UNKNOWN','STOPPING'):
   services.append({'name':a[0],'state':a[1]})
 stage='file_inventory'
 files={}
 for name in ('agent/nox_ops/task_admin_owner.py','agent/nox_ops/genesis_contracts.py','agent/nox_ops/nox_supermind_ten_algorithms_v1.py','agent/nox_ops/subagents/scaler.py','agent/nox_ops/acceptance_hook.py','webserve/genesis/scene.js','webserve/src/pages/section.js'):
  f=root/name
  if f.is_file() and not f.is_symlink() and f.stat().st_size<=2000000:
   files[name]={'sha256':sha(f.read_bytes()),'bytes':f.stat().st_size}
 stage='readback'
 detail={'hostname':socket.gethostname(),'boot_sha256':sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip()),'services':services,'files':files,'free_bytes':os.statvfs(root).f_bavail*os.statvfs(root).f_frsize,'state':'OBSERVED','supervisor_rc':p.returncode}
except Exception as e:
 detail={'state':'UNAVAILABLE','stage':stage,'error_type':type(e).__name__}
envelope=encrypt(zlib.compress(canonical(detail)))
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':'genesis-ix-status2-1797808118','envelope':envelope},sort_keys=True,separators=(',',':')))
PYTHON
