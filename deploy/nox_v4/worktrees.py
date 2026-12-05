# -*- coding: utf-8 -*-
"""SRV-OPS-030-V4-01: реальные git worktrees, CPU-параллелизм, ОДИН GPU admission, настоящий интегратор и проверяемый sandbox. stdlib + git (+ bubblewrap).

  1. create_worktree: git worktree add; затем rev-parse --show-toplevel / HEAD и worktree list --porcelain; сохраняет actual path/branch/base.
     Если запрошенная изоляция не создана — IsolationError (в исходном каталоге молча не продолжаем).
  2. integrate_branches: настоящее объединённое дерево (git merge в отдельном worktree), конфликт = блок; контрактные тесты повторяются на ТОЧНОМ tree SHA;
     «оба соло PASS, вместе FAIL» блокирует; новый target SHA инвалидирует прежнюю квитанцию (receipt_valid).
  3. sandbox_run / prove_sandbox: исполнение сгенерированного кода в user+mount+net namespace (bubblewrap): корень read-only, writable только назначенный workspace,
     сеть закрыта; ЭТО ДОКАЗЫВАЕТСЯ проверкой (prove_sandbox пишет вне ws и открывает сокет), а не комментарием. Нет изоляции -> fail-closed (NO_SANDBOX),
     `python -E -s` изоляцией не считается.
  4. GpuAdmission: межпроцессный lease (flock) на устройство; один admission (slots=1) либо число слотов, ограниченное ДОКАЗАННЫМ совместным профилем;
     recheck chat/cancel ПОСЛЕ ожидания lease (а не только перед URL-замком). CPU-параллелизм ограничен cpu_budget() (cgroup cpu.max/affinity).
Всё это инфраструктура: модели не загружает, GPU не занимает, веса не трогает.
"""
import concurrent.futures as cf
import fcntl, json, os, re, shutil, stat, subprocess, sys, tempfile, threading, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v4common as V


_DISPOSABLE_WORKTREES = {}


class IsolationError(Exception):
    pass


def git(args, cwd=None, timeout=120):
    r = subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True, text=True, timeout=timeout, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
    return r.returncode, (r.stdout + r.stderr).strip()


# ---------------- worktrees ----------------
def list_worktrees(repo):
    rc, out = git(["worktree", "list", "--porcelain"], repo)
    wts, cur = [], {}
    for ln in out.splitlines():
        if not ln.strip():
            if cur: wts.append(cur); cur = {}
            continue
        k, _, v = ln.partition(" ")
        cur[k] = v
    if cur: wts.append(cur)
    return wts


def create_worktree(repo, name, base="HEAD", root=None):
    """Реальный worktree + проверка. -> receipt. IsolationError, если изоляция не создана или не совпала с запрошенной."""
    repo = os.path.realpath(repo)
    rc, top = git(["rev-parse", "--show-toplevel"], repo)
    if rc: raise IsolationError("не git-репозиторий: " + top)
    rc, base_sha = git(["rev-parse", "--verify", base + "^{commit}"], repo)
    if rc: raise IsolationError("base не найден: " + base)
    root = os.path.realpath(root or tempfile.mkdtemp(prefix="nox_wt_"))
    path = os.path.join(root, re.sub(r"[^\w.-]", "_", name)); branch = "nox/" + re.sub(r"[^\w./-]", "_", name)
    rc, out = git(["worktree", "add", "-b", branch, path, base_sha], repo)
    if rc: raise IsolationError("git worktree add не удался: " + out[:300])
    rc1, wt_top = git(["rev-parse", "--show-toplevel"], path); rc2, head = git(["rev-parse", "HEAD"], path)
    listed = [w for w in list_worktrees(repo) if os.path.realpath(w.get("worktree", "")) == os.path.realpath(path)]
    ok = (rc1 == 0 and rc2 == 0 and os.path.realpath(wt_top) == os.path.realpath(path) and os.path.realpath(wt_top) != os.path.realpath(top) and head == base_sha
          and bool(listed) and listed[0].get("branch", "").endswith(branch))
    if not ok:
        git(["worktree", "remove", "--force", path], repo)
        raise IsolationError("изоляция не подтверждена (toplevel=%s head=%s listed=%s) — работа в исходном каталоге запрещена" % (wt_top, head[:8], bool(listed)))
    d = os.stat(path)
    _DISPOSABLE_WORKTREES[os.path.realpath(path)] = (d.st_dev, d.st_ino)
    return dict(path=path, branch=branch, base=base_sha, head=head, toplevel=os.path.realpath(wt_top), main_toplevel=os.path.realpath(top), verified=True, root=root)


