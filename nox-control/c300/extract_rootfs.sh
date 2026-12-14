#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B -c '"""Fixed historical-package data extraction; no archive code is executed or installed."""
import base64,datetime,hashlib,hmac,io,json,os,re,socket,stat,subprocess,sys,time,zipfile,zlib
from pathlib import Path,PurePosixPath
HOST='"'"'196be165daab'"'"'
BOOT='"'"'be476d3b-8d66-42ec-ad1f-d5316694f7c5'"'"'
REQUEST_ID='"'"'nox-rootfs-extract-20261214T180000Z-01'"'"'
CONTEXT='"'"'NOX_CHANNEL_REPLY_V1:'"'"'+REQUEST_ID
SERVER_KEY='"'"'/workspace/nox/state/ops/aci-transport-20261210/k1-private.pem'"'"'
SERVER_SHA='"'"'9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c'"'"'
REPLY_SHA='"'"'843aa83192aedd5984cbcad2fa4f332d52b0d96a4df5afa47b07ed1272146e21'"'"'
INPUT_SHA='"'"'8ba1dfacaf73b685c1cef8cb8feba6a5ede0246cc7a46e1286e08daa346573d2'"'"'
INPUT_BYTES=562639
INPUT_CONTEXT='"'"'nox-core-swarm-serial59-20261211'"'"'
PACKED_SHA='"'"'476a4ab009fc59b5b71f0230eed964f948f2efb27e51a85082c63447f58ba89f'"'"'
PACKED_BYTES=421265
MAX_FILE=512*1024
DEADLINE=datetime.datetime.fromisoformat('"'"'2026-12-14T18:30:00+00:00'"'"').timestamp()
REPORT={'"'"'schema'"'"':'"'"'nox.k1.rootfs_extract.v1'"'"','"'"'status'"'"':'"'"'HOLD'"'"','"'"'request_id'"'"':REQUEST_ID,'"'"'identity'"'"':{},
 '"'"'native_mutation_attempted'"'"':False,'"'"'workload_acceptance_verified'"'"':False,'"'"'archive_code_executed'"'"':False}
