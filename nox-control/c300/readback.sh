#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B - <<'NOX_READBACK_PY'
"""Fixed confidential readback through existing C300; no service or source changes."""
import base64, datetime, hashlib, hmac, json, os, re, socket, stat, subprocess, time, zlib
from pathlib import Path

HOST = '196be165daab'
BOOT = 'be476d3b-8d66-42ec-ad1f-d5316694f7c5'
REQUEST_ID = 'nox-recovery-readback-20261214T170000Z-01'
CONTEXT = 'NOX_CHANNEL_REPLY_V1:' + REQUEST_ID
REPLY_PUBLIC = base64.b64decode('LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUFvejJONHhQUWpFOWorclllTHpuYgpSNWZyZmFRRjVPTXJmSzFWOXpVSHh0M3EwWWRQZUJRRFRBdkM5bitad2pPb3JzMmtwRW04dFR4UUo2N044aGcrCitvZEltTUFENmxTUEZCU1hrTFpKcVpSQ0cyenpkZEVybGRpMk5jVUo3c0E5RGJiRm40empERG5kcG1lenllQkUKM1k1QmdEc2dnQU8vN2NMV2FobEptOVkyTjJhdkEzeHZTQmVDVzdyZDc3Nmo4eGVxSGdHY0pRQk8rckd1enA2SwplTXJOS2NHWDBkU3F2TENJenVXTnVRY1BMSW5KOFdUZS9Ic3VFMng3eTlSbXl5ZElkWE5kd0Jvc1FEMGlBT1cvClV5Sm9aSk9QbXY2ajZNM0dPNEtJUXUrY0FnTCtWUmowZHBoSkJnMTFEZUptNFdjUi9MSEcwOHJzSjRjMEZDYkcKdW5yVW9qRE1iTVluSHdJd2EvbUtMZm5BQkFDM2lzbnpsQmFaaFlyMHFZcm81RUsyRE1mVnp2NzdvVXlWQytlOQp5Y0xIbFFJTkd0b0Q2bnVTdXk2ek80d2tWKzVoV3Nwa2R2cEJJTTdlYUg5ZkNEUkRvenFTbnJQLzF6WVdicjBCCmR5TGtTRnk5ZCs1S05SOUhadjVVQ3RlZFQxek9CWUFkUFV1cnZBVGVCeENWQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg==', validate=True)
REPLY_SHA = '843aa83192aedd5984cbcad2fa4f332d52b0d96a4df5afa47b07ed1272146e21'
SERVER_KEY = '/workspace/nox/state/ops/aci-transport-20261210/k1-private.pem'
SERVER_SHA = '9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c'
BYTE_SPECS = [('/workspace/nox/config/serving_profiles.v6.json', '2be8b3a5127dca30b6d9f1d234c71f443db355462d04ecbf6d7e524e38489c02'), ('/workspace/nox/config/swarm_capacity.v5.json', '22a5a11e3f321ab9c2d530f28118ce0f1fdd14a402c2d9f0995116c9513ad65d'), ('/workspace/nox/agent/nox_ops/serving_profiles_v6.py', None), ('/workspace/nox/agent/nox_ops/idlefeeding_support/recover.py', None), ('/workspace/nox/state/task_admin/serving_profile.v6.json', None), ('/workspace/nox/ops/web_services/run_web.py', '3327db79bf86e39df8a51950a50fb4d58530a4c4992dd35935c4f03edd0af17a'), ('/workspace/nox/ops/supervisor_t70/RESTORE.sh', '5e2d2839b7078e29cba93b6dcf89751e95e9478fd0f802db117b98ca00d6eeb5'), ('/workspace/nox/state/ops/idlefeeding07/runtime_resume43/code_backup/20261211T125421Z-314db7c4/nox_model_manager.conf', '91f0cbe14c5a639ebcde8922d5e1bdd31015c83f846a3b8c9933325ff9c4757b'), ('/workspace/nox/ops/web_chat_auth/nox_web_chat_url.conf', '95f0b37912aba29e6c847cb5196a531f6f41963a14b909df5e0f24e74127b52b'), ('/workspace/nox/state/ops/idlefeeding07/integration49/code_backup/20261212T165235Z-c65c36f6/body_supervisor.conf', 'f94a0e1b2c698dab2a3e897562a837549674a516cb99682d66a541c7c1ce507f'), ('/workspace/nox/ops/web_chat_auth/Caddyfile', None)]
META_PATHS = ['/workspace/nox/state/core/s03.db', '/workspace/nox/state/memory/nox_memory.sqlite', '/workspace/nox/state/core/s03_archive', '/workspace/nox/state/core/m10_owner_questions.json', '/workspace/nox/state/brain/channel_memory.json', '/opt/instance-tools/bin/caddy', '/workspace/nox/bin/cloudflared']
CONF_ROOTS = ['/workspace/nox/ops/supervisor_t70', '/workspace/nox/state/ops/idlefeeding07/integration49/code_backup', '/workspace/nox/state/ops/idlefeeding07/runtime_resume43/code_backup', '/workspace/nox/backups', '/workspace/nox/backup']
WEB_DIRECTORY = '/workspace/nox/ops/web_chat_auth'
DEADLINE = datetime.datetime.fromisoformat('2026-12-14T17:30:00+00:00').timestamp()
MAX_FILE, MAX_TOTAL = 512 * 1024, 2 * 1024 * 1024
REPORT = {'schema': 'nox.k1.closed_readback.v1', 'status': 'HOLD', 'request_id': REQUEST_ID,
          'identity': {}, 'native_mutation_attempted': False, 'workload_acceptance_verified': False}