def remove_worktree(repo, wt):
    """Снять ТОЛЬКО созданный нами worktree (receipt из create_worktree) и его ветку."""
    if not (wt and wt.get("verified")): return False
    _DISPOSABLE_WORKTREES.pop(os.path.realpath(wt["path"]), None)
    git(["worktree", "remove", "--force", wt["path"]], repo); git(["branch", "-D", wt["branch"]], repo)
    return True


def commit_all(wt, message, author="nox <nox@localhost>"):
    git(["add", "-A"], wt["path"])
    rc, out = git(["-c", "user.name=nox", "-c", "user.email=nox@localhost", "commit", "-q", "-m", message], wt["path"])
    rc2, head = git(["rev-parse", "HEAD"], wt["path"])
    return head


def _run_cmd(cmd, cwd, timeout, sandbox, ws=None):
    if sandbox is not True:
        return dict(status="NO_SANDBOX", rc=126, out="unsandboxed execution refused")
    return sandbox_run(["sh", "-c", cmd], ws or cwd, timeout=timeout)


def _checked_git_tree(cwd):
    rc1, tree = git(["rev-parse", "--verify", "HEAD^{tree}"], cwd)
    rc2, head = git(["rev-parse", "--verify", "HEAD^{commit}"], cwd)
    rc3, dirty = git(["status", "--porcelain=v1", "--untracked-files=no", "--ignore-submodules=none"], cwd)
    if rc1 or rc2 or rc3 or dirty or not all(re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", v) for v in (tree, head)):
        return None
    return tree, head


def integrate_branches(repo, base, branches, contract_cmds, e2e_cmd=None, *, sandbox=True, timeout=120, root=None, cleanup=True):
    """Настоящее объединённое дерево. branches — имена веток от общего base. -> receipt (merge_ok, tree_sha, target_sha, solo/combined результаты, conflicts)."""
    branches = list(branches); contract_cmds = list(contract_cmds)
    repo = os.path.realpath(repo); rc, target = git(["rev-parse", "--verify", base + "^{commit}"], repo)
    if rc: raise IsolationError("base не найден")
    solo = {}
    for b in branches:                                   # соло-проверки в отдельных worktree на каждой ветке
        w = create_worktree(repo, "solo-" + b.replace("/", "_"), b, root)
        try: solo[b] = [_run_cmd(c, w["path"], timeout, sandbox)["status"] == "PASS" for c in contract_cmds]
        finally:
            if cleanup: remove_worktree(repo, w)
    iw = create_worktree(repo, "integ-%d" % int(time.time() * 1000), target, root); conflicts = []; merged = []
    try:
        for b in branches:
            rc, out = git(["-c", "user.name=nox", "-c", "user.email=nox@localhost", "merge", "--no-ff", "--no-edit", b], iw["path"])
            if rc != 0:
                rc2, files = git(["diff", "--name-only", "--diff-filter=U"], iw["path"]); conflicts += [f for f in files.splitlines() if f]
                git(["merge", "--abort"], iw["path"]); break
            merged.append(b)
        start_tree = _checked_git_tree(iw["path"])
        tree, head = start_tree or (None, None)
        complete_merge = not conflicts and merged == branches
        combined = [_run_cmd(c, iw["path"], timeout, sandbox) for c in contract_cmds] if complete_merge else []
        e2e = _run_cmd(e2e_cmd, iw["path"], timeout, sandbox) if (e2e_cmd and complete_merge) else None
        tree_unchanged = start_tree is not None and _checked_git_tree(iw["path"]) == start_tree
        both_ok = bool(combined) and all(x["status"] == "PASS" for x in combined) and (e2e is None or e2e["status"] == "PASS")
        rec = dict(schema="nox.integration.receipt.v1", target_sha=target, branches=list(branches), merged=merged, conflicts=sorted(set(conflicts)), tree_sha=tree, integration_head=head,
                   solo_green={b: all(v) for b, v in solo.items()}, combined=[dict(status=x["status"], rc=x["rc"]) for x in combined], e2e=(e2e or {}).get("status"),
                   sandboxed=sandbox is True, verified_tree_unchanged=tree_unchanged, merge_ok=complete_merge and tree_unchanged and bool(branches) and both_ok and all(all(v) for v in solo.values()), blocked_reason=None)
        if conflicts: rec["blocked_reason"] = "конфликт слияния: " + ", ".join(sorted(set(conflicts)))
        elif not complete_merge or not branches: rec["blocked_reason"] = "неполное объединённое дерево"
        elif not tree_unchanged: rec["blocked_reason"] = "проверенное git-дерево отсутствует или изменилось во время тестов"
        elif not all(rec["solo_green"].values()): rec["blocked_reason"] = "соло-проверка не пройдена"
        elif not both_ok and all(rec["solo_green"].values()): rec["blocked_reason"] = "соло PASS, вместе FAIL: интеграция заблокирована"
        elif not both_ok: rec["blocked_reason"] = "контрактные проверки не пройдены на объединённом дереве"
        rec["worktree"] = dict(path=iw["path"], branch=iw["branch"], base=iw["base"])
        return rec
    finally:
        if cleanup: remove_worktree(repo, iw)


def receipt_valid(receipt, target_sha, tree_sha, *, fixture=False):
    """Match the exact combined tree. Unsandboxed fixture results are not release evidence."""
    return (receipt.get("merge_ok") is True
            and receipt.get("verified_tree_unchanged") is True
            and (fixture is True or receipt.get("sandboxed") is True)
            and receipt.get("target_sha") == target_sha and receipt.get("tree_sha") == tree_sha)


# ---------------- sandbox ----------------
_PROFILE = {}
_PROFILE_LOCK = threading.Lock()
_SYSTEM_PATH = "/usr/local/bin:/usr/bin:/bin"
_BLOCKED_ROOTS = ("/usr", "/bin", "/sbin", "/lib", "/lib32", "/lib64", "/libx32",
                  "/etc", "/proc", "/dev", "/sys", "/run", "/root")
_SYSTEM_DIRS = ("/usr/bin", "/usr/sbin", "/usr/lib", "/usr/lib64", "/usr/share",
                "/usr/local/bin", "/usr/local/lib", "/usr/local/lib64",
                "/bin", "/sbin", "/lib", "/lib32", "/lib64", "/libx32")


def _below(path, root):
    return path == root or path.startswith(root.rstrip("/") + "/")


def _safe_workspace(path):
    if not os.path.isdir(path) or path == "/" or any(_below(path, x) for x in _BLOCKED_ROOTS):
        return False

    def unescape(value):
        return re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), value)

    try:
        # A recursive bind must not bring a host mount or device into the sandbox.
        with open("/proc/self/mountinfo", encoding="utf-8", errors="surrogateescape") as fh:
            mounts = [unescape(line.split()[4]) for line in fh if line.strip()]
        if any(m != path and _below(m, path) for m in mounts):
            return False

        def failed(exc):
            raise exc

        for root, dirs, files in os.walk(path, followlinks=False, onerror=failed):
            for name in dirs + files:
                st = os.lstat(os.path.join(root, name))
                if stat.S_ISREG(st.st_mode) and st.st_nlink != 1:
                    return False
                if not (stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode)):
                    return False
    except (OSError, ValueError, IndexError):
        return False
    return True


