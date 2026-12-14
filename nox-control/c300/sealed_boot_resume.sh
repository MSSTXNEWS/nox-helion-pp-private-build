#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B -c '"""One fixed sealed K1 restore through existing C300; no arbitrary inputs or retry."""
import base64, datetime, hashlib, hmac, json, os, re, socket, stat, subprocess, sys, time, uuid, zlib
from pathlib import Path
HOST = '"'"'196be165daab'"'"'
BOOT = '"'"'be476d3b-8d66-42ec-ad1f-d5316694f7c5'"'"'
REQUEST_ID = '"'"'656d95a4-f3ce-442a-bcdb-c328f5886fb3'"'"'
INSTALLER_NAME = '"'"'INSTALL_BOOT_RESUME_K1_PRIVATE.py'"'"'
INSTALLER_SHA = '"'"'7ab5c955fc3e737c4730136bf442595efb91d6fc3b7050ac95f4b8b94b97a546'"'"'
BUNDLE_SHA = '"'"'a7c9d99e45389b7d790d724e04875b922b6b91e7c552ac86c8151126d1ffbb10'"'"'
ENVELOPE_SHA = '"'"'c8569923d568a5ac70a2ff467e738af35ad24b5d06cddb7b338ab1fe0f953c98'"'"'
INPUT_BYTES = 28413
SERVER_KEY = '"'"'/workspace/nox/state/ops/aci-transport-20261210/k1-private.pem'"'"'
SERVER_SHA = '"'"'9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c'"'"'
REPLY_SHA = '"'"'843aa83192aedd5984cbcad2fa4f332d52b0d96a4df5afa47b07ed1272146e21'"'"'
REPLY_PUBLIC = base64.b64decode('"'"'LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUFvejJONHhQUWpFOWorclllTHpuYgpSNWZyZmFRRjVPTXJmSzFWOXpVSHh0M3EwWWRQZUJRRFRBdkM5bitad2pPb3JzMmtwRW04dFR4UUo2N044aGcrCitvZEltTUFENmxTUEZCU1hrTFpKcVpSQ0cyenpkZEVybGRpMk5jVUo3c0E5RGJiRm40empERG5kcG1lenllQkUKM1k1QmdEc2dnQU8vN2NMV2FobEptOVkyTjJhdkEzeHZTQmVDVzdyZDc3Nmo4eGVxSGdHY0pRQk8rckd1enA2SwplTXJOS2NHWDBkU3F2TENJenVXTnVRY1BMSW5KOFdUZS9Ic3VFMng3eTlSbXl5ZElkWE5kd0Jvc1FEMGlBT1cvClV5Sm9aSk9QbXY2ajZNM0dPNEtJUXUrY0FnTCtWUmowZHBoSkJnMTFEZUptNFdjUi9MSEcwOHJzSjRjMEZDYkcKdW5yVW9qRE1iTVluSHdJd2EvbUtMZm5BQkFDM2lzbnpsQmFaaFlyMHFZcm81RUsyRE1mVnp2NzdvVXlWQytlOQp5Y0xIbFFJTkd0b0Q2bnVTdXk2ek80d2tWKzVoV3Nwa2R2cEJJTTdlYUg5ZkNEUkRvenFTbnJQLzF6WVdicjBCCmR5TGtTRnk5ZCs1S05SOUhadjVVQ3RlZFQxek9CWUFkUFV1cnZBVGVCeENWQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg=='"'"', validate=True)
CONTEXT = '"'"'NOX_CHANNEL_REPLY_V1:'"'"' + REQUEST_ID
REQUEST_CONTEXT = '"'"'NOX_CHANNEL_REQUEST_V1:'"'"' + REQUEST_ID
MAX_FILE = 512 * 1024
DEADLINE = datetime.datetime.fromisoformat('"'"'2026-12-14T19:15:00+00:00'"'"').timestamp()
RECEIPT_KEYS = set(['"'"'schema'"'"', '"'"'status'"'"', '"'"'mode'"'"', '"'"'request_id'"'"', '"'"'source_sha256'"'"', '"'"'target_hostname_sha256'"'"', '"'"'boot_id_sha256'"'"', '"'"'expires_utc'"'"', '"'"'native_mutation_attempted'"'"', '"'"'effects_unknown'"'"', '"'"'files_write_requested'"'"', '"'"'files_created'"'"', '"'"'files_existing_identical'"'"', '"'"'boot_chain'"'"', '"'"'callback_source_sha256'"'"', '"'"'hook_sha256'"'"', '"'"'hook_installed'"'"', '"'"'same_boot_callback_requested'"'"', '"'"'same_boot_callback_verified'"'"', '"'"'callback_result'"'"', '"'"'callback_exit_code'"'"', '"'"'callback_stdout_sha256'"'"', '"'"'callback_stderr_sha256'"'"', '"'"'coverage_sha256'"'"', '"'"'source_set_sha256'"'"', '"'"'python_identity'"'"', '"'"'provider_onstart_changed'"'"', '"'"'provider_stages_changed'"'"', '"'"'body_config_changed'"'"', '"'"'managed_generation_changed'"'"', '"'"'source_pin_migration_replayed'"'"', '"'"'ordinary_restart_hook_installed'"'"', '"'"'actual_restart_verified'"'"', '"'"'rootfs_recreation_supported'"'"', '"'"'new_daemon_or_queue_created'"'"', '"'"'authentication_changed'"'"', '"'"'capacity_changed'"'"', '"'"'bank_or_keys_created'"'"', '"'"'old_jobs_replayed'"'"', '"'"'native_admission_guards_preserved'"'"', '"'"'full_nox_acceptance_verified'"'"', '"'"'inference_calls'"'"', '"'"'tests_run'"'"', '"'"'reason'"'"'])
REPORT = {'"'"'schema'"'"': '"'"'nox.k1.sealed_apply.v1'"'"', '"'"'status'"'"': '"'"'HOLD'"'"', '"'"'request_id'"'"': REQUEST_ID, '"'"'identity'"'"': {}, '"'"'installer_sha256'"'"': INSTALLER_SHA, '"'"'bundle_sha256'"'"': BUNDLE_SHA, '"'"'input_envelope_sha256'"'"': ENVELOPE_SHA, '"'"'native_mutation_attempted'"'"': False, '"'"'private_payload_staged'"'"': False, '"'"'execution_requested'"'"': False, '"'"'native_workload_acceptance_verified'"'"': False}

