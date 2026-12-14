#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B -c '"""One fixed sealed K1 restore through existing C300; no arbitrary inputs or retry."""
import base64, datetime, hashlib, hmac, json, os, re, socket, stat, subprocess, sys, time, uuid, zlib
from pathlib import Path
HOST = '"'"'196be165daab'"'"'
BOOT = '"'"'be476d3b-8d66-42ec-ad1f-d5316694f7c5'"'"'
REQUEST_ID = '"'"'82051239-4973-4adf-9ed0-24681004e97a'"'"'
INSTALLER_NAME = '"'"'RESTORE_COMBANK_STATIC19_PRIVATE.py'"'"'
INSTALLER_SHA = '"'"'f688249e52776bf65c3b9ae339dc565b76605908db25e47b00ce25a8a21d3b00'"'"'
BUNDLE_SHA = '"'"'2995abbecb09c2cf8ee5b9b240379afe057d2f4977bfd15c40a888bbad7bc851'"'"'
ENVELOPE_SHA = '"'"'f7ef19f05ceae39007cdadb795279f331e833e4939032e5ae724afa892fbd87a'"'"'
INPUT_BYTES = 345430
SERVER_KEY = '"'"'/workspace/nox/state/ops/aci-transport-20261210/k1-private.pem'"'"'
SERVER_SHA = '"'"'9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c'"'"'
REPLY_SHA = '"'"'843aa83192aedd5984cbcad2fa4f332d52b0d96a4df5afa47b07ed1272146e21'"'"'
REPLY_PUBLIC = base64.b64decode('"'"'LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUFvejJONHhQUWpFOWorclllTHpuYgpSNWZyZmFRRjVPTXJmSzFWOXpVSHh0M3EwWWRQZUJRRFRBdkM5bitad2pPb3JzMmtwRW04dFR4UUo2N044aGcrCitvZEltTUFENmxTUEZCU1hrTFpKcVpSQ0cyenpkZEVybGRpMk5jVUo3c0E5RGJiRm40empERG5kcG1lenllQkUKM1k1QmdEc2dnQU8vN2NMV2FobEptOVkyTjJhdkEzeHZTQmVDVzdyZDc3Nmo4eGVxSGdHY0pRQk8rckd1enA2SwplTXJOS2NHWDBkU3F2TENJenVXTnVRY1BMSW5KOFdUZS9Ic3VFMng3eTlSbXl5ZElkWE5kd0Jvc1FEMGlBT1cvClV5Sm9aSk9QbXY2ajZNM0dPNEtJUXUrY0FnTCtWUmowZHBoSkJnMTFEZUptNFdjUi9MSEcwOHJzSjRjMEZDYkcKdW5yVW9qRE1iTVluSHdJd2EvbUtMZm5BQkFDM2lzbnpsQmFaaFlyMHFZcm81RUsyRE1mVnp2NzdvVXlWQytlOQp5Y0xIbFFJTkd0b0Q2bnVTdXk2ek80d2tWKzVoV3Nwa2R2cEJJTTdlYUg5ZkNEUkRvenFTbnJQLzF6WVdicjBCCmR5TGtTRnk5ZCs1S05SOUhadjVVQ3RlZFQxek9CWUFkUFV1cnZBVGVCeENWQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg=='"'"', validate=True)
CONTEXT = '"'"'NOX_CHANNEL_REPLY_V1:'"'"' + REQUEST_ID
REQUEST_CONTEXT = '"'"'NOX_CHANNEL_REQUEST_V1:'"'"' + REQUEST_ID
MAX_FILE = 512 * 1024
DEADLINE = datetime.datetime.fromisoformat('"'"'2026-12-14T18:30:00+00:00'"'"').timestamp()
RECEIPT_KEYS = set(['"'"'acceptance_enabled'"'"', '"'"'admissions_created'"'"', '"'"'bank_or_keys_created'"'"', '"'"'boot_id_sha256'"'"', '"'"'conflicts'"'"', '"'"'directories_created'"'"', '"'"'effects_unknown'"'"', '"'"'files_existing_identical'"'"', '"'"'files_written'"'"', '"'"'full_nox_acceptance_verified'"'"', '"'"'inference_calls'"'"', '"'"'journal_claimed'"'"', '"'"'mode'"'"', '"'"'native_mutation_attempted'"'"', '"'"'native_workload_acceptance'"'"', '"'"'observed_utc'"'"', '"'"'other_static_files_unrestored'"'"', '"'"'payload_sha256'"'"', '"'"'pending_operation'"'"', '"'"'persistent_artifacts_written'"'"', '"'"'preflight'"'"', '"'"'private_receipt_save_failed'"'"', '"'"'reason'"'"', '"'"'request_id'"'"', '"'"'restored_code_executed'"'"', '"'"'schema'"'"', '"'"'selected_static_files'"'"', '"'"'services_changed'"'"', '"'"'source_sha256'"'"', '"'"'static_files_verified'"'"', '"'"'status'"'"', '"'"'target_hostname_sha256'"'"', '"'"'tests_run'"'"', '"'"'total_required_static_files'"'"'])
REPORT = {'"'"'schema'"'"': '"'"'nox.k1.sealed_apply.v1'"'"', '"'"'status'"'"': '"'"'HOLD'"'"', '"'"'request_id'"'"': REQUEST_ID, '"'"'identity'"'"': {}, '"'"'installer_sha256'"'"': INSTALLER_SHA, '"'"'bundle_sha256'"'"': BUNDLE_SHA, '"'"'input_envelope_sha256'"'"': ENVELOPE_SHA, '"'"'native_mutation_attempted'"'"': False, '"'"'private_payload_staged'"'"': False, '"'"'execution_requested'"'"': False, '"'"'native_workload_acceptance_verified'"'"': False}