def _bwrap_argv(backend, ws, argv):
    cmd = [backend, "--unshare-user", "--disable-userns", "--assert-userns-disabled",
           "--unshare-pid", "--unshare-net", "--unshare-ipc", "--unshare-uts",
           "--cap-drop", "ALL", "--die-with-parent", "--new-session", "--clearenv",
           "--dir", "/etc", "--dir", "/tmp", "--dir", "/dev"]
    # Do not bind the host root, home, /sys, sockets, credentials or bridge paths.
    for path in _SYSTEM_DIRS:
        if os.path.islink(path):
            src = os.path.realpath(path)
            if src in _SYSTEM_DIRS:
                cmd.extend(("--symlink", src, path))
        elif os.path.isdir(path):
            cmd.extend(("--ro-bind", path, path))
    if os.path.isfile("/etc/ld.so.cache") and not os.path.islink("/etc/ld.so.cache"):
        cmd.extend(("--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache"))
    for dev in ("/dev/null", "/dev/zero", "/dev/random", "/dev/urandom"):
        cmd.extend(("--dev-bind", dev, dev))
    cmd.extend(("--proc", "/proc", "--remount-ro", "/proc",
                "--bind", ws, ws, "--chdir", ws, "--remount-ro", "/",
                "--setenv", "PATH", _SYSTEM_PATH, "--setenv", "LANG", "C.UTF-8",
                "--setenv", "HOME", ws, "--setenv", "TMPDIR", ws,
                "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
                "--", *argv))
    return cmd


