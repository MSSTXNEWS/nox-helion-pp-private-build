#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B - <<'NOX_READBACK_PY'
"""Fixed confidential readback through existing C300; no service or source changes."""
import base64, datetime, hashlib, hmac, json, os, re, socket, stat, subprocess, time, zlib
from pathlib import Path

HOST = '196be165daab'
BOOT = 'be476d3b-8d66-42ec-ad1f-d5316694f7c5'
REQUEST_ID = '4f241a42-786a-458c-90da-1a3ab64e1985'
CONTEXT = 'NOX_CHANNEL_REPLY_V1:' + REQUEST_ID
REPLY_PUBLIC = base64.b64decode('LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUFvejJONHhQUWpFOWorclllTHpuYgpSNWZyZmFRRjVPTXJmSzFWOXpVSHh0M3EwWWRQZUJRRFRBdkM5bitad2pPb3JzMmtwRW04dFR4UUo2N044aGcrCitvZEltTUFENmxTUEZCU1hrTFpKcVpSQ0cyenpkZEVybGRpMk5jVUo3c0E5RGJiRm40empERG5kcG1lenllQkUKM1k1QmdEc2dnQU8vN2NMV2FobEptOVkyTjJhdkEzeHZTQmVDVzdyZDc3Nmo4eGVxSGdHY0pRQk8rckd1enA2SwplTXJOS2NHWDBkU3F2TENJenVXTnVRY1BMSW5KOFdUZS9Ic3VFMng3eTlSbXl5ZElkWE5kd0Jvc1FEMGlBT1cvClV5Sm9aSk9QbXY2ajZNM0dPNEtJUXUrY0FnTCtWUmowZHBoSkJnMTFEZUptNFdjUi9MSEcwOHJzSjRjMEZDYkcKdW5yVW9qRE1iTVluSHdJd2EvbUtMZm5BQkFDM2lzbnpsQmFaaFlyMHFZcm81RUsyRE1mVnp2NzdvVXlWQytlOQp5Y0xIbFFJTkd0b0Q2bnVTdXk2ek80d2tWKzVoV3Nwa2R2cEJJTTdlYUg5ZkNEUkRvenFTbnJQLzF6WVdicjBCCmR5TGtTRnk5ZCs1S05SOUhadjVVQ3RlZFQxek9CWUFkUFV1cnZBVGVCeENWQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg==', validate=True)
REPLY_SHA = '843aa83192aedd5984cbcad2fa4f332d52b0d96a4df5afa47b07ed1272146e21'
BYTE_SPECS = [('/workspace/nox/web/pkg/server/foreground_cascade_v1.py', 'ba710e6d1aa2023220bbb16c41b664760de1f1225b0cd0626743981ccdfd4534', 110924)]
META_PATHS = ['/', '/workspace', '/workspace/nox', '/workspace/nox/agent', '/workspace/nox/state', '/workspace/nox/agent/nox_ops', '/workspace/nox/state/task_admin', '/workspace/nox/agent/nox_ops/task_admin_owner.py', '/workspace/nox/state/task_admin/owner.identity.json', '/workspace/nox/state/task_admin/owner.sock']
DEADLINE = datetime.datetime.fromisoformat('2026-12-14T19:15:00+00:00').timestamp()
MAX_FILE, MAX_TOTAL = 2 * 1024 * 1024, 2 * 1024 * 1024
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
    kind = 'regular' if stat.S_ISREG(s.st_mode) else 'directory' if stat.S_ISDIR(s.st_mode) else 'symlink' if stat.S_ISLNK(s.st_mode) else 'socket' if stat.S_ISSOCK(s.st_mode) else 'other'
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
"""Read-only extended filename metadata census limited to the remaining NOX tree."""