FALSE_FLAGS = ['"'"'restored_code_executed'"'"', '"'"'services_changed'"'"', '"'"'acceptance_enabled'"'"', '"'"'bank_or_keys_created'"'"', '"'"'admissions_created'"'"', '"'"'native_workload_acceptance'"'"', '"'"'full_nox_acceptance_verified'"'"']
ZERO_FIELDS = ['"'"'inference_calls'"'"', '"'"'tests_run'"'"']
EXIT0_STATES = ['"'"'STATIC19_PLAN_ONLY'"'"', '"'"'STATIC19_RESTORED'"'"', '"'"'STATIC19_ALREADY_PRESENT'"'"']
EXIT2_STATES = ['"'"'HOLD'"'"', '"'"'PARTIAL_HOLD'"'"', '"'"'UNKNOWN_PARTIAL'"'"']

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
    except OSError as error: return {'"'"'path'"'"': path, '"'"'status'"'"': '"'"'UNAVAILABLE'"'"', '"'"'error_type'"'"': type(error).__name__}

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
        pass_fds=descriptors, timeout=8, env={'"'"'PATH'"'"': '"'"'/usr/bin:/bin'"'"', '"'"'LANG'"'"': '"'"'C'"'"', '"'"'LC_ALL'"'"': '"'"'C'"'"'})
    check(run.returncode == 0, '"'"'OPENSSL_OPERATION_FAILED'"'"')
    check(len(run.stdout) <= 2 * 1024 * 1024, '"'"'OPENSSL_OUTPUT_LIMIT'"'"')
    return run.stdout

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
        value = dict(items)
        check(len(value) == len(items), '"'"'DUPLICATE_JSON_KEYS'"'"')
        return value
    return json.loads(raw, object_pairs_hook=pairs)

