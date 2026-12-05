# -*- coding: utf-8 -*-
"""SRV-OPS-030-V4-01: реальные git worktrees, CPU-параллелизм, ОДИН GPU admission, настоящий интегратор и проверяемый sandbox. stdlib + git (+ unshare).

  1. create_worktree: git worktree add; затем rev-parse --show-toplevel / HEAD и worktree list --porcelain; сохраняет actual path/branch/base.
     Если запрошенная изоляция не создана — IsolationError (в исходном каталоге молча не продолжаем).
  2. integrate_branches: настоящее объединённое дерево (git merge в отдельном worktree), конфликт = блок; контрактные тесты повторяются на ТОЧНОМ tree SHA;
     «оба соло PASS, вместе FAIL» блокирует; новый target SHA инвалидирует прежнюю квитанцию (receipt_valid).
  3. sandbox_run / prove_sandbox: исполнение сгенерированного кода в user+mount+net namespace (unshare): корень read-only, writable только назначенный workspace,
     сеть закрыта; ЭТО ДОКАЗЫВАЕТСЯ проверкой (prove_sandbox пишет вне ws и открывает сокет), а не комментарием. Нет изоляции -> fail-closed (NO_SANDBOX),
     `python -E -s` изоляцией не считается.
  4. GpuAdmission: межпроцессный lease (flock) на устройство; один admission (slots=1) либо число слотов, ограниченное ДОКАЗАННЫМ совместным профилем;
     recheck chat/cancel ПОСЛЕ ожидания lease (а не только перед URL-замком). CPU-параллелизм ограничен cpu_budget() (cgroup cpu.max/affinity).
Всё это инфраструктура: модели не загружает, GPU не занимает, веса не трогает.
"""
import concurrent.futures as cf
import fcntl, json, os, re, resource, shutil, subprocess, sys, tempfile, threading, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v4common as V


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
    return dict(path=path, branch=branch, base=base_sha, head=head, toplevel=os.path.realpath(wt_top), main_toplevel=os.path.realpath(top), verified=True, root=root)


def remove_worktree(repo, wt):
    """Снять ТОЛЬКО созданный нами worktree (receipt из create_worktree) и его ветку."""
    if not (wt and wt.get("verified")): return False
    git(["worktree", "remove", "--force", wt["path"]], repo); git(["branch", "-D", wt["branch"]], repo)
    return True


def commit_all(wt, message, author="nox <nox@localhost>"):
    git(["add", "-A"], wt["path"])
    rc, out = git(["-c", "user.name=nox", "-c", "user.email=nox@localhost", "commit", "-q", "-m", message], wt["path"])
    rc2, head = git(["rev-parse", "HEAD"], wt["path"])
    return head