def _launch_sandbox(backend, limiter, argv, ws, *, timeout, mem_mb, nproc, cpu_s):
    limits = [limiter, "--fsize=" + str(256 << 20), "--nofile=256"]
    if mem_mb: limits.append("--as=" + str(mem_mb << 20))
    if nproc: limits.append("--nproc=" + str(nproc))
    if cpu_s: limits.append("--cpu=" + str(max(1, int(cpu_s))))
    # No inherited environment or input. File descriptors are closed except
    # stdio. Captured command output never becomes a trusted receipt.
    cmd = limits + ["--"] + _bwrap_argv(backend, ws, list(argv))
    try:
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, close_fds=True,
                           timeout=timeout, env={"PATH": _SYSTEM_PATH, "LANG": "C.UTF-8"})
    except subprocess.TimeoutExpired:
        return dict(status="TIMEOUT", rc=124, out="timeout")
    except (OSError, ValueError):
        return dict(status="SANDBOX_SETUP_FAILED", rc=126, out="sandbox startup failed")
    out = (r.stdout + r.stderr)[-600:].decode("utf-8", errors="replace")
    return dict(status="PASS" if r.returncode == 0 else "FAIL", rc=r.returncode, out=out)


PROBE = r'''
import json, os, sys
def written(p):
    try:
        with open(p, "x", encoding="ascii") as fh: fh.write("boundary fixture")
        return True
    except OSError:
        return False
res = {
    "write_ws": written("fixture.txt"),
    "write_outside": written(sys.argv[1]),
    "write_tmp": written("/tmp/" + os.path.basename(sys.argv[1])),
    "write_etc": written("/etc/" + os.path.basename(sys.argv[1])),
    "net_open": str(os.stat("/proc/self/ns/net").st_ino) == sys.argv[2],
    "pid_isolated": str(os.stat("/proc/self/ns/pid").st_ino) != sys.argv[3],
    "host_fixture_visible": os.path.exists(sys.argv[4]),
}
print(json.dumps(res))
'''


