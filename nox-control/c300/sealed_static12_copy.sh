#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B -c '"""One fixed sealed K1 restore through existing C300; no arbitrary inputs or retry."""
import base64, datetime, hashlib, hmac, json, os, re, socket, stat, subprocess, sys, time, uuid, zlib
from pathlib import Path
HOST = '"'"'196be165daab'"'"'
BOOT = '"'"'be476d3b-8d66-42ec-ad1f-d5316694f7c5'"'"'
REQUEST_ID = '"'"'90a765f7-5f8f-4b50-821b-654a172829b8'"'"'
INSTALLER_NAME = '"'"'RESTORE_COMBANK_STATIC12_COPY_PRIVATE.py'"'"'
INSTALLER_SHA = '"'"'f9f6acf1749136aee2c13999e1337d603357557fea0e7470c50d426e313db708'"'"'
BUNDLE_SHA = '"'"'f0914b63cb386605a0580e289a150aa6989eeadd82f64568db68ef3f131fb042'"'"'
ENVELOPE_SHA = '"'"'735fa4101453a23229323565c90cced90103542d98991240a5bf938671450f80'"'"'
INPUT_BYTES = 15017
SERVER_KEY = '"'"'/workspace/nox/state/ops/aci-transport-20261210/k1-private.pem'"'"'
SERVER_SHA = '"'"'9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c'"'"'
REPLY_SHA = '"'"'843aa83192aedd5984cbcad2fa4f332d52b0d96a4df5afa47b07ed1272146e21'"'"'
REPLY_PUBLIC = base64.b64decode('"'"'LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUFvejJONHhQUWpFOWorclllTHpuYgpSNWZyZmFRRjVPTXJmSzFWOXpVSHh0M3EwWWRQZUJRRFRBdkM5bitad2pPb3JzMmtwRW04dFR4UUo2N044aGcrCitvZEltTUFENmxTUEZCU1hrTFpKcVpSQ0cyenpkZEVybGRpMk5jVUo3c0E5RGJiRm40empERG5kcG1lenllQkUKM1k1QmdEc2dnQU8vN2NMV2FobEptOVkyTjJhdkEzeHZTQmVDVzdyZDc3Nmo4eGVxSGdHY0pRQk8rckd1enA2SwplTXJOS2NHWDBkU3F2TENJenVXTnVRY1BMSW5KOFdUZS9Ic3VFMng3eTlSbXl5ZElkWE5kd0Jvc1FEMGlBT1cvClV5Sm9aSk9QbXY2ajZNM0dPNEtJUXUrY0FnTCtWUmowZHBoSkJnMTFEZUptNFdjUi9MSEcwOHJzSjRjMEZDYkcKdW5yVW9qRE1iTVluSHdJd2EvbUtMZm5BQkFDM2lzbnpsQmFaaFlyMHFZcm81RUsyRE1mVnp2NzdvVXlWQytlOQp5Y0xIbFFJTkd0b0Q2bnVTdXk2ek80d2tWKzVoV3Nwa2R2cEJJTTdlYUg5ZkNEUkRvenFTbnJQLzF6WVdicjBCCmR5TGtTRnk5ZCs1S05SOUhadjVVQ3RlZFQxek9CWUFkUFV1cnZBVGVCeENWQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg=='"'"', validate=True)
CONTEXT = '"'"'NOX_CHANNEL_REPLY_V1:'"'"' + REQUEST_ID
REQUEST_CONTEXT = '"'"'NOX_CHANNEL_REQUEST_V1:'"'"' + REQUEST_ID
MAX_FILE = 512 * 1024
DEADLINE = datetime.datetime.fromisoformat('"'"'2026-12-14T19:30:00+00:00'"'"').timestamp()
RECEIPT_KEYS = set(['"'"'schema'"'"', '"'"'status'"'"', '"'"'mode'"'"', '"'"'request_id'"'"', '"'"'source_sha256'"'"', '"'"'source_manifest_sha256'"'"', '"'"'target_hostname_sha256'"'"', '"'"'boot_id_sha256'"'"', '"'"'native_mutation_attempted'"'"', '"'"'persistent_artifacts_written'"'"', '"'"'effects_unknown'"'"', '"'"'journal_claimed'"'"', '"'"'pending_operation'"'"', '"'"'preflight'"'"', '"'"'files_written'"'"', '"'"'files_existing_identical'"'"', '"'"'directories_created'"'"', '"'"'conflicts'"'"', '"'"'static_files_verified'"'"', '"'"'selected_static_files'"'"', '"'"'source_files_verified'"'"', '"'"'source_bytes_read'"'"', '"'"'total_required_static_files'"'"', '"'"'previously_verified_static_files'"'"', '"'"'remaining_static_files_outside_this_copy'"'"', '"'"'restored_code_executed'"'"', '"'"'services_changed'"'"', '"'"'acceptance_enabled'"'"', '"'"'bank_or_keys_created'"'"', '"'"'admissions_created'"'"', '"'"'native_workload_acceptance'"'"', '"'"'full_nox_acceptance_verified'"'"', '"'"'inference_calls'"'"', '"'"'tests_run'"'"', '"'"'reason'"'"', '"'"'private_receipt_save_failed'"'"', '"'"'observed_utc'"'"'])
REPORT = {'"'"'schema'"'"': '"'"'nox.k1.sealed_apply.v1'"'"', '"'"'status'"'"': '"'"'HOLD'"'"', '"'"'request_id'"'"': REQUEST_ID, '"'"'identity'"'"': {}, '"'"'installer_sha256'"'"': INSTALLER_SHA, '"'"'bundle_sha256'"'"': BUNDLE_SHA, '"'"'input_envelope_sha256'"'"': ENVELOPE_SHA, '"'"'native_mutation_attempted'"'"': False, '"'"'private_payload_staged'"'"': False, '"'"'execution_requested'"'"': False, '"'"'native_workload_acceptance_verified'"'"': False}

