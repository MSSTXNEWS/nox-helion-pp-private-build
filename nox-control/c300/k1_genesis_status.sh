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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:v78-k1-activation-1797810202','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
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

ENVELOPE={'schema': 'nox.aci.confidential-transport.v1', 'context': 'NOX_V78_BUS_ACK_REPAIR_20261221', 'recipient_public_sha256': '9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c', 'plaintext_sha256': 'bae9c7f745180addc00b8c72ec2cf9ff87d94f827410c85ada57420c4c597751', 'plaintext_bytes': 1005, 'encrypted_key_b64': 'bLHKuPPcLle75LWPd5WNm8EkQMNiL8aLLSGhXB+QzsRbsnG+W8Ecvpiuxq3T7Z1y/xsaiF+DicizPh0H7JTQXmikOTk/ogvqZrdwnEDomr5ejRbt9z+0V0wyR4R9gu9Cnh+S3VzdXdaRPwuj53C+viB2FnBKiJ87JOq/RRNr7+PYA9A8ohCyLc5Ve7gPfSTGGaN9/slR3ZK4SUvZrTajktbWMfgbPlmooIYLLlZcjb7YBsgdaEQZMyO+ThcdUB6h4na0ffpAcKCSVwXtRxgGdBO0/Dl0zJUBQif+L02SDS36wJv0IUsaSgXrvFSIJ/4hRUgiB/WaRSzPJiepc6zsqAcx+FZ0pC8r5Pen+AbyoZR4veQeV107jxl5/wjXmuXN1BvHIsCeBQVkA0AlsaYAP0YTpbMPxmKy8ZY3VGZKk5v14DG8Zaer+8tkt501YvGhaGTaaWjp8DOLh4uYBN4SRfhYxVaieVWk0vVQyQEX0xphu0Ls+hrk7M6nCyIqyPdb', 'ciphertext_b64': 'DKqEt0alhdJkeJAbv/x4fRC2fOJtbvXO5kzT3WU3i1NpDd5f0axBZh+jBogoAU+B7IFeHcUlGhUysDUljyaJ5n2r6ZLyG4m/nR5/bh091xlTA3UQweMgYL4jdvs2XgYiJKTvN1NGRoMHIqFGkek2rLuUS0jddrNeRtZY62xrIRdEVZl3sYp2+8G1Dp7RhucksSPal2YxjlvvYj/CCwca30PVXTWGhROUVedJbGKjdFNaKqCcCG1X0iELH9Zsg0kWDfsbIQY/mLutsAmNVB1VSrZx9pb5d+SH6TaAxJ5HlvEfP2+18kA82uuqtNaf9V7lescXB9jRKNAc9BcMKzQuhuKHE50J12rrLUW90ykoi1W/c2T5QNuHUrz25fkXhT7xXEI0hE7My4FmTiWtCRPlDc4CK1q20fQGr59L5RmCB+Xg+nfpIEwRwPZOQyIbVLDOcAKQgFx/5vF4wYV6TQpq3Hn0PwXg2kwWUFKQRo/RiY4GgQsp5+/HVX2FfYdo9Iit7+d6hHwgsi4asyMeKiYAhy+KUa9KFTJG/hu7NbeThIUjmqxMj7vGQZAdrxfTkSrHPsXGYzmLwdoKayXFqlnZChaDG3hdtTIhg7OW90TUbB34MxwAjSR+sggiGRbJIqSZPu4CN0pwX8v845DYQzlihpWWZkCgV3fJqew2q1cRqS6hM2scQIhGmY3qOtbasPzA1FHOMz3P7zOTyYA+ZfbaLdKdR3Dbr7sTkEzloypYKMSQ0XWPX9hFw7OM8fERrnZmtc8hqRZMyR15bauJeqLsnJuysfp5kZ46ogycUHNtDpX46EfKL/IcvChET35dYfyNmDR8DEko77U34DTd4ETEaU5nUrQPs45iGIcOJtPthOvpO5RuoncKjWXAFLrqorZGZAfXNV67swaZBpfjBUnPcBKJd/SEiS8eUiCdMSxLoCKlB6dcgdMi16POD6xigbRy3Blg06iYcv49a4SLXNOprTaCKUcv3zlulK9NuT1/qAw6c9AAOgIb0utu46ilJbycsOHoHWvM8SYzlnkZXMhFMm+QyWYf5Cr6/SFgUDpvXgmAc/w5mpRm6cZLi3ThtAYiYUxHmpkse0bGicO/87ZL5Bu3MWd4tQJRk0LC67kmmoiiWQ+5CdooZf+AS4fZrfoqFxqmBMpSzXJ2LwhuGKLYSCMuZObby7bDfmf82X0UG/HzjojGYNlQNUIacNzbxE1oojaTcteI3iv9ZvG/GLSw0QtNviVvMo4xLROtVltqxdQxGIbbWm6k6BOL0VIHzquvkUDD+9tEMmUHgZ4waABXxI4P/U382tPRk+VLxqurZQBZqlpUBJS+jo1bPqWeWQFN', 'hmac_sha256': '20f392ac5b648eadece8e1d35c13a32b3fedc72dbb958a715343573268323961'}
DEADLINE=1797812902

