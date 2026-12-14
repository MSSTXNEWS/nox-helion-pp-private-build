#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B -c '"""One fixed sealed K1 restore through existing C300; no arbitrary inputs or retry."""
import base64, datetime, hashlib, hmac, json, os, re, socket, stat, subprocess, sys, time, uuid, zlib
from pathlib import Path
HOST = '"'"'196be165daab'"'"'
BOOT = '"'"'be476d3b-8d66-42ec-ad1f-d5316694f7c5'"'"'
REQUEST_ID = '"'"'ca045a10-327f-4314-b60a-d643a57038db'"'"'
INSTALLER_NAME = '"'"'RESTORE_COMBANK_STATIC12_EMBEDDED_PRIVATE.py'"'"'
INSTALLER_SHA = '"'"'92a553910dea068fb01e25438c259496a6b5048ab2e1249d3841c13e94b9b27c'"'"'
BUNDLE_SHA = '"'"'e97b20fe262fcdf6eb7428356336c0cdcfda9c78beaf50ddb0a68c48c671aec4'"'"'
ENVELOPE_SHA = '"'"'f8ee42d982f456c44d875bfd0cc498d7a9373848e70edf1464dbacfc82934f99'"'"'
INPUT_BYTES = 420606
SERVER_KEY = '"'"'/workspace/nox/state/ops/aci-transport-20261210/k1-private.pem'"'"'
SERVER_SHA = '"'"'9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c'"'"'
REPLY_SHA = '"'"'843aa83192aedd5984cbcad2fa4f332d52b0d96a4df5afa47b07ed1272146e21'"'"'
REPLY_PUBLIC = base64.b64decode('"'"'LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUFvejJONHhQUWpFOWorclllTHpuYgpSNWZyZmFRRjVPTXJmSzFWOXpVSHh0M3EwWWRQZUJRRFRBdkM5bitad2pPb3JzMmtwRW04dFR4UUo2N044aGcrCitvZEltTUFENmxTUEZCU1hrTFpKcVpSQ0cyenpkZEVybGRpMk5jVUo3c0E5RGJiRm40empERG5kcG1lenllQkUKM1k1QmdEc2dnQU8vN2NMV2FobEptOVkyTjJhdkEzeHZTQmVDVzdyZDc3Nmo4eGVxSGdHY0pRQk8rckd1enA2SwplTXJOS2NHWDBkU3F2TENJenVXTnVRY1BMSW5KOFdUZS9Ic3VFMng3eTlSbXl5ZElkWE5kd0Jvc1FEMGlBT1cvClV5Sm9aSk9QbXY2ajZNM0dPNEtJUXUrY0FnTCtWUmowZHBoSkJnMTFEZUptNFdjUi9MSEcwOHJzSjRjMEZDYkcKdW5yVW9qRE1iTVluSHdJd2EvbUtMZm5BQkFDM2lzbnpsQmFaaFlyMHFZcm81RUsyRE1mVnp2NzdvVXlWQytlOQp5Y0xIbFFJTkd0b0Q2bnVTdXk2ek80d2tWKzVoV3Nwa2R2cEJJTTdlYUg5ZkNEUkRvenFTbnJQLzF6WVdicjBCCmR5TGtTRnk5ZCs1S05SOUhadjVVQ3RlZFQxek9CWUFkUFV1cnZBVGVCeENWQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg=='"'"', validate=True)
CONTEXT = '"'"'NOX_CHANNEL_REPLY_V1:'"'"' + REQUEST_ID
REQUEST_CONTEXT = '"'"'NOX_CHANNEL_REQUEST_V1:'"'"' + REQUEST_ID
MAX_FILE = 512 * 1024
DEADLINE = datetime.datetime.fromisoformat('"'"'2026-12-14T19:30:00+00:00'"'"').timestamp()
RECEIPT_KEYS = set(['"'"'schema'"'"', '"'"'status'"'"', '"'"'mode'"'"', '"'"'request_id'"'"', '"'"'source_sha256'"'"', '"'"'payload_sha256'"'"', '"'"'target_hostname_sha256'"'"', '"'"'boot_id_sha256'"'"', '"'"'native_mutation_attempted'"'"', '"'"'persistent_artifacts_written'"'"', '"'"'effects_unknown'"'"', '"'"'journal_claimed'"'"', '"'"'pending_operation'"'"', '"'"'preflight'"'"', '"'"'files_written'"'"', '"'"'files_existing_identical'"'"', '"'"'directories_created'"'"', '"'"'conflicts'"'"', '"'"'static_files_verified'"'"', '"'"'selected_static_files'"'"', '"'"'total_required_static_files'"'"', '"'"'previously_verified_static_files'"'"', '"'"'remaining_static_files_outside_this_restore'"'"', '"'"'restored_code_executed'"'"', '"'"'services_changed'"'"', '"'"'acceptance_enabled'"'"', '"'"'bank_or_keys_created'"'"', '"'"'admissions_created'"'"', '"'"'native_workload_acceptance'"'"', '"'"'full_nox_acceptance_verified'"'"', '"'"'inference_calls'"'"', '"'"'tests_run'"'"', '"'"'reason'"'"', '"'"'private_receipt_save_failed'"'"', '"'"'observed_utc'"'"'])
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