REPLY_PUBLIC=base64.b64decode('"'"'LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUFvejJONHhQUWpFOWorclllTHpuYgpSNWZyZmFRRjVPTXJmSzFWOXpVSHh0M3EwWWRQZUJRRFRBdkM5bitad2pPb3JzMmtwRW04dFR4UUo2N044aGcrCitvZEltTUFENmxTUEZCU1hrTFpKcVpSQ0cyenpkZEVybGRpMk5jVUo3c0E5RGJiRm40empERG5kcG1lenllQkUKM1k1QmdEc2dnQU8vN2NMV2FobEptOVkyTjJhdkEzeHZTQmVDVzdyZDc3Nmo4eGVxSGdHY0pRQk8rckd1enA2SwplTXJOS2NHWDBkU3F2TENJenVXTnVRY1BMSW5KOFdUZS9Ic3VFMng3eTlSbXl5ZElkWE5kd0Jvc1FEMGlBT1cvClV5Sm9aSk9QbXY2ajZNM0dPNEtJUXUrY0FnTCtWUmowZHBoSkJnMTFEZUptNFdjUi9MSEcwOHJzSjRjMEZDYkcKdW5yVW9qRE1iTVluSHdJd2EvbUtMZm5BQkFDM2lzbnpsQmFaaFlyMHFZcm81RUsyRE1mVnp2NzdvVXlWQytlOQp5Y0xIbFFJTkd0b0Q2bnVTdXk2ek80d2tWKzVoV3Nwa2R2cEJJTTdlYUg5ZkNEUkRvenFTbnJQLzF6WVdicjBCCmR5TGtTRnk5ZCs1S05SOUhadjVVQ3RlZFQxek9CWUFkUFV1cnZBVGVCeENWQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg=='"'"',validate=True)
TARGET_PINS={'"'"'/opt/nox-kombank-intake-v10e/scoped-megaprint-05/codec.py'"'"': '"'"'00eafd1fd1b6ce95bd2d65276143bddd9bf88476fcff61514c09b5b5c8f49a3b'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-megaprint-05/owner_acceptance.py'"'"': '"'"'239167205e0d7a80154e655f33e60d2f55dae634fb90329b2ff71dac53e88c92'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-megaprint-05/plan.json'"'"': '"'"'d458298993c8f6ad75691065a20927476f52fb51bc1e90a8f2f4c9996d1ec1f3'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-megaprint-05/planner.py'"'"': '"'"'d0e4ecc1c85b5922732a33e1073dad80286bb0a393f42f26a0ad3cf72e0bfe0d'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-megaprint-05/policy.json'"'"': '"'"'cfd9da107c564e22763b2efb7f56f29b28f39ef644846251d4afe9c1a495c02f'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-megaprint-05/registry.hex'"'"': '"'"'b06ed1668c2349269820fe7d12f8f19df23a9706e3d02e67344028f6bdedeaef'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-megaprint-05/scoped_acceptance_v1.py'"'"': '"'"'147dc2080c3236469cffc2f2dda28ee442c2e58b7484ab6791bcf6a100f4bb97'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-web6-v1/activation.json'"'"': '"'"'3edfd2fa074841d005ce1a62b1f5df285630fc59624817906501ff46bda33eb8'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-web6-v1/owner_acceptance.py'"'"': '"'"'30846d1a8c0acce02bb7067cd25c00c764e8d84d21726632185d0335ed947a37'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-web6-v1/plan.json'"'"': '"'"'83d2db7f01482a6fc1c2be6e14753cf54e94189fff294e79eb54449efeb8062a'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-web6-v1/policy.json'"'"': '"'"'99d2464438773226eb269578b61b78be2cbea9373202c3a82557f150f242581f'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-web6-v1/scoped_acceptance_v1.py'"'"': '"'"'6d1c5c19d906ed1e2a6167ff349dd36bf2338158fc34c26584ee93578b2fea34'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-proc24-v1/activation.json'"'"': '"'"'3c05b1450b3ad50cace4c4e1b7326613fd681ff8ddf472039a2f733f40068336'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-proc24-v1/owner_acceptance.py'"'"': '"'"'750620a51729c8b5f5a89cac4e18507c72d6dad9ca3447e560e6abc75221db3d'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-proc24-v1/plan.json'"'"': '"'"'af7b588f1332c65e2c128cb9abb496a05068e46935e5faf921da2ca0ae91ece3'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-proc24-v1/policy.json'"'"': '"'"'261f2c4e4add7525f6393ac380e6c509f30465d26729e66235f07ab24046c492'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-proc24-v1/scoped_acceptance_v1.py'"'"': '"'"'ff1ddaf4a6138989099d8b897ecbf6339ce4923fb3def1e0e3a50528a5746797'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-proc70-v1/activation.json'"'"': '"'"'f35e67c23528ef3b9a1bb1812f2561614370b8c7f13db8022c6568e8071bfca9'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-proc70-v1/owner_acceptance.py'"'"': '"'"'21519b68ce899ae7f699cf80e3613dd2448a7a4757c17597e2a93bc3be471373'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-proc70-v1/plan.json'"'"': '"'"'17779571240b2b571b24fc753322cebd93df03254bbe470a8bfb5cf06ba8d499'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-proc70-v1/policy.json'"'"': '"'"'655572dc9d5a5d65ae711112c49dc41321458f694c5808da7662aa7888a8e53e'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-proc70-v1/scoped_acceptance_v1.py'"'"': '"'"'e8d72299b0c4905482f55c1ed40db6abb4351497d130d74d8403f0feecbf48a9'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-plink24-v1/activation.json'"'"': '"'"'80447e1e3fa403f739ac4c0895864dba3efd1e70b1020d63c4caa134d0b7f3f2'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-plink24-v1/owner_acceptance.py'"'"': '"'"'386b8a1c7d11be11c963e49136ec61d6383f02188ddc209c76cff1c97b0d3035'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-plink24-v1/plan.json'"'"': '"'"'7ce216950cb5c6a7be546a503f01897d2e861603ef6cac21aa8c4116ad723d5f'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-plink24-v1/policy.json'"'"': '"'"'92ac3a32a8fa47cc9744144e1d0417b04e98ede8421889f0c712c97b4f37433c'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-plink24-v1/scoped_acceptance_v1.py'"'"': '"'"'5c887fcbae05921f6a124d78f07ac959df83eceff59b4891ed408efa01fec502'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-v86-v1/activation.json'"'"': '"'"'54d4c73ae7990d891937c4ecb0ed9e38229eb2d3dd4b6fe4dc67cf3824fab56f'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-v86-v1/owner_acceptance.py'"'"': '"'"'af30426aa89716121b3aa8af76cd0b16487962f68090dafd96e976287d12c903'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-v86-v1/plan.json'"'"': '"'"'e88de362cf794f0ac184402ae43e87916ef407a7df5ce68b1fd006337fe39175'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-v86-v1/policy.json'"'"': '"'"'20885908375cd685c87b461e315c1d5a92e4e5c12935c265dbbddee9ab0345e4'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-v86-v1/scoped_acceptance_v1.py'"'"': '"'"'c58e3170ef10c6d0e3780541664370aed56077335f2c337f5885eb6b7e869a15'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-load22-v1/activation.json'"'"': '"'"'b8a56a4e9bb61a5f8609059a9311fb470e140a8ee531c379d3aebde68b718a5c'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-load22-v1/owner_acceptance.py'"'"': '"'"'6292def4e829514df5fe754e38c68c789370a48d3de29ef08bb9a3cd06786ba8'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-load22-v1/plan.json'"'"': '"'"'e7fa52f816d30e157a8bc5d1ac723b752946c24e58c495a13d2d21810cca7f06'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-load22-v1/policy.json'"'"': '"'"'898e289edb568610896f834ed3cb0f32d037b4ad60bb8f2aedae255c08ffc31f'"'"', '"'"'/opt/nox-kombank-intake-v10e/scoped-load22-v1/scoped_acceptance_v1.py'"'"': '"'"'cc5afff0056ee146c421e8d145fac5966bcdf6848fddcdd7c81b7d9cd86afea0'"'"'}
META_PATHS=('"'"'/workspace/nox/state/nox_unique_backup_disk/current.tar.gz.age'"'"','"'"'/workspace/nox/control_reports/NOX_V138_UNIQUE_PC_DISK_BACKUP.json'"'"','"'"'/workspace/nox/state/nox_pc_backup_v138.json'"'"')
TECHNICAL_MANIFESTS=('"'"'/workspace/nox/state/ops/nox200-kombank-stage.eo1o1LPo/manifest.json'"'"','"'"'/workspace/nox/state/ops/nox200-kombank-stage-v2.LOoge0qK/manifest.json'"'"')
TECHNICAL_MANIFEST_SHA='"'"'cc480370d4f1a2474f51b9deb0a3a3d01b17758295675865059ce756c62543f2'"'"'
class Hold(Exception): pass
def check(ok, code):
    if not ok: raise Hold(code)
