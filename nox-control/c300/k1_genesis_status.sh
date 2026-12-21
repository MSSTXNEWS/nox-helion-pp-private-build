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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:v88-k1-evidence-correction-1797854025','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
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
 if env.get('context')!='NOX_V88_EVIDENCE_POLICY_FIX_20261221' or env.get('recipient_public_sha256')!=sha(pub): raise RuntimeError('ENVELOPE_SCOPE')
 keys=openssl(['pkeyutl','-decrypt','-inkey',str(p),'-pkeyopt','rsa_padding_mode:oaep','-pkeyopt','rsa_oaep_md:sha256','-pkeyopt','rsa_mgf1_md:sha256'],base64.b64decode(env['encrypted_key_b64'],validate=True))
 if len(keys)!=80: raise RuntimeError('KEY_LENGTH')
 tag=hmac.new(keys[48:],canonical({k:v for k,v in env.items() if k!='hmac_sha256'}),hashlib.sha256).hexdigest()
 if not hmac.compare_digest(tag,env['hmac_sha256']): raise RuntimeError('HMAC')
 wire=openssl(['enc','-aes-256-cbc','-d','-nosalt','-K',keys[:32].hex(),'-iv',keys[32:48].hex()],base64.b64decode(env['ciphertext_b64'],validate=True))
 if len(wire)!=env['plaintext_bytes'] or sha(wire)!=env['plaintext_sha256'] or sha(wire)!='0d13c36553285688f26de2dd1ab232e7c3d278f2755f054e4bd35b008d2e76ae':raise RuntimeError('PACKAGE_PIN')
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

ENVELOPE={'schema': 'nox.aci.confidential-transport.v1', 'context': 'NOX_V88_EVIDENCE_POLICY_FIX_20261221', 'recipient_public_sha256': '9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c', 'plaintext_sha256': '0d13c36553285688f26de2dd1ab232e7c3d278f2755f054e4bd35b008d2e76ae', 'plaintext_bytes': 7977, 'encrypted_key_b64': 'SumtzfIcgoV+rCN9O3EqEcvkrG7tmVge61J3z+BTxKJLxQ+jI/1fY6dbUKStXsx3OWCifSvn7X+aoMBaVrojNKhYIJ3OluHhhsMfHZwcz0+pJZQmXsbC2T/b+ijvGSU7fdpArVwDXtSqmAgWCuxTS41SRCoHWuOA3B1anbyDDo+KaZ4WD1M1VRw3ijLWEzejMmLf+n7uIOs4jKE7tk85CeO4Qc9bVhl5lwz/paTHYPvW/3w2TDe5SC7iHxcCM4O7i/g5yblI64vJB8MX2fG9QBUHUnqdjZD+OS6e7RdsBKChUkklTxwmfTaH9u3oVNg6pjZJEBHMNn+JYLzvkHD5cfty3lJn5wfCDEgMkVOiSipif09UTq+tL13HpbicnFF24F8C3ySjNtttmDsYsfGHdNoQUtUGaWZa/+ozDyVqMWHn2eeampxJnsr9TX5TvvyuPMRlJGp/WMKenwsrf78AmBSO1PSwl9TlY4naWyJp7VYHsfTNWm1JbaKIa56K9lLv', 'ciphertext_b64': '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', 'hmac_sha256': '66876faf91bd5f8d2f620aad380b7976fe704e26e54a97d95a3abdfd8467cf83'}
DEADLINE=1797855825
REQUEST_ID='v88-k1-evidence-correction-1797854025'
NEW_SHA='b99a319818d53ec73b381e1bfbd4468b0c49f1b7552648948c9114a2e3f0c617'
OLD_SHA="fd1cb4ba6b5f62fc234ff1e24c8f6dcda150f3b347c365345d1c7fad01a7ff08"

