#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B -c '"""Unsealed fixed cleanup carrier template. Requires reviewed exact source and receipt contract before use."""
import base64, datetime, hashlib, hmac, json, os, re, socket, stat, subprocess, sys, time, zlib
from pathlib import Path

# Fixed request, ciphertext, source and public-recipient constants inserted by the local builder.
REQUEST_ID = '"'"'d9100869-c739-47d3-8e05-ca63686d132f'"'"'
EXPIRES_UTC = '"'"'2026-12-15T03:00:00Z'"'"'
INPUT_BYTES = 13309
INPUT_SHA = '"'"'5d92114701e1fd4812229fb3488d9e9f7f604107390fbae7bd07d6b440a37bec'"'"'
PACKED_BYTES = 9255
PACKED_SHA = '"'"'509c1da698c824f6ef7d60d8c07a1f95ebcc9025df79b651e2893a2bfc95d5dd'"'"'
SOURCE_BYTES = 32436
SOURCE_SHA = '"'"'55bd64833e8162827a271d92575173119caf8721eaaa038fcb66e3096b05d1b9'"'"'
SERVER_PUBLIC_SHA = '"'"'9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c'"'"'
REPLY_SHA = '"'"'21243b35f76634f6a242bcae12cab052e372e954b8de2b8cbf503091e409291c'"'"'
RECEIPT_KEYS = {'"'"'service_actions_requested'"'"', '"'"'observed_free_delta'"'"', '"'"'observed_free_before'"'"', '"'"'effects_unknown'"'"', '"'"'schema'"'"', '"'"'mode'"'"', '"'"'owner_rpc_count'"'"', '"'"'native_workload_acceptance'"'"', '"'"'expires_utc'"'"', '"'"'status'"'"', '"'"'private_key_contents_read'"'"', '"'"'details_saved'"'"', '"'"'manifest_sha256'"'"', '"'"'target_unlink_requested'"'"', '"'"'deleted_count'"'"', '"'"'interpreter_changed'"'"', '"'"'native_mutation_attempted'"'"', '"'"'reason'"'"', '"'"'target_hostname_sha256'"'"', '"'"'source_sha256'"'"', '"'"'request_journal_created'"'"', '"'"'retained_copy_verified'"'"', '"'"'private_receipt_save_failed'"'"', '"'"'observed_free_after'"'"', '"'"'skipped_count'"'"', '"'"'request_id'"'"', '"'"'boot_id_sha256'"'"', '"'"'model_requests_sent'"'"', '"'"'full_nox_acceptance_verified'"'"', '"'"'queues_or_history_modified'"'"', '"'"'expected_allocated_bytes'"'"', '"'"'expected_targets'"'"'}
REQUIRED_KEYS = {'"'"'service_actions_requested'"'"', '"'"'observed_free_delta'"'"', '"'"'observed_free_before'"'"', '"'"'effects_unknown'"'"', '"'"'schema'"'"', '"'"'mode'"'"', '"'"'owner_rpc_count'"'"', '"'"'native_workload_acceptance'"'"', '"'"'expires_utc'"'"', '"'"'status'"'"', '"'"'private_key_contents_read'"'"', '"'"'details_saved'"'"', '"'"'manifest_sha256'"'"', '"'"'target_unlink_requested'"'"', '"'"'deleted_count'"'"', '"'"'interpreter_changed'"'"', '"'"'native_mutation_attempted'"'"', '"'"'target_hostname_sha256'"'"', '"'"'source_sha256'"'"', '"'"'request_journal_created'"'"', '"'"'retained_copy_verified'"'"', '"'"'observed_free_after'"'"', '"'"'skipped_count'"'"', '"'"'request_id'"'"', '"'"'boot_id_sha256'"'"', '"'"'model_requests_sent'"'"', '"'"'full_nox_acceptance_verified'"'"', '"'"'queues_or_history_modified'"'"', '"'"'expected_allocated_bytes'"'"'}
MANIFEST_SHA = '"'"'e7c4e1740376f146da73b885e14175129dec5872ac2950d713275eaea60d70ce'"'"'
REPLY_PUBLIC = base64.b64decode('"'"'LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUE0MGdOaWZnYUZWSDZNenYzaWlWcwp4T1BQYTBuQW1mc3RJbkcxOFo3R2t6SFd1MUQyMFZraVRqL3NEUXpBZUhLRlYyclRsTk5QYXNXSkx5WWZXQzVlClNzVTFoRWpmWjdyWGNKd2MrZ0RuNW05K1Evb250UW82bE5HbWlHMEQyV1B4ajZueExDbWVxOGt6Wk1LcTBlRkoKOW5YS1RyUUc2NXdkNFQyaSsrQjUyeXZIa0ZSeWhGdlEyL0Nka2lUekZrMmJTVFZTeUFraXN4WUk3WGFZZEtLYgpZZkJqYXFmOTRnUENtSGdWZk1MaUFJT2NqUjc2OXhJSjVvMFFVWEJYbWVWSkQ4VFMzZHUwdGpkMmNHaVVRVHB1CkJjT3BpaHdEZ3pueC9uSTM5UHhCcnRmR3FoWUZwblBlMjVHSjY2aGZOSmlieHF2UmY3TGllZ28rcE13MFBZNE4KTy9sVTk5Tk5lK3pES2xHQ3RzNjQrdHFpd0dtUlBqaHhaL25YbFBHWXM4elpYVkpGMUxLOVJ4S2J3RlhYVUR6TgpnVkZRSGlmeTVsR2hBdUd3eUd4ZUtJcW8vZG92UXU3dmZPbC8vbnJhTzJacGF6Zm44Ty9pdTBwVG1BaHJmT3NvCmltQTRvL08zdVBGWnArZEZDMjlmYU1WZGhLeE1aa0RzQVVJVWhnK0lBSUIxQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg=='"'"', validate=True)