def decrypt_fixed_input():
    envelope_raw = sys.stdin.buffer.read(INPUT_BYTES + 1)
    check(len(envelope_raw) == INPUT_BYTES <= 1024 * 1024 and sha(envelope_raw) == ENVELOPE_SHA, '"'"'SEALED_ENVELOPE_PIN'"'"')
    envelope = parse(envelope_raw)
    fields = {'"'"'schema'"'"', '"'"'context'"'"', '"'"'recipient_public_sha256'"'"', '"'"'plaintext_sha256'"'"', '"'"'plaintext_bytes'"'"',
              '"'"'encrypted_key_b64'"'"', '"'"'ciphertext_b64'"'"', '"'"'hmac_sha256'"'"'}
    check(type(envelope) is dict and set(envelope) == fields and
          envelope['"'"'schema'"'"'] == '"'"'nox.aci.confidential-transport.v1'"'"' and
          envelope['"'"'context'"'"'] == REQUEST_CONTEXT and envelope['"'"'recipient_public_sha256'"'"'] == SERVER_SHA,
          '"'"'SEALED_ENVELOPE_BINDING'"'"')
    check(type(envelope['"'"'plaintext_bytes'"'"']) is int and 0 < envelope['"'"'plaintext_bytes'"'"'] <= 1024 * 1024,
          '"'"'SEALED_PLAINTEXT_LIMIT'"'"')
    wrapped = base64.b64decode(envelope['"'"'encrypted_key_b64'"'"'], validate=True)
    ciphertext = base64.b64decode(envelope['"'"'ciphertext_b64'"'"'], validate=True)
    check(256 <= len(wrapped) <= 1024 and len(ciphertext) <= 1024 * 1024 + 16, '"'"'SEALED_CIPHERTEXT_LIMIT'"'"')
    fd, before = open_regular(SERVER_KEY, 16384, private=True)
    try:
        public = openssl(['"'"'pkey'"'"', '"'"'-in'"'"', '"'"'/proc/self/fd/'"'"' + str(fd), '"'"'-pubout'"'"'], descriptors=(fd,))
        check(sha(public) == SERVER_SHA, '"'"'SERVER_PUBLIC_IDENTITY'"'"')
        os.lseek(fd, 0, os.SEEK_SET)
        keys = openssl(['"'"'pkeyutl'"'"', '"'"'-decrypt'"'"', '"'"'-inkey'"'"', '"'"'/proc/self/fd/'"'"' + str(fd),
            '"'"'-pkeyopt'"'"', '"'"'rsa_padding_mode:oaep'"'"', '"'"'-pkeyopt'"'"', '"'"'rsa_oaep_md:sha256'"'"',
            '"'"'-pkeyopt'"'"', '"'"'rsa_mgf1_md:sha256'"'"'], wrapped, (fd,))
        check(identity(before) == identity(os.fstat(fd)), '"'"'SERVER_KEY_CHANGED'"'"')
    finally: os.close(fd)
    check(len(keys) == 80, '"'"'SEALED_KEY_LENGTH'"'"')
    signed = {key: value for key, value in envelope.items() if key != '"'"'hmac_sha256'"'"'}
    tag = hmac.new(keys[48:], canonical(signed), hashlib.sha256).hexdigest()
    check(type(envelope['"'"'hmac_sha256'"'"']) is str and hmac.compare_digest(tag, envelope['"'"'hmac_sha256'"'"']), '"'"'SEALED_AUTHENTICATION'"'"')
    compressed = openssl(['"'"'enc'"'"', '"'"'-aes-256-cbc'"'"', '"'"'-d'"'"', '"'"'-nosalt'"'"', '"'"'-K'"'"', keys[:32].hex(), '"'"'-iv'"'"', keys[32:48].hex()], ciphertext)
    check(len(compressed) == envelope['"'"'plaintext_bytes'"'"'] and sha(compressed) == envelope['"'"'plaintext_sha256'"'"'], '"'"'SEALED_COMPRESSED_PIN'"'"')
    dec = zlib.decompressobj(); plain = dec.decompress(compressed, 2 * 1024 * 1024 + 1)
    check(len(plain) <= 2 * 1024 * 1024 and dec.eof and not dec.unconsumed_tail and not dec.unused_data, '"'"'SEALED_DECOMPRESSION_LIMIT'"'"')
    check(sha(plain) == BUNDLE_SHA, '"'"'SEALED_BUNDLE_PIN'"'"')
    bundle = parse(plain)
    check(type(bundle) is dict and set(bundle) == {'"'"'schema'"'"', '"'"'request_id'"'"', '"'"'hostname'"'"', '"'"'boot_id'"'"',
          '"'"'installer_name'"'"', '"'"'installer_sha256'"'"', '"'"'installer_bytes'"'"', '"'"'installer_b64'"'"'}, '"'"'SEALED_BUNDLE_FIELDS'"'"')
    check(bundle['"'"'schema'"'"'] == '"'"'nox.k1.sealed_apply_bundle.v1'"'"' and bundle['"'"'request_id'"'"'] == REQUEST_ID and
          bundle['"'"'hostname'"'"'] == HOST and bundle['"'"'boot_id'"'"'] == BOOT and bundle['"'"'installer_name'"'"'] == INSTALLER_NAME and
          bundle['"'"'installer_sha256'"'"'] == INSTALLER_SHA, '"'"'SEALED_BUNDLE_BINDING'"'"')
    source = base64.b64decode(bundle['"'"'installer_b64'"'"'], validate=True)
    check(0 < len(source) <= 512 * 1024 and len(source) == bundle['"'"'installer_bytes'"'"'] and sha(source) == INSTALLER_SHA,
          '"'"'PRIVATE_INSTALLER_PIN'"'"')
    return source