class Hold(Exception): pass
def check(ok, code):
    if not ok: raise Hold(code)
def sha(raw): return hashlib.sha256(raw).hexdigest()
def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode()
def identity(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_nlink)
def describe(path, s):
    kind = 'regular' if stat.S_ISREG(s.st_mode) else 'directory' if stat.S_ISDIR(s.st_mode) else 'symlink' if stat.S_ISLNK(s.st_mode) else 'other'
    return {'path': path, 'status': 'OBSERVED', 'kind': kind, 'size': s.st_size, 'uid': s.st_uid,
            'gid': s.st_gid, 'mode': format(stat.S_IMODE(s.st_mode), '04o'), 'mtime_ns': s.st_mtime_ns,
            'device': s.st_dev, 'inode': s.st_ino, 'link_count': s.st_nlink}
def metadata(path):
    try: return describe(path, os.lstat(path))
    except FileNotFoundError: return {'path': path, 'status': 'ABSENT'}
    except OSError as exc: return {'path': path, 'status': 'UNAVAILABLE', 'error_type': type(exc).__name__}
def open_regular(path, limit, private=False):
    parts = Path(path).parts
    check(parts[0] == '/' and all(p not in ('.', '..') for p in parts), 'ABSOLUTE_PATH_REQUIRED')
    directory = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        for component in parts[1:-1]:
            child = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=directory)
            os.close(directory); directory = child
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=directory)
    finally: os.close(directory)
    try:
        info = os.fstat(fd)
        check(stat.S_ISREG(info.st_mode) and info.st_size <= limit, 'REGULAR_FILE_LIMIT')
        if private:
            check(info.st_uid == 0 and info.st_nlink == 1 and not stat.S_IMODE(info.st_mode) & 0o077, 'PRIVATE_KEY_METADATA')
        return fd, info
    except BaseException:
        os.close(fd); raise
def file_bytes(path, limit=MAX_FILE):
    fd, before = open_regular(path, limit)
    with os.fdopen(fd, 'rb') as stream:
        raw = stream.read(limit + 1)
        check(len(raw) == before.st_size and identity(before) == identity(os.fstat(stream.fileno())), 'FILE_CHANGED_DURING_READ')
    return raw, describe(path, before)