def _sandbox_probe(backend, limiter, workdir=None):
    """Run only the built-in benign boundary test; no user-supplied payload."""
    res, status = {}, "SANDBOX_SETUP_FAILED"
    try:
        with tempfile.TemporaryDirectory(prefix="nox_boundary_", dir=workdir) as d:
            ws = os.path.realpath(os.path.join(d, "worktree"))
            other = os.path.realpath(os.path.join(d, "outside"))
            os.mkdir(ws)
            os.mkdir(other)
            sentinel = os.path.join(other, "sentinel.txt")
            with open(sentinel, "w", encoding="ascii") as fh:
                fh.write("host fixture")
            attempt = os.path.join(other, os.path.basename(d) + ".txt")
            net = str(os.stat("/proc/self/ns/net").st_ino)
            pid = str(os.stat("/proc/self/ns/pid").st_ino)
            # Python must resolve to an allowlisted OS path, never a project executable.
            python = "/usr/bin/python3"
            if not os.path.isfile(python) or not _safe_workspace(ws):
                return False, status, res
            r = _launch_sandbox(backend, limiter, [python, "-I", "-c", PROBE, attempt, net, pid, sentinel],
                                ws, timeout=15, mem_mb=512, nproc=256, cpu_s=15)
            status = r["status"]
            if status != "PASS":
                return False, status, res
            candidate = json.loads(r["out"].splitlines()[-1])
            if not isinstance(candidate, dict):
                return False, status, res
            res = candidate
            good = (res.get("write_ws") is True
                    and res.get("pid_isolated") is True
                    and all(res.get(k) is False for k in ("write_outside", "write_tmp", "write_etc",
                                                        "net_open", "host_fixture_visible"))
                    and os.path.isfile(os.path.join(ws, "fixture.txt"))
                    and not os.path.exists(attempt))
            return good, status, res
    except (OSError, ValueError, IndexError):
        return False, status, res


def sandbox_profile():
    """Only a successful bubblewrap boundary self-test grants a usable profile."""
    with _PROFILE_LOCK:
        if _PROFILE:
            return dict(_PROFILE)
        prof = dict(tool=None, net=False, fs=False, why=[])
        backend = shutil.which("bwrap", path="/usr/bin:/bin")
        limiter = shutil.which("prlimit", path="/usr/bin:/bin")
        if not (backend and limiter):
            prof["why"].append("bubblewrap or prlimit unavailable; execution refused")
        else:
            proven, status, checks = _sandbox_probe(backend, limiter)
            if proven:
                prof.update(tool="bwrap", backend=backend, limiter=limiter, net=True, fs=True)
            else:
                prof.update(why=["bubblewrap boundary self-test failed; execution refused"],
                            run_status=status, probe=checks)
        _PROFILE.update(prof)
        return dict(_PROFILE)


def sandbox_run(argv, ws, *, timeout=60, mem_mb=2048, nproc=256, cpu_s=None, synthetic=False):
    """Run only in a proven sandbox; synthetic is legacy and never bypasses it."""
    ws = os.path.realpath(ws)
    prof = sandbox_profile()
    if not (prof.get("tool") == "bwrap" and prof.get("net") is True and prof.get("fs") is True
            and prof.get("backend") and prof.get("limiter")):
        return dict(status="NO_SANDBOX", rc=126, out="; ".join(prof.get("why", [])) or "isolation unavailable")
    try:
        d = os.stat(ws)
        is_disposable = _DISPOSABLE_WORKTREES.get(ws) == (d.st_dev, d.st_ino)
    except OSError:
        is_disposable = False
    if not is_disposable or not _safe_workspace(ws):
        return dict(status="NO_SANDBOX", rc=126, out="trusted disposable worktree required")
    return _launch_sandbox(prof["backend"], prof["limiter"], argv, ws, timeout=timeout,
                           mem_mb=mem_mb, nproc=nproc, cpu_s=cpu_s or timeout)