def secure_directory(path, create=False):
    current = Path('"'"'/'"'"')
    for part in Path(path).parts[1:]:
        check(part not in ('"'"'.'"'"', '"'"'..'"'"'), '"'"'DIRECTORY_PATH'"'"')
        current /= part
        if create:
            try: current.mkdir(mode=0o700)
            except FileExistsError: pass
        info = current.lstat()
        check(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and not stat.S_IMODE(info.st_mode) & 0o002,
              '"'"'STAGING_PARENT_PERMISSIONS'"'"')

def stage_once(source):
    base = Path('"'"'/workspace/nox/state/ops/recovery-startup-20261214'"'"')
    check(not os.path.lexists(base / REQUEST_ID), '"'"'PRIOR_INSTALLER_REQUEST_STATE'"'"')
    parent = base / '"'"'incoming'"'"'
    REPORT['"'"'native_mutation_attempted'"'"'] = True
    secure_directory(parent, create=True)
    target_dir = parent / REQUEST_ID
    check(not os.path.lexists(target_dir), '"'"'PRIOR_PRIVATE_STAGE'"'"')
    target_dir.mkdir(mode=0o700)
    secure_directory(target_dir)
    check(stat.S_IMODE(target_dir.lstat().st_mode) == 0o700, '"'"'FRESH_STAGE_MODE'"'"')
    target = target_dir / INSTALLER_NAME
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(fd, '"'"'wb'"'"') as stream:
        stream.write(source); stream.flush(); os.fsync(stream.fileno())
    copied, _ = file_bytes(str(target), 512 * 1024)
    check(sha(copied) == INSTALLER_SHA, '"'"'STAGED_INSTALLER_PIN'"'"')
    REPORT['"'"'private_payload_staged'"'"'] = True
    return target

CENSUS_CTL_PATH = '"'"'/usr/local/bin/supervisorctl'"'"'
CENSUS_CTL_SHA = '"'"'e8ffed288e3e5b627ece3cd753e1f7d49e186e5a8b4787733bb2902f164ae95e'"'"'
def boot_script_metadata():
    root = '"'"'/etc/vast_boot.d'"'"'; result = {'"'"'path'"'"': root, '"'"'status'"'"': '"'"'UNAVAILABLE'"'"', '"'"'files'"'"': [], '"'"'truncated'"'"': False}
    try:
        check(stat.S_ISDIR(os.lstat(root).st_mode), '"'"'BOOT_DIRECTORY_TYPE'"'"')
        names = []; seen = 0
        with os.scandir(root) as entries:
            for entry in entries:
                seen += 1
                if seen > 256 or len(names) >= 100: result['"'"'truncated'"'"'] = True; break
                if entry.name.endswith('"'"'.sh'"'"'): names.append(entry.name)
        for name in sorted(names):
            path = root + '"'"'/'"'"' + name; row = metadata(path); row['"'"'name'"'"'] = name
            try:
                raw, _ = file_bytes(path, 256 * 1024); row['"'"'sha256'"'"'] = sha(raw)
            except Exception as error: row['"'"'hash_error_type'"'"'] = type(error).__name__
            result['"'"'files'"'"'].append(row)
        result['"'"'status'"'"'] = '"'"'OBSERVED'"'"'
    except FileNotFoundError: result['"'"'status'"'"'] = '"'"'ABSENT'"'"'
    except Exception as error: result['"'"'error_type'"'"'] = type(error).__name__
    return result

