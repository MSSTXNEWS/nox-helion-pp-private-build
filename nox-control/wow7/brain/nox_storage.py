"""Operator-pinned, content-addressed NOX weights in Linux tmpfs. Inventory is read-only."""
import argparse
from collections import OrderedDict
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import math
import threading
import time
import urllib.parse
import urllib.request

CHUNK = 1024 * 1024
MIB = CHUNK
PUBLISHERS = frozenset({
    "huggingface.co", "hf.co", "cdn-lfs.huggingface.co", "cdn-lfs.hf.co",
    "cdn-lfs-us-1.hf.co", "cdn-lfs-eu-1.hf.co", "cas-bridge.xethub.hf.co",
    "github.com", "raw.githubusercontent.com", "objects.githubusercontent.com",
    "release-assets.githubusercontent.com", "media.githubusercontent.com",
})
PROTECTED = frozenset({"user", "unique", "personal", "checkpoint", "secret", "canon", "backup"})
KINDS = PROTECTED | {"weights", "tool", "ephemeral", "cache"}
ID = re.compile(r"^[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,159}$")


_verified_files = OrderedDict()
_verification_lock = threading.Lock()


class StorageError(RuntimeError):
    pass


def _url(value):
    try:
        parts = urllib.parse.urlsplit(value)
        good = (parts.scheme == "https" and parts.hostname in PUBLISHERS and
                parts.port in (443, None) and parts.username is None and
                parts.password is None and not parts.fragment)
    except (TypeError, ValueError):
        good = False
    if not good:
        raise StorageError("publisher_not_allowed")
    return value


class _Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, _url(newurl))


def _transport(url, timeout):
    request = urllib.request.Request(_url(url), headers={"Accept-Encoding": "identity", "User-Agent": "NOX-Storage/1"})
    return urllib.request.build_opener(_Redirect()).open(request, timeout=timeout)


def _manifest(project_root, manifest_path):
    root = Path(project_root).resolve()
    mf = Path(manifest_path or os.environ.get("NOX_STORAGE_MANIFEST") or root / "config/nox_storage_manifest.json")
    with mf.open("rb") as handle:
        raw = handle.read(4 * MIB + 1)
    if len(raw) > 4 * MIB:
        raise StorageError("manifest_too_large")
    try:
        cfg = json.loads(raw)
        entries = cfg.get("items", cfg.get("models"))
        if not isinstance(entries, list):
            raise ValueError
        result = {}
        for item in entries:
            key, kind = item["id"], item.get("kind", "weights")
            if not ID.fullmatch(key) or key in result or kind not in KINDS:
                raise ValueError
            local = item.get("local_path")
            if local is not None:
                p = Path(local)
                if p.is_absolute() or ".." in p.parts or not p.parts:
                    raise ValueError
            protected = kind in PROTECTED
            if not protected:
                if (not re.fullmatch("[0-9a-f]{64}", item["sha256"]) or
                        type(item["bytes"]) is not int or not 0 < item["bytes"] <= 512 * 1024**3 or
                        not isinstance(item["license"], str) or not item["license"].strip() or
                        not isinstance(item["ref"], str) or not item["ref"].strip()):
                    raise ValueError
                if item.get("url"):
                    _url(item["url"])
                if not local and not item.get("url"):
                    raise ValueError
            for flag in ("offline_required", "keep"):
                if flag in item and type(item[flag]) is not bool:
                    raise ValueError
            if item.get("offline_required") and not local:
                raise ValueError
            for metric in ("reuse_per_week","saved_reload_ms"):
                if metric in item and (type(item[metric]) not in (int,float) or not math.isfinite(item[metric]) or item[metric]<0):
                    raise ValueError
            if item.get("tier", "auto") not in ("auto","pinned","remote_ram","warm"):
                raise ValueError
            if item.get("tier")=="pinned" and not local:
                raise ValueError
            result[key] = dict(item, kind=kind)
        if "warm_cache_budget_bytes" in cfg and (type(cfg["warm_cache_budget_bytes"]) is not int or cfg["warm_cache_budget_bytes"]<0):
            raise ValueError
    except (ValueError, AttributeError, KeyError, TypeError) as exc:
        raise StorageError("invalid_operator_manifest") from exc
    return root, result, cfg


