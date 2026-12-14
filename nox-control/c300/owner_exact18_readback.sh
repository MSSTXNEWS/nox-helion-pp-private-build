#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B - <<'NOX_READBACK_PY'
"""Fixed confidential readback through existing C300; no service or source changes."""
import base64, datetime, hashlib, hmac, json, os, re, socket, stat, subprocess, time, zlib
from pathlib import Path

HOST = '196be165daab'
BOOT = 'be476d3b-8d66-42ec-ad1f-d5316694f7c5'
REQUEST_ID = '60d8e422-869f-4a05-a0c8-19d5a0ab98c9'
CONTEXT = 'NOX_CHANNEL_REPLY_V1:' + REQUEST_ID
REPLY_PUBLIC = base64.b64decode('LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUFvejJONHhQUWpFOWorclllTHpuYgpSNWZyZmFRRjVPTXJmSzFWOXpVSHh0M3EwWWRQZUJRRFRBdkM5bitad2pPb3JzMmtwRW04dFR4UUo2N044aGcrCitvZEltTUFENmxTUEZCU1hrTFpKcVpSQ0cyenpkZEVybGRpMk5jVUo3c0E5RGJiRm40empERG5kcG1lenllQkUKM1k1QmdEc2dnQU8vN2NMV2FobEptOVkyTjJhdkEzeHZTQmVDVzdyZDc3Nmo4eGVxSGdHY0pRQk8rckd1enA2SwplTXJOS2NHWDBkU3F2TENJenVXTnVRY1BMSW5KOFdUZS9Ic3VFMng3eTlSbXl5ZElkWE5kd0Jvc1FEMGlBT1cvClV5Sm9aSk9QbXY2ajZNM0dPNEtJUXUrY0FnTCtWUmowZHBoSkJnMTFEZUptNFdjUi9MSEcwOHJzSjRjMEZDYkcKdW5yVW9qRE1iTVluSHdJd2EvbUtMZm5BQkFDM2lzbnpsQmFaaFlyMHFZcm81RUsyRE1mVnp2NzdvVXlWQytlOQp5Y0xIbFFJTkd0b0Q2bnVTdXk2ek80d2tWKzVoV3Nwa2R2cEJJTTdlYUg5ZkNEUkRvenFTbnJQLzF6WVdicjBCCmR5TGtTRnk5ZCs1S05SOUhadjVVQ3RlZFQxek9CWUFkUFV1cnZBVGVCeENWQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg==', validate=True)
REPLY_SHA = '843aa83192aedd5984cbcad2fa4f332d52b0d96a4df5afa47b07ed1272146e21'
DEADLINE = datetime.datetime.fromisoformat('2026-12-14T19:15:00+00:00').timestamp()
MAX_FILE, MAX_TOTAL = 2 * 1024 * 1024, 2 * 1024 * 1024
REPORT = {'schema': 'nox.k1.closed_observation.v1', 'status': 'HOLD', 'request_id': REQUEST_ID,
          'identity': {}, 'native_mutation_attempted': False, 'workload_acceptance_verified': False,
          'native_housekeeping_may_run': True, 'owner_status_execution_requested': False,
          'owner_rpc_attempted': False, 'owner_rpc_count': 0, 'owner_effects_unknown': False,
          'direct_file_mutations': False, 'task_claims_requested': False,
          'leases_requested': False, 'registration_requested': False}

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
    check(len(run.stdout) <= 4 * 1024 * 1024, 'OPENSSL_OUTPUT_LIMIT')
    return run.stdout
def encode_envelope(raw):
    # Compatible with the existing nox.aci.confidential-transport.v1 format.
    check(0 < len(raw) <= 3 * 1024 * 1024 and sha(REPLY_PUBLIC) == REPLY_SHA, 'REPLY_INPUT_OR_RECIPIENT')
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
"""One incumbent OwnerPort status request; its native housekeeping is explicit.

Define-only helper for the existing sealed courier. No native imports, task
registration, dispatch, lease requests, retries, or direct state-file writes.
Only aggregate fields leave the helper; the complete Owner reply is discarded.
"""