def current_swarm_census():
    result = {'"'"'services'"'"': {}, '"'"'workers'"'"': [], '"'"'exact_worker_path_count'"'"': 0, '"'"'scan_errors'"'"': 0, '"'"'truncated'"'"': False}
    try:
        source, _ = file_bytes(CENSUS_CTL_PATH, 256 * 1024); check(sha(source) == CENSUS_CTL_SHA, '"'"'CENSUS_CTL_PIN'"'"')
        call = subprocess.run([CENSUS_CTL_PATH, '"'"'status'"'"', '"'"'nox_task_admin'"'"', '"'"'nox_subagents_scaler'"'"'], stdin=subprocess.DEVNULL,
            capture_output=True, timeout=8, env={'"'"'PATH'"'"': '"'"'/venv/main/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'"'"', '"'"'LANG'"'"': '"'"'C'"'"', '"'"'LC_ALL'"'"': '"'"'C'"'"'})
        check(len(call.stdout) <= 65536 and len(call.stderr) <= 65536, '"'"'CENSUS_STATUS_LIMIT'"'"')
        result['"'"'supervisor_exit_code'"'"'] = call.returncode
        for line in call.stdout.decode('"'"'utf-8'"'"', '"'"'replace'"'"').splitlines():
            words = line.split(); name = words[0].split('"'"':'"'"', 1)[0] if words else '"'"''"'"'
            if name not in ('"'"'nox_task_admin'"'"', '"'"'nox_subagents_scaler'"'"') or len(words) < 2: continue
            if words[1] not in ('"'"'RUNNING'"'"', '"'"'STARTING'"'"', '"'"'STOPPED'"'"', '"'"'BACKOFF'"'"', '"'"'EXITED'"'"', '"'"'FATAL'"'"', '"'"'STOPPING'"'"', '"'"'UNKNOWN'"'"'): continue
            hit = re.search(r'"'"'\bpid (\d+),'"'"', line)
            result['"'"'services'"'"'][name] = {'"'"'state'"'"': words[1], '"'"'pid'"'"': int(hit[1]) if hit else None}
    except Exception as error: result['"'"'supervisor_error_type'"'"'] = type(error).__name__
    deadline = time.monotonic() + 2; examined = 0
    for entry in Path('"'"'/proc'"'"').iterdir():
        if not entry.name.isdigit(): continue
        examined += 1
        if examined > 8192 or time.monotonic() > deadline: result['"'"'truncated'"'"'] = True; break
        try:
            with (entry / '"'"'cmdline'"'"').open('"'"'rb'"'"') as stream: raw = stream.read(8193)
            if len(raw) > 8192: result['"'"'scan_errors'"'"'] += 1; continue
            if b'"'"'/workspace/nox/agent/nox_ops/subagents/worker.py'"'"' not in raw.split(b'"'"'\0'"'"'): continue
            start = int((entry / '"'"'stat'"'"').read_text().rsplit('"'"')'"'"', 1)[1].split()[19])
            result['"'"'workers'"'"'].append({'"'"'pid'"'"': int(entry.name), '"'"'start_ticks'"'"': start})
        except (FileNotFoundError, ProcessLookupError): continue
        except OSError: result['"'"'scan_errors'"'"'] += 1
    result['"'"'workers'"'"'].sort(key=lambda row: row['"'"'pid'"'"']); result['"'"'exact_worker_path_count'"'"'] = len(result['"'"'workers'"'"'])
    return result