FALSE_FLAGS = ['"'"'provider_onstart_changed'"'"', '"'"'provider_stages_changed'"'"', '"'"'body_config_changed'"'"', '"'"'managed_generation_changed'"'"', '"'"'source_pin_migration_replayed'"'"', '"'"'actual_restart_verified'"'"', '"'"'rootfs_recreation_supported'"'"', '"'"'new_daemon_or_queue_created'"'"', '"'"'authentication_changed'"'"', '"'"'capacity_changed'"'"', '"'"'bank_or_keys_created'"'"', '"'"'old_jobs_replayed'"'"', '"'"'full_nox_acceptance_verified'"'"']
ZERO_FIELDS = ['"'"'inference_calls'"'"', '"'"'tests_run'"'"']
EXIT0_STATES = ['"'"'READ_ONLY_BOOT_INSTALL_PLAN'"'"', '"'"'BOOT_HOOK_INSTALLED_SAME_BOOT_VERIFIED'"'"', '"'"'BOOT_HOOK_INSTALLED_CALLBACK_HOLD'"'"']
EXIT2_STATES = ['"'"'HOLD'"'"', '"'"'UNKNOWN_RECONCILE'"'"']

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

CALLBACK_RECEIPT_KEYS = ['"'"'schema'"'"', '"'"'status'"'"', '"'"'source_sha256'"'"', '"'"'callback_invoked'"'"', '"'"'boot_execution_verified'"'"', '"'"'reboot_verified'"'"', '"'"'scope'"'"', '"'"'target_hostname_sha256'"'"', '"'"'boot_id_sha256'"'"', '"'"'supervisor_pid'"'"', '"'"'supervisor_start_ticks'"'"', '"'"'incarnation_key'"'"', '"'"'service_start_requested'"'"', '"'"'profile_refresh_requested'"'"', '"'"'binding_write_requested'"'"', '"'"'body_service_state'"'"', '"'"'body_binding_changed'"'"', '"'"'embedding_binding_changed'"'"', '"'"'effects_unknown'"'"', '"'"'source_set_sha256'"'"', '"'"'body_binding'"'"', '"'"'embedding_binding'"'"', '"'"'coverage_complete'"'"', '"'"'body_state_before_sha256'"'"', '"'"'body_state_after_sha256'"'"', '"'"'coverage_before_sha256'"'"', '"'"'coverage_after_sha256'"'"', '"'"'managed_generation_changed'"'"', '"'"'source_pin_migration_replayed'"'"', '"'"'configs_changed'"'"', '"'"'owner_or_scaler_restarted'"'"', '"'"'curator_started'"'"', '"'"'capacity_changed'"'"', '"'"'authentication_changed'"'"', '"'"'native_admission_guards_preserved'"'"', '"'"'old_jobs_replayed'"'"', '"'"'bank_or_keys_created'"'"', '"'"'full_nox_acceptance_verified'"'"', '"'"'inference_calls'"'"', '"'"'tests_run'"'"', '"'"'reason'"'"']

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

    root = Path('"'"'/workspace/nox/state/task_admin'"'"')
    source = Path('"'"'/workspace/nox/agent/nox_ops/task_admin_owner.py'"'"')
    expected_source = '"'"'20bcd127c072e7b755a5f0b748df5c1f6871ddebad8cdb6b6b22c511ff343f04'"'"'
    result = {'"'"'schema'"'"': '"'"'nox.k1.owner_status_aggregate.v1'"'"', '"'"'status'"'"': '"'"'HOLD'"'"',
              '"'"'native_housekeeping_may_run'"'"': True, '"'"'rpc_send_attempted'"'"': False, '"'"'rpc_count'"'"': 0,
              '"'"'effects_unknown'"'"': False, '"'"'retries'"'"': 0, '"'"'registration_requested'"'"': False,
              '"'"'lease_requested'"'"': False, '"'"'forced_eligibility'"'"': False, '"'"'registry_file_read'"'"': False,
              '"'"'raw_owner_reply_returned'"'"': False, '"'"'native_acceptance_asserted'"'"': False,
              '"'"'owner_source_sha256'"'"': expected_source, '"'"'reason_coverage'"'"': '"'"'aggregate_conditions_only'"'"'}
    connection = None
    deadline = time.monotonic() + 6

    def need(condition, reason):
        if not condition:
            raise ValueError(reason)

    def trusted_parent(path):
        for parent in reversed((path,) + tuple(path.parents)):
            info = parent.lstat()
            need(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o002,
                 '"'"'UNTRUSTED_PARENT'"'"')

    def regular(path, maximum):
        trusted_parent(path.parent)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            before = os.fstat(fd)
            need(stat.S_ISREG(before.st_mode) and before.st_uid == 0 and before.st_nlink == 1
                 and not before.st_mode & 0o022 and before.st_size <= maximum, '"'"'UNSAFE_INPUT_FILE'"'"')
            raw = b'"'"''"'"'
            while len(raw) <= maximum:
                part = os.read(fd, min(65536, maximum + 1 - len(raw)))
                if not part: break
                raw += part
            after = os.fstat(fd)
            fields = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns)
            need(len(raw) <= maximum and fields(before) == fields(after), '"'"'INPUT_CHANGED'"'"')
            return raw
        finally:
            os.close(fd)

    def unique(pairs):
        value = dict(pairs)
        need(len(value) == len(pairs), '"'"'DUPLICATE_JSON_KEY'"'"')
        return value

    def decode(raw):
        return json.loads(raw.decode('"'"'utf-8'"'"'), object_pairs_hook=unique)

    def ticks(pid):
        text = Path('"'"'/proc'"'"', str(pid), '"'"'stat'"'"').read_text()
        return int(text.rsplit('"'"')'"'"', 1)[1].split()[19])

    def number(value):
        return type(value) in (int, float) and math.isfinite(value) and value >= 0

    def scalar_fields(value, names):
        if type(value) is not dict:
            return {}
        return {key: value[key] for key in names if key in value and
                (type(value[key]) is bool or number(value[key]) or value[key] is None)}

    try:
        need(os.getuid() == os.geteuid() == 0 and socket.gethostname() == '"'"'196be165daab'"'"', '"'"'TARGET_IDENTITY'"'"')
        need(Path('"'"'/proc/sys/kernel/random/boot_id'"'"').read_text().strip() ==
             '"'"'be476d3b-8d66-42ec-ad1f-d5316694f7c5'"'"', '"'"'TARGET_BOOT'"'"')
        need(hashlib.sha256(regular(source, 262144)).hexdigest() == expected_source, '"'"'OWNER_SOURCE_CHANGED'"'"')
        identity = decode(regular(root / '"'"'owner.identity.json'"'"', 8192))
        need(type(identity) is dict and identity.get('"'"'version'"'"') == 1 and
             type(identity.get('"'"'pid'"'"')) is int and identity['"'"'pid'"'"'] > 1 and
             type(identity.get('"'"'start_ticks'"'"')) is int and ticks(identity['"'"'pid'"'"']) == identity['"'"'start_ticks'"'"'],
             '"'"'OWNER_IDENTITY_UNPROVEN'"'"')
        socket_path = root / '"'"'owner.sock'"'"'
        need(identity.get('"'"'socket'"'"') == str(socket_path), '"'"'OWNER_SOCKET_BINDING'"'"')
        info = socket_path.lstat()
        need(stat.S_ISSOCK(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o077,
             '"'"'OWNER_SOCKET_IDENTITY'"'"')
        # Native status observes STOP and may reconcile leases itself. No marker
        # is removed and no permission to pull/begin/renew is requested here.
        stops = ('"'"'/run/nox/STOP'"'"', '"'"'/workspace/nox/STOP'"'"', '"'"'/workspace/nox/STOP_ALL'"'"',
                 '"'"'/workspace/nox/state/STOP'"'"', '"'"'/workspace/nox/state/STOP_ALL'"'"',
                 '"'"'/workspace/nox/state/NOX_STOP'"'"', '"'"'/workspace/nox/state/owner_stop.active'"'"',
                 '"'"'/workspace/nox/state/task_admin.off'"'"', '"'"'/workspace/nox/state/nox_subagents.off'"'"',
                 '"'"'/workspace/nox/state/agents.off'"'"')
        result['"'"'stop_marker_count'"'"'] = sum(os.path.lexists(path) for path in stops)
        result['"'"'owner_identity'"'"'] = {'"'"'pid'"'"': identity['"'"'pid'"'"'], '"'"'start_ticks'"'"': identity['"'"'start_ticks'"'"']}
        rid = '"'"'recovery-status-'"'"' + uuid.uuid4().hex
        request = {'"'"'v'"'"': 1, '"'"'op'"'"': '"'"'status'"'"', '"'"'rid'"'"': rid, '"'"'wid'"'"': '"'"'recovery_observer'"'"', '"'"'pid'"'"': os.getpid()}
        wire = json.dumps(request, sort_keys=True, separators=('"'"','"'"', '"'"':'"'"')).encode('"'"'ascii'"'"') + b'"'"'\n'"'"'
        connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        connection.settimeout(min(2, max(.1, deadline - time.monotonic())))
        connection.connect(str(socket_path))
        peer = struct.unpack('"'"'3i'"'"', connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        need(peer[0] == identity['"'"'pid'"'"'] and peer[1] == 0 and ticks(peer[0]) == identity['"'"'start_ticks'"'"'],
             '"'"'OWNER_SOCKET_PEER_CHANGED'"'"')
        need(time.monotonic() < deadline, '"'"'TIME_BUDGET'"'"')
        result.update(rpc_send_attempted=True, rpc_count=1, effects_unknown=True)
        connection.sendall(wire)
        raw = b'"'"''"'"'
        while b'"'"'\n'"'"' not in raw:
            remaining = deadline - time.monotonic()
            need(remaining > 0, '"'"'TIME_BUDGET'"'"')
            connection.settimeout(remaining)
            part = connection.recv(min(65536, 262145 - len(raw)))
            need(part, '"'"'INCOMPLETE_OWNER_FRAME'"'"')
            raw += part
            need(len(raw) <= 262144, '"'"'OWNER_RESPONSE_LIMIT'"'"')
        frame, suffix = raw.split(b'"'"'\n'"'"', 1)
        need(not suffix.strip(), '"'"'MULTIPLE_OWNER_FRAMES'"'"')
        reply = decode(frame)
        need(type(reply) is dict and reply.get('"'"'rid'"'"') == rid, '"'"'OWNER_REPLY_BINDING'"'"')
        result['"'"'reply_bytes'"'"'] = len(raw)
        result['"'"'reply_sha256'"'"'] = hashlib.sha256(raw).hexdigest()
        if reply.get('"'"'ok'"'"') is not True:
            result.update(status='"'"'OWNER_STATUS_REJECTED'"'"', effects_unknown=False)
            result['"'"'error_category'"'"'] = reply.get('"'"'error'"'"') if reply.get('"'"'error'"'"') in (
                '"'"'protocol_version'"'"', '"'"'peer_identity'"'"', '"'"'peer_process_gone'"'"', '"'"'worker_identity'"'"',
                '"'"'request_id'"'"', '"'"'request_id_conflict'"'"', '"'"'invalid_request'"'"') else '"'"'OWNER_REJECTED'"'"'
            return result
        producer = reply.get('"'"'producer'"'"')
        need(type(producer) is dict and producer.get('"'"'pid'"'"') == identity['"'"'pid'"'"'] and
             producer.get('"'"'start_ticks'"'"') == identity['"'"'start_ticks'"'"'] and ticks(identity['"'"'pid'"'"']) == identity['"'"'start_ticks'"'"'],
             '"'"'OWNER_REPLY_PRODUCER'"'"')
        need(number(reply.get('"'"'ts'"'"')) and 0 <= time.time() - reply['"'"'ts'"'"'] <= 10, '"'"'OWNER_REPLY_STALE'"'"')
        need(type(reply.get('"'"'acceptance_ready'"'"')) is bool, '"'"'ACCEPTANCE_READY_TYPE'"'"')
        counts = ('"'"'ready'"'"', '"'"'running'"'"', '"'"'claimed'"'"', '"'"'review'"'"', '"'"'unknown'"'"', '"'"'acceptance_reserved'"'"',
                  '"'"'native_accepted_count'"'"', '"'"'accepted_registry_rows'"'"')
        need(all(type(reply.get(key)) is int and reply[key] >= 0 for key in counts), '"'"'AGGREGATE_COUNT_TYPE'"'"')
        by_resource = reply.get('"'"'ready_by_resource'"'"')
        need(type(by_resource) is dict and all(type(by_resource.get(key)) is int and by_resource[key] >= 0
             for key in ('"'"'light'"'"', '"'"'cpu'"'"', '"'"'model'"'"')), '"'"'READY_RESOURCE_TYPE'"'"')
        result.update({key: reply[key] for key in counts})
        result.update(acceptance_ready=reply['"'"'acceptance_ready'"'"'], owner_observed_at=reply['"'"'ts'"'"'],
                      ready_by_resource={key: by_resource[key] for key in ('"'"'light'"'"', '"'"'cpu'"'"', '"'"'model'"'"')})
        result['"'"'resources'"'"'] = scalar_fields(reply.get('"'"'resources'"'"'), ('"'"'fresh'"'"', '"'"'resources_ok'"'"', '"'"'pool_cap'"'"',
            '"'"'cpu_permitted'"'"', '"'"'model_permitted'"'"', '"'"'chat_state'"'"', '"'"'chat_busy'"'"', '"'"'draw_busy'"'"', '"'"'background_slots_idle'"'"'))
        result['"'"'foreground'"'"'] = scalar_fields(reply.get('"'"'foreground'"'"'), ('"'"'roots_open'"'"', '"'"'reserved'"'"', '"'"'submitted'"'"', '"'"'unknown'"'"'))
        result['"'"'runtime'"'"'] = scalar_fields(reply.get('"'"'runtime_v5'"'"'), ('"'"'active_components'"'"', '"'"'capability_gaps'"'"', '"'"'completed_operations'"'"'))
        result['"'"'megaprint'"'"'] = scalar_fields(reply.get('"'"'megaprint'"'"'), ('"'"'enabled'"'"', '"'"'contracts'"'"', '"'"'not_issued'"'"',
            '"'"'unmapped'"'"', '"'"'ready'"'"', '"'"'running'"'"', '"'"'accepted'"'"', '"'"'failed'"'"', '"'"'waiting'"'"'))
        result['"'"'conditions'"'"'] = []
        if not reply['"'"'acceptance_ready'"'"']:
            result['"'"'conditions'"'"'].append('"'"'ACCEPTANCE_THREAD_UNAVAILABLE'"'"')
        if reply['"'"'ready'"'"'] == 0:
            result['"'"'conditions'"'"'].append('"'"'NO_ELIGIBLE_TASKS_REPORTED'"'"')
        if reply['"'"'unknown'"'"'] > 0:
            result['"'"'conditions'"'"'].append('"'"'UNRECONCILED_EFFECTS_PRESENT'"'"')
        if reply['"'"'resources'"'"'].get('"'"'chat_state'"'"') != 2 or reply['"'"'resources'"'"'].get('"'"'chat_busy'"'"') or reply['"'"'resources'"'"'].get('"'"'draw_busy'"'"'):
            result['"'"'conditions'"'"'].append('"'"'FOREGROUND_PRIORITY_MAY_FILTER_CPU_MODEL'"'"')
        result.update(status='"'"'OWNER_AGGREGATES_OBSERVED'"'"', effects_unknown=False)
    except Exception as error:
        result['"'"'status'"'"'] = '"'"'UNKNOWN_NATIVE_HOUSEKEEPING'"'"' if result['"'"'rpc_send_attempted'"'"'] else '"'"'HOLD'"'"'
        result['"'"'effects_unknown'"'"'] = result['"'"'rpc_send_attempted'"'"']
        reason = str(error)
        result['"'"'error_category'"'"'] = reason if isinstance(error, ValueError) and re.fullmatch(r'"'"'[A-Z0-9_]{1,80}'"'"', reason) else type(error).__name__
    finally:
        if connection is not None:
            connection.close()
    return result


def encrypted_diagnostics(stdout, stderr):
    files = []
    for path in ('"'"'/etc/vast_boot.d/00-00-nox-boot-resume.sh'"'"', '"'"'/workspace/nox/state/task_admin/serving_profile.v6.json'"'"', '"'"'/workspace/nox/state/core/chat_presence.coverage.json'"'"'):
        try:
            raw, row = file_bytes(path, 256 * 1024)
            row.update(sha256=sha(raw), content_b64=base64.b64encode(raw).decode('"'"'ascii'"'"'))
        except Exception as exc:
            row = {'"'"'path'"'"': path, '"'"'status'"'"': '"'"'UNAVAILABLE'"'"', '"'"'error_type'"'"': type(exc).__name__}
        files.append(row)
    detail = {'"'"'schema'"'"': '"'"'nox.k1.sealed_apply.detail.v1'"'"', '"'"'request_id'"'"': REQUEST_ID,
        '"'"'identity'"'"': REPORT['"'"'identity'"'"'], '"'"'files'"'"': files, '"'"'installer_exit_code'"'"': REPORT.get('"'"'installer_exit_code'"'"'),
        '"'"'owner_status_aggregate'"'"': owner_status_aggregate(),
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
        check(time.time() + 210 < DEADLINE, '"'"'INSUFFICIENT_EXECUTION_TTL'"'"')
        REPORT['"'"'execution_requested'"'"'] = True
        child = subprocess.Popen(['"'"'/usr/bin/python3'"'"', '"'"'-I'"'"', '"'"'-B'"'"', str(target), '"'"'--apply'"'"',
            '"'"'--request-id'"'"', REQUEST_ID, '"'"'--expected-source-sha256'"'"', INSTALLER_SHA],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env={'"'"'PATH'"'"': '"'"'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'"'"', '"'"'LANG'"'"': '"'"'C'"'"', '"'"'LC_ALL'"'"': '"'"'C'"'"'})
        stdout, stderr = child.communicate(timeout=190)
        REPORT.update(installer_exit_code=child.returncode, installer_stdout_sha256=sha(stdout), installer_stderr_sha256=sha(stderr))
        check(len(stdout) <= 1024 * 1024 and len(stderr) <= 1024 * 1024, '"'"'INSTALLER_OUTPUT_LIMIT'"'"')
        prefix = '"'"'NOX_K1_BOOT_INSTALL '"'"'
        frames = [line[len(prefix):] for line in stdout.decode('"'"'utf-8'"'"', '"'"'strict'"'"').splitlines() if line.startswith(prefix)]
        check(len(frames) == 1, '"'"'INSTALLER_RECEIPT_FRAME'"'"')
        receipt = parse(frames[0])
        check(type(receipt) is dict and set(receipt) <= RECEIPT_KEYS, '"'"'INSTALLER_RECEIPT_FIELDS'"'"')
        check(receipt.get('"'"'schema'"'"') == '"'"'nox.k1.boot_install.v1'"'"' and receipt.get('"'"'mode'"'"') == '"'"'apply'"'"' and
              receipt.get('"'"'request_id'"'"') == REQUEST_ID and receipt.get('"'"'source_sha256'"'"') == INSTALLER_SHA and
              receipt.get('"'"'target_hostname_sha256'"'"') == sha(HOST.encode()) and receipt.get('"'"'boot_id_sha256'"'"') == sha(BOOT.encode()),
              '"'"'INSTALLER_RECEIPT_BINDING'"'"')
        check(all(receipt.get(key) is False for key in FALSE_FLAGS) and
              all(receipt.get(key) is True for key in ['"'"'native_admission_guards_preserved'"'"']) and
              all(type(receipt.get(key)) is bool for key in ['"'"'native_mutation_attempted'"'"', '"'"'effects_unknown'"'"', '"'"'hook_installed'"'"', '"'"'ordinary_restart_hook_installed'"'"', '"'"'same_boot_callback_requested'"'"', '"'"'same_boot_callback_verified'"'"']) and
              all(type(receipt.get(key)) is int and receipt.get(key) == 0 for key in ZERO_FIELDS), '"'"'INSTALLER_ACCEPTANCE_SCOPE'"'"')
        check((child.returncode == 0 and receipt.get('"'"'status'"'"') in EXIT0_STATES) or
              (child.returncode == 2 and receipt.get('"'"'status'"'"') in EXIT2_STATES), '"'"'INSTALLER_STATUS_EXIT_BINDING'"'"')
        check(set(receipt) == RECEIPT_KEYS and receipt.get('"'"'expires_utc'"'"') == '"'"'2026-12-14T19:15:00Z'"'"' and
              receipt.get('"'"'callback_source_sha256'"'"') == '"'"'ab11186462a52776c82b7ceafc0cae03b36f7fed0bb5f4554fbcf0a834731bbb'"'"' and
              receipt.get('"'"'hook_sha256'"'"') == '"'"'6c3e5998fbe1c7c78d3c0531475aa42e9a8027eb87faaf88902d8afb5801247d'"'"', '"'"'BOOT_FIXED_CONTRACT'"'"')
        nested = receipt.get('"'"'callback_result'"'"')
        check(type(nested) is dict, '"'"'BOOT_CALLBACK_METADATA_TYPE'"'"')
        if nested:
            check(set(nested) == set(CALLBACK_RECEIPT_KEYS) and nested.get('"'"'schema'"'"') == '"'"'nox.k1.boot_resume.v1'"'"' and
                  nested.get('"'"'source_sha256'"'"') == receipt['"'"'callback_source_sha256'"'"'] and
                  nested.get('"'"'target_hostname_sha256'"'"') == sha(HOST.encode()) and nested.get('"'"'boot_id_sha256'"'"') == sha(BOOT.encode()) and
                  nested.get('"'"'scope'"'"') == '"'"'existing_body_cpu_binding'"'"' and nested.get('"'"'callback_invoked'"'"') is True and
                  nested.get('"'"'native_admission_guards_preserved'"'"') is True and
                  all(nested.get(k) is False for k in ('"'"'boot_execution_verified'"'"', '"'"'reboot_verified'"'"', '"'"'managed_generation_changed'"'"',
                      '"'"'source_pin_migration_replayed'"'"', '"'"'configs_changed'"'"', '"'"'owner_or_scaler_restarted'"'"', '"'"'curator_started'"'"', '"'"'capacity_changed'"'"',
                      '"'"'authentication_changed'"'"', '"'"'old_jobs_replayed'"'"', '"'"'bank_or_keys_created'"'"', '"'"'full_nox_acceptance_verified'"'"')) and
                  all(type(nested.get(k)) is int and nested[k] == 0 for k in ('"'"'inference_calls'"'"', '"'"'tests_run'"'"')), '"'"'BOOT_CALLBACK_RECEIPT_BINDING'"'"')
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
    check(time.time() + 250 < DEADLINE, '"'"'SEALED_APPLY_EXPIRED'"'"')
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