import sqlite3, urllib.request, collections
root=pathlib.Path('/workspace/nox')
def command(args,timeout=12):
 return subprocess.run(args,capture_output=True,text=True,timeout=timeout)
def status():
 r=command(['supervisorctl','status'])
 return {l.split()[0]:l.split()[1] for l in r.stdout.splitlines() if len(l.split())>=2}
def stop():
 return (root/'channel/STOP').exists()
def ping():
 p=command(['supervisorctl','pid','nox_svc_bus']).stdout.strip()
 if not p.isdigit() or int(p)<2:return {'error':'NO_BUS_PID'}
 argv=pathlib.Path('/proc/'+p+'/cmdline').read_bytes().split(b'\0'); exe=os.fsdecode(argv[0])
 if not os.path.isabs(exe):exe=os.readlink('/proc/'+p+'/exe')
 code="import sys,json; sys.path.insert(0,'/workspace/nox/accel'); from nox_codec import codec,bus; r=bus.call('nox_bus',codec.make('PING',{},src='service:health'),timeout=3); print(json.dumps(r['body']))"
 r=command([exe,'-B','-c',code],timeout=10)
 return {'rc':r.returncode,'body':json.loads(r.stdout) if r.returncode==0 else None,'error':r.stderr.splitlines()[-1][:160] if r.stderr else None}
def observed_json(name,keys):
 p=root/name
 try:
  if p.is_symlink() or p.stat().st_size>64*1024*1024:return {'state':'SKIPPED'}
  obj=json.loads(p.read_bytes())
  return {'age':round(time.time()-p.stat().st_mtime,1),'data':{k:obj.get(k) for k in keys}}
 except Exception as e:return {'error':type(e).__name__}