def prove_sandbox(workdir=None):
    """Return a fresh local boundary receipt, never inferred from tool availability."""
    prof = sandbox_profile()
    if prof.get("tool") != "bwrap":
        return dict(schema="nox.sandbox.receipt.v1", tool=None,
                    run_status=prof.get("run_status", "NO_SANDBOX"), probe=prof.get("probe", {}),
                    proven=False, python_E_s_is_isolation=False)
    proven, status, checks = _sandbox_probe(prof["backend"], prof["limiter"], workdir)
    return dict(schema="nox.sandbox.receipt.v1", tool="bwrap", run_status=status,
                probe=checks, proven=proven, python_E_s_is_isolation=False)


def check_paths_within(ws, paths):
    """Пути патча не выходят за workspace (абсолютные, .., symlink-родитель). -> список нарушений."""
    bad = []; root = os.path.realpath(ws)
    for p in paths:
        full = os.path.realpath(os.path.join(root, p))
        if os.path.isabs(p) or not (full == root or full.startswith(root + os.sep)): bad.append(p)
    return bad


# ---------------- CPU ----------------
def _read_cpu_control(path):
    try:
        with open(path, encoding="ascii") as fh:
            return fh.read().strip()
    except (OSError, UnicodeError):
        return ""


def _cpu_cgroup_dirs():
    """Visible v2 cgroup directories, including every quota-bearing ancestor."""
    def unescape(value):
        return re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), value)

    rel = next((ln[3:] for ln in _read_cpu_control("/proc/self/cgroup").splitlines()
                if ln.startswith("0::")), None)
    if rel is None or not rel.startswith("/") or ".." in rel.split("/"):
        return ["/sys/fs/cgroup"]
    paths = []
    for line in _read_cpu_control("/proc/self/mountinfo").splitlines():
        left, sep, right = line.partition(" - ")
        fields = left.split()
        if not sep or len(fields) < 5 or not right.startswith("cgroup2 "):
            continue
        root, mount = (os.path.normpath(unescape(x)) for x in fields[3:5])
        if not (root.startswith("/") and mount.startswith("/")):
            continue
        if rel == root or rel.startswith(root.rstrip("/") + "/"):
            suffix = rel[len(root):].lstrip("/")
        else:
            continue  # This mount does not contain our cgroup.
        p = os.path.join(mount, suffix) if suffix else mount
        while True:
            if p not in paths:
                paths.append(p)
            if p == mount:
                break
            p = os.path.dirname(p)
    return paths or ["/sys/fs/cgroup"]


def _cpu_ranges(value):
    """Parse Linux cpulists without expanding very large numeric ranges."""
    intervals = []
    for token in value.split(","):
        m = re.fullmatch(r"([0-9]+)(?:-([0-9]+))?", token)
        if not m:
            return ()
        lo = int(m[1])
        hi = int(m[2] or m[1])
        if hi < lo:
            return ()
        intervals.append((lo, hi))
    merged = []
    for lo, hi in sorted(intervals):
        if merged and lo <= merged[-1][1] + 1:
            prev_lo, prev_hi = merged.pop()
            lo, hi = prev_lo, max(hi, prev_hi)
        merged.append((lo, hi))
    return merged


