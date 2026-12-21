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
 env={'schema':'nox.aci.confidential-transport.v1','context':'NOX_CHANNEL_REPLY_V1:v88-k1-method-correction-1797854196','recipient_public_sha256':sha(public),'plaintext_sha256':sha(raw),'plaintext_bytes':len(raw),'encrypted_key_b64':base64.b64encode(wrapped).decode(),'ciphertext_b64':base64.b64encode(cipher).decode()}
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
 if len(wire)!=env['plaintext_bytes'] or sha(wire)!=env['plaintext_sha256'] or sha(wire)!='49ffa4ffb439c96b3b1cb4cb47ab1c3d8513be849e1fa9890a6a75ca5523653f':raise RuntimeError('PACKAGE_PIN')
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

ENVELOPE={'schema': 'nox.aci.confidential-transport.v1', 'context': 'NOX_V88_METHOD_EVIDENCE_FIX_20261221', 'recipient_public_sha256': '9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c', 'plaintext_sha256': '49ffa4ffb439c96b3b1cb4cb47ab1c3d8513be849e1fa9890a6a75ca5523653f', 'plaintext_bytes': 5291, 'encrypted_key_b64': 'jWfzrFDpIBog5TeaJ/dj4lopzUkrw6w/EsYLns5y+buxsfW8nep1dhQssfiszlmApuVhGQa9DNbKDAdb5MEtQ/2yhX0Z1Pu0ee1EKX5Uovrf/8wjG7IeUHk74+5Arw/YsRkJearUWUyfQDpwlR9ARJU/jLYhn/0xs4buzGk3VKcBIdlIZhPnqnIE7W5smQ9xT0oKjodkGMRKZQ8/SpnAAyrWbCKMcdmwqQ6LErTTS92LqJu7bc45+qTps+lHcwMgH4xVAu1HVWC8h9K64RHsGN3rpf8hqjosgwaT/LMDVB9VNv1RCACBERZ06sVkC6dyrUaAadORzeHYdTCeqcaaWXcUIz5uY2HiAJ7+ZRe7Vuqq+FSivB4M5ma7PmeFujBeBdPcfhUoNSD5+7sONTvth/qE9BKybNfTHLldJvsVUePTIBuRnjgnNINbgxuKnh37VyYvZ7PmuOxkLcxjdr6Bu0EmAdHHfK2XibVYvo30zOR1zGSfMaPk88fyCuVDZ3MZ', 'ciphertext_b64': 'I4BKJnlzhPoY978Stb/FZ0bZVr8Pw15lC3pqllL/24EvU8cF3PXWBQqGJ91vFZw69ffLJDsvK+KJzxcIQpaNia3oP43Xboi2KcanejmIiM/CgAYIskRlUktD0vxYHrfPn2PL5ui7FhHCDrUeJWusXg+k//zfyROMQqWC+0O+L4TnZiAu/B1gLuF39rrCSYN/xUS0MMABJEVhx4HtnQNVpfzX5bAD8Ls4OO4VHYGiys5akeAS0jUQcFgyjgA3SF1FIakQnUn/sBPYgp8E4zZ71vM6mn6PDkYWnY6DNYNJoFkmA3EBlb3E68G9LQGxfXpLxonPV+KylT7PNi5pZLKgEg852d3yxbCQDo93vhvv+5BhdghlJEILdE5tm41betgYAt10e+OIi0yChqr65ZOALPajPkb2J/8E+MolYgiTXHYLTvqLi/kUthAahhC8TmbXKUuYX0uZ4HLTIFQpvTuSHa9FDQj+I8DZQkal45h6VLWxBtyBhkAcJ2pgV8CXmc0sGktshVDZ2hK5V2BgJCVjdU+8VSwzvNBctLIkfehGtW80V9aXw60aqoAsxzZxhDBmvtnXGyoGenFdipKul9gS8f/3kVUmBUaFxpf3t3sulBu0zJtF7PNzAbbWklmyDoL4NAr8UCgOVU2BjCxSp3PeeTEIIt+FzTvwGvNzAk2I+s/GQHLcXYfKCkkTJXE1crFZsJITiMAQ6jzvqqA+v0KDzAwp3edf/NQT5pBPWiIQY5s+2w5qW+9861du0INOmT1LmRX8GK4Yv+Z1dgUs3NCZYgksfJIqvwPxd0ViPpK7H89Nd0p3EEFGB/R4xxlA6XlBeMw+5TjRGXEYHl7WD4tL5F4fSD0DYFGJopMvqH7XDwuAlOLIjGLzyM4qKh5w07MuwjcqN2kNCd/eR0PjqXg0L2k6tCoD+mAt4szySqxiBGmHAoegSfJxZF1iOQ7p6vFXRxhD4JJYxu+Ec7m1672dX886iz3EuU4fBHoGrR5EEIEej9eQCCTVIE8zV5Obge3/9/QSxixOSDQGmgd1kt5aqr+YnIKDKhwXxuYsx+UvElb/SAB8jQSlQwU9R3OxvlxDonvVjwTaZZshVdfV1jvm+/EZ8P7jJlpai5Wjjrqke1NBhS1/Wx2DH/rVtdj50EbD3hUwXYz7hPIfn+JWPP8vZRXg8ohBcdj7lcz0AmhI9NzfjIVBJmZodBZQ8vCK+Ie27ZG8wvPSCHd7NV/VVSe8lqxmeRaFIcG8AMOmLknPmhy4PNBjmi/MBKLLyOxoqCqJORlGZfpimi9zTwlxhKy7oSysm959KAjCoTl+6VySK0UKnl5oUb1aeZNzYdHZVCoxc39ti6Q4lV876G8qgawCQdyD1rkZmHEjsUFu3TmpxdZY7f2GnqJY0rPGTX982djsD9XGtG8QHnAa80dDfg9OdiC2vumWgEUjvGqXnCCrWbvSo5bZY8I2B43GAEgK0R+cxQu7YYxhROTNFRCLDCeDqfXTmK71q2USFKF4ZyfvqFSoOiPbzeQqzFbCZlE+ji4YSgWlf7nfNUlOkA72SYJoMGaq86db5lRDi7qtA73XNtABZhCAbBQA+bkH2NC73VFksSQ+Q94N0JSz9nSOrU/cUagySYzvs9Y0h+kXyo2pD2NwF8S4Byb99+y4H9DhSXbAO9EasC0Z7Ml1UsNnbnstOEgOLcFtxrk+NHEtNjVFclfkJYV0mPJ1gXS8+G9B/fiHTTInrM/zvUsugdcWGhbD/TkCDllt+17HKi2v+les4mWb3ivthCFunEQsJZ+AsGtqkWJ0sGBTCkiuKykgelepzQXAk35OIKTWR/UnV7mIlgEixX3fvgetA693xcGr6CPr5a2VD65WpXma1XgzP7i8vW+Qpa1PCSjdlx8FUX09sa6PkC09Nypk+z8j/H2lqX5YXr/sRxcqyQ1U3dsC5AmCMzfKewztdu4hzx57YWoz75Cug0VZNJ2I8GL6/2aK7qAffXTQxYUQ/GfqT4q9tGD2jocZOcEF2B60oXcXKcH5aDKF0WOgApbzsnx4qstujLcDpZcsDm48s19zNZsBH1vomgVYwF4T54ybECE6uh9Yop5Ai6MpkXpVdkAWD0sbSPUb5UGfCgCNO+snLkM73MLRu9nacTKEjjHt1Ky46mBdtRiIKJaw8jdDzNqb7uEx2XnFC2F7VB4lqHQcvx3JkNIwg87Vgjx42uYzGeYbIy4n/pBMITegez5bJHr9Dh2sSXoLgJXIoHe2aPJY4hNGRuc86qtFi54Y7rhAnSs3CbSyX8QZpclW8oAo/MWP2xKv3NTI8AOSJ7u8936wQf6md5g4rgo76K5I+nEgYoDYIzK48b+oFn0C2kn5hq6nhvg37/d4H6RC84qj1WOyj+at7xswyTaKvQ2XvWFQHno+uR1gXwpIhJeFwSnymgbMX3LxO0WavBJmnpLmPOvX7q+v8T2PC1WW/I9r3YRtpSMiPv0YWKdLq06RxBz7hjXf6iluNlrvpXOWO6T3R9haAeSiN6O/0hHHMtjPFkXhL/L6K3k66vzh95TmadgcqF5LCzAB9suYES05BmB8qD7XQBXCH0c0RlcWEQTwmyXbBy6RZeKE65UJQiQ3DQPFbFAOj1rRAUv3bzeOnPzQGTwSipy+PPCmy2C43c7Sp3XbsyWsi0O/ON+0rozHgVE1o5r1QAaZ0dZCQxnwk8AZRYrcYsrH/JfLyF5U+B7HzYfpP13B9QJZ4R4t/beYBnOeYgt+WlPtbV+q87z9rY6A05QpuUnrGQ8hz4Qeb5qpPAiJabv/rPJJxnbY1mvAX9k8/lm4AbN4UTwBf4W9huobiHTa6PC3wNYMTiuAwpBy9zIaE7AHinaJR/fcfHwlhF3rAGMlXQEjgIBvIOPXom4mBcVVTpo5QiLv16TEciox0hQN2p7iFZefwEkBmh6vUzuKwldq5aMCMmHG7c8wYsquMb5BjOGHPcKMDJyOVZcwIc5IAFd7K6B/8lQSK4YHIfT+ra2GxfQV06Y1N2PsyhLEJ2uTwOmsptgxBpoPBH6FgGjv0n/cjZolGgILrwXcb0PFM8ReBWuEzdkS6eIzaIMDBeLf8s2TxA6AXkowbIyhxuRyd1GPSBuF6gLwwCOPsaklLW16E7ZrdDshQw5sMqSqdgJUne2v5S654CF3dzwfB1pVzOQtV/9cZf/Z3MbXSQf9NPrN+n5vtQuFapzLXQWWfICfx3XcBgb+ZNCtNmxaiaPqsEdxqB8FzfxHhtrHReVkucO0783ogZntPFQGAN3beNHiti2Zda8LrEUg7gDWflCLdSPWMrGYHTf7t6GsAHIA6sBiGIHcvbD1X4HrkQygcTUmhATVMusz3oYv6bkjwrMrcuVfQ7fLUQwlvx1709GOYLGxWRMnangzd97qbKJNV705UWLLJH+KTDRcquvzpuvQcYtCBVvvGv8lYXw+Pp5VzyaPlsvjcHyp4PfRwnXUwiW4rJEDk0Hle9UZgUeiTnia6gT/Bk0cp7dTOYrdU/DvMg/aRgYmrHa9MBD8n444M97fxPJ9hCcnWf6LeuCyZEOei59y4hkk/Qyq/nX2zwzKQlWlgyz5/0Bx3q4vWVQ6TXJ7EtHCXj1mpAldlAQ86DyYzOh4CSiXsjsxdxurGW04lJvtKgvrdD1yNm9Rt0U+KtN6heMmltZP3Vp4rMjnpRjT+jH4Sf/XknwbK1WleKnzt07hRalg3987Hij/IpBXL4BXEOcmsMj61VJMqMQkHo66Jw6b7RdVk8bGQ397hCFnZymbnW3NXA3RC+BOWnLaeqfQKwEO7vXYwLXjKf80N6LjMWNnVKRRPbdLpG+DxSSqxVvfHJzAjE+qlPpcuxaVaGa+50zr9Wjhp+/rRKHRqvTTShvBGCTTEZAx4CNX2S/Wkmj3kgHz78hovbfdBc7gKl5hkmy2o5+LFnIfS0lgAJAgSridxFm3DdoB9+KaVwrIqGts2fKezq01cesP/CtQpVHQE+4/6J5zH0tsJVo3LU7GtYGPYsU7FAes0eOu0Dvf8IZjlWyE8Fj+WFaSw1MIZu9OyxtQKiC8+swijc4+DkB8rGYEdDjYLg0IFGTLgSO8MPwADG7SIKBSqbc8rMEoxVnGU/FTEN2YHBpUwlPJfqMozDfxuNpSPTgS9YjPQfC//VSb6DnBrR1xnX+xofxcL2vlOML5+5uqKnzeBA7lH4o5pnBl9rOOExbwTh4jmMTjdr5HmI8J7LVmXIJeRYmBlerfyNxb7DhvLta6S85yp/S2LDQddbYLth2vnCPq2VdJXqRDus2X0RdSKkmIKts3Fy9kyOTMtzjLm5sfzkWtus2HcEY8+2LdoPiEvNDbZF7vLgYI3IOImhpr0NdvaXdGA0LeUWUxRUhJADZdhi7zbm3OHsew+GX7vQhwa4v0lwgq96UtZIuQkVIF8SwhWUJOndWrtqkrjB/2uhEwsI6eL8s7fPzA0i9Sh3QEmpJXiFV+tj4XnHrE/GZdhQimCdJl9PQoOtUHrcohVJuyPsrmKMfzuVGDP1BwgBZ1GuQReEgkNO4vfQm8vO+S6WU0bH3yxmeGoVrINqkZZiBM7lScYk4+NuSsX0+J5P5ob3qIvlvpj/Rdw+dkB7uPrs6tOFPi+Y9KRRjBb/PrsJOHDngeU8SLEeKjni4bQLH9mIxTegEkYUMwURJAk1NRHyBB2hqa+W14gLQegh5BRkbZ46zy28sM5BdanuyA2ciWyXSseezbSOje3XlUIcNbYWW8KcJ/XuHMrFqTE/iXXHMJecCDZnZ/1RaAnhXE4CUCTy+Pa2FYjBuOJBK1JX8Mjns/HtabqWae1S33DvhZg41hCY+YyxiuNKA1lyJweS6KXJhurEu9xpz/U4ZRU55gVr6+WfzxFt5yEbt0CygWorsmFw24x8VNJxtS8yp+Qp1DWwraceoDC7F06aLXJUZFYu8DRnoYvYSn354Ta0vCnNZwr2WL06UCo6RrlOPvRJYkDP5Nog4j9yOHafZdS6JpE3CiKA0VD6Q1ROsEZ7Uxn+KENbWm/pV9GUkP38NgAZHH+iQ/GOfPg4To8hDSM6oOL8LUe/mn/TzQMNDTHolXlbMSpqVlfKWJS3hLhoNVe4l3sm00ANJDQj1bcLdEdj7OwmmPUyzrqATCXufGZtLa5HFeKjgqMIPK+JrnFQadxp5U2tohlDOCUEYaLK+F+m5bfgBe5obCwo7PaKOu6VQH0dj+mABCXMPQCPHXLhW6EaD7uHgYXtKsLPBwox0V3RFSfHlIPttTLYtS3utGAnQO5oL4sb0OyM8RK+4A1Q8YCfl2/bkuhIpPs58W70phcyD8xvFQmTl/yL+Q4EmEqBTlcpP59cGFyqJjDZXthNYexsRdbpP56I/aboijPUZEe6RGXg9xZ0lXgzMGrmcJfiRRB2uFzADcbuiXaP6X/kBUKKZAeqgIC34TpHRyNrEnvW3vZGwGeYUuwc+XA8HqpIB2GRfJn/z+CtD+WjRnIDajEG7G5BDuSPlWzq4aQey0GHRMVRW8uFU3AV9Jtl8w7bRU/Orxpq87q9e0dTVPh2RzTSVeE7q1VGDFl3RW7lmAfz/fMh3TGqR4XAldfOVNnizgvEzK4QB1HGneqHThaTuWnM3hgPKcxiohDdHhajf9817FgO6asdvzkHzAEBngUV6rRK5fAwFjERMrOZYxtOdAmAGoBhjTrVeRvJW8leihTWhJQoDcwibfykL99js4nF1gAv/hMVmgbsg84YrUEXlsmpjQcRkZ3qOc+ZBa3xrPwR0SwbFckD3qRIXP9KS6wY8Vrm/Mp30yTOX8f4Fkhwra2P2UCfACDB902WXsWoTEhH5+dYXbj9V8ev6RdGei2Uc6onF4jCnx3TEmUN6plFGYa737gH/KIguHvyXVhtMDJziQDH3+70mr1Tq/3Iaj1atJOTyyvG0sNjlK72IecdIODeen9tjOg5dh+1GbmTua09ivKJlXtJ88Ti1hPfQFOO3TSsW5Ew+P4IZx7/7/de24kLOCZ9W9cyyENRPCfjKZed7nkWxpXFM78OgPP3zI9/UvZyJD7pJ7ReJv8tbAfQ4ZQ570FhK51thsyjG2ayggyWQTKZBUpptXhHEdcE9sM091DHoKkOHFcIwEjPkgezrFrqXIRFMenyXrJUAeWvTNWrk1nv7Xcf3dbl/Ht9zqr1FSAvYIRfGCdb6cZ+xYLyfKe48i2fSLMqgZa1+glVragmuVPw9zsK6qXLjHUZF1+8aXOpe5WH1FDzVf/BUPW1lc+UQgIwgZiMYFefs5OeaE+YsZzXeHO7T13LXYhRNiVL9u1kQLkYgUPZnlGHrICZEUdrGGBTXdYqXHLSgMjaE3CU6Z0Q/jAEcnJRvt4ddotZNeJgbjrTWmQbIk6i4OovFvDLdzD7T/4+rHbSqTJ1ZEcWL/h7DFV7BmTgYakci4NpvT4xjtMuO/fE9xgVHydc5YCoeGJzm22QszPDZuqwXmG1+8d1okHHO2n8xfm1/rsN1TWeoLEYkDx45DxQhYpAVgGtLntZikwIh8cF/jjrbOO7fguEUIJ6Uuj8TCUqji820b8qYaXYMUsWiGIJD8itHrbwROT2bY19BadVxuYY1RTK5vF6SQ6gGPzhGlB0uP+yZdPL8n6P2BQxvJRKm+DX2B5rwISpGF+sw8/ofVc6VRbOwxfHy5U8iFFIXrg+KV0Y99yA+i8ZD7ZIOrK3rWcNZRTYN7j42dGZ2JgqeUPmCgqPSQQ9TEwDWQopNTr36Bkz+zAQngGejGZIoRgPnXidU2g/up4UWfCDNLJt1w31NazlxZRnGk0+Q85Cs6aojBC5IfA1uEfelVbTR4rTXMNOmsnDlkuMerr14VMrF5Fu3SugfTd/MHfFAObbJgrV0xmR0AI2jiDKILS5K/qIl3BLxEaUYD0/T6JCNin9pIFz4GTto93qy+nSEk5f3GgMMF9CbARZ5Wx9daWbRQF3PKWjFXW9I2W+/E3xN/Gwb8HjKH9QoyIgqb/sqkHzN7oFP855f3g/O8XkkxOmjolCDYkD9DcCIh5ux6KV27H+Bg7F0HFZtL6Td9k3TpaYw0UE2a8mvCEQ==', 'hmac_sha256': '3d557ce39a6a11491f87a6aa5f3dca8d76acdb84796ef727221eddb2416eba5d'}
DEADLINE=1797855996
REQUEST_ID='v88-k1-method-correction-1797854196'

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
  changes.append((n.lineno-1,n.end_lineno,d['new_lines'],name));out['matched'].append(name)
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