def encrypted_diagnostics(stdout, stderr):
    files = []
    for path in ('"'"'/workspace/nox/ops/nox_manager/nox_manager_loop.py'"'"', '"'"'/workspace/nox/web/pkg/server/chat_core.py'"'"'):
        try:
            raw, row = file_bytes(path, 2 * 1024 * 1024 if path == '"'"'/workspace/nox/web/pkg/server/chat_core.py'"'"' else 256 * 1024)
            row.update(sha256=sha(raw), content_b64=base64.b64encode(raw).decode('"'"'ascii'"'"'))
        except Exception as exc:
            row = {'"'"'path'"'"': path, '"'"'status'"'"': '"'"'UNAVAILABLE'"'"', '"'"'error_type'"'"': type(exc).__name__}
        files.append(row)
    detail = {'"'"'schema'"'"': '"'"'nox.k1.sealed_apply.detail.v1'"'"', '"'"'request_id'"'"': REQUEST_ID,
        '"'"'identity'"'"': REPORT['"'"'identity'"'"'], '"'"'files'"'"': files, '"'"'installer_exit_code'"'"': REPORT.get('"'"'installer_exit_code'"'"'),
        '"'"'boot_script_metadata'"'"': boot_script_metadata(), '"'"'swarm_census'"'"': current_swarm_census(),
        '"'"'metadata_only'"'"': [metadata('"'"'/opt/instance-tools/bin/boot_custom.sh'"'"'), metadata('"'"'/tmp/boot_custom.sh'"'"')],
        '"'"'stdout_b64'"'"': base64.b64encode(stdout[:65536]).decode('"'"'ascii'"'"'),
        '"'"'stderr_b64'"'"': base64.b64encode(stderr[:65536]).decode('"'"'ascii'"'"'),
        '"'"'stdout_truncated'"'"': len(stdout) > 65536, '"'"'stderr_truncated'"'"': len(stderr) > 65536}
    envelope = encode_envelope(zlib.compress(canonical(detail), 6))
    REPORT['"'"'encrypted_detail'"'"'] = envelope
    REPORT['"'"'encrypted_detail_sha256'"'"'] = sha(canonical(envelope))