FALSE_FLAGS = ['"'"'restored_code_executed'"'"', '"'"'services_changed'"'"', '"'"'acceptance_enabled'"'"', '"'"'bank_or_keys_created'"'"', '"'"'admissions_created'"'"', '"'"'native_workload_acceptance'"'"', '"'"'full_nox_acceptance_verified'"'"']
ZERO_FIELDS = ['"'"'inference_calls'"'"', '"'"'tests_run'"'"']
EXIT0_STATES = ['"'"'STATIC12_PLAN_ONLY'"'"', '"'"'STATIC12_RESTORED'"'"', '"'"'STATIC12_ALREADY_PRESENT'"'"']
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
    check(len(run.stdout) <= 4 * 1024 * 1024, '"'"'OPENSSL_OUTPUT_LIMIT'"'"')
    return run.stdout

def encode_envelope(raw):
    # Compatible with the existing nox.aci.confidential-transport.v1 format.
    check(0 < len(raw) <= 3 * 1024 * 1024 and sha(REPLY_PUBLIC) == REPLY_SHA, '"'"'REPLY_INPUT_OR_RECIPIENT'"'"')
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

"""Bounded inert search for six pinned historical COMBANK JSON files.

Define-only helper for the existing encrypted courier. New roots are searched
first; previously scanned state/backup roots are read only for new filename
variants, not their already checked exact basenames. It executes no recovered
source, opens no key or database, changes no state, and returns bytes only when
their SHA-256 is one of the six fixed historical pins below. Exact original
sizes are unavailable; the 1 MiB per-file limit is the incumbent protocol limit.
"""