CONTEXT = '"'"'NOX_CHANNEL_REPLY_V1:'"'"' + REQUEST_ID
HOST = '"'"'196be165daab'"'"'
BOOT = '"'"'be476d3b-8d66-42ec-ad1f-d5316694f7c5'"'"'
SERVER_KEY = '"'"'/workspace/nox/state/ops/aci-transport-20261210/k1-private.pem'"'"'
BASE = Path('"'"'/workspace/nox/state/ops/recovery-startup-20261214'"'"')
INCOMING = BASE / '"'"'incoming'"'"'
STAGING = INCOMING / REQUEST_ID
SOURCE = STAGING / '"'"'CLEANUP_OLD_STAGING_K1_PRIVATE.py'"'"'
REPORT = dict(schema='"'"'nox.k1.sealed_cleanup_apply.v1'"'"', status='"'"'HOLD'"'"',
    request_id=REQUEST_ID, expires_utc=EXPIRES_UTC, source_sha256=SOURCE_SHA,
    identity={}, private_file_staged=False, private_execution_requested=False,
    native_receipt_status=None, native_mutation_attempted=False, effects_unknown=False,
    full_nox_acceptance_verified=False, owner_rpc_count=0, model_requests_sent=0)


class Hold(Exception):
    pass


def check(condition, reason):
    if not condition:
        raise Hold(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=('"'"','"'"', '"'"':'"'"'), ensure_ascii=True).encode()


def openssl(arguments, data=None, descriptors=()):
    run = subprocess.run(['"'"'/usr/bin/openssl'"'"', *arguments], input=data, capture_output=True,
        pass_fds=descriptors, timeout=15, env={'"'"'PATH'"'"': '"'"'/usr/bin:/bin'"'"', '"'"'LANG'"'"': '"'"'C'"'"', '"'"'LC_ALL'"'"': '"'"'C'"'"'})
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

"""Fixed technical observations after the separately reviewed cleanup action."""