def facts():
 out={'services':status(),'stop':stop(),'files':{},'http':{},'db':{}}
 for n in ('services/nox_core/nox_v78_grand_registry_and_live_activator.py','services/nox_core/nox_v72_unified_mind_orchestrator.py','organs/life/nox_living_brain_tick.py','services/nox_core/nox_v67_self_healing_and_bus_doctor.py','ops/api/v7_unified_server.py','services/nox_svc/bus.py'):
  p=root/n
  if p.is_file() and not p.is_symlink():
   raw=p.read_bytes();out['files'][n]={'sha256':sha(raw),'bytes':len(raw)}
   if 'v72_unified' in n:out['files'][n]['mentions_v78']='nox_v78_grand_registry_and_live_activator' in raw.decode(errors='replace')
  else:out['files'][n]=None
 cr=command(['crontab','-l'])
 out['cron']={'living_tick':sum('nox_living_brain_tick.py' in l for l in cr.stdout.splitlines() if not l.lstrip().startswith('#')),'v67':sum('nox_v67_self_healing_and_bus_doctor.py' in l for l in cr.stdout.splitlines() if not l.lstrip().startswith('#'))}
 for port,path in [(18221,'/v7/mind/v78'),(18221,'/v7/canon/registry'),(18221,'/v7/canon/730'),(18221,'/v7/scientia/sympy'),(18221,'/v7/health/routes'),(18220,'/health')]:
  try:
   with urllib.request.urlopen('http://127.0.0.1:'+str(port)+path,timeout=4) as r:out['http'][str(port)+path]=r.status
  except Exception as e:out['http'][str(port)+path]=getattr(e,'code',type(e).__name__)
 p=root/'state/memory/s03_unified_mind.sqlite'
 if p.is_file() and not p.is_symlink():
  try:
   con=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=2)
   tables={r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
   out['db']['tables']=len(tables)
   names=('v132_supercode_4524','v132_edges_22620','v73_awakening_100','v73_omega_mechanisms_30','v74_canon_200_reqs','v75_imperium_70_reqs','v76_omnigenesis_160_reqs','v77_gap_closure_170_reqs','v78_master_canon_registry','v78_live_external_radar','v78_sympy_proofs')
   for n in names:out['db'][n]=con.execute('SELECT COUNT(*) FROM '+n).fetchone()[0] if n in tables else None
   con.close()
  except Exception as e:out['db']['error']=type(e).__name__
 out['registry']=observed_json('state/mind/v78_master_canon_registry.json',['version','ts','s03_summary'])
 out['swarm']=observed_json('state/swarm/channels_100_status.json',['workers_cap','active_channels','real_done_ok','rate_tasks_per_min','done_total'])
 out['swarm247']=observed_json('state/swarm/swarm_247_status.json',['state','wave'])
 out['taskadmin']=observed_json('state/task_admin/status.json',['counts','native_accepted_count','accepted_registry_rows','logical_count'])
 out['genesis24']=observed_json('state/task_admin/genesis.status.json',['availability','counts','reason'])
 return out
detail={}
try:
 if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time()>=DEADLINE or sha(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())!='532f99aa8d7c7e19f024e2ed64c4758bf41d8dee4b90321eeef544adb6466dc6':raise RuntimeError('IDENTITY')
 detail['before']=ping()
 f=root/'services/nox_svc/bus.py';old=read_target(f)
 replacement=unpack(ENVELOPE)['content'].encode()
 ast.parse(replacement)
 if sha(replacement)!='3a5741b339c069e34d6131879aae384110fad7fad2ae03776927e60a223c2ad5':raise RuntimeError('FIX_PIN')
 detail['repair']='UNCHANGED'
 if stop():detail['repair']='STOP_ACTIVE'
 elif old==replacement:detail['repair']='ALREADY_MATCHED'
 elif old is not None and sha(old)=='69f2f419fe6ebd3730d9fcd49a1151c21d79528ea78d347aeefad1a5ddabb723' and detail['before'].get('body',{}).get('code')=='HANDLER' and "unknown field 'svc'" in detail['before'].get('body',{}).get('msg',''):
  if status().get('nox_svc_bus')!='RUNNING':raise RuntimeError('BUS_NOT_RUNNING')
  if stop():raise RuntimeError('STOP_ACTIVE')
  synced_replace(f,replacement,old,root/'state/ops/v78_bus_ack_69f2f419.previous.py')
  if stop():raise RuntimeError('STOP_AFTER_SOURCE_CHANGE')
  restart=command(['supervisorctl','restart','nox_svc_bus'],timeout=30)
  detail['restart_rc']=restart.returncode
  time.sleep(2)
  detail['repair']='SOURCE_REPLACED'
 else:detail['repair']='PREIMAGE_OR_ERROR_CHANGED'
 detail['after']=ping()
 detail['facts']=facts()
 detail['state']='NATIVE_READBACK_COMPLETE'
except Exception as e:detail['state']='NATIVE_INCOMPLETE';detail['error']=type(e).__name__;detail['reason']=str(e)[:120] if isinstance(e,RuntimeError) else None
envelope=encrypt(zlib.compress(canonical(detail)))
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':'v78-k1-activation-1797810202','envelope':envelope},sort_keys=True,separators=(',',':')))
PYTHON