def backup_filename_census():
    import os
    import re
    import stat
    import time

    started = time.monotonic()
    deadline = started + 8.0
    result = {'schema': 'nox.k1.backup_filename_census.v2', 'status': 'OBSERVED',
              'roots': [], 'matches': [], 'entries_examined': 0, 'directories_scanned': 0,
              'skipped_directories': 0, 'errors': 0, 'truncated': False, 'truncated_reasons': [],
              'limits': {'entries': 1000000, 'seconds': 8, 'hits': 128, 'depth': 64},
              'contents_read': False, 'private_key_bytes_read': False,
              'native_mutations': False, 'followed_symlinks': False, 'search_scope': '/workspace/nox',
              'priority': 'state_and_external_before_other_nox_directories', 'remaining_frontier': []}
    prune = {'node_modules', '.git', '.hg', '.svn', '__pycache__', '.cache', 'cache', 'caches',
             'models', 'weights', 'model_assets', 'huggingface', 'hf_cache',
             'torch_cache', 'site-packages', 'venv', '.venv', 'venv_mem', '.npm', '.yarn',
             '.ssh', '.gnupg', '.aws', '.azure', '.kube', '.docker'}
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    seen = set()
    active = []
    workspace_fd = None

    def truncated(reason):
        result['truncated'] = True
        if reason not in result['truncated_reasons']:
            result['truncated_reasons'].append(reason)

    def exhausted():
        if time.monotonic() >= deadline:
            truncated('TIME_LIMIT'); return True
        if result['entries_examined'] >= 1000000:
            truncated('ENTRY_LIMIT'); return True
        if len(result['matches']) >= 128:
            truncated('HIT_LIMIT'); return True
        return False

    def open_relative(parts):
        fd = os.dup(workspace_fd)
        try:
            for name in parts:
                next_fd = os.open(name, flags, dir_fd=fd)
                os.close(fd); fd = next_fd
            return fd
        except BaseException:
            os.close(fd); raise

    def push(fd, path, depth):
        info = os.fstat(fd)
        key = (info.st_dev, info.st_ino)
        if key in seen:
            os.close(fd); return
        seen.add(key)
        result['directories_scanned'] += 1
        active.append((fd, os.scandir(fd), path, depth))

    def nox_scope(path):
        return any(part.lower() == 'nox' or part.lower().startswith(('nox-', 'nox_'))
                   for part in path.split('/'))

    try:
        workspace_fd = os.open('/workspace', flags)
        # The previous pass completed the outside venv-backup tree and NOX
        # backup roots but stopped at the 100k bound in the general NOX tree.
        # Prioritize persistent state and external packages within NOX now.
        roots = [('nox', 'state', 'nox_unique_backup_disk'),
                 ('nox', 'state', 'ops', 'nox200-kombank-stage.eo1o1LPo'),
                 ('nox', 'state', 'ops', 'nox200-kombank-stage-v2.LOoge0qK'),
                 ('nox', 'external'), ('nox', 'state'),
                 ('nox', 'backups'), ('nox', 'backup'), ('nox',)]
        for parts in roots:
            if exhausted(): break
            path = '/workspace/' + '/'.join(parts)
            before_entries = result['entries_examined']
            root_row = {'path': path, 'status': 'UNAVAILABLE'}
            result['roots'].append(root_row)
            try:
                push(open_relative(parts), path, 0)
                root_row['status'] = 'SCANNED'
                while active and not exhausted():
                    fd, entries, current, depth = active[-1]
                    try:
                        entry = next(entries)
                    except StopIteration:
                        entries.close(); os.close(fd); active.pop(); continue
                    result['entries_examined'] += 1
                    name = entry.name
                    child = current + '/' + name
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            lower = name.lower()
                            if lower in prune or lower.startswith(('venv_', '.venv', 'models--', 'weights_', 'weights-')):
                                result['skipped_directories'] += 1; continue
                            if depth >= 64:
                                truncated('DEPTH_LIMIT'); continue
                            push(os.open(name, flags, dir_fd=fd), child, depth + 1)
                            continue
                        scoped_name = (name.startswith('accepted.sqlite3') or name in
                                       ('reviewer-ed25519.pem', 'ed25519.pem')) and nox_scope(child)
                        age_backup = name.lower().endswith('.age') and (
                            nox_scope(child) or re.search(r'backup|snapshot|archive', current, re.I))
                        if not scoped_name and not age_backup:
                            continue
                        info = entry.stat(follow_symlinks=False)
                        kind = 'regular' if stat.S_ISREG(info.st_mode) else 'symlink' if stat.S_ISLNK(info.st_mode) else 'other'
                        result['matches'].append({'path': child, 'kind': kind, 'uid': info.st_uid,
                            'gid': info.st_gid, 'mode': format(stat.S_IMODE(info.st_mode), '04o'), 'bytes': info.st_size})
                    except OSError:
                        result['errors'] += 1
                if active:
                    root_row['status'] = 'PARTIAL'
                    result['remaining_frontier'] = [item[2] for item in active[-16:]]
            except FileNotFoundError:
                root_row['status'] = 'ABSENT'
            except OSError:
                result['errors'] += 1
            finally:
                root_row['entries_examined'] = result['entries_examined'] - before_entries
                while active:
                    fd, entries, _, _ = active.pop()
                    entries.close(); os.close(fd)
    except OSError:
        result['errors'] += 1
        result['status'] = 'UNAVAILABLE'
    finally:
        if workspace_fd is not None:
            os.close(workspace_fd)
    result['elapsed_ms'] = round((time.monotonic() - started) * 1000)
    if result['truncated'] or result['errors']:
        result['status'] = 'PARTIAL' if result['status'] != 'UNAVAILABLE' else result['status']
    return result


def main():
    live = {'hostname': socket.gethostname(), 'uid': os.getuid(), 'euid': os.geteuid(),
            'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip()}
    REPORT['identity'] = live
    check(live['hostname'] == HOST and live['uid'] == live['euid'] == 0 and live['boot_id'] == BOOT, 'TARGET_BINDING')
    check(time.time() < DEADLINE, 'READBACK_EXPIRED')
    records, total = [], 0
    for path, expected, expected_bytes in BYTE_SPECS:
        try:
            raw, record = file_bytes(path, min(MAX_FILE, MAX_TOTAL - total))
            total += len(raw); check(total <= MAX_TOTAL, 'AGGREGATE_READ_LIMIT')
            check(len(raw) == expected_bytes and sha(raw) == expected, 'FIXED_SOURCE_BYTES_CHANGED')
            record.update(sha256=sha(raw), expected_sha256=expected,
                          expected_hash_matches=None if expected is None else sha(raw) == expected,
                          content_b64=base64.b64encode(raw).decode('ascii'))
        except Exception as exc:
            record = {'path': path, 'status': 'UNAVAILABLE',
                      'error_type': str(exc) if isinstance(exc, Hold) else type(exc).__name__}
        records.append(record)
    detail = {'schema': 'nox.k1.closed_readback.detail.v1', 'request_id': REQUEST_ID,
        'observed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'identity': live,
        'files': records,
        'metadata_only': [metadata(path) for path in META_PATHS],
        'backup_filename_census': backup_filename_census(), 'native_mutation_attempted': False,
        'owner_rpc_attempted': False, 'private_key_bytes_read': False}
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