def sha(raw): return hashlib.sha256(raw).hexdigest()
def canonical(value):
    return json.dumps(value, sort_keys=True, separators=('"'"','"'"', '"'"':'"'"'), ensure_ascii=True, allow_nan=False).encode()
def identity(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_nlink)
def describe(path, s):
    kind = '"'"'regular'"'"' if stat.S_ISREG(s.st_mode) else '"'"'directory'"'"' if stat.S_ISDIR(s.st_mode) else '"'"'symlink'"'"' if stat.S_ISLNK(s.st_mode) else '"'"'other'"'"'
    return {'"'"'path'"'"': path, '"'"'status'"'"': '"'"'OBSERVED'"'"', '"'"'kind'"'"': kind, '"'"'size'"'"': s.st_size, '"'"'uid'"'"': s.st_uid,
            '"'"'gid'"'"': s.st_gid, '"'"'mode'"'"': format(stat.S_IMODE(s.st_mode), '"'"'04o'"'"'), '"'"'mtime_ns'"'"': s.st_mtime_ns,
            '"'"'device'"'"': s.st_dev, '"'"'inode'"'"': s.st_ino, '"'"'link_count'"'"': s.st_nlink}
def metadata(path):
    try: return describe(path, os.lstat(path))
    except FileNotFoundError: return {'"'"'path'"'"': path, '"'"'status'"'"': '"'"'ABSENT'"'"'}
    except OSError as exc: return {'"'"'path'"'"': path, '"'"'status'"'"': '"'"'UNAVAILABLE'"'"', '"'"'error_type'"'"': type(exc).__name__}
