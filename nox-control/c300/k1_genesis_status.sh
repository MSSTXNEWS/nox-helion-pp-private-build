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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:v88-k1-exact-method-correction-1797854357','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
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
 if env.get('context')!='NOX_V88_METHOD_EVIDENCE_FIX_20261221' or env.get('recipient_public_sha256')!=sha(pub): raise RuntimeError('ENVELOPE_SCOPE')
 keys=openssl(['pkeyutl','-decrypt','-inkey',str(p),'-pkeyopt','rsa_padding_mode:oaep','-pkeyopt','rsa_oaep_md:sha256','-pkeyopt','rsa_mgf1_md:sha256'],base64.b64decode(env['encrypted_key_b64'],validate=True))
 if len(keys)!=80: raise RuntimeError('KEY_LENGTH')
 tag=hmac.new(keys[48:],canonical({k:v for k,v in env.items() if k!='hmac_sha256'}),hashlib.sha256).hexdigest()
 if not hmac.compare_digest(tag,env['hmac_sha256']): raise RuntimeError('HMAC')
 wire=openssl(['enc','-aes-256-cbc','-d','-nosalt','-K',keys[:32].hex(),'-iv',keys[32:48].hex()],base64.b64decode(env['ciphertext_b64'],validate=True))
 if len(wire)!=env['plaintext_bytes'] or sha(wire)!=env['plaintext_sha256'] or sha(wire)!='ef91d464629c9e95c91d2eee58d1b23a8da37f4d4d7535c5ac5fbdaa0935694f':raise RuntimeError('PACKAGE_PIN')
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

ENVELOPE={'schema': 'nox.aci.confidential-transport.v1', 'context': 'NOX_V88_METHOD_EVIDENCE_FIX_20261221', 'recipient_public_sha256': '9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c', 'plaintext_sha256': 'ef91d464629c9e95c91d2eee58d1b23a8da37f4d4d7535c5ac5fbdaa0935694f', 'plaintext_bytes': 5212, 'encrypted_key_b64': 'O7wx3U1zloFiEYlVCBrL+W6905a8IInG3SQjjLu09JA+KrjeIDRn+08arPA1tuMG9FahgF87q507W41GpFuZwijl8DPtF9wp4W2FvKGJUQgvX/cvO9x72ljz8Q95lkKJFOVUMcixYjQdRARomPmqBAg8I5wlwbsLw12jde9iiQ9+ax+f3YLIX9WyemNjkeQzHZlQZSDa6IflH5A4CGTz5MjOWy8kBPl89dNfJdnaPhHBB0liLPB9Uc/VF3sP7najF1zYja1nA74wr4/ojSTnkP892RTjJuQjdq6kMnrKXGfF1uw2d4wlXNS0GP6AjXo3OcKfopyvLgv2mHGvn40tDbdQ0JvGKhP6qJ+D/3x1t0qxw3fJaPr7/zVCfcEsGWy50GYbmNtFyhVea7GMNB36xUGHu4ZAqwC2qAWTc5jCbI32aj6Tia0Pr8kUBXcQjTu3k3S1z8vnVF957eWVsTW2FcCA1iQPegMH0yhJVm5hWhw0KHPH30fZudGiUrQ64lpm', 'ciphertext_b64': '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', 'hmac_sha256': '92184095808eafa7283c70151802817321dad0a49fea8bbfae1d254e9cd99e39'}
DEADLINE=1797856157
REQUEST_ID='v88-k1-exact-method-correction-1797854357'

import textwrap
root=pathlib.Path('/workspace/nox')
file=root/'services/nox_core/nox_v88_deep_closer_e2e_dr_od16.py'
def stop():return any(pathlib.Path(x).exists() for x in ('/run/nox/STOP','/workspace/nox/STOP','/workspace/nox/STOP_ALL','/workspace/nox/channel/STOP'))
out={'state':'NO_CHANGE','matched':[],'different':[]}
def digest(n):return sha(ast.dump(n,include_attributes=False).encode())
try:
 if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=DEADLINE or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
 old=read_target(file)
 if not old or sha(old)!='72c15b65691cc8911a26829a40ae1d9232d24126f7fa36a90cdc72fa7fec0a86':raise RuntimeError('SOURCE_CHANGED_SINCE_READBACK')
 out['source_before']=sha(old);data=unpack(ENVELOPE)
 source=old.decode();lines=source.splitlines(keepends=True);tree=ast.parse(source)
 cls=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='DeepRemainderCloserV88']
 if len(cls)!=1:raise RuntimeError('CLASS_MISMATCH')
 byname={n.name:n for n in cls[0].body if isinstance(n,ast.FunctionDef)}
 byname.update({n.name:n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='run_v88_isolated_selftest'})
 changes=[]
 for name,d in data.items():
  n=byname.get(name)
  if n is None or digest(n)!=d['old_ast_sha']:
   out['different'].append(name)
   if n is not None:out.setdefault('unmatched_source',{})[name]=ast.get_source_segment(source,n)
   continue
  if name=='run_v88_isolated_selftest' and not all(x in out['matched'] for x in data if x!=name):
   out['different'].append(name);continue
  # The old AST is identical to the reviewed attachment function, even though
  # other parts of the module differ. Preserve all unrelated live source.
  changes.append((n.lineno-1,n.end_lineno,textwrap.indent(d['new_lines'],' '*n.col_offset),name));out['matched'].append(name)
 if not changes:out['state']='NO_MATCHING_METHODS'
 elif stop():out['state']='STOP_ACTIVE'
 else:
  for a,b,raw,name in sorted(changes,reverse=True):lines[a:b]=[raw if raw.endswith('\n') else raw+'\n']
  replacement=''.join(lines).encode();check=ast.parse(replacement)
  for n in ast.walk(check):
   if isinstance(n,ast.FunctionDef) and n.name in out['matched'] and digest(n)!=data[n.name]['new_ast_sha']:raise RuntimeError('PATCH_AST_MISMATCH')
  synced_replace(file,replacement,old,root/'state/ops/v88_72c15b65.previous.py')
  out['source_after']=sha(read_target(file));out['state']='SOURCE_REPLACED_READBACK'
  # No restart or unrestricted code execution; existing jobs import updated
  # files on their next fresh run, not necessarily in a cached API process.
except Exception as e:out['error']=type(e).__name__;out['reason']=str(e)[:120] if isinstance(e,RuntimeError) else None
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':REQUEST_ID,'envelope':encrypt(zlib.compress(canonical(out)))},sort_keys=True,separators=(',',':')))
PYTHON