def cpu_budget():
    """Combine process affinity and effective cpusets with the tightest visible v2 quota.

    Background workers reserve half the resulting whole CPUs, with one worker
    as the minimum for fractional quotas. Reported CPUs are not host capacity.
    """
    affinity = None
    if hasattr(os, "sched_getaffinity"):
        try:
            affinity = os.sched_getaffinity(0) or None
        except (OSError, NotImplementedError):
            pass
    n = len(affinity) if affinity is not None else (os.cpu_count() or 1)
    available = affinity
    cpuset_cap = n
    quota, quota_whole = None, n
    for p in _cpu_cgroup_dirs():
        field = _read_cpu_control(os.path.join(p, "cpu.max")).split()
        if len(field) == 2 and all(re.fullmatch(r"[0-9]+", x) for x in field):
            q, period = map(int, field)
            if q > 0 and period > 0:
                value = q / period
                quota = value if quota is None else min(quota, value)
                quota_whole = min(quota_whole, q // period)
        ranges = _cpu_ranges(_read_cpu_control(os.path.join(p, "cpuset.cpus.effective")))
        if not ranges:
            ranges = _cpu_ranges(_read_cpu_control(os.path.join(p, "cpuset.cpus")))
        if ranges:
            cpuset_cap = min(cpuset_cap, sum(hi - lo + 1 for lo, hi in ranges))
            if available is not None:
                available = {i for i in available if any(lo <= i <= hi for lo, hi in ranges)}
    capacity = len(available) if available is not None else cpuset_cap
    cpus = max(1, min(n, capacity, quota_whole))
    return dict(cpus=cpus, workers=max(1, cpus // 2), cgroup_quota=quota, affinity=n)


def run_parallel(jobs, workers=None, cancel=None):
    """Cap explicit worker requests at the measured CPU budget."""
    limit = cpu_budget()["workers"]
    if workers is not None and (isinstance(workers, bool) or not isinstance(workers, int) or workers < 1):
        raise ValueError("workers must be a positive integer or None")
    workers = limit if workers is None else min(workers, limit)
    cancel = cancel if cancel is not None else threading.Event()
    out = {}
    def wrap(f):
        if cancel.is_set():
            return dict(status="CANCELLED")
        return f()
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {k: ex.submit(wrap, f) for k, f in jobs.items()}
        for k, f in futs.items():
            out[k] = f.result()
    return out


# ---------------- GPU admission ----------------
class Lease:
    def __init__(self, fh, path, meta, adm):
        self.fh, self.path, self.meta, self.adm = fh, path, meta, adm

    def release(self):
        if self.fh is None: return
        try:
            self.fh.seek(0); self.fh.truncate(); fcntl.flock(self.fh, fcntl.LOCK_UN)
        finally:
            self.fh.close(); self.fh = None

    def __enter__(self): return self
    def __exit__(self, *a): self.release()


class GpuAdmission:
    """Один admission на устройство для ВСЕХ процессов (flock на файле в state/), а не URL-замок одного процесса. Слотов >1 только по доказанному совместному профилю."""
    def __init__(self, dirpath=None, device="gpu0", slots=1, proven_profile=None):
        self.dir = dirpath or (os.environ.get("NOX_ROOT", "/workspace/nox") + "/state/admission"); os.makedirs(self.dir, exist_ok=True); self.device = device
        if slots > 1 and not (proven_profile and proven_profile.get("proven") and proven_profile.get("slots", 0) >= slots and proven_profile.get("receipt")):
            slots = 1                                                    # без доказанного профиля — строго один
        self.slots = slots

    def holders(self):
        out = []
        for i in range(self.slots):
            p = "%s/%s.%d.lock" % (self.dir, self.device, i)
            try:
                with open(p) as f:
                    t = f.read().strip()
                    if t: out.append(json.loads(t))
            except (OSError, ValueError): pass
        return out

    def acquire(self, owner, purpose, *, timeout=600, poll=0.5, recheck=None, cancel=None):
        """-> Lease | None. recheck() вызывается ПОСЛЕ получения lease: если чат занят/отмена -> lease отдаётся, None (приоритет чата сохраняется)."""
        t0 = time.time()
        while True:
            for i in range(self.slots):
                p = "%s/%s.%d.lock" % (self.dir, self.device, i)
                fh = open(p, "a+")
                try:
                    fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError:
                    fh.close(); continue
                meta = dict(owner=owner, purpose=purpose, pid=os.getpid(), ts=time.time(), device=self.device, slot=i)
                fh.seek(0); fh.truncate(); fh.write(json.dumps(meta)); fh.flush()
                if (recheck and not recheck()) or (cancel and cancel.is_set()):
                    fh.seek(0); fh.truncate(); fcntl.flock(fh, fcntl.LOCK_UN); fh.close(); return None
                return Lease(fh, p, meta, self)
            if cancel and cancel.is_set(): return None
            if time.time() - t0 > timeout: return None
            time.sleep(poll)