def open_regular(path, limit, private=False):
    parts = Path(path).parts
    check(parts[0] == '"'"'/'"'"' and all(p not in ('"'"'.'"'"', '"'"'..'"'"') for p in parts), '"'"'ABSOLUTE_PATH_REQUIRED'"'"')
    directory = os.open('"'"'/'"'"', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        for component in parts[1:-1]:
            child = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=directory)
            os.close(directory); directory = child
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=directory)
    finally: os.close(directory)
    try:
        info = os.fstat(fd)
        check(stat.S_ISREG(info.st_mode) and info.st_size <= limit, '"'"'REGULAR_FILE_LIMIT'"'"')
        if private:
            check(info.st_uid == 0 and info.st_nlink == 1 and not stat.S_IMODE(info.st_mode) & 0o077, '"'"'PRIVATE_KEY_METADATA'"'"')
        return fd, info
    except BaseException:
        os.close(fd); raise
def file_bytes(path, limit=MAX_FILE):
    fd, before = open_regular(path, limit)
    with os.fdopen(fd, '"'"'rb'"'"') as stream:
        raw = stream.read(limit + 1)
        check(len(raw) == before.st_size and identity(before) == identity(os.fstat(stream.fileno())), '"'"'FILE_CHANGED_DURING_READ'"'"')
    return raw, describe(path, before)
def openssl(arguments, data=None, descriptors=()):
    run = subprocess.run(['"'"'/usr/bin/openssl'"'"', *arguments], input=data, capture_output=True,
        pass_fds=descriptors, timeout=15, env={'"'"'PATH'"'"': '"'"'/usr/bin:/bin'"'"', '"'"'LANG'"'"': '"'"'C'"'"', '"'"'LC_ALL'"'"': '"'"'C'"'"'})
    check(run.returncode == 0, '"'"'OPENSSL_OPERATION_FAILED'"'"')
    check(len(run.stdout) <= 2 * 1024 * 1024, '"'"'OPENSSL_OUTPUT_LIMIT'"'"')
    return run.stdout
def derive_server_public():
    fd, before = open_regular(SERVER_KEY, 16384, private=True)
    try:
        public = openssl(['"'"'pkey'"'"', '"'"'-in'"'"', '"'"'/proc/self/fd/'"'"' + str(fd), '"'"'-pubout'"'"'], descriptors=(fd,))
        check(identity(before) == identity(os.fstat(fd)), '"'"'SERVER_KEY_CHANGED'"'"')
    finally: os.close(fd)
    check(len(public) <= 4096 and sha(public) == SERVER_SHA, '"'"'SERVER_PUBLIC_IDENTITY'"'"')
    return public.decode('"'"'ascii'"'"')