def _local(root, entry):
    if not entry.get("local_path"):
        return None
    path = root / entry["local_path"]
    cursor = root
    for part in Path(entry["local_path"]).parts:
        cursor = cursor / part
        if cursor.is_symlink():
            raise StorageError("symlink_local_source")
    return path


def _ram_path(value=None):
    return Path(value or os.environ.get("NOX_RAM_BANK") or ("/dev/shm/nox-storage-%d" % os.getuid()))


def _fs_type(path):
    found = ("", "")
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        left, right = line.split(" - ", 1)
        mount = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), left.split()[4])
        if path.is_relative_to(mount) and len(mount) >= len(found[0]):
            found = (mount, right.split()[0])
    return found[1]


def _store(value):
    root = _ram_path(value)
    if not root.is_absolute() or root.resolve() != root or _fs_type(root) != "tmpfs":
        raise StorageError("private_tmpfs_required")
    root.mkdir(mode=0o700, exist_ok=True)
    info = root.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise StorageError("private_tmpfs_required")
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        marker = root / ".nox-tmpfs-owner"
        if not marker.exists():
            if any(root.iterdir()):
                raise StorageError("unowned_tmpfs_directory")
            with marker.open("x") as out:
                out.write("NOX_TMPFS_V1 " + str(os.getuid()))
        if not stat.S_ISREG(marker.lstat().st_mode) or marker.read_text() != "NOX_TMPFS_V1 " + str(os.getuid()):
            raise StorageError("unowned_tmpfs_directory")
    finally:
        os.close(fd)
    return root


def _read_number(path):
    try:
        return int(Path(path).read_text().strip())
    except (FileNotFoundError, OSError, ValueError):
        return None


def _cgroup_available():
    """Account for parent cgroup limits as well as the leaf; None means unobservable."""
    detected = False
    available = []
    try:
        memberships = Path("/proc/self/cgroup").read_text().splitlines()
        mounts = Path("/proc/self/mountinfo").read_text().splitlines()
    except OSError:
        return None
    for line in mounts:
        left, right = line.split(" - ", 1)
        fstype, _, opts = right.split()[:3]
        if fstype not in ("cgroup", "cgroup2") or (fstype == "cgroup" and "memory" not in opts.split(",")):
            continue
        mount_root, mount_path = left.split()[3:5]
        for membership in memberships:
            _, controllers, cpath = membership.split(":", 2)
            if fstype == "cgroup2" and controllers or fstype == "cgroup" and "memory" not in controllers.split(","):
                continue
            try:
                remainder = Path(cpath).relative_to(mount_root)
            except ValueError:
                continue
            if ".." in remainder.parts:
                continue
            base = Path(mount_path)
            current = base / remainder
            while current.is_relative_to(base):
                lim = current / ("memory.max" if fstype == "cgroup2" else "memory.limit_in_bytes")
                use = current / ("memory.current" if fstype == "cgroup2" else "memory.usage_in_bytes")
                try:
                    limit = lim.read_text().strip()
                    if limit != "max":
                        usage = _read_number(use)
                        if usage is None:
                            return None
                        available.append(max(0, int(limit) - usage))
                    detected = True
                except (OSError, ValueError):
                    return None
                if current == base:
                    break
                current = current.parent
    return min(available, default=2**63-1) if detected else None


def _capacity(root):
    fs = os.statvfs(root)
    budgets = [fs.f_bavail * fs.f_frsize]
    match = re.search(r"^MemAvailable:\s+(\d+)\s+kB", Path("/proc/meminfo").read_text(), re.M)
    if not match:
        raise StorageError("ram_capacity_unknown")
    budgets.append(int(match[1]) * 1024)
    cgroup = _cgroup_available()
    explicit = os.environ.get("NOX_RAM_LIMIT_BYTES")
    if cgroup is None and explicit is None:
        raise StorageError("cgroup_capacity_unknown")
    if cgroup is not None:
        budgets.append(cgroup)
    if explicit is not None:
        try:
            allowance = int(explicit)
            if allowance <= 0: raise ValueError
        except ValueError as exc:
            raise StorageError("invalid_ram_limit") from exc
        occupied = sum(p.lstat().st_size for p in root.iterdir() if p.name.endswith((".blob", ".partial")))
        budgets.append(allowance - occupied)
    return min(budgets)