def execute_fixed(target):
    stdout, stderr, child = b'"'"''"'"', b'"'"''"'"', None
    try:
        check(time.time() + 95 < DEADLINE, '"'"'INSUFFICIENT_EXECUTION_TTL'"'"')
        REPORT['"'"'execution_requested'"'"'] = True
        child = subprocess.Popen(['"'"'/usr/bin/python3'"'"', '"'"'-I'"'"', '"'"'-B'"'"', str(target), '"'"'--apply'"'"',
            '"'"'--request-id'"'"', REQUEST_ID, '"'"'--expected-source-sha256'"'"', INSTALLER_SHA],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env={'"'"'PATH'"'"': '"'"'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'"'"', '"'"'LANG'"'"': '"'"'C'"'"', '"'"'LC_ALL'"'"': '"'"'C'"'"'})
        stdout, stderr = child.communicate(timeout=75)
        REPORT.update(installer_exit_code=child.returncode, installer_stdout_sha256=sha(stdout), installer_stderr_sha256=sha(stderr))
        check(len(stdout) <= 1024 * 1024 and len(stderr) <= 1024 * 1024, '"'"'INSTALLER_OUTPUT_LIMIT'"'"')
        prefix = '"'"'NOX_K1_COMBANK_STATIC_RESTORE '"'"'
        frames = [line[len(prefix):] for line in stdout.decode('"'"'utf-8'"'"', '"'"'strict'"'"').splitlines() if line.startswith(prefix)]
        check(len(frames) == 1, '"'"'INSTALLER_RECEIPT_FRAME'"'"')
        receipt = parse(frames[0])
        check(type(receipt) is dict and set(receipt) <= RECEIPT_KEYS, '"'"'INSTALLER_RECEIPT_FIELDS'"'"')
        check(receipt.get('"'"'schema'"'"') == '"'"'nox.k1.combank_static_restore.v1'"'"' and receipt.get('"'"'mode'"'"') == '"'"'apply'"'"' and
              receipt.get('"'"'request_id'"'"') == REQUEST_ID and receipt.get('"'"'source_sha256'"'"') == INSTALLER_SHA and
              receipt.get('"'"'target_hostname_sha256'"'"') == sha(HOST.encode()) and receipt.get('"'"'boot_id_sha256'"'"') == sha(BOOT.encode()),
              '"'"'INSTALLER_RECEIPT_BINDING'"'"')
        check(all(receipt.get(key) is False for key in FALSE_FLAGS) and
              all(receipt.get(key) is True for key in []) and
              all(type(receipt.get(key)) is bool for key in ['"'"'native_mutation_attempted'"'"', '"'"'persistent_artifacts_written'"'"', '"'"'effects_unknown'"'"', '"'"'journal_claimed'"'"']) and
              all(type(receipt.get(key)) is int and receipt.get(key) == 0 for key in ZERO_FIELDS), '"'"'INSTALLER_ACCEPTANCE_SCOPE'"'"')
        check((child.returncode == 0 and receipt.get('"'"'status'"'"') in EXIT0_STATES) or
              (child.returncode == 2 and receipt.get('"'"'status'"'"') in EXIT2_STATES), '"'"'INSTALLER_STATUS_EXIT_BINDING'"'"')
        REPORT.update(status='"'"'APPLY_RECEIPT_OBSERVED'"'"', installer_receipt=receipt)
    finally:
        if child is not None and child.poll() is None:
            child.kill()
            stdout, stderr = child.communicate(timeout=5)
            REPORT.update(installer_exit_code=child.returncode, installer_stdout_sha256=sha(stdout), installer_stderr_sha256=sha(stderr))
        try: encrypted_diagnostics(stdout, stderr)
        except Exception as exc:
            REPORT['"'"'encrypted_detail_error'"'"'] = str(exc) if isinstance(exc, Hold) else type(exc).__name__

def main():
    live = {'"'"'hostname'"'"': socket.gethostname(), '"'"'uid'"'"': os.getuid(), '"'"'euid'"'"': os.geteuid(),
            '"'"'boot_id'"'"': Path('"'"'/proc/sys/kernel/random/boot_id'"'"').read_text().strip()}
    REPORT['"'"'identity'"'"'] = live
    check(live['"'"'hostname'"'"'] == HOST and live['"'"'uid'"'"'] == live['"'"'euid'"'"'] == 0 and live['"'"'boot_id'"'"'] == BOOT, '"'"'TARGET_BINDING'"'"')
    check(time.time() + 135 < DEADLINE, '"'"'SEALED_APPLY_EXPIRED'"'"')
    check(str(uuid.UUID(REQUEST_ID)) == REQUEST_ID, '"'"'CANONICAL_REQUEST_UUID'"'"')
    check(all(re.fullmatch(r'"'"'[0-9a-f]{64}'"'"', value) for value in (INSTALLER_SHA, BUNDLE_SHA, ENVELOPE_SHA)), '"'"'UNSEALED_APPLY'"'"')
    source = decrypt_fixed_input()
    target = stage_once(source)
    execute_fixed(target)

if __name__ == '"'"'__main__'"'"':
    try: main()
    except BaseException as exc:
        REPORT.update(status='"'"'UNKNOWN_RECONCILE'"'"' if REPORT['"'"'execution_requested'"'"'] else '"'"'HOLD'"'"',
                      reason=str(exc) if isinstance(exc, Hold) else type(exc).__name__)
    REPORT['"'"'observed_utc'"'"'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    print('"'"'NOX_K1_SEALED_APPLY '"'"' + canonical(REPORT).decode('"'"'ascii'"'"'), flush=True)
    raise SystemExit(0 if REPORT['"'"'status'"'"'] == '"'"'APPLY_RECEIPT_OBSERVED'"'"' else 75)'
