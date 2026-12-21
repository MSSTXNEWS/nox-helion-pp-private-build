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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:v88-k1-text-pinned-method-correction-1797854475','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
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
 if len(wire)!=env['plaintext_bytes'] or sha(wire)!=env['plaintext_sha256'] or sha(wire)!='224443963801d2a670ca885479b62f1133c86d24bf289401c5867e9b84135ec6':raise RuntimeError('PACKAGE_PIN')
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

ENVELOPE={'schema': 'nox.aci.confidential-transport.v1', 'context': 'NOX_V88_METHOD_EVIDENCE_FIX_20261221', 'recipient_public_sha256': '9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c', 'plaintext_sha256': '224443963801d2a670ca885479b62f1133c86d24bf289401c5867e9b84135ec6', 'plaintext_bytes': 5463, 'encrypted_key_b64': 'puu+nhUWBJw5/n32HCfH0ltDez5rHODXmjr+Xy/tU7pbA8pjXBPxoC5YBOldzjiSUfXkxQftB6DQY2pwryXmUiCizT758HT0Xh/7uWppn/F5TXDZb/OfZ28EhGEQF7SJvAOSR2CoN97rE/5Le0VnWwlMdftX0GZ+5RuzljlFHsUu6eSHYM29mW7qVqgvALa/8EDj7POL8pTMY6IhyS0UzXpdhmRpCILfBWkFIVKaXSI+6dZp3/HXb90GQMkfY31BpH9lTXZRA8IvS0Vk4uXRgb8493UfI7MuK1pGRdQG0ONK6uTxRFsxrPOos4eRQYGAKyiH5dbiWfrhGwLBPwdVSHcxGSKmw4hA1YkRjgk2vVSUYUbe1EdQkQgLEtKGUGrxgvPClzAJkVMqymDcrFHreq4H3g7EoJBGZ/Pmxd/cQnni2NSFlDZmB/aSZK2BudYf66snMd22uaDDGxXF65e8gGt03wg228/3YUlfHYW1Gw9jMANE3D70eZwx8Y3ESSGV', 'ciphertext_b64': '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', 'hmac_sha256': '32f66061fb68eb49fb59d270ac0c4c3ffa97d4f5b9637a879617b0d4a44c6467'}
DEADLINE=1797856275
REQUEST_ID='v88-k1-text-pinned-method-correction-1797854475'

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
  if n is None or sha(ast.get_source_segment(source,n).encode())!=d['old_text_sha']:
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
   if isinstance(n,ast.FunctionDef) and n.name in out['matched']:
    expected=ast.parse(data[n.name]['new_lines']).body[0]
    if digest(n)!=digest(expected):raise RuntimeError('PATCH_AST_MISMATCH')
  synced_replace(file,replacement,old,root/'state/ops/v88_72c15b65.previous.py')
  out['source_after']=sha(read_target(file));out['state']='SOURCE_REPLACED_READBACK'
  # No restart or unrestricted code execution; existing jobs import updated
  # files on their next fresh run, not necessarily in a cached API process.
except Exception as e:out['error']=type(e).__name__;out['reason']=str(e)[:120] if isinstance(e,RuntimeError) else None
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':REQUEST_ID,'envelope':encrypt(zlib.compress(canonical(out)))},sort_keys=True,separators=(',',':')))
PYTHON