def exact6_json_search():
    import base64
    import hashlib
    import os
    import stat
    import time

    expected = {
        '"'"'scoped-v86-v1/policy.json'"'"': '"'"'20885908375cd685c87b461e315c1d5a92e4e5c12935c265dbbddee9ab0345e4'"'"',
        '"'"'scoped-v86-v1/plan.json'"'"': '"'"'e88de362cf794f0ac184402ae43e87916ef407a7df5ce68b1fd006337fe39175'"'"',
        '"'"'scoped-v86-v1/activation.json'"'"': '"'"'54d4c73ae7990d891937c4ecb0ed9e38229eb2d3dd4b6fe4dc67cf3824fab56f'"'"',
        '"'"'scoped-load22-v1/policy.json'"'"': '"'"'898e289edb568610896f834ed3cb0f32d037b4ad60bb8f2aedae255c08ffc31f'"'"',
        '"'"'scoped-load22-v1/plan.json'"'"': '"'"'e7fa52f816d30e157a8bc5d1ac723b752946c24e58c495a13d2d21810cca7f06'"'"',
        '"'"'scoped-load22-v1/activation.json'"'"': '"'"'b8a56a4e9bb61a5f8609059a9311fb470e140a8ee531c379d3aebde68b718a5c'"'"',
    }
    by_sha = {digest: target for target, digest in expected.items()}
    basenames = {'"'"'policy.json'"'"', '"'"'plan.json'"'"', '"'"'activation.json'"'"'}
    max_file = 1048576
    max_read = 64 * 1048576
    max_return = 2 * 1048576
    started = time.monotonic()
    deadline = started + 8.0
    result = {
        '"'"'schema'"'"': '"'"'nox.k1.exact6_json_search.v1'"'"', '"'"'status'"'"': '"'"'OBSERVED'"'"',
        '"'"'source_authority_sha256'"'"': '"'"'eae63e2ecdafb1c15be1550c3e1d377434f7e6478cb194305a0d2500db177bee'"'"',
        '"'"'exact_original_sizes_known'"'"': False, '"'"'expected_file_count'"'"': 6,
        '"'"'search_scope'"'"': '"'"'/workspace/nox technical directories, then prior state roots with new filename variants'"'"',
        '"'"'previous_exact_scan_request_id'"'"': '"'"'60d8e422-869f-4a05-a0c8-19d5a0ab98c9'"'"',
        '"'"'filename_selection'"'"': '"'"'.json names containing policy, plan, activation, v86 or load22'"'"',
        '"'"'roots'"'"': [], '"'"'files'"'"': [], '"'"'entries_examined'"'"': 0, '"'"'directories_scanned'"'"': 0,
        '"'"'candidate_files'"'"': 0, '"'"'files_hashed'"'"': 0, '"'"'bytes_read'"'"': 0, '"'"'bytes_returned'"'"': 0,
        '"'"'skipped_directories'"'"': 0, '"'"'skipped_nonregular'"'"': 0, '"'"'skipped_sizes'"'"': 0,
        '"'"'errors'"'"': 0, '"'"'truncated'"'"': False, '"'"'truncated_reasons'"'"': [],
        '"'"'limits'"'"': {'"'"'entries'"'"': 1000000, '"'"'seconds'"'"': 8, '"'"'depth'"'"': 64, '"'"'candidates'"'"': 512,
                   '"'"'per_file_bytes'"'"': max_file, '"'"'read_bytes'"'"': max_read, '"'"'return_bytes'"'"': max_return},
        '"'"'matched_count'"'"': 0, '"'"'returned_count'"'"': 0, '"'"'missing_targets'"'"': [],
        '"'"'remaining_frontier'"'"': [], '"'"'native_mutations'"'"': False, '"'"'owner_rpc_attempted'"'"': False,
        '"'"'private_key_bytes_read'"'"': False, '"'"'bank_bytes_read'"'"': False,
        '"'"'unmatched_contents_returned'"'"': False, '"'"'restored_code_executed'"'"': False,
        '"'"'followed_symlinks'"'"': False,
    }
    previous_roots = {'"'"'state'"'"', '"'"'backups'"'"', '"'"'backup'"'"', '"'"'external'"'"'}
    roots = [('"'"'config'"'"',), ('"'"'configs'"'"',), ('"'"'releases'"'"',), ('"'"'release'"'"',), ('"'"'packages'"'"',),
             ('"'"'package'"'"',), ('"'"'compat'"'"',), ('"'"'ops'"'"',), (),
             ('"'"'state'"'"',), ('"'"'backups'"'"',), ('"'"'backup'"'"',), ('"'"'external'"'"',)]
    prune = {'"'"'node_modules'"'"', '"'"'.git'"'"', '"'"'.hg'"'"', '"'"'.svn'"'"', '"'"'__pycache__'"'"', '"'"'.cache'"'"', '"'"'cache'"'"', '"'"'caches'"'"',
             '"'"'models'"'"', '"'"'weights'"'"', '"'"'model_assets'"'"', '"'"'huggingface'"'"', '"'"'hf_cache'"'"', '"'"'torch_cache'"'"',
             '"'"'site-packages'"'"', '"'"'venv'"'"', '"'"'.venv'"'"', '"'"'venv_mem'"'"', '"'"'.npm'"'"', '"'"'.yarn'"'"',
             '"'"'.ssh'"'"', '"'"'.gnupg'"'"', '"'"'.aws'"'"', '"'"'.azure'"'"', '"'"'.kube'"'"', '"'"'.docker'"'"',
             '"'"'secrets'"'"', '"'"'credentials'"'"', '"'"'private_state'"'"', '"'"'private'"'"', '"'"'personal'"'"',
             '"'"'data'"'"', '"'"'memory'"'"', '"'"'memories'"'"', '"'"'soul'"'"', '"'"'history'"'"', '"'"'user_data'"'"',
             '"'"'conversations'"'"', '"'"'chats'"'"', '"'"'dialogues'"'"', '"'"'corpus'"'"', '"'"'logs'"'"'}
    dir_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    file_flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
    seen = set()
    found = set()
    active = []
    base_fd = None

    def mark_truncated(reason):
        result['"'"'truncated'"'"'] = True
        if reason not in result['"'"'truncated_reasons'"'"']:
            result['"'"'truncated_reasons'"'"'].append(reason)

    def exhausted():
        if len(found) == 6:
            return True
        if time.monotonic() >= deadline:
            mark_truncated('"'"'TIME_LIMIT'"'"'); return True
        if result['"'"'entries_examined'"'"'] >= 1000000:
            mark_truncated('"'"'ENTRY_LIMIT'"'"'); return True
        if result['"'"'candidate_files'"'"'] >= 512:
            mark_truncated('"'"'CANDIDATE_LIMIT'"'"'); return True
        if result['"'"'bytes_read'"'"'] >= max_read:
            mark_truncated('"'"'READ_BYTE_LIMIT'"'"'); return True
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
        result['"'"'directories_scanned'"'"'] += 1
        active.append((fd, iterator, path, depth))

    def identity(info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
                info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_nlink)

    def inspect_file(parent_fd, name, path):
        result['"'"'candidate_files'"'"'] += 1
        before_path = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        if not stat.S_ISREG(before_path.st_mode):
            result['"'"'skipped_nonregular'"'"'] += 1; return
        if not 1 <= before_path.st_size <= max_file:
            result['"'"'skipped_sizes'"'"'] += 1; return
        if result['"'"'bytes_read'"'"'] + before_path.st_size + 1 > max_read:
            mark_truncated('"'"'READ_BYTE_LIMIT'"'"'); return
        fd = os.open(name, file_flags, dir_fd=parent_fd)
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or identity(before) != identity(before_path):
                result['"'"'errors'"'"'] += 1; return
            raw = bytearray()
            while len(raw) <= before.st_size:
                if time.monotonic() >= deadline:
                    mark_truncated('"'"'TIME_LIMIT'"'"'); return
                block = os.read(fd, min(65536, before.st_size + 1 - len(raw)))
                result['"'"'bytes_read'"'"'] += len(block)
                if not block:
                    break
                raw.extend(block)
            after = os.fstat(fd)
            after_path = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
            if len(raw) != before.st_size or identity(before) != identity(after) or identity(after) != identity(after_path):
                result['"'"'errors'"'"'] += 1; return
            digest = hashlib.sha256(raw).hexdigest()
            result['"'"'files_hashed'"'"'] += 1
            target = by_sha.get(digest)
            if target is None or target in found:
                return
            found.add(target)
            row = {'"'"'source_path'"'"': path, '"'"'target_path'"'"': '"'"'/opt/nox-kombank-intake-v10e/'"'"' + target,
                   '"'"'sha256'"'"': digest, '"'"'bytes'"'"': len(raw), '"'"'uid'"'"': before.st_uid, '"'"'gid'"'"': before.st_gid,
                   '"'"'mode'"'"': format(stat.S_IMODE(before.st_mode), '"'"'04o'"'"'), '"'"'content_returned'"'"': False}
            if result['"'"'bytes_returned'"'"'] + len(raw) <= max_return:
                row['"'"'content_b64'"'"'] = base64.b64encode(raw).decode('"'"'ascii'"'"')
                row['"'"'content_returned'"'"'] = True
                result['"'"'bytes_returned'"'"'] += len(raw)
                result['"'"'returned_count'"'"'] += 1
            else:
                mark_truncated('"'"'RETURN_BYTE_LIMIT'"'"')
            result['"'"'files'"'"'].append(row)
        finally:
            os.close(fd)

    try:
        slash_fd = os.open('"'"'/'"'"', dir_flags)
        try:
            workspace_fd = os.open('"'"'workspace'"'"', dir_flags, dir_fd=slash_fd)
            try:
                base_fd = os.open('"'"'nox'"'"', dir_flags, dir_fd=workspace_fd)
            finally:
                os.close(workspace_fd)
        finally:
            os.close(slash_fd)
        for parts in roots:
            if exhausted():
                break
            path = '"'"'/workspace/nox'"'"' + ('"'"'/'"'"' + '"'"'/'"'"'.join(parts) if parts else '"'"''"'"')
            variants_only = bool(parts and parts[0] in previous_roots)
            before_entries = result['"'"'entries_examined'"'"']
            root_row = {'"'"'path'"'"': path, '"'"'status'"'"': '"'"'UNAVAILABLE'"'"',
                        '"'"'filename_mode'"'"': '"'"'variants_only'"'"' if variants_only else '"'"'exact_and_variants'"'"'}
            result['"'"'roots'"'"'].append(root_row)
            try:
                push(open_relative(parts), path, 0)
                root_row['"'"'status'"'"'] = '"'"'SCANNED'"'"'
                while active and not exhausted():
                    fd, entries, current, depth = active[-1]
                    try:
                        entry = next(entries)
                    except StopIteration:
                        entries.close(); os.close(fd); active.pop(); continue
                    result['"'"'entries_examined'"'"'] += 1
                    name = entry.name
                    child = current + '"'"'/'"'"' + name
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            lower = name.lower()
                            if current == '"'"'/workspace/nox'"'"' and name in previous_roots:
                                result['"'"'skipped_directories'"'"'] += 1; continue
                            if lower in prune or lower.startswith(('"'"'venv_'"'"', '"'"'.venv'"'"', '"'"'models--'"'"', '"'"'weights_'"'"', '"'"'weights-'"'"')):
                                result['"'"'skipped_directories'"'"'] += 1; continue
                            if depth >= 64:
                                mark_truncated('"'"'DEPTH_LIMIT'"'"'); continue
                            push(os.open(name, dir_flags, dir_fd=fd), child, depth + 1)
                        elif name.lower().endswith('"'"'.json'"'"'):
                            lower = name.lower()
                            selected = any(word in lower for word in ('"'"'policy'"'"', '"'"'plan'"'"', '"'"'activation'"'"', '"'"'v86'"'"', '"'"'load22'"'"'))
                            if selected and not (variants_only and name in basenames):
                                inspect_file(fd, name, child)
                    except OSError:
                        result['"'"'errors'"'"'] += 1
                if active and len(found) != 6:
                    root_row['"'"'status'"'"'] = '"'"'PARTIAL'"'"'
                    result['"'"'remaining_frontier'"'"'] = [item[2] for item in active[-16:]]
            except FileNotFoundError:
                root_row['"'"'status'"'"'] = '"'"'ABSENT'"'"'
            except OSError:
                result['"'"'errors'"'"'] += 1
            finally:
                root_row['"'"'entries_examined'"'"'] = result['"'"'entries_examined'"'"'] - before_entries
                while active:
                    fd, entries, _, _ = active.pop()
                    entries.close(); os.close(fd)
    except OSError:
        result['"'"'errors'"'"'] += 1
        result['"'"'status'"'"'] = '"'"'UNAVAILABLE'"'"'
    finally:
        if base_fd is not None:
            os.close(base_fd)
    result['"'"'matched_count'"'"'] = len(found)
    result['"'"'missing_targets'"'"'] = ['"'"'/opt/nox-kombank-intake-v10e/'"'"' + x for x in expected if x not in found]
    result['"'"'elapsed_ms'"'"'] = round((time.monotonic() - started) * 1000)
    if result['"'"'status'"'"'] != '"'"'UNAVAILABLE'"'"':
        result['"'"'status'"'"'] = ('"'"'EXACT_MATCHES_FOUND'"'"' if found else '"'"'NO_EXACT_MATCH_IN_SCANNED_ROOTS'"'"')
        if result['"'"'truncated'"'"'] or result['"'"'errors'"'"']:
            result['"'"'status'"'"'] = '"'"'PARTIAL'"'"'
    return result