def openssl(arguments, data=None, descriptors=()):
    run = subprocess.run(['/usr/bin/openssl', *arguments], input=data, capture_output=True,
        pass_fds=descriptors, timeout=15, env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C'})
    check(run.returncode == 0, 'OPENSSL_OPERATION_FAILED')
    check(len(run.stdout) <= 2 * 1024 * 1024, 'OPENSSL_OUTPUT_LIMIT')
    return run.stdout
def derive_server_public():
    fd, before = open_regular(SERVER_KEY, 16384, private=True)
    try:
        public = openssl(['pkey', '-in', '/proc/self/fd/' + str(fd), '-pubout'], descriptors=(fd,))
        check(identity(before) == identity(os.fstat(fd)), 'SERVER_KEY_CHANGED')
    finally: os.close(fd)
    check(len(public) <= 4096 and sha(public) == SERVER_SHA, 'SERVER_PUBLIC_IDENTITY')
    return public.decode('ascii')
def encode_envelope(raw):
    # Compatible with the existing nox.aci.confidential-transport.v1 format.
    check(0 < len(raw) <= 640 * 1024 and sha(REPLY_PUBLIC) == REPLY_SHA, 'REPLY_INPUT_OR_RECIPIENT')
    aes, iv, mac = os.urandom(32), os.urandom(16), os.urandom(32)
    public_fd = os.memfd_create('nox-reply-public', flags=os.MFD_CLOEXEC)
    try:
        check(os.write(public_fd, REPLY_PUBLIC) == len(REPLY_PUBLIC), 'PUBLIC_KEY_MEMORY_WRITE')
        os.lseek(public_fd, 0, os.SEEK_SET)
        wrapped = openssl(['pkeyutl', '-encrypt', '-pubin', '-inkey', '/proc/self/fd/' + str(public_fd),
            '-pkeyopt', 'rsa_padding_mode:oaep', '-pkeyopt', 'rsa_oaep_md:sha256',
            '-pkeyopt', 'rsa_mgf1_md:sha256'], aes + iv + mac, (public_fd,))
    finally: os.close(public_fd)
    ciphertext = openssl(['enc', '-aes-256-cbc', '-e', '-nosalt', '-K', aes.hex(), '-iv', iv.hex()], raw)
    result = {'schema': 'nox.aci.confidential-transport.v1', 'context': CONTEXT,
        'recipient_public_sha256': REPLY_SHA, 'plaintext_sha256': sha(raw), 'plaintext_bytes': len(raw),
        'encrypted_key_b64': base64.b64encode(wrapped).decode('ascii'),
        'ciphertext_b64': base64.b64encode(ciphertext).decode('ascii')}
    result['hmac_sha256'] = hmac.new(mac, canonical(result), hashlib.sha256).hexdigest()
    return result
def directory_metadata(path):
    result = {'path': path, 'entries': [], 'truncated': False}
    try:
        check(stat.S_ISDIR(os.lstat(path).st_mode), 'DIRECTORY_TYPE')
        with os.scandir(path) as iterator:
            for entry in iterator:
                if len(result['entries']) >= 100:
                    result['truncated'] = True; break
                result['entries'].append(describe(entry.path, entry.stat(follow_symlinks=False)))
    except Exception as exc: result['error_type'] = type(exc).__name__
    return result
def conf_metadata():
    found, pending, entries = [], [(path, 0) for path in CONF_ROOTS], 0
    stop = time.monotonic() + 5
    skipped = {'proofs', 'packages', 'node_modules', '.git', '__pycache__', 'models', 'venv'}
    while pending and entries < 6000 and len(found) < 256 and time.monotonic() < stop:
        directory, depth = pending.pop(0)
        try:
            if not stat.S_ISDIR(os.lstat(directory).st_mode): continue
            with os.scandir(directory) as iterator:
                for entry in iterator:
                    entries += 1
                    if entries >= 6000 or len(found) >= 256 or time.monotonic() >= stop: break
                    info = entry.stat(follow_symlinks=False)
                    if stat.S_ISDIR(info.st_mode) and depth < 5 and entry.name not in skipped:
                        pending.append((entry.path, depth + 1))
                    elif stat.S_ISREG(info.st_mode) and re.search(r'\.conf(?:[._-].*)?$', entry.name):
                        record = describe(entry.path, info)
                        try:
                            raw, _ = file_bytes(entry.path, 128 * 1024); record['sha256'] = sha(raw)
                        except Exception as exc: record['hash_error_type'] = type(exc).__name__
                        found.append(record)
        except OSError: continue
    return {'files': found, 'entries_seen': entries,
            'truncated': bool(pending) or entries >= 6000 or len(found) >= 256 or time.monotonic() >= stop}
def main():
    live = {'hostname': socket.gethostname(), 'uid': os.getuid(), 'euid': os.geteuid(),
            'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip()}
    REPORT['identity'] = live
    check(live['hostname'] == HOST and live['uid'] == live['euid'] == 0 and live['boot_id'] == BOOT, 'TARGET_BINDING')
    check(time.time() < DEADLINE, 'READBACK_EXPIRED')
    public = derive_server_public()
    records, total = [], 0
    for path, expected in BYTE_SPECS:
        try:
            raw, record = file_bytes(path, min(MAX_FILE, MAX_TOTAL - total))
            total += len(raw); check(total <= MAX_TOTAL, 'AGGREGATE_READ_LIMIT')
            record.update(sha256=sha(raw), expected_sha256=expected,
                          expected_hash_matches=None if expected is None else sha(raw) == expected,
                          content_b64=base64.b64encode(raw).decode('ascii'))
        except Exception as exc:
            record = {'path': path, 'status': 'UNAVAILABLE',
                      'error_type': str(exc) if isinstance(exc, Hold) else type(exc).__name__}
        records.append(record)
    detail = {'schema': 'nox.k1.closed_readback.detail.v1', 'request_id': REQUEST_ID,
        'observed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'identity': live,
        'files': records, 'server_public_pem': public, 'server_public_sha256': SERVER_SHA,
        'metadata_only': [metadata(path) for path in META_PATHS],
        'web_directory_metadata_only': directory_metadata(WEB_DIRECTORY),
        'conf_metadata_only': conf_metadata(), 'native_mutation_attempted': False}
    plain = canonical(detail); check(len(plain) <= 4 * 1024 * 1024, 'DETAIL_LIMIT')
    envelope = encode_envelope(zlib.compress(plain, 6))
    REPORT.update(status='ENCRYPTED_READBACK_READY', recipient_public_sha256=REPLY_SHA,
        file_count=len(records), readable_file_count=sum('content_b64' in record for record in records),
        envelope=envelope, envelope_sha256=sha(canonical(envelope)))
    check(len(canonical(REPORT)) <= 900 * 1024, 'PUBLIC_RECEIPT_LIMIT')

if __name__ == '__main__':
    try: main()
    except BaseException as exc:
        REPORT.pop('envelope', None); REPORT.pop('envelope_sha256', None)
        REPORT.update(status='HOLD', reason=str(exc) if isinstance(exc, Hold) else type(exc).__name__)
    print('NOX_K1_CLOSED_READBACK ' + canonical(REPORT).decode('ascii'), flush=True)
    raise SystemExit(0 if REPORT['status'] == 'ENCRYPTED_READBACK_READY' else 75)
NOX_READBACK_PY