def observe_cleanup_followup():
    import base64
    import hashlib
    import json
    import os
    from pathlib import Path
    import re
    import stat
    import subprocess
    import time

    started = time.monotonic()
    result = dict(schema='"'"'nox.k1.cleanup_followup_observation.v1'"'"', files=[], fast_state={},
                  flux_readiness={}, model_requests_sent=0, owner_rpc_count=0,
                  service_actions_requested=False, state_files_modified=False)
    specs = (
        ('"'"'/workspace/nox/web/pkg/server/creative_proxy.py'"'"', 262144,
         '"'"'d1f4d2492b7745ce7963ad3a331895e787f1a68c971da7a9d4a0971e88a2d06c'"'"'),
        ('"'"'/workspace/nox/web/pkg/server/foreground_cascade_v1.py'"'"', 110924,
         '"'"'ba710e6d1aa2023220bbb16c41b664760de1f1225b0cd0626743981ccdfd4534'"'"'),
        ('"'"'/workspace/nox/config/managed_fast_backends.v1.json'"'"', 65536,
         '"'"'9df2bfa556e511da59317c34286fe0d8f049e24d9282f77433e11d2927e9533b'"'"'),
    )

    def sha(raw):
        return hashlib.sha256(raw).hexdigest()

    def identity(info):
        return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)

    def read(path, cap):
        fd = os.open('"'"'/'"'"', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        target = None
        try:
            parts = Path(path).parts
            for name in parts[1:-1]:
                child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
                os.close(fd)
                fd = child
            target = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=fd)
            before = os.fstat(target)
            if not stat.S_ISREG(before.st_mode) or before.st_size > cap:
                raise ValueError('"'"'FILE_TYPE_OR_SIZE'"'"')
            raw = bytearray()
            while len(raw) <= cap:
                block = os.read(target, min(65536, cap + 1 - len(raw)))
                if not block:
                    break
                raw.extend(block)
            if (len(raw) != before.st_size or identity(os.fstat(target)) != identity(before) or
                identity(os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)) != identity(before)):
                raise ValueError('"'"'FILE_CHANGED'"'"')
            return bytes(raw)
        finally:
            if target is not None:
                os.close(target)
            os.close(fd)

    for path, cap, pin in specs:
        row = dict(path=path, expected_sha256=pin)
        try:
            raw = read(path, cap)
            row.update(status='"'"'OBSERVED'"'"', bytes=len(raw), sha256=sha(raw), matches_expected=sha(raw) == pin,
                       content_b64=base64.b64encode(raw).decode('"'"'ascii'"'"'))
        except Exception as exc:
            row.update(status='"'"'ABSENT'"'"' if isinstance(exc, FileNotFoundError) else '"'"'UNAVAILABLE'"'"', error_type=type(exc).__name__)
        result['"'"'files'"'"'].append(row)

    path = '"'"'/workspace/nox/state/nox_manager/fast_backends.v1.json'"'"'
    try:
        raw = read(path, 262144)
        state = json.loads(raw)
        safe = dict(path=path, status='"'"'OBSERVED'"'"', bytes=len(raw), sha256=sha(raw))
        for key in ('"'"'schema'"'"', '"'"'status'"'"', '"'"'reason'"'"', '"'"'generation'"'"', '"'"'config_sha256'"'"'):
            value = state.get(key)
            if isinstance(value, str) and re.fullmatch(r'"'"'[A-Za-z0-9_.: -]{1,256}'"'"', value):
                safe[key if key != '"'"'status'"'"' else '"'"'native_status'"'"'] = value
        for group in ('"'"'manager'"'"', '"'"'children'"'"', '"'"'roles'"'"'):
            value = state.get(group)
            if not isinstance(value, dict):
                continue
            if group == '"'"'manager'"'"':
                safe[group] = {k: v for k, v in value.items() if k in ('"'"'pid'"'"', '"'"'start_ticks'"'"') and type(v) is int}
                continue
            output = {}
            for role in ('"'"'S'"'"', '"'"'A1'"'"', '"'"'A2'"'"'):
                item = value.get(role)
                if not isinstance(item, dict):
                    continue
                output[role] = {k: v for k, v in item.items()
                                if (k in ('"'"'pid'"'"', '"'"'start_ticks'"'"', '"'"'port'"'"') and type(v) is int) or
                                   (k in ('"'"'sha256'"'"', '"'"'model_sha256'"'"', '"'"'checkpoint_sha256'"'"') and isinstance(v, str) and re.fullmatch(r'"'"'[0-9a-f]{64}'"'"', v))}
            safe[group] = output
        result['"'"'fast_state'"'"'] = safe
    except Exception as exc:
        result['"'"'fast_state'"'"'] = dict(path=path, status='"'"'ABSENT'"'"' if isinstance(exc, FileNotFoundError) else '"'"'UNAVAILABLE'"'"', error_type=type(exc).__name__)

    path = '"'"'/workspace/nox/imgsvc/flux2_canonical.py'"'"'
    pin = '"'"'26868f2aa8b7ce180bbfe88adc9b70ad650c7c92d57c2e533cba5bb6a6c919e6'"'"'
    try:
        raw = read(path, 131072)
        if sha(raw) != pin:
            raise ValueError('"'"'FLUX_SOURCE_CHANGED'"'"')
        admission = read('"'"'/workspace/nox/agent/nox_ops/admission_v6.py'"'"', 1048576)
        if sha(admission) != '"'"'c3329c957c8e0c66b3a72b488be120d0c7c2c22306815132fa99d873b9f3b432'"'"':
            raise ValueError('"'"'FLUX_ADMISSION_SOURCE_CHANGED'"'"')
        # This fixed native CLI only evaluates bundle_readiness and STOP files;
        # it does not enter onejob/worker/generate or bind a listening socket.
        run = subprocess.run(['"'"'/usr/bin/python3.10'"'"', '"'"'-I'"'"', '"'"'-B'"'"', path, '"'"'readiness'"'"'],
                             stdin=subprocess.DEVNULL, capture_output=True, timeout=8,
                             cwd='"'"'/'"'"', env={'"'"'PATH'"'"': '"'"'/usr/bin:/bin'"'"', '"'"'LANG'"'"': '"'"'C'"'"', '"'"'LC_ALL'"'"': '"'"'C'"'"'})
        row = dict(source_sha256=pin, exit_code=run.returncode, stdout_sha256=sha(run.stdout),
                   stderr_sha256=sha(run.stderr), model_generation_requested=False)
        if run.returncode == 0 and len(run.stdout) <= 65536 and sha(read(path, 131072)) == pin:
            data = json.loads(run.stdout)
            if type(data) is dict:
                row['"'"'native_readiness'"'"'] = {k: v for k, v in data.items()
                    if (k in ('"'"'ok'"'"', '"'"'on_demand'"'"', '"'"'busy'"'"') and type(v) is bool) or
                       (k in ('"'"'model'"'"', '"'"'reason'"'"') and isinstance(v, str) and re.fullmatch(r'"'"'[A-Za-z0-9_.:-]{1,128}'"'"', v))}
        result['"'"'flux_readiness'"'"'] = row
    except Exception as exc:
        result['"'"'flux_readiness'"'"'] = dict(status='"'"'UNAVAILABLE'"'"', error_type=type(exc).__name__, model_generation_requested=False)
    result['"'"'elapsed_seconds'"'"'] = round(time.monotonic() - started, 3)
    return result