def encode_envelope(raw):
    # Compatible with the existing nox.aci.confidential-transport.v1 format.
    check(0 < len(raw) <= 640 * 1024 and sha(REPLY_PUBLIC) == REPLY_SHA, '"'"'REPLY_INPUT_OR_RECIPIENT'"'"')
    aes, iv, mac = os.urandom(32), os.urandom(16), os.urandom(32)
    public_fd = os.memfd_create('"'"'nox-reply-public'"'"', flags=os.MFD_CLOEXEC)
    try:
        check(os.write(public_fd, REPLY_PUBLIC) == len(REPLY_PUBLIC), '"'"'PUBLIC_KEY_MEMORY_WRITE'"'"')
        os.lseek(public_fd, 0, os.SEEK_SET)
        wrapped = openssl(['"'"'pkeyutl'"'"', '"'"'-encrypt'"'"', '"'"'-pubin'"'"', '"'"'-inkey'"'"', '"'"'/proc/self/fd/'"'"' + str(public_fd),
            '"'"'-pkeyopt'"'"', '"'"'rsa_padding_mode:oaep'"'"', '"'"'-pkeyopt'"'"', '"'"'rsa_oaep_md:sha256'"'"',
            '"'"'-pkeyopt'"'"', '"'"'rsa_mgf1_md:sha256'"'"'], aes + iv + mac, (public_fd,))
    finally: os.close(public_fd)
    ciphertext = openssl(['"'"'enc'"'"', '"'"'-aes-256-cbc'"'"', '"'"'-e'"'"', '"'"'-nosalt'"'"', '"'"'-K'"'"', aes.hex(), '"'"'-iv'"'"', iv.hex()], raw)
    result = {'"'"'schema'"'"': '"'"'nox.aci.confidential-transport.v1'"'"', '"'"'context'"'"': CONTEXT,
        '"'"'recipient_public_sha256'"'"': REPLY_SHA, '"'"'plaintext_sha256'"'"': sha(raw), '"'"'plaintext_bytes'"'"': len(raw),
        '"'"'encrypted_key_b64'"'"': base64.b64encode(wrapped).decode('"'"'ascii'"'"'),
        '"'"'ciphertext_b64'"'"': base64.b64encode(ciphertext).decode('"'"'ascii'"'"')}
    result['"'"'hmac_sha256'"'"'] = hmac.new(mac, canonical(result), hashlib.sha256).hexdigest()
    return result

def parse(raw):
    def pairs(items):
        value=dict(items);check(len(value)==len(items),'"'"'DUPLICATE_JSON_KEYS'"'"');return value
    return json.loads(raw,object_pairs_hook=pairs)

def decrypt_package(raw):
    check(len(raw)==INPUT_BYTES and sha(raw)==INPUT_SHA,'"'"'HISTORICAL_CIPHERTEXT_PIN'"'"')
    envelope=parse(raw)
    fields={'"'"'schema'"'"','"'"'context'"'"','"'"'recipient_public_sha256'"'"','"'"'plaintext_sha256'"'"','"'"'plaintext_bytes'"'"',
            '"'"'encrypted_key_b64'"'"','"'"'ciphertext_b64'"'"','"'"'hmac_sha256'"'"'}
    check(type(envelope) is dict and set(envelope)==fields,'"'"'HISTORICAL_ENVELOPE_FIELDS'"'"')
    check(envelope['"'"'schema'"'"']=='"'"'nox.aci.confidential-transport.v1'"'"' and envelope['"'"'context'"'"']==INPUT_CONTEXT and
          envelope['"'"'recipient_public_sha256'"'"']==SERVER_SHA and envelope['"'"'plaintext_sha256'"'"']==PACKED_SHA and
          type(envelope['"'"'plaintext_bytes'"'"']) is int and envelope['"'"'plaintext_bytes'"'"']==PACKED_BYTES,'"'"'HISTORICAL_ENVELOPE_BINDING'"'"')
    wrapped=base64.b64decode(envelope['"'"'encrypted_key_b64'"'"'],validate=True)
    encrypted=base64.b64decode(envelope['"'"'ciphertext_b64'"'"'],validate=True)
    check(256<=len(wrapped)<=1024 and len(encrypted)<=PACKED_BYTES+16,'"'"'HISTORICAL_CIPHERTEXT_LIMIT'"'"')
    fd,before=open_regular(SERVER_KEY,16384,private=True)
    try:
        pub=openssl(['"'"'pkey'"'"','"'"'-in'"'"','"'"'/proc/self/fd/'"'"'+str(fd),'"'"'-pubout'"'"'],descriptors=(fd,))
        check(sha(pub)==SERVER_SHA,'"'"'SERVER_PUBLIC_IDENTITY'"'"');os.lseek(fd,0,os.SEEK_SET)
        keys=openssl(['"'"'pkeyutl'"'"','"'"'-decrypt'"'"','"'"'-inkey'"'"','"'"'/proc/self/fd/'"'"'+str(fd),'"'"'-pkeyopt'"'"','"'"'rsa_padding_mode:oaep'"'"',
              '"'"'-pkeyopt'"'"','"'"'rsa_oaep_md:sha256'"'"','"'"'-pkeyopt'"'"','"'"'rsa_mgf1_md:sha256'"'"'],wrapped,(fd,))
        check(identity(before)==identity(os.fstat(fd)),'"'"'SERVER_KEY_CHANGED'"'"')
    finally:os.close(fd)
    check(len(keys)==80,'"'"'HISTORICAL_KEY_LENGTH'"'"')
    signed={k:v for k,v in envelope.items() if k!='"'"'hmac_sha256'"'"'}
    tag=hmac.new(keys[48:],canonical(signed),hashlib.sha256).hexdigest()
    check(type(envelope['"'"'hmac_sha256'"'"']) is str and hmac.compare_digest(tag,envelope['"'"'hmac_sha256'"'"']),'"'"'HISTORICAL_AUTHENTICATION'"'"')
    packed=openssl(['"'"'enc'"'"','"'"'-aes-256-cbc'"'"','"'"'-d'"'"','"'"'-nosalt'"'"','"'"'-K'"'"',keys[:32].hex(),'"'"'-iv'"'"',keys[32:48].hex()],encrypted)
    check(len(packed)==PACKED_BYTES and sha(packed)==PACKED_SHA,'"'"'HISTORICAL_PACKED_PIN'"'"')
    dec=zlib.decompressobj();plain=dec.decompress(packed,32*1024*1024+1)
    check(len(plain)<=32*1024*1024 and dec.eof and not dec.unconsumed_tail and not dec.unused_data,'"'"'HISTORICAL_DECOMPRESSION_LIMIT'"'"')
    return plain