"""Define-only bounded metadata catalog of preserved compat installers.

Called by an approved courier; no archive expansion, source return or execution.
File hashes identify candidate bytes, not approval to execute those bytes.
"""


def compat_technical_catalog():
    import hashlib
    import os
    import re
    import stat
    import time

    root = "/workspace/nox/state/compat-1212"
    limits = dict(entries=100000, rows=128, seconds=5, depth=32,
                  hash_bytes=64 * 1024 * 1024,
                  archive_bytes=16 * 1024 * 1024,
                  script_bytes=2 * 1024 * 1024)
    result = dict(
        schema="nox.k1.compat_technical_catalog.v1", root=root,
        status="CATALOG_NOT_STARTED", files=[], entries_examined=0,
        directories_scanned=0, bytes_hashed=0, files_hashed=0,
        skipped_symlinks=0, skipped_directories=0, errors=0,
        hash_skips=0, truncated=False, truncated_reasons=[],
        limits=limits, native_mutations=0, owner_rpc_attempted=False,
        source_contents_returned=False, archive_members_read=False,
        private_key_contents_read=False, restored_code_executed=False,
        followed_symlinks=False)
    started = time.monotonic()
    stopped = False
    script_name = re.compile(r"install|build|generate|capture|scoped|v86|load22|apply", re.I)
    prune = {".git", "node_modules", "__pycache__", ".cache", "cache",
             "venv", ".venv", "models", "weights", "secrets", "secret",
             "credentials", "private", "private_state", "memory", "memories",
             "data", "personal", "soul", "history", "conversations", "chats"}
    dir_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    file_flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC

    def truncate(reason):
        result["truncated"] = True
        if reason not in result["truncated_reasons"]:
            result["truncated_reasons"].append(reason)

    def expired():
        if time.monotonic() - started >= limits["seconds"]:
            truncate("TIME_LIMIT")
            return True
        return False

    def same(a, b):
        return (a.st_dev, a.st_ino, a.st_mode, a.st_uid, a.st_gid,
                a.st_nlink, a.st_size, a.st_mtime_ns, a.st_ctime_ns) == (
                    b.st_dev, b.st_ino, b.st_mode, b.st_uid, b.st_gid,
                    b.st_nlink, b.st_size, b.st_mtime_ns, b.st_ctime_ns)

    def kind(st):
        if stat.S_ISREG(st.st_mode):
            return "regular"
        if stat.S_ISLNK(st.st_mode):
            return "symlink"
        if stat.S_ISDIR(st.st_mode):
            return "directory"
        return "other"

    def selected(name):
        lower = name.lower()
        # Key/certificate/environment files are never candidates for hashing.
        if any(s in lower for s in ("private-key", "private_key", "ed25519", "credential")):
            return None
        if lower.endswith((".zip", ".tar", ".tgz", ".gz")):
            return "archive"
        if lower.endswith((".py", ".sh", ".cmd", ".ps1")) and script_name.search(name):
            return "script"
        return None

    def fingerprint(fd, name, st, row):
        cap = limits["archive_bytes"] if row["candidate_type"] == "archive" else limits["script_bytes"]
        if not stat.S_ISREG(st.st_mode):
            row["hash_status"] = "NOT_REGULAR"
            return
        if st.st_size > cap:
            row["hash_status"] = "FILE_SIZE_LIMIT"
            result["hash_skips"] += 1
            truncate("HASH_FILE_SIZE_LIMIT")
            return
        if st.st_size > limits["hash_bytes"] - result["bytes_hashed"]:
            row["hash_status"] = "TOTAL_BYTE_LIMIT"
            result["hash_skips"] += 1
            truncate("HASH_BYTE_LIMIT")
            return
        f = None
        try:
            f = os.open(name, file_flags, dir_fd=fd)
            before = os.fstat(f)
            if not stat.S_ISREG(before.st_mode) or not same(st, before):
                row["hash_status"] = "CHANGED_BEFORE_READ"
                result["errors"] += 1
                return
            digest = hashlib.sha256()
            remaining = st.st_size
            while remaining:
                if expired():
                    row["hash_status"] = "TIME_LIMIT"
                    result["hash_skips"] += 1
                    return
                chunk = os.read(f, min(65536, remaining))
                if not chunk:
                    row["hash_status"] = "SHORT_READ"
                    result["errors"] += 1
                    return
                digest.update(chunk)
                remaining -= len(chunk)
                result["bytes_hashed"] += len(chunk)
            after = os.fstat(f)
            path_after = os.stat(name, dir_fd=fd, follow_symlinks=False)
            if not same(before, after) or not same(after, path_after):
                row["hash_status"] = "CHANGED_DURING_READ"
                result["errors"] += 1
                return
            row["sha256"] = digest.hexdigest()
            row["hash_status"] = "HASHED_STABLE_BYTES"
            result["files_hashed"] += 1
        except OSError:
            row["hash_status"] = "UNAVAILABLE"
            result["errors"] += 1
        finally:
            if f is not None:
                os.close(f)

    def walk(fd, relative, depth):
        nonlocal stopped
        result["directories_scanned"] += 1
        try:
            with os.scandir(fd) as entries:
                for entry in entries:
                    if stopped or expired():
                        stopped = True
                        return
                    if result["entries_examined"] >= limits["entries"]:
                        truncate("ENTRY_LIMIT")
                        stopped = True
                        return
                    result["entries_examined"] += 1
                    name = entry.name
                    rel = relative + "/" + name if relative else name
                    try:
                        st = os.stat(name, dir_fd=fd, follow_symlinks=False)
                        if stat.S_ISLNK(st.st_mode):
                            result["skipped_symlinks"] += 1
                        if stat.S_ISDIR(st.st_mode):
                            if name.lower() in prune:
                                result["skipped_directories"] += 1
                                continue
                            if depth >= limits["depth"]:
                                truncate("DEPTH_LIMIT")
                                continue
                            child = os.open(name, dir_flags, dir_fd=fd)
                            try:
                                current = os.fstat(child)
                                if (current.st_dev, current.st_ino) != (st.st_dev, st.st_ino):
                                    result["errors"] += 1
                                    continue
                                walk(child, rel, depth + 1)
                            finally:
                                os.close(child)
                            continue
                        category = selected(name)
                        if category is None:
                            continue
                        if len(result["files"]) >= limits["rows"]:
                            truncate("ROW_LIMIT")
                            stopped = True
                            return
                        row = dict(path=root + "/" + rel, kind=kind(st),
                                   candidate_type=category, bytes=st.st_size,
                                   uid=st.st_uid, gid=st.st_gid,
                                   mode=format(stat.S_IMODE(st.st_mode), "04o"),
                                   device=st.st_dev, inode=st.st_ino,
                                   mtime_ns=st.st_mtime_ns)
                        result["files"].append(row)
                        fingerprint(fd, name, st, row)
                    except OSError:
                        result["errors"] += 1
        except OSError:
            result["errors"] += 1

    fd = None
    try:
        fd = os.open("/", dir_flags)
        for component in root.strip("/").split("/"):
            child = os.open(component, dir_flags, dir_fd=fd)
            os.close(fd)
            fd = child
        walk(fd, "", 0)
        result["status"] = "CATALOG_OBSERVED"
    except FileNotFoundError:
        result["status"] = "ROOT_ABSENT"
    except OSError:
        result["status"] = "ROOT_UNAVAILABLE"
        result["errors"] += 1
    finally:
        if fd is not None:
            os.close(fd)
    result["elapsed_ms"] = int((time.monotonic() - started) * 1000)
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
        '"'"'owner_rpc_attempted'"'"': False, '"'"'installer_source_parent_reads'"'"': False,
        '"'"'compat_technical_catalog'"'"': compat_technical_catalog(),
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
        prefix = '"'"'NOX_K1_COMBANK_STATIC12_RESTORE '"'"'
        frames = [line[len(prefix):] for line in stdout.decode('"'"'utf-8'"'"', '"'"'strict'"'"').splitlines() if line.startswith(prefix)]
        check(len(frames) == 1, '"'"'INSTALLER_RECEIPT_FRAME'"'"')
        receipt = parse(frames[0])
        check(type(receipt) is dict and set(receipt) <= RECEIPT_KEYS, '"'"'INSTALLER_RECEIPT_FIELDS'"'"')
        check(receipt.get('"'"'schema'"'"') == '"'"'nox.k1.combank_static12_embedded_restore.v1'"'"' and receipt.get('"'"'mode'"'"') == '"'"'apply'"'"' and
              receipt.get('"'"'request_id'"'"') == REQUEST_ID and receipt.get('"'"'source_sha256'"'"') == INSTALLER_SHA and
              receipt.get('"'"'target_hostname_sha256'"'"') == sha(HOST.encode()) and receipt.get('"'"'boot_id_sha256'"'"') == sha(BOOT.encode()),
              '"'"'INSTALLER_RECEIPT_BINDING'"'"')
        check(all(receipt.get(key) is False for key in FALSE_FLAGS) and
              all(receipt.get(key) is True for key in []) and
              all(type(receipt.get(key)) is bool for key in ['"'"'native_mutation_attempted'"'"', '"'"'persistent_artifacts_written'"'"', '"'"'effects_unknown'"'"', '"'"'journal_claimed'"'"']) and
              all(type(receipt.get(key)) is int and receipt.get(key) == 0 for key in ZERO_FIELDS), '"'"'INSTALLER_ACCEPTANCE_SCOPE'"'"')
        check((child.returncode == 0 and receipt.get('"'"'status'"'"') in EXIT0_STATES) or
              (child.returncode == 2 and receipt.get('"'"'status'"'"') in EXIT2_STATES), '"'"'INSTALLER_STATUS_EXIT_BINDING'"'"')
        check(receipt.get('"'"'payload_sha256'"'"') == '"'"'99b846d043b0ae064774be8210cf247ae782b460669115a7096aa9e08d07ee34'"'"' and
              type(receipt.get('"'"'selected_static_files'"'"')) is int and receipt['"'"'selected_static_files'"'"'] == 12 and
              receipt.get('"'"'total_required_static_files'"'"') == 37 and receipt.get('"'"'previously_verified_static_files'"'"') == 19 and
              receipt.get('"'"'remaining_static_files_outside_this_restore'"'"') == 6 and
              type(receipt.get('"'"'static_files_verified'"'"')) is int and 0 <= receipt['"'"'static_files_verified'"'"'] <= 12, '"'"'STATIC12_FIXED_EMBEDDED_SCOPE'"'"')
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