@contextlib.contextmanager
def _lock(path, deadline, shared=False):
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
    try:
        while True:
            try:
                fcntl.flock(fd, (fcntl.LOCK_SH if shared else fcntl.LOCK_EX) | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline: raise StorageError("ram_lock_timeout")
                time.sleep(0.02)
        yield
    finally:
        os.close(fd)


def _open_project_file(root, relative):
    """Directory-relative open with no symlink traversal at any path component."""
    parts = Path(relative).parts
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for component in parts[:-1]:
            next_fd = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = next_fd
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    finally:
        os.close(directory)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise StorageError("invalid_local_source")
    return os.fdopen(fd,"rb")


def _valid(path, size, digest, project=None):
    try:
        src = (_open_project_file(project,path.relative_to(project)) if project is not None else
               os.fdopen(os.open(path,os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK),"rb"))
    except FileNotFoundError:
        return False
    with src:
        def identity():
            st = os.fstat(src.fileno())
            return (st.st_dev, st.st_ino, st.st_size, st.st_ctime_ns, st.st_mtime_ns, st.st_mode, digest)
        identity_before = identity()
        if not stat.S_ISREG(identity_before[5]) or identity_before[2] != size: return False
        with _verification_lock:
            if identity_before in _verified_files:
                _verified_files.move_to_end(identity_before)
                return True
        if hashlib.file_digest(src,"sha256").hexdigest() != digest or identity() != identity_before:
            return False
        with _verification_lock:
            _verified_files[identity_before] = True
            if len(_verified_files)>256: _verified_files.popitem(last=False)
        return True


def _regular(path):
    if path is None:
        return None
    try:
        s = path.lstat()
        return s.st_size if stat.S_ISREG(s.st_mode) else None
    except FileNotFoundError:
        return None


def disk_inventory(project_root, *, manifest_path=None, ram_root=None, verify_local=False, previous_pressure=None):
    """Return policy for listed artifacts only. No file modification, network or weight scan."""
    try:
        root, entries, config = _manifest(project_root, manifest_path)
    except (OSError, StorageError) as exc:
        return {"status": "manifest_missing" if isinstance(exc, FileNotFoundError) else "manifest_invalid",
                "items": [], "protected": [], "keep": [], "remote": [], "ram_only": [], "scope": "operator_manifest"}
    bank = _ram_path(ram_root)
    groups = {"protected": [], "keep": [], "remote": [], "ram_only": []}
    data = []
    for key,e in entries.items():
        protected = e["kind"] in PROTECTED
        keep = protected or e.get("offline_required", False) or e.get("keep", False) or e.get("tier") == "pinned"
        remote = bool(e.get("url")) and not protected
        ram_only = remote and not keep and not e.get("local_path")
        for group,flag in (("protected",protected),("keep",keep),("remote",remote),("ram_only",ram_only)):
            if flag: groups[group].append(key)
        try:
            local_size = _regular(_local(root, e))
            mem_size = _regular(bank / (e["sha256"] + ".blob")) if not protected else None
            if protected: status = "protected_present" if local_size is not None else "protected_unobserved"
            elif local_size is not None: status = "local_present_unverified" if local_size == e["bytes"] else "local_size_mismatch"
            elif e.get("offline_required"): status = "offline_copy_missing"
            elif e.get("tier") == "pinned": status = "pinned_copy_missing"
            elif mem_size is not None: status = "ram_present_unverified" if mem_size == e["bytes"] else "ram_size_mismatch"
            else: status = "remote_available_by_manifest" if remote else "missing"
            if verify_local and not protected and status == "local_present_unverified":
                status = "local_verified" if _valid(_local(root,e),e["bytes"],e["sha256"],root) else "local_sha_mismatch"
        except (OSError, StorageError):
            local_size = mem_size = None
            status = "inaccessible"
        data.append({"id":key,"kind":e["kind"],"status":status,"local_bytes":local_size,"ram_bytes":mem_size,
                     "expected_bytes":e.get("bytes"),"sha256":e.get("sha256") if not protected else None,
                     "license":e.get("license") if not protected else None,"ref":e.get("ref") if not protected else None,
                     "publisher":urllib.parse.urlsplit(e["url"]).hostname if remote else None,
                     "protected":protected,"keep":keep,"remote":remote,
                     "ram_only":ram_only,"offline_required":e.get("offline_required",False)})
    space = os.statvfs(root)
    free = space.f_bavail * space.f_frsize
    gb = 10**9
    pressure = "normal" if free >= 15*gb else "restrained" if free >= 12*gb else "hold" if free >= 8*gb else "critical"
    if previous_pressure in ("hold","critical") and free < 15*gb and pressure=="restrained":
        pressure = "hold"
    unique_local = {entries[r["id"]]["sha256"]: r["local_bytes"] for r in data
                    if not r["keep"] and r["local_bytes"] is not None and not r["protected"]}
    optional_cap = config.get("warm_cache_budget_bytes")
    capacity = max(0, free + sum(unique_local.values()) - 15*gb)
    if optional_cap is not None:
        capacity = min(capacity, optional_cap)
    def score(row):
        e = entries[row["id"]]
        return e.get("reuse_per_week",0)*e.get("saved_reload_ms",0) / max(1,e.get("bytes",0))
    selected = set()
    remaining = capacity
    for r in sorted(data,key=lambda row:(-score(row),row["id"])):
        e=entries[r["id"]]
        if r["protected"]: decision = "protected_unique"
        elif r["keep"]: decision = "pinned_disk"
        elif e.get("tier")=="remote_ram": decision = "remote_ram"
        elif r["status"] in ("local_sha_mismatch","local_size_mismatch"): decision = "verify_or_recover"
        elif score(r)>0 and (e["sha256"] in selected or remaining>=e["bytes"]):
            decision = "verified_warm" if r["status"]=="local_verified" else "warm_candidate_verify"
            if e["sha256"] not in selected:
                remaining -= e["bytes"]
                selected.add(e["sha256"])
        elif r["local_bytes"] is not None and score(r)==0: decision = "retain_pending_usage_measurement"
        elif r["remote"]: decision = "remote_ram"
        else: decision = "review_source"
        r["disk_policy"] = decision
        r["saved_reload_ms_per_week"] = e.get("reuse_per_week",0)*e.get("saved_reload_ms",0)
        r["score_ms_per_week_per_byte"] = score(r)
    return {"status":"ok","items":data,"scope":"operator_manifest","disk":{
        "free_bytes":free,"pressure":pressure,"watermarks_bytes":[15*gb,12*gb,8*gb],
        "warm_budget_bytes":capacity,"warm_selected_bytes":capacity-remaining,
        "plan_only":True,"resume_optional_writes_at_bytes":15*gb},**groups}


def _reservation(root, key, required, dest):
    outstanding = 0
    for record in root.glob("*.reserve"):
        if record.name == key + ".reserve": continue
        if not re.fullmatch(r"[a-f0-9]{64}", record.stem):
            raise StorageError("ram_reservation_invalid")
        try:
            with _lock(root/(record.stem+".lock"), time.monotonic()):
                (root/(record.stem+".partial")).unlink(missing_ok=True)
                record.unlink(missing_ok=True)
                continue
        except StorageError as exc:
            if str(exc)!="ram_lock_timeout": raise
        try:
            amount = int(record.read_text())
            partial = root / (record.stem + ".partial")
            outstanding += max(0, amount - (_regular(partial) or 0))
        except FileNotFoundError:
            continue
        except (OSError, ValueError) as exc:
            raise StorageError("ram_reservation_invalid") from exc
    if _capacity(root) - outstanding < required + 32 * MIB:
        raise StorageError("insufficient_tmpfs_or_cgroup_headroom")
    dest.write_text(str(required))


def ensure_in_ram(project_root, model_id, *, ram_root=None, manifest_path=None, timeout=120,
                  transport=None, expected_sha256=None):
    """Verify or atomically acquire one manifest artifact in private tmpfs, returning its path."""
    root, entries, _ = _manifest(project_root, manifest_path)
    if not isinstance(model_id, str) or model_id not in entries:
        raise StorageError("unknown_artifact_id")
    entry = entries[model_id]
    if entry["kind"] in PROTECTED:
        raise StorageError("protected_content")
    if expected_sha256 is not None and expected_sha256 != entry["sha256"]:
        raise StorageError("manifest_digest_mismatch")
    if not 0 < timeout <= 86400:
        raise StorageError("invalid_timeout")
    bank = _store(ram_root)
    sha, size = entry["sha256"], entry["bytes"]
    published = bank / (sha + ".blob")
    deadline = time.monotonic() + timeout
    local = _local(root, entry)
    pinned = entry.get("offline_required") or entry.get("tier") == "pinned"
    def hot():
        if pinned and (local is None or _regular(local)!=size):
            raise StorageError("offline_copy_missing_or_size_mismatch")
        if not _valid(published,size,sha): return False
        if pinned and not _valid(local,size,sha,root):
            raise StorageError("offline_copy_digest_mismatch")
        return True
    # Readers can share hot weights while a lazy consumer holds its own lease.
    with _lock(bank / (sha + ".lock"), deadline, shared=True):
        if hot(): return published
    with _lock(bank / (sha + ".lock"), deadline):
        if hot(): return published
        partial = bank / (sha + ".partial")
        reserve = bank / (sha + ".reserve")
        # Same artifact's exclusive lock proves an earlier writer has exited.
        partial.unlink(missing_ok=True)
        with _lock(bank / "budget.lock", deadline):
            reserve.unlink(missing_ok=True)
            _reservation(bank, sha, size, reserve)
        try:
            if local is not None and _regular(local) is not None:
                source = _open_project_file(root, entry["local_path"])
            else:
                if entry.get("offline_required") or not entry.get("url"):
                    raise StorageError("local_source_missing")
                source = (transport or _transport)(_url(entry["url"]), max(0.001, deadline-time.monotonic()))
            with contextlib.closing(source):
                final_url = getattr(source, "geturl", lambda: None)()
                if final_url: _url(final_url)
                received, digest = 0, hashlib.sha256()
                with partial.open("xb") as out:
                    while True:
                        if time.monotonic() >= deadline: raise StorageError("download_timeout")
                        block = source.read(min(CHUNK, size - received + 1))
                        if not block: break
                        received += len(block)
                        if received > size: raise StorageError("size_mismatch")
                        digest.update(block)
                        out.write(block)
                    if received != size: raise StorageError("size_mismatch")
                    if digest.hexdigest() != sha: raise StorageError("sha256_mismatch")
                    out.flush()
                    os.fsync(out.fileno())
            os.replace(partial, published)
            return published
        finally:
            partial.unlink(missing_ok=True)
            reserve.unlink(missing_ok=True)


@contextlib.contextmanager
def use_in_ram(project_root, model_id, **kwargs):
    """Hold a shared reader lease as long as a streaming or lazy-opening consumer needs it."""
    deadline = time.monotonic() + kwargs.get("timeout", 120)
    while time.monotonic() < deadline:
        path = ensure_in_ram(project_root, model_id, **kwargs)
        with _lock(path.with_suffix(".lock"), deadline, shared=True):
            if path.exists():
                yield path
                return
    raise StorageError("ram_lock_timeout")


def release_ram(project_root, model_id, *, ram_root=None, manifest_path=None, timeout=0.1):
    """Explicit release of an ephemeral tmpfs copy, after all cooperating reader leases ended."""
    _, entries, _ = _manifest(project_root, manifest_path)
    entry = entries.get(model_id)
    if not entry: raise StorageError("unknown_artifact_id")
    if entry["kind"] in PROTECTED or entry.get("keep") or entry.get("offline_required") or entry.get("tier") == "pinned":
        raise StorageError("protected_content")
    if any(e.get("sha256") == entry["sha256"] and (e["kind"] in PROTECTED or e.get("keep") or e.get("offline_required") or e.get("tier") == "pinned") for e in entries.values()):
        raise StorageError("protected_content")
    bank = _store(ram_root)
    path = bank / (entry["sha256"] + ".blob")
    with _lock(path.with_suffix(".lock"), time.monotonic()+timeout):
        if not _valid(path, entry["bytes"], entry["sha256"]): return False
        path.unlink()
        return True


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--project-root", default=".")
    cli.add_argument("--manifest")
    cli.add_argument("--ram-root")
    cli.add_argument("--ensure", metavar="MANIFEST_ID", help="acquire one pinned artifact explicitly")
    args=cli.parse_args()
    extra={"manifest_path":args.manifest,"ram_root":args.ram_root}
    if args.ensure: print(ensure_in_ram(args.project_root, args.ensure, **extra))
    else: print(json.dumps(disk_inventory(args.project_root, **extra), ensure_ascii=False))


if __name__ == "__main__":
    main()