def parent_fd(path, writable=False):
    parts = Path(path).parts
    check(parts[0] == '"'"'/'"'"' and '"'"'..'"'"' not in parts, '"'"'PATH'"'"')
    fd = os.open('"'"'/'"'"', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        for part in parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
            os.close(fd)
            fd = child
            s = os.fstat(fd)
            if writable:
                check(s.st_uid == s.st_gid == 0 and not s.st_mode & 0o002, '"'"'STAGING_PARENT_AUTHORITY'"'"')
        return fd
    except BaseException:
        os.close(fd)
        raise


def read_fixed(path, cap):
    directory = parent_fd(path)
    fd = None
    try:
        fd = os.open(Path(path).name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=directory)
        before = os.fstat(fd)
        check(stat.S_ISREG(before.st_mode) and before.st_uid == 0 and not before.st_mode & 0o077 and before.st_size <= cap, '"'"'PRIVATE_FILE_AUTHORITY'"'"')
        raw = bytearray()
        while len(raw) <= cap:
            block = os.read(fd, min(65536, cap + 1 - len(raw)))
            if not block:
                break
            raw.extend(block)
        after = os.fstat(fd)
        fields = lambda x: (x.st_dev,x.st_ino,x.st_size,x.st_uid,x.st_gid,x.st_mode,x.st_mtime_ns,x.st_ctime_ns)
        check(fields(before) == fields(after) == fields(os.stat(Path(path).name, dir_fd=directory, follow_symlinks=False)) and len(raw) == before.st_size, '"'"'PRIVATE_READ_RACE'"'"')
        return bytes(raw)
    finally:
        if fd is not None:
            os.close(fd)
        os.close(directory)


def decrypt_fixed(envelope):
    fields = {'"'"'schema'"'"','"'"'context'"'"','"'"'recipient_public_sha256'"'"','"'"'plaintext_sha256'"'"','"'"'plaintext_bytes'"'"',
        '"'"'encrypted_key_b64'"'"','"'"'ciphertext_b64'"'"','"'"'hmac_sha256'"'"'}
    check(type(envelope) is dict and set(envelope) == fields and envelope['"'"'schema'"'"'] == '"'"'nox.aci.confidential-transport.v1'"'"', '"'"'ENVELOPE_SCHEMA'"'"')
    check(envelope['"'"'context'"'"'] == '"'"'NOX_CHANNEL_REQUEST_V1:'"'"' + REQUEST_ID and envelope['"'"'recipient_public_sha256'"'"'] == SERVER_PUBLIC_SHA,
        '"'"'ENVELOPE_REQUEST_RECIPIENT'"'"')
    check(envelope['"'"'plaintext_bytes'"'"'] == PACKED_BYTES and envelope['"'"'plaintext_sha256'"'"'] == PACKED_SHA, '"'"'PACKED_BINDING'"'"')
    wrapped = base64.b64decode(envelope['"'"'encrypted_key_b64'"'"'], validate=True)
    ciphertext = base64.b64decode(envelope['"'"'ciphertext_b64'"'"'], validate=True)
    check(256 <= len(wrapped) <= 1024 and len(ciphertext) <= PACKED_BYTES + 16, '"'"'CIPHERTEXT_SIZE'"'"')
    directory = parent_fd(SERVER_KEY)
    fd = None
    try:
        fd = os.open(Path(SERVER_KEY).name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=directory)
        s = os.fstat(fd)
        check(stat.S_ISREG(s.st_mode) and s.st_uid == 0 and not s.st_mode & 0o077 and 0 < s.st_size <= 16384, '"'"'SERVER_KEY_METADATA'"'"')
        key_path = '"'"'/proc/self/fd/'"'"' + str(fd)
        public = openssl(['"'"'pkey'"'"', '"'"'-in'"'"', key_path, '"'"'-pubout'"'"'], descriptors=(fd,))
        check(sha(public) == SERVER_PUBLIC_SHA, '"'"'SERVER_PUBLIC_PIN'"'"')
        os.lseek(fd, 0, os.SEEK_SET)
        keys = openssl(['"'"'pkeyutl'"'"', '"'"'-decrypt'"'"', '"'"'-inkey'"'"', key_path,
            '"'"'-pkeyopt'"'"', '"'"'rsa_padding_mode:oaep'"'"', '"'"'-pkeyopt'"'"', '"'"'rsa_oaep_md:sha256'"'"',
            '"'"'-pkeyopt'"'"', '"'"'rsa_mgf1_md:sha256'"'"'], wrapped, (fd,))
    finally:
        if fd is not None:
            os.close(fd)
        os.close(directory)
    check(len(keys) == 80, '"'"'WRAPPED_KEY_LENGTH'"'"')
    body = {k:v for k,v in envelope.items() if k != '"'"'hmac_sha256'"'"'}
    check(type(envelope['"'"'hmac_sha256'"'"']) is str and hmac.compare_digest(
        hmac.new(keys[48:], canonical(body), hashlib.sha256).hexdigest(), envelope['"'"'hmac_sha256'"'"']), '"'"'ENVELOPE_AUTHENTICATION'"'"')
    packed = openssl(['"'"'enc'"'"','"'"'-aes-256-cbc'"'"','"'"'-d'"'"','"'"'-nosalt'"'"','"'"'-K'"'"',keys[:32].hex(),'"'"'-iv'"'"',keys[32:48].hex()], ciphertext)
    check(len(packed) == PACKED_BYTES and sha(packed) == PACKED_SHA, '"'"'DECRYPTED_PIN'"'"')
    decoder = zlib.decompressobj()
    raw = decoder.decompress(packed, SOURCE_BYTES + 1)
    check(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail and
        len(raw) == SOURCE_BYTES and sha(raw) == SOURCE_SHA, '"'"'PRIVATE_SOURCE_PIN'"'"')
    return raw


def stage(raw):
    parent = parent_fd(INCOMING, writable=True)
    try:
        try:
            os.mkdir(INCOMING.name, 0o700, dir_fd=parent)
            os.fsync(parent)
        except FileExistsError:
            pass
        fd = os.open(INCOMING.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent)
        try:
            info = os.fstat(fd)
            check(info.st_uid == info.st_gid == 0 and stat.S_IMODE(info.st_mode) == 0o700, '"'"'INCOMING_AUTHORITY'"'"')
            os.mkdir(REQUEST_ID, 0o700, dir_fd=fd)
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        os.close(parent)
    directory = parent_fd(SOURCE, writable=True)
    try:
        fd = os.open(SOURCE.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=directory)
        with os.fdopen(fd, '"'"'wb'"'"') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.fsync(directory)
        check(sha(read_fixed(SOURCE, SOURCE_BYTES)) == SOURCE_SHA, '"'"'SAVED_SOURCE_PIN'"'"')
    finally:
        os.close(directory)
    REPORT['"'"'private_file_staged'"'"'] = True


def main():
    live = dict(hostname=socket.gethostname(), uid=os.getuid(), euid=os.geteuid(),
        boot_id=Path('"'"'/proc/sys/kernel/random/boot_id'"'"').read_text().strip())
    REPORT['"'"'identity'"'"'] = live
    check(live == dict(hostname=HOST,uid=0,euid=0,boot_id=BOOT), '"'"'TARGET_BINDING'"'"')
    check(time.time() < datetime.datetime.fromisoformat(EXPIRES_UTC.replace('"'"'Z'"'"','"'"'+00:00'"'"')).timestamp(), '"'"'REQUEST_EXPIRED'"'"')
    raw = sys.stdin.buffer.read(INPUT_BYTES + 1)
    check(len(raw) == INPUT_BYTES and sha(raw) == INPUT_SHA, '"'"'FIXED_CIPHERTEXT_INPUT'"'"')
    source = decrypt_fixed(json.loads(raw))
    check(not os.path.lexists(BASE / REQUEST_ID), '"'"'REQUEST_ALREADY_CLAIMED'"'"')
    stage(source)
    REPORT['"'"'private_execution_requested'"'"'] = True
    child = subprocess.run([sys.executable, '"'"'-I'"'"', '"'"'-B'"'"', str(SOURCE), '"'"'--apply'"'"', '"'"'--request-id'"'"', REQUEST_ID,
        '"'"'--expected-source-sha256'"'"', SOURCE_SHA], stdin=subprocess.DEVNULL, capture_output=True, timeout=190,
        cwd='"'"'/'"'"', env={'"'"'PATH'"'"':'"'"'/usr/local/bin:/usr/bin:/bin'"'"','"'"'LANG'"'"':'"'"'C'"'"','"'"'LC_ALL'"'"':'"'"'C'"'"'})
    REPORT['"'"'child_exit_code'"'"'] = child.returncode
    check(len(child.stdout) <= 262144 and len(child.stderr) <= 65536, '"'"'CHILD_OUTPUT_LIMIT'"'"')
    lines = child.stdout.decode('"'"'utf-8'"'"','"'"'strict'"'"').splitlines()
    marker = '"'"'NOX_K1_OLD_STAGING_CLEANUP '"'"'
    check(len(lines) == 1 and lines[0].startswith(marker), '"'"'CHILD_RECEIPT_FRAME'"'"')
    receipt = json.loads(lines[0][len(marker):])
    check(type(receipt) is dict and set(receipt) <= RECEIPT_KEYS and REQUIRED_KEYS <= set(receipt), '"'"'CHILD_RECEIPT_KEYS'"'"')
    check(receipt.get('"'"'schema'"'"') == '"'"'nox.k1.old_staging_cleanup.v1'"'"' and receipt.get('"'"'request_id'"'"') == REQUEST_ID and
        receipt.get('"'"'source_sha256'"'"') == SOURCE_SHA and receipt.get('"'"'expires_utc'"'"') == EXPIRES_UTC and receipt.get('"'"'mode'"'"') == '"'"'apply'"'"', '"'"'CHILD_RECEIPT_BINDING'"'"')
    check(receipt.get('"'"'target_hostname_sha256'"'"') == sha(HOST.encode()) and receipt.get('"'"'boot_id_sha256'"'"') == sha(BOOT.encode()), '"'"'CHILD_TARGET_BINDING'"'"')
    for key in ('"'"'native_mutation_attempted'"'"', '"'"'target_unlink_requested'"'"', '"'"'effects_unknown'"'"',
                '"'"'request_journal_created'"'"', '"'"'retained_copy_verified'"'"', '"'"'details_saved'"'"'):
        check(type(receipt.get(key)) is bool, '"'"'CHILD_BOOLEAN'"'"')
    for key in ('"'"'full_nox_acceptance_verified'"'"', '"'"'native_workload_acceptance'"'"',
                '"'"'service_actions_requested'"'"', '"'"'interpreter_changed'"'"', '"'"'queues_or_history_modified'"'"',
                '"'"'private_key_contents_read'"'"'):
        check(receipt.get(key) is False, '"'"'CHILD_SCOPE'"'"')
    for key in ('"'"'owner_rpc_count'"'"', '"'"'model_requests_sent'"'"'):
        check(type(receipt.get(key)) is int and receipt[key] == 0, '"'"'CHILD_COUNT_SCOPE'"'"')
    for key in ('"'"'deleted_count'"'"', '"'"'skipped_count'"'"'):
        check(type(receipt.get(key)) is int and 0 <= receipt[key] <= 2, '"'"'CHILD_TARGET_COUNT'"'"')
    check(receipt['"'"'manifest_sha256'"'"'] == MANIFEST_SHA and
          receipt['"'"'expected_allocated_bytes'"'"'] == 3067686912, '"'"'CHILD_ALLOWLIST_BINDING'"'"')
    check((receipt['"'"'status'"'"'] == '"'"'CLEANUP_COMPLETED'"'"' and child.returncode == 0) or
          (receipt['"'"'status'"'"'] in {'"'"'HOLD'"'"', '"'"'CLEANUP_PARTIAL'"'"', '"'"'UNKNOWN_RECONCILE'"'"'} and child.returncode == 2),
          '"'"'CHILD_STATUS_EXIT'"'"')
    detail = dict(schema='"'"'nox.k1.cleanup_apply.detail.v1'"'"',request_id=REQUEST_ID,expires_utc=EXPIRES_UTC,
        identity=live,native_receipt=receipt,child_stderr_sha256=sha(child.stderr),diagnostics=None)
    if receipt['"'"'details_saved'"'"']:
        raw = read_fixed(BASE / REQUEST_ID / '"'"'details.json'"'"', 65536)
        diagnostics = json.loads(raw)
        check(diagnostics.get('"'"'schema'"'"') == '"'"'nox.k1.old_staging_cleanup.details.v1'"'"' and diagnostics.get('"'"'request_id'"'"') == REQUEST_ID, '"'"'DIAGNOSTICS_BINDING'"'"')
        detail['"'"'diagnostics'"'"'] = diagnostics
        detail['"'"'diagnostics_sha256'"'"'] = sha(raw)
    detail['"'"'followup'"'"'] = observe_cleanup_followup()
    envelope = encode_envelope(zlib.compress(canonical(detail),6))
    REPORT.update(status='"'"'SEALED_CLEANUP_RESULT_READY'"'"', native_receipt_status=receipt['"'"'status'"'"'],
        native_mutation_attempted=receipt['"'"'native_mutation_attempted'"'"'], effects_unknown=receipt['"'"'effects_unknown'"'"'],
        receipt_sha256=sha(canonical(receipt)),recipient_public_sha256=REPLY_SHA,
        envelope=envelope,envelope_sha256=sha(canonical(envelope)))


if __name__ == '"'"'__main__'"'"':
    try:
        main()
    except BaseException as exc:
        REPORT['"'"'status'"'"'] = '"'"'UNKNOWN_RECONCILE'"'"' if REPORT['"'"'private_execution_requested'"'"'] else '"'"'HOLD'"'"'
        REPORT['"'"'effects_unknown'"'"'] = REPORT['"'"'private_execution_requested'"'"']
        REPORT['"'"'reason'"'"'] = str(exc) if isinstance(exc, Hold) else type(exc).__name__
    print('"'"'NOX_K1_SEALED_CLEANUP '"'"' + canonical(REPORT).decode('"'"'ascii'"'"'), flush=True)
    raise SystemExit(0 if REPORT['"'"'status'"'"'] == '"'"'SEALED_CLEANUP_RESULT_READY'"'"' else 75)
'