def owner_status_aggregate():
    import hashlib
    import json
    import math
    import os
    import re
    import socket
    import stat
    import struct
    import time
    import uuid
    from pathlib import Path

    root = Path('/workspace/nox/state/task_admin')
    source = Path('/workspace/nox/agent/nox_ops/task_admin_owner.py')
    expected_source = '20bcd127c072e7b755a5f0b748df5c1f6871ddebad8cdb6b6b22c511ff343f04'
    result = {'schema': 'nox.k1.owner_status_aggregate.v1', 'status': 'HOLD',
              'native_housekeeping_may_run': True, 'rpc_send_attempted': False, 'rpc_count': 0,
              'effects_unknown': False, 'retries': 0, 'registration_requested': False,
              'lease_requested': False, 'forced_eligibility': False, 'registry_file_read': False,
              'raw_owner_reply_returned': False, 'native_acceptance_asserted': False,
              'owner_source_sha256': expected_source, 'reason_coverage': 'aggregate_conditions_only'}
    connection = None
    deadline = time.monotonic() + 6

    def need(condition, reason):
        if not condition:
            raise ValueError(reason)

    def trusted_parent(path):
        for parent in reversed((path,) + tuple(path.parents)):
            info = parent.lstat()
            observed_source_directory = (
                str(parent) == '/workspace/nox/agent/nox_ops'
                and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode), info.st_dev, info.st_ino)
                == (1000, 1000, 0o755, 66307, 1125228054))
            need(stat.S_ISDIR(info.st_mode) and not info.st_mode & 0o002
                 and (info.st_uid == 0 or observed_source_directory), 'UNTRUSTED_PARENT')

    def regular(path, maximum):
        trusted_parent(path.parent)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            before = os.fstat(fd)
            need(stat.S_ISREG(before.st_mode) and before.st_uid == 0 and before.st_nlink == 1
                 and not before.st_mode & 0o022 and before.st_size <= maximum, 'UNSAFE_INPUT_FILE')
            raw = b''
            while len(raw) <= maximum:
                part = os.read(fd, min(65536, maximum + 1 - len(raw)))
                if not part: break
                raw += part
            after = os.fstat(fd)
            fields = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns)
            need(len(raw) <= maximum and fields(before) == fields(after), 'INPUT_CHANGED')
            return raw
        finally:
            os.close(fd)

    def unique(pairs):
        value = dict(pairs)
        need(len(value) == len(pairs), 'DUPLICATE_JSON_KEY')
        return value

    def decode(raw):
        return json.loads(raw.decode('utf-8'), object_pairs_hook=unique)

    def ticks(pid):
        text = Path('/proc', str(pid), 'stat').read_text()
        return int(text.rsplit(')', 1)[1].split()[19])

    def number(value):
        return type(value) in (int, float) and math.isfinite(value) and value >= 0

    def scalar_fields(value, names):
        if type(value) is not dict:
            return {}
        return {key: value[key] for key in names if key in value and
                (type(value[key]) is bool or number(value[key]) or value[key] is None)}

    try:
        need(os.getuid() == os.geteuid() == 0 and socket.gethostname() == '196be165daab', 'TARGET_IDENTITY')
        need(Path('/proc/sys/kernel/random/boot_id').read_text().strip() ==
             'be476d3b-8d66-42ec-ad1f-d5316694f7c5', 'TARGET_BOOT')
        need(hashlib.sha256(regular(source, 262144)).hexdigest() == expected_source, 'OWNER_SOURCE_CHANGED')
        identity = decode(regular(root / 'owner.identity.json', 8192))
        need(type(identity) is dict and identity.get('version') == 1 and
             type(identity.get('pid')) is int and identity['pid'] > 1 and
             type(identity.get('start_ticks')) is int and ticks(identity['pid']) == identity['start_ticks'],
             'OWNER_IDENTITY_UNPROVEN')
        socket_path = root / 'owner.sock'
        need(identity.get('socket') == str(socket_path), 'OWNER_SOCKET_BINDING')
        info = socket_path.lstat()
        need(stat.S_ISSOCK(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o077,
             'OWNER_SOCKET_IDENTITY')
        # Native status observes STOP and may reconcile leases itself. No marker
        # is removed and no permission to pull/begin/renew is requested here.
        stops = ('/run/nox/STOP', '/workspace/nox/STOP', '/workspace/nox/STOP_ALL',
                 '/workspace/nox/state/STOP', '/workspace/nox/state/STOP_ALL',
                 '/workspace/nox/state/NOX_STOP', '/workspace/nox/state/owner_stop.active',
                 '/workspace/nox/state/task_admin.off', '/workspace/nox/state/nox_subagents.off',
                 '/workspace/nox/state/agents.off')
        result['stop_marker_count'] = sum(os.path.lexists(path) for path in stops)
        result['owner_identity'] = {'pid': identity['pid'], 'start_ticks': identity['start_ticks']}
        rid = 'recovery-status-' + uuid.uuid4().hex
        request = {'v': 1, 'op': 'status', 'rid': rid, 'wid': 'recovery_observer', 'pid': os.getpid()}
        wire = json.dumps(request, sort_keys=True, separators=(',', ':')).encode('ascii') + b'\n'
        connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        connection.settimeout(min(2, max(.1, deadline - time.monotonic())))
        connection.connect(str(socket_path))
        peer = struct.unpack('3i', connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        need(peer[0] == identity['pid'] and peer[1] == 0 and ticks(peer[0]) == identity['start_ticks'],
             'OWNER_SOCKET_PEER_CHANGED')
        need(time.monotonic() < deadline, 'TIME_BUDGET')
        result.update(rpc_send_attempted=True, rpc_count=1, effects_unknown=True)
        connection.sendall(wire)
        raw = b''
        while b'\n' not in raw:
            remaining = deadline - time.monotonic()
            need(remaining > 0, 'TIME_BUDGET')
            connection.settimeout(remaining)
            part = connection.recv(min(65536, 262145 - len(raw)))
            need(part, 'INCOMPLETE_OWNER_FRAME')
            raw += part
            need(len(raw) <= 262144, 'OWNER_RESPONSE_LIMIT')
        frame, suffix = raw.split(b'\n', 1)
        need(not suffix.strip(), 'MULTIPLE_OWNER_FRAMES')
        reply = decode(frame)
        need(type(reply) is dict and reply.get('rid') == rid, 'OWNER_REPLY_BINDING')
        result['reply_bytes'] = len(raw)
        result['reply_sha256'] = hashlib.sha256(raw).hexdigest()
        if reply.get('ok') is not True:
            result.update(status='OWNER_STATUS_REJECTED', effects_unknown=False)
            result['error_category'] = reply.get('error') if reply.get('error') in (
                'protocol_version', 'peer_identity', 'peer_process_gone', 'worker_identity',
                'request_id', 'request_id_conflict', 'invalid_request') else 'OWNER_REJECTED'
            return result
        producer = reply.get('producer')
        need(type(producer) is dict and producer.get('pid') == identity['pid'] and
             producer.get('start_ticks') == identity['start_ticks'] and ticks(identity['pid']) == identity['start_ticks'],
             'OWNER_REPLY_PRODUCER')
        need(number(reply.get('ts')) and 0 <= time.time() - reply['ts'] <= 10, 'OWNER_REPLY_STALE')
        need(type(reply.get('acceptance_ready')) is bool, 'ACCEPTANCE_READY_TYPE')
        counts = ('ready', 'running', 'claimed', 'review', 'unknown', 'acceptance_reserved',
                  'native_accepted_count', 'accepted_registry_rows')
        need(all(type(reply.get(key)) is int and reply[key] >= 0 for key in counts), 'AGGREGATE_COUNT_TYPE')
        by_resource = reply.get('ready_by_resource')
        need(type(by_resource) is dict and all(type(by_resource.get(key)) is int and by_resource[key] >= 0
             for key in ('light', 'cpu', 'model')), 'READY_RESOURCE_TYPE')
        result.update({key: reply[key] for key in counts})
        result.update(acceptance_ready=reply['acceptance_ready'], owner_observed_at=reply['ts'],
                      ready_by_resource={key: by_resource[key] for key in ('light', 'cpu', 'model')})
        result['resources'] = scalar_fields(reply.get('resources'), ('fresh', 'resources_ok', 'pool_cap',
            'cpu_permitted', 'model_permitted', 'chat_state', 'chat_busy', 'draw_busy', 'background_slots_idle'))
        result['foreground'] = scalar_fields(reply.get('foreground'), ('roots_open', 'reserved', 'submitted', 'unknown'))
        result['runtime'] = scalar_fields(reply.get('runtime_v5'), ('active_components', 'capability_gaps', 'completed_operations'))
        result['megaprint'] = scalar_fields(reply.get('megaprint'), ('enabled', 'contracts', 'not_issued',
            'unmapped', 'ready', 'running', 'accepted', 'failed', 'waiting'))
        result['conditions'] = []
        if not reply['acceptance_ready']:
            result['conditions'].append('ACCEPTANCE_THREAD_UNAVAILABLE')
        if reply['ready'] == 0:
            result['conditions'].append('NO_ELIGIBLE_TASKS_REPORTED')
        if reply['unknown'] > 0:
            result['conditions'].append('UNRECONCILED_EFFECTS_PRESENT')
        if reply['resources'].get('chat_state') != 2 or reply['resources'].get('chat_busy') or reply['resources'].get('draw_busy'):
            result['conditions'].append('FOREGROUND_PRIORITY_MAY_FILTER_CPU_MODEL')
        result.update(status='OWNER_AGGREGATES_OBSERVED', effects_unknown=False)
    except Exception as error:
        result['status'] = 'UNKNOWN_NATIVE_HOUSEKEEPING' if result['rpc_send_attempted'] else 'HOLD'
        result['effects_unknown'] = result['rpc_send_attempted']
        reason = str(error)
        result['error_category'] = reason if isinstance(error, ValueError) and re.fullmatch(r'[A-Z0-9_]{1,80}', reason) else type(error).__name__
    finally:
        if connection is not None:
            connection.close()
    return result


"""Bounded inert search for eighteen pinned historical COMBANK JSON files.

Define-only helper for the existing encrypted courier. It executes no recovered
source, opens no key or database, changes no state, and returns bytes only when
their SHA-256 is one of the eighteen fixed historical pins below. Exact original
sizes are unavailable; the 1 MiB per-file limit is the incumbent protocol limit.
"""


def exact18_json_search():
    import base64
    import hashlib
    import os
    import stat
    import time

    expected = {
        'scoped-web6-v1/policy.json': '99d2464438773226eb269578b61b78be2cbea9373202c3a82557f150f242581f',
        'scoped-web6-v1/plan.json': '83d2db7f01482a6fc1c2be6e14753cf54e94189fff294e79eb54449efeb8062a',
        'scoped-web6-v1/activation.json': '3edfd2fa074841d005ce1a62b1f5df285630fc59624817906501ff46bda33eb8',
        'scoped-proc24-v1/policy.json': '261f2c4e4add7525f6393ac380e6c509f30465d26729e66235f07ab24046c492',
        'scoped-proc24-v1/plan.json': 'af7b588f1332c65e2c128cb9abb496a05068e46935e5faf921da2ca0ae91ece3',
        'scoped-proc24-v1/activation.json': '3c05b1450b3ad50cace4c4e1b7326613fd681ff8ddf472039a2f733f40068336',
        'scoped-proc70-v1/policy.json': '655572dc9d5a5d65ae711112c49dc41321458f694c5808da7662aa7888a8e53e',
        'scoped-proc70-v1/plan.json': '17779571240b2b571b24fc753322cebd93df03254bbe470a8bfb5cf06ba8d499',
        'scoped-proc70-v1/activation.json': 'f35e67c23528ef3b9a1bb1812f2561614370b8c7f13db8022c6568e8071bfca9',
        'scoped-plink24-v1/policy.json': '92ac3a32a8fa47cc9744144e1d0417b04e98ede8421889f0c712c97b4f37433c',
        'scoped-plink24-v1/plan.json': '7ce216950cb5c6a7be546a503f01897d2e861603ef6cac21aa8c4116ad723d5f',
        'scoped-plink24-v1/activation.json': '80447e1e3fa403f739ac4c0895864dba3efd1e70b1020d63c4caa134d0b7f3f2',
        'scoped-v86-v1/policy.json': '20885908375cd685c87b461e315c1d5a92e4e5c12935c265dbbddee9ab0345e4',
        'scoped-v86-v1/plan.json': 'e88de362cf794f0ac184402ae43e87916ef407a7df5ce68b1fd006337fe39175',
        'scoped-v86-v1/activation.json': '54d4c73ae7990d891937c4ecb0ed9e38229eb2d3dd4b6fe4dc67cf3824fab56f',
        'scoped-load22-v1/policy.json': '898e289edb568610896f834ed3cb0f32d037b4ad60bb8f2aedae255c08ffc31f',
        'scoped-load22-v1/plan.json': 'e7fa52f816d30e157a8bc5d1ac723b752946c24e58c495a13d2d21810cca7f06',
        'scoped-load22-v1/activation.json': 'b8a56a4e9bb61a5f8609059a9311fb470e140a8ee531c379d3aebde68b718a5c',
    }
    by_sha = {digest: target for target, digest in expected.items()}
    basenames = {'policy.json', 'plan.json', 'activation.json'}
    max_file = 1048576
    max_read = 64 * 1048576
    max_return = 2 * 1048576
    started = time.monotonic()
    deadline = started + 8.0
    result = {
        'schema': 'nox.k1.exact18_json_search.v1', 'status': 'OBSERVED',
        'source_authority_sha256': 'eae63e2ecdafb1c15be1550c3e1d377434f7e6478cb194305a0d2500db177bee',
        'exact_original_sizes_known': False, 'expected_file_count': 18,
        'search_scope': '/workspace/nox technical state and backup directories',
        'roots': [], 'files': [], 'entries_examined': 0, 'directories_scanned': 0,
        'candidate_files': 0, 'files_hashed': 0, 'bytes_read': 0, 'bytes_returned': 0,
        'skipped_directories': 0, 'skipped_nonregular': 0, 'skipped_sizes': 0,
        'errors': 0, 'truncated': False, 'truncated_reasons': [],
        'limits': {'entries': 1000000, 'seconds': 8, 'depth': 64, 'candidates': 512,
                   'per_file_bytes': max_file, 'read_bytes': max_read, 'return_bytes': max_return},
        'matched_count': 0, 'returned_count': 0, 'missing_targets': [],
        'remaining_frontier': [], 'native_mutations': False, 'owner_rpc_attempted': False,
        'private_key_bytes_read': False, 'bank_bytes_read': False,
        'unmatched_contents_returned': False, 'restored_code_executed': False,
        'followed_symlinks': False,
    }
    roots = [('state', 'ops'), ('external',), ('backups',), ('backup',),
             ('state', 'nox_unique_backup_disk'), ('state', 'task_admin'), ('state',)]
    prune = {'node_modules', '.git', '.hg', '.svn', '__pycache__', '.cache', 'cache', 'caches',
             'models', 'weights', 'model_assets', 'huggingface', 'hf_cache', 'torch_cache',
             'site-packages', 'venv', '.venv', 'venv_mem', '.npm', '.yarn',
             '.ssh', '.gnupg', '.aws', '.azure', '.kube', '.docker',
             'secrets', 'credentials', 'private_state', 'memory', 'memories',
             'conversations', 'chats', 'dialogues', 'corpus', 'logs'}
    dir_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    file_flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
    seen = set()
    found = set()
    active = []
    base_fd = None

    def mark_truncated(reason):
        result['truncated'] = True
        if reason not in result['truncated_reasons']:
            result['truncated_reasons'].append(reason)

    def exhausted():
        if len(found) == 18:
            return True
        if time.monotonic() >= deadline:
            mark_truncated('TIME_LIMIT'); return True
        if result['entries_examined'] >= 1000000:
            mark_truncated('ENTRY_LIMIT'); return True
        if result['candidate_files'] >= 512:
            mark_truncated('CANDIDATE_LIMIT'); return True
        if result['bytes_read'] >= max_read:
            mark_truncated('READ_BYTE_LIMIT'); return True
        return False

    def open_relative(parts):
        fd = os.dup(base_fd)
        try:
            for name in parts:
                next_fd = os.open(name, dir_flags, dir_fd=fd)
                os.close(fd); fd = next_fd
            return fd
        except BaseException:
            os.close(fd); raise

    def push(fd, path, depth):
        try:
            info = os.fstat(fd)
            key = (info.st_dev, info.st_ino)
            if key in seen:
                os.close(fd); return
            iterator = os.scandir(fd)
        except BaseException:
            os.close(fd); raise
        seen.add(key)
        result['directories_scanned'] += 1
        active.append((fd, iterator, path, depth))

    def identity(info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
                info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_nlink)

    def inspect_file(parent_fd, name, path):
        result['candidate_files'] += 1
        before_path = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        if not stat.S_ISREG(before_path.st_mode):
            result['skipped_nonregular'] += 1; return
        if not 1 <= before_path.st_size <= max_file:
            result['skipped_sizes'] += 1; return
        if result['bytes_read'] + before_path.st_size + 1 > max_read:
            mark_truncated('READ_BYTE_LIMIT'); return
        fd = os.open(name, file_flags, dir_fd=parent_fd)
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or identity(before) != identity(before_path):
                result['errors'] += 1; return
            raw = bytearray()
            while len(raw) <= before.st_size:
                if time.monotonic() >= deadline:
                    mark_truncated('TIME_LIMIT'); return
                block = os.read(fd, min(65536, before.st_size + 1 - len(raw)))
                result['bytes_read'] += len(block)
                if not block:
                    break
                raw.extend(block)
            after = os.fstat(fd)
            after_path = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
            if len(raw) != before.st_size or identity(before) != identity(after) or identity(after) != identity(after_path):
                result['errors'] += 1; return
            digest = hashlib.sha256(raw).hexdigest()
            result['files_hashed'] += 1
            target = by_sha.get(digest)
            if target is None or target in found or target.rsplit('/', 1)[-1] != name:
                return
            found.add(target)
            row = {'source_path': path, 'target_path': '/opt/nox-kombank-intake-v10e/' + target,
                   'sha256': digest, 'bytes': len(raw), 'uid': before.st_uid, 'gid': before.st_gid,
                   'mode': format(stat.S_IMODE(before.st_mode), '04o'), 'content_returned': False}
            if result['bytes_returned'] + len(raw) <= max_return:
                row['content_b64'] = base64.b64encode(raw).decode('ascii')
                row['content_returned'] = True
                result['bytes_returned'] += len(raw)
                result['returned_count'] += 1
            else:
                mark_truncated('RETURN_BYTE_LIMIT')
            result['files'].append(row)
        finally:
            os.close(fd)

    try:
        slash_fd = os.open('/', dir_flags)
        try:
            workspace_fd = os.open('workspace', dir_flags, dir_fd=slash_fd)
            try:
                base_fd = os.open('nox', dir_flags, dir_fd=workspace_fd)
            finally:
                os.close(workspace_fd)
        finally:
            os.close(slash_fd)
        for parts in roots:
            if exhausted():
                break
            path = '/workspace/nox/' + '/'.join(parts)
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
                                mark_truncated('DEPTH_LIMIT'); continue
                            push(os.open(name, dir_flags, dir_fd=fd), child, depth + 1)
                        elif name in basenames:
                            inspect_file(fd, name, child)
                    except OSError:
                        result['errors'] += 1
                if active and len(found) != 18:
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
        if base_fd is not None:
            os.close(base_fd)
    result['matched_count'] = len(found)
    result['missing_targets'] = ['/opt/nox-kombank-intake-v10e/' + x for x in expected if x not in found]
    result['elapsed_ms'] = round((time.monotonic() - started) * 1000)
    if result['status'] != 'UNAVAILABLE':
        result['status'] = ('EXACT_MATCHES_FOUND' if found else 'NO_EXACT_MATCH_IN_SCANNED_ROOTS')
        if result['truncated'] or result['errors']:
            result['status'] = 'PARTIAL'
    return result


def main():
    live = {'hostname': socket.gethostname(), 'uid': os.getuid(), 'euid': os.geteuid(),
            'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip()}
    REPORT['identity'] = live
    check(live['hostname'] == HOST and live['uid'] == live['euid'] == 0 and live['boot_id'] == BOOT, 'TARGET_BINDING')
    check(time.time() + 40 < DEADLINE, 'OBSERVATION_EXPIRED')
    REPORT.update(owner_status_execution_requested=True, native_mutation_attempted=True, owner_effects_unknown=True)
    aggregate = owner_status_aggregate()
    check(aggregate.get('schema') == 'nox.k1.owner_status_aggregate.v1' and
          type(aggregate.get('rpc_send_attempted')) is bool and type(aggregate.get('effects_unknown')) is bool and
          type(aggregate.get('rpc_count')) is int and 0 <= aggregate['rpc_count'] <= 1 and
          all(aggregate.get(k) is False for k in ('registration_requested', 'lease_requested', 'forced_eligibility', 'registry_file_read', 'raw_owner_reply_returned', 'native_acceptance_asserted')) and
          aggregate.get('retries') == 0, 'OWNER_AGGREGATE_CONTRACT')
    REPORT.update(native_mutation_attempted=aggregate['rpc_send_attempted'],
        owner_rpc_attempted=aggregate['rpc_send_attempted'], owner_rpc_count=aggregate['rpc_count'],
        owner_effects_unknown=aggregate['effects_unknown'])
    selected = exact18_json_search()
    check(selected.get('schema') == 'nox.k1.exact18_json_search.v1' and selected.get('native_mutations') is False and
          selected.get('private_key_bytes_read') is False and selected.get('bank_bytes_read') is False and
          selected.get('restored_code_executed') is False, 'EXACT18_SEARCH_SCOPE')
    detail = {'schema': 'nox.k1.closed_observation.detail.v1', 'request_id': REQUEST_ID,
        'observed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'identity': live,
        'owner_status_aggregate': aggregate, 'exact18_json_search': selected,
        'native_housekeeping_may_run': True, 'old_requests_replayed': False,
        'direct_file_mutations': False, 'task_claims_requested': False,
        'leases_requested': False, 'registration_requested': False}
    plain = canonical(detail); check(len(plain) <= 4 * 1024 * 1024, 'DETAIL_LIMIT')
    envelope = encode_envelope(zlib.compress(plain, 6))
    REPORT.update(status='ENCRYPTED_OBSERVATION_READY', recipient_public_sha256=REPLY_SHA,
        matched_file_count=selected['matched_count'], returned_file_count=selected['returned_count'],
        envelope=envelope, envelope_sha256=sha(canonical(envelope)))
    check(len(canonical(REPORT)) <= 4 * 1024 * 1024, 'PUBLIC_RECEIPT_LIMIT')

if __name__ == '__main__':
    try: main()
    except BaseException as exc:
        REPORT.pop('envelope', None); REPORT.pop('envelope_sha256', None)
        REPORT.update(status='UNKNOWN_OBSERVATION' if REPORT['owner_status_execution_requested'] else 'HOLD',
                      reason=str(exc) if isinstance(exc, Hold) else type(exc).__name__)
    print('NOX_K1_CLOSED_OBSERVATION ' + canonical(REPORT).decode('ascii'), flush=True)
    raise SystemExit(0 if REPORT['status'] == 'ENCRYPTED_OBSERVATION_READY' else 75)
NOX_READBACK_PY