def _run_cmd(cmd, cwd, timeout, sandbox, ws=None):
    if sandbox:
        return sandbox_run(["sh", "-c", cmd], ws or cwd, timeout=timeout)
    try:
        r = subprocess.run(["sh", "-c", cmd], cwd=cwd, capture_output=True, text=True, timeout=timeout, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        return dict(rc=r.returncode, out=(r.stdout + r.stderr)[-600:], status="PASS" if r.returncode == 0 else "FAIL")
    except subprocess.TimeoutExpired:
        return dict(rc=124, out="timeout", status="TIMEOUT")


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
        rc, tree = git(["rev-parse", "HEAD^{tree}"], iw["path"]); rc, head = git(["rev-parse", "HEAD"], iw["path"])
        complete_merge = not conflicts and merged == branches
        combined = [_run_cmd(c, iw["path"], timeout, sandbox) for c in contract_cmds] if complete_merge else []
        e2e = _run_cmd(e2e_cmd, iw["path"], timeout, sandbox) if (e2e_cmd and complete_merge) else None
        both_ok = bool(combined) and all(x["status"] == "PASS" for x in combined) and (e2e is None or e2e["status"] == "PASS")
        rec = dict(schema="nox.integration.receipt.v1", target_sha=target, branches=list(branches), merged=merged, conflicts=sorted(set(conflicts)), tree_sha=tree, integration_head=head,
                   solo_green={b: all(v) for b, v in solo.items()}, combined=[dict(status=x["status"], rc=x["rc"]) for x in combined], e2e=(e2e or {}).get("status"),
                   sandboxed=sandbox, merge_ok=complete_merge and bool(branches) and both_ok and all(all(v) for v in solo.values()), blocked_reason=None)
        if conflicts: rec["blocked_reason"] = "конфликт слияния: " + ", ".join(sorted(set(conflicts)))
        elif not complete_merge or not branches: rec["blocked_reason"] = "неполное объединённое дерево"
        elif not all(rec["solo_green"].values()): rec["blocked_reason"] = "соло-проверка не пройдена"
        elif not both_ok and all(rec["solo_green"].values()): rec["blocked_reason"] = "соло PASS, вместе FAIL: интеграция заблокирована"
        elif not both_ok: rec["blocked_reason"] = "контрактные проверки не пройдены на объединённом дереве"
        rec["worktree"] = dict(path=iw["path"], branch=iw["branch"], base=iw["base"])
        return rec
    finally:
        if cleanup: remove_worktree(repo, iw)


def receipt_valid(receipt, target_sha, tree_sha):
    """Новый target SHA (или другое дерево) инвалидирует прежний общий результат."""
    return bool(receipt.get("merge_ok")) and receipt.get("target_sha") == target_sha and receipt.get("tree_sha") == tree_sha


# ---------------- sandbox ----------------
_PROFILE = {}


def sandbox_profile():
    """Что реально доступно: unshare (user+mount+net ns). Кэшируется. Проверка запуском, а не по наличию бинаря."""
    if _PROFILE: return _PROFILE
    prof = dict(tool=None, net=False, fs=False, why=[])
    if shutil.which("unshare"):
        try:
            r = subprocess.run(["unshare", "-r", "-m", "-n", "--propagation", "private", "true"], capture_output=True, timeout=10)
            if r.returncode == 0: prof.update(tool="unshare", net=True, fs=True)
            else: prof["why"].append("unshare недоступен для пользователя: " + (r.stderr or b"").decode()[:100])
        except (OSError, subprocess.SubprocessError) as e: prof["why"].append(str(e)[:100])
    else: prof["why"].append("нет unshare")
    _PROFILE.update(prof); return _PROFILE


def _limits(mem_mb, nproc, cpu_s):
    def f():
        os.setsid()
        if mem_mb: resource.setrlimit(resource.RLIMIT_AS, (mem_mb << 20, mem_mb << 20))
        if cpu_s: resource.setrlimit(resource.RLIMIT_CPU, (cpu_s, cpu_s))
        if nproc: resource.setrlimit(resource.RLIMIT_NPROC, (nproc, nproc))
        resource.setrlimit(resource.RLIMIT_FSIZE, (256 << 20, 256 << 20)); resource.setrlimit(resource.RLIMIT_NOFILE, (256, 256))
    return f


_WRAP = 'mount --bind "$1" "$1" && mount -o remount,ro,bind / || exit 97; cd "$1" && shift && exec "$@"'


def sandbox_run(argv, ws, *, timeout=60, mem_mb=2048, nproc=256, cpu_s=None, synthetic=False):
    """Исполнить команду в sandbox: сеть закрыта, корень ro, rw только ws. Нет изоляции -> status=NO_SANDBOX (fail-closed), кроме synthetic=True (явно помеченный helper)."""
    ws = os.path.realpath(ws); prof = sandbox_profile()
    if not (prof["tool"] and prof["net"] and prof["fs"]):
        if synthetic: return _plain(argv, ws, timeout)
        return dict(status="NO_SANDBOX", rc=126, out="; ".join(prof["why"]) or "изоляция недоступна — сгенерированный код не исполняется")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TMPDIR=ws, HOME=ws)
    cmd = ["unshare", "-r", "-m", "-n", "--propagation", "private", "sh", "-c", _WRAP, "sh", ws] + list(argv)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env, preexec_fn=_limits(mem_mb, nproc, cpu_s or timeout))
    except subprocess.TimeoutExpired:
        return dict(status="TIMEOUT", rc=124, out="timeout")
    st = "SANDBOX_SETUP_FAILED" if r.returncode == 97 else ("PASS" if r.returncode == 0 else "FAIL")
    return dict(status=st, rc=r.returncode, out=(r.stdout + r.stderr)[-600:])


def _plain(argv, cwd, timeout):
    try:
        r = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        return dict(status="PASS" if r.returncode == 0 else "FAIL", rc=r.returncode, out=(r.stdout + r.stderr)[-600:], unsandboxed=True)
    except subprocess.TimeoutExpired:
        return dict(status="TIMEOUT", rc=124, out="timeout", unsandboxed=True)


PROBE = r'''
import os, socket, sys, json
res = {}
try:
    open(sys.argv[1] + "/inside.txt", "w").write("ok"); res["write_ws"] = True
except OSError: res["write_ws"] = False
for k, p in (("write_outside", sys.argv[2]), ("write_etc", "/etc/nox_sandbox_probe")):
    try: open(p, "w").write("x"); res[k] = True
    except OSError: res[k] = False
try:
    socket.create_connection(("1.1.1.1", 53), timeout=2); res["net_open"] = True
except OSError: res["net_open"] = False
try:
    s = socket.socket(); s.settimeout(1); s.connect(("127.0.0.1", 9)); res["net_open"] = True
except OSError: pass
print(json.dumps(res))
'''


def prove_sandbox(workdir=None):
    """Квитанция профиля sandbox ПРОВЕРКОЙ СРЕДЫ: запись в ws разрешена, вне ws запрещена, сеть закрыта. Не комментарий."""
    ws = tempfile.mkdtemp(prefix="nox_sbx_ws_", dir=workdir); other = tempfile.mkdtemp(prefix="nox_sbx_other_", dir=workdir)
    try:
        pf = os.path.join(ws, "_probe.py")
        with open(pf, "w") as fh: fh.write(PROBE)
        r = sandbox_run([sys.executable, "-I", pf, ws, os.path.join(other, "x.txt")], ws, timeout=30)
        res = {}
        if r["status"] in ("PASS", "FAIL"):
            try: res = json.loads(r["out"].strip().splitlines()[-1])
            except (ValueError, IndexError): res = {}
        proven = bool(res) and res.get("write_ws") is True and res.get("write_outside") is False and res.get("write_etc") is False and res.get("net_open") is False
        return dict(schema="nox.sandbox.receipt.v1", tool=sandbox_profile()["tool"], run_status=r["status"], probe=res, proven=proven, python_E_s_is_isolation=False)
    finally:
        shutil.rmtree(ws, ignore_errors=True); shutil.rmtree(other, ignore_errors=True)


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