def encrypted_diagnostics(stdout, stderr):
    files = []
    for path in ():
        try:
            raw, row = file_bytes(path, 256 * 1024)
            row.update(sha256=sha(raw), content_b64=base64.b64encode(raw).decode('"'"'ascii'"'"'))
        except Exception as exc:
            row = {'"'"'path'"'"': path, '"'"'status'"'"': '"'"'UNAVAILABLE'"'"', '"'"'error_type'"'"': type(exc).__name__}
        files.append(row)
    detail = {'"'"'schema'"'"': '"'"'nox.k1.sealed_apply.detail.v1'"'"', '"'"'request_id'"'"': REQUEST_ID,
        '"'"'identity'"'"': REPORT['"'"'identity'"'"'], '"'"'files'"'"': files, '"'"'installer_exit_code'"'"': REPORT.get('"'"'installer_exit_code'"'"'),
        '"'"'exact6_json_search'"'"': exact6_json_search(),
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
        prefix = '"'"'NOX_K1_COMBANK_STATIC_COPY '"'"'
        frames = [line[len(prefix):] for line in stdout.decode('"'"'utf-8'"'"', '"'"'strict'"'"').splitlines() if line.startswith(prefix)]
        check(len(frames) == 1, '"'"'INSTALLER_RECEIPT_FRAME'"'"')
        receipt = parse(frames[0])
        check(type(receipt) is dict and set(receipt) <= RECEIPT_KEYS, '"'"'INSTALLER_RECEIPT_FIELDS'"'"')
        check(receipt.get('"'"'schema'"'"') == '"'"'nox.k1.combank_static_copy.v1'"'"' and receipt.get('"'"'mode'"'"') == '"'"'apply'"'"' and
              receipt.get('"'"'request_id'"'"') == REQUEST_ID and receipt.get('"'"'source_sha256'"'"') == INSTALLER_SHA and
              receipt.get('"'"'target_hostname_sha256'"'"') == sha(HOST.encode()) and receipt.get('"'"'boot_id_sha256'"'"') == sha(BOOT.encode()),
              '"'"'INSTALLER_RECEIPT_BINDING'"'"')
        check(all(receipt.get(key) is False for key in FALSE_FLAGS) and
              all(receipt.get(key) is True for key in []) and
              all(type(receipt.get(key)) is bool for key in ['"'"'native_mutation_attempted'"'"', '"'"'persistent_artifacts_written'"'"', '"'"'effects_unknown'"'"', '"'"'journal_claimed'"'"']) and
              all(type(receipt.get(key)) is int and receipt.get(key) == 0 for key in ZERO_FIELDS), '"'"'INSTALLER_ACCEPTANCE_SCOPE'"'"')
        check((child.returncode == 0 and receipt.get('"'"'status'"'"') in EXIT0_STATES) or
              (child.returncode == 2 and receipt.get('"'"'status'"'"') in EXIT2_STATES), '"'"'INSTALLER_STATUS_EXIT_BINDING'"'"')
        check(receipt.get('"'"'source_manifest_sha256'"'"') == '"'"'549d44b0ec1d51c029521cc91c61cea985f55eb4410e0e4c7848764a14d1a71c'"'"' and
              type(receipt.get('"'"'selected_static_files'"'"')) is int and receipt['"'"'selected_static_files'"'"'] == 12 and
              receipt.get('"'"'total_required_static_files'"'"') == 37 and receipt.get('"'"'previously_verified_static_files'"'"') == 19 and
              receipt.get('"'"'remaining_static_files_outside_this_copy'"'"') == 6 and
              type(receipt.get('"'"'source_files_verified'"'"')) is int and 0 <= receipt['"'"'source_files_verified'"'"'] <= 12 and
              type(receipt.get('"'"'static_files_verified'"'"')) is int and 0 <= receipt['"'"'static_files_verified'"'"'] <= 12 and
              type(receipt.get('"'"'source_bytes_read'"'"')) is int and receipt['"'"'source_bytes_read'"'"'] in (0, 1094155), '"'"'STATIC12_FIXED_COPY_SCOPE'"'"')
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