import sqlite3,collections
root=pathlib.Path('/workspace/nox')
f=root/'services/nox_core/nox_v88_deep_closer_e2e_dr_od16.py'
def stop():return any(pathlib.Path(x).exists() for x in ('/run/nox/STOP','/workspace/nox/STOP','/workspace/nox/STOP_ALL','/workspace/nox/channel/STOP'))
def snapshot(rel,fields):
 try:
  p=root/rel
  if p.is_symlink() or p.stat().st_size>8*1024*1024:return {'state':'SKIPPED'}
  d=json.loads(p.read_bytes())
  return {'age':round(time.time()-p.stat().st_mtime,1),'data':{k:d.get(k) for k in fields}}
 except Exception as e:return {'error':type(e).__name__}
out={'state':'NO_CHANGE','evidence':{}}
try:
 if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=DEADLINE or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
 old=read_target(f);out['source_before']=sha(old) if old else None;out['source_bytes']=len(old) if old else 0
 replacement=unpack(ENVELOPE)['content'].encode();ast.parse(replacement)
 if sha(replacement)!=NEW_SHA:raise RuntimeError('PAYLOAD')
 if old is not None and sha(old)==OLD_SHA and not stop():
  synced_replace(f,replacement,old,root/'state/ops/v88_fd1cb4ba.previous.py')
  out['state']='SOURCE_REPLACED_READBACK';out['source_after']=sha(read_target(f))
 elif old==replacement:out['state']='ALREADY_MATCHED'
 elif stop():out['state']='STOP_ACTIVE'
 else:out['state']='PREIMAGE_NOT_MATCHED'
 # Read only; do not invoke browser, models, backup or new tests. No restart
 # of V7 API during owner chat; existing fresh processes will load new source.
 for rel,keys in [('state/mind/genesis_v88_closure_state.json',['ok','snap_id','canon_version','ms']),('state/restic_dr_last_verify.json',['ok','dr_run_id','files_backed_up','files_restored_sha_ok','secrets_excluded_verified','ts']),('state/od16_playwright_verify.json',['ok','engine','console_errors','sw_under_1mb','min_font_ok','tap_44px_ok','mock_catalog_zero','ts']),('state/task_admin/status.json',['counts','native_accepted_count','logical_count']),('state/swarm/channels_100_status.json',['version','workers_cap','queue_total','done_total','pending_total','real_done_ok']),('state/mind/genesis_v83_selfwrite_state.json',['allow_deploy','selfwrite_staged'])]:
  out['evidence'][rel]=snapshot(rel,keys)
 for p in (root/'state/k1hub',root/'state/ops'):
  if p.is_dir():
   for q in p.glob('*v88d-run-green-and-verify*'):
    if q.is_file() and not q.is_symlink() and q.stat().st_size<20*1024*1024:
     try:
      d=json.loads(q.read_bytes());out['evidence']['v88d_receipt']={'sha':sha(q.read_bytes()),'path':str(q.relative_to(root)),'keys':list(d)[:40],'values':{k:d.get(k) for k in ('rc','status','ok','state','exit_code')}}
     except Exception as e:out['evidence']['v88d_receipt']={'error':type(e).__name__}
 con=sqlite3.connect((root/'state/memory/s03_unified_mind.sqlite').as_uri()+'?mode=ro',uri=True,timeout=3)
 out['db']={}
 for t, in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND (name LIKE 'v88_%' OR name='v81_edge_attestations')"):
  out['db'][t]=con.execute('SELECT COUNT(*) FROM "'+t+'"').fetchone()[0]
 if 'v81_edge_attestations' in out['db']:
  out['edge_status']=con.execute("SELECT status,COUNT(*) FROM v81_edge_attestations GROUP BY status").fetchall()
 if 'v88_cascade_e2e_probes' in out['db']:
  out['cascade_last']=con.execute("SELECT body_ttft_ms,fair_yield_under_2s,roles_ok,roles_total,voice_norm_ok,created_ts FROM v88_cascade_e2e_probes ORDER BY created_ts DESC LIMIT 1").fetchone()
 con.close()
except Exception as e:out['error']=type(e).__name__;out['reason']=str(e)[:120] if isinstance(e,RuntimeError) else None
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':REQUEST_ID,'envelope':encrypt(zlib.compress(canonical(out)))},sort_keys=True,separators=(',',':')))
PYTHON