def load_entries(raw):
    entries={};total=0
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        check(1<=len(archive.infolist())<=256,'"'"'ARCHIVE_ENTRY_COUNT'"'"')
        for entry in archive.infolist():
            name=entry.filename;p=PurePosixPath(name)
            check(not p.is_absolute() and p.as_posix()==name and '"'"'..'"'"' not in p.parts and '"'"'\\'"'"' not in name and
                  '"'"'\x00'"'"' not in name and not entry.is_dir() and name not in entries,'"'"'ARCHIVE_PATH'"'"')
            total+=entry.file_size
            check(total<=32*1024*1024 and entry.file_size<=8*1024*1024 and not entry.flag_bits&1 and
                  stat.S_IFMT(entry.external_attr>>16) in (0,stat.S_IFREG),'"'"'ARCHIVE_SIZE_OR_TYPE'"'"')
            entries[name]=archive.read(entry)
    check('"'"'transport_manifest.json'"'"' in entries and '"'"'package_manifest.json'"'"' in entries,'"'"'ARCHIVE_MANIFEST_MISSING'"'"')
    manifest_raw=entries.pop('"'"'transport_manifest.json'"'"');manifest=parse(manifest_raw)
    check(type(manifest) is dict and type(manifest.get('"'"'files'"'"')) is list,'"'"'ARCHIVE_MANIFEST_SCHEMA'"'"')
    rows=manifest['"'"'files'"'"']
    check(all(type(r) is dict and type(r.get('"'"'path'"'"')) is str for r in rows),'"'"'ARCHIVE_MANIFEST_ROWS'"'"')
    names=[r['"'"'path'"'"'] for r in rows]
    check(len(set(names))==len(names) and set(names)==set(entries),'"'"'ARCHIVE_MANIFEST_SET'"'"')
    for r in rows:
        data=entries[r['"'"'path'"'"']]
        check(type(r.get('"'"'bytes'"'"')) is int and r['"'"'bytes'"'"']==len(data) and r.get('"'"'sha256'"'"')==sha(data),'"'"'ARCHIVE_ENTRY_PIN'"'"')
    return entries,sha(manifest_raw)

def main():
    live={'"'"'hostname'"'"':socket.gethostname(),'"'"'uid'"'"':os.getuid(),'"'"'euid'"'"':os.geteuid(),
          '"'"'boot_id'"'"':Path('"'"'/proc/sys/kernel/random/boot_id'"'"').read_text().strip()}
    REPORT['"'"'identity'"'"']=live
    check(live['"'"'hostname'"'"']==HOST and live['"'"'uid'"'"']==live['"'"'euid'"'"']==0 and live['"'"'boot_id'"'"']==BOOT,'"'"'TARGET_BINDING'"'"')
    check(time.time()<DEADLINE,'"'"'EXTRACTION_EXPIRED'"'"')
    raw=sys.stdin.buffer.read(INPUT_BYTES+1)
    entries,manifest_sha=load_entries(decrypt_package(raw))
    by_hash={}
    for name,data in entries.items():by_hash.setdefault(sha(data),[]).append(name)
    selected=[];missing=[]
    for target,expected in sorted(TARGET_PINS.items()):
        names=sorted(by_hash.get(expected,[]))
        if not names:missing.append({'"'"'target_path'"'"':target,'"'"'expected_sha256'"'"':expected});continue
        data=entries[names[0]]
        selected.append({'"'"'target_path'"'"':target,'"'"'archive_paths'"'"':names,'"'"'bytes'"'"':len(data),'"'"'sha256'"'"':sha(data),
                         '"'"'content_b64'"'"':base64.b64encode(data).decode('"'"'ascii'"'"')})
    technical=[]
    for path in TECHNICAL_MANIFESTS:
        try:
            data,row=file_bytes(path,6031)
            check(len(data)==6031 and sha(data)==TECHNICAL_MANIFEST_SHA,'"'"'TECHNICAL_MANIFEST_PIN'"'"')
            row.update(sha256=sha(data),content_b64=base64.b64encode(data).decode('"'"'ascii'"'"'))
        except Exception as exc:row={'"'"'path'"'"':path,'"'"'status'"'"':'"'"'UNAVAILABLE'"'"','"'"'error_type'"'"':str(exc) if isinstance(exc,Hold) else type(exc).__name__}
        technical.append(row)
    detail={'"'"'schema'"'"':'"'"'nox.k1.rootfs_extract.detail.v1'"'"','"'"'request_id'"'"':REQUEST_ID,'"'"'identity'"'"':live,
      '"'"'input_sha256'"'"':INPUT_SHA,'"'"'packed_sha256'"'"':PACKED_SHA,'"'"'transport_manifest_sha256'"'"':manifest_sha,
      '"'"'selected_files'"'"':selected,'"'"'missing_files'"'"':missing,
      '"'"'archive_entries'"'"':[{'"'"'path'"'"':n,'"'"'bytes'"'"':len(d),'"'"'sha256'"'"':sha(d)} for n,d in sorted(entries.items())],
      '"'"'metadata_only'"'"':[metadata(p) for p in META_PATHS],'"'"'technical_manifests'"'"':technical,
      '"'"'native_mutation_attempted'"'"':False,'"'"'archive_code_executed'"'"':False}
    plain=canonical(detail);check(len(plain)<=4*1024*1024,'"'"'EXTRACTION_DETAIL_LIMIT'"'"')
    envelope=encode_envelope(zlib.compress(plain,6))
    REPORT.update(status='"'"'ENCRYPTED_ROOTFS_EXTRACTION_READY'"'"',input_sha256=INPUT_SHA,
      packed_sha256=PACKED_SHA,target_count=len(TARGET_PINS),selected_count=len(selected),missing_count=len(missing),
      archive_entry_count=len(entries),recipient_public_sha256=REPLY_SHA,envelope=envelope,envelope_sha256=sha(canonical(envelope)))
    check(len(canonical(REPORT))<=900*1024,'"'"'EXTRACTION_PUBLIC_LIMIT'"'"')

if __name__=='"'"'__main__'"'"':
    try:main()
    except BaseException as exc:
        REPORT.pop('"'"'envelope'"'"',None);REPORT.pop('"'"'envelope_sha256'"'"',None)
        REPORT.update(status='"'"'HOLD'"'"',reason=str(exc) if isinstance(exc,Hold) else type(exc).__name__)
    print('"'"'NOX_K1_ROOTFS_EXTRACTION '"'"'+canonical(REPORT).decode('"'"'ascii'"'"'),flush=True)
    raise SystemExit(0 if REPORT['"'"'status'"'"']=='"'"'ENCRYPTED_ROOTFS_EXTRACTION_READY'"'"' else 75)
'
