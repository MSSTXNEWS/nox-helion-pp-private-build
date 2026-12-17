#!/usr/bin/env python3
"""NOX K1 <-> Google Drive control channel.

Drive folder layout (rclone remote root = channel folder):
  IN/   cmd_<id>.json   commands written by the owner / Claude
  OUT/  res_<id>.json   results, plus hb.json (heartbeat, rewritten every poll)
  DONE/ processed command files

Commands (JSON): {"id": "a1", "type": "safe"|"sh", "cmd": "...", "ts": <epoch>}
  safe : no shell, allow-listed programs, paths only under SAFE_PATHS
  sh   : arbitrary bash -c, runs ONLY while the file  <BASE>/EXEC_ENABLED  exists
Any STOP file pauses processing (commands stay in IN/). Each id runs once (ledger).
Usage: nox_drive_channel.py run | once | status
"""
import json, os, pathlib, re, shlex, socket, subprocess, sys, time

BASE = pathlib.Path(os.environ.get("NOXCH_BASE", "/workspace/nox/channel"))
REMOTE = os.environ.get("NOXCH_REMOTE", "k1drive:")
RC = os.environ.get("NOXCH_RCLONE", "rclone")
POLL = int(os.environ.get("NOXCH_POLL", "30"))
STOPS = ["/run/nox/STOP", "/workspace/nox/STOP", str(BASE / "STOP")]
MAXOUT, MAXAGE, MAXT = 200_000, 600, 300
HB_EVERY = int(os.environ.get("NOXCH_HB_EVERY", "120"))  # Drive heartbeat period (quota-friendly)
_last_hb = [0.0]
_fails = [0]
SAFE_PATHS = ("/workspace/nox", "/var/log", "/proc/meminfo", "/proc/loadavg", "/etc/supervisor")
SAFE = {"nvidia-smi", "df", "du", "ps", "ss", "ls", "cat", "tail", "head", "uptime", "hostname",
        "date", "free", "wc", "grep", "stat", "lsblk", "id", "pwd", "sha256sum", "supervisorctl", "curl"}
ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


def rc(*a, inp=None, t=90):
    return subprocess.run([RC, *a], input=inp, capture_output=True, timeout=t)


def safe_check(argv):
    if not argv or argv[0] not in SAFE:
        return "PROGRAM_NOT_ALLOWED"
    if argv[0] == "supervisorctl" and argv[1:2] != ["status"]:
        return "SUPERVISORCTL_STATUS_ONLY"
    if argv[0] == "curl":
        bad = [x for x in argv[1:] if x.startswith("-") and x not in ("-s", "-S", "-m", "-I")]
        urls = [x for x in argv[1:] if x.startswith("http")]
        if bad or not urls or not all(re.match(r"^http://127\.0\.0\.1[:/]", u) for u in urls):
            return "CURL_LOCALHOST_GET_ONLY"
    for x in argv[1:]:
        if ".." in x:
            return "DOTDOT_FORBIDDEN"
        if x.startswith("/") and not x.startswith(SAFE_PATHS):
            return "PATH_NOT_ALLOWED"
    return None


def run_cmd(m):
    t = min(int(m.get("timeout", 60)), MAXT)
    if m["type"] == "sh":
        if not (BASE / "EXEC_ENABLED").exists():
            return 126, "", "EXEC_DISABLED (create EXEC_ENABLED to allow type=sh)"
        argv = ["bash", "-c", m["cmd"]]
    else:
        try:
            argv = shlex.split(m["cmd"])
        except ValueError as e:
            return 126, "", "PARSE:" + str(e)
        why = safe_check(argv)
        if why:
            return 126, "", why
    try:
        p = subprocess.run(argv, capture_output=True, timeout=t)
        return p.returncode, p.stdout.decode(errors="replace"), p.stderr.decode(errors="replace")
    except subprocess.TimeoutExpired:
        return 124, "", "TIMEOUT %ss" % t
    except Exception as e:
        return 127, "", repr(e)


def sh_out(cmd):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, timeout=10).stdout.decode().strip()
    except Exception:
        return ""


def heartbeat(stopped):
    hb = {"ts": int(time.time()), "host": socket.gethostname(), "poll_s": POLL, "stop": stopped,
          "exec_enabled": (BASE / "EXEC_ENABLED").exists(), "load": sh_out("cat /proc/loadavg"),
          "gpu": sh_out("nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv,noheader 2>&1 | head -4"),
          "disk": sh_out("df -h /workspace | tail -1")}
    data = json.dumps(hb, ensure_ascii=False).encode()
    (BASE / "hb.json").write_bytes(data)
    if time.time() - _last_hb[0] >= HB_EVERY:
        r = rc("rcat", REMOTE + "OUT/hb.json", inp=data)
        if r.returncode == 0:
            _last_hb[0] = time.time()
        else:
            _fails[0] += 1
            print("hb upload failed:", r.stderr.decode()[-200:], file=sys.stderr)
    return hb


def ledger():
    f = BASE / "ledger.jsonl"
    return {json.loads(l)["id"] for l in f.read_text().splitlines() if l.strip()} if f.exists() else set()


def drive_cycle():
    BASE.mkdir(parents=True, exist_ok=True)
    stopped = any(os.path.lexists(p) for p in STOPS)
    heartbeat(stopped)
    if stopped:
        return 0
    r = rc("lsjson", REMOTE + "IN")
    if r.returncode:
        if r.returncode != 3:
            _fails[0] += 1
            print("lsjson failed:", r.stderr.decode()[-200:], file=sys.stderr)
        return 0
    _fails[0] = 0
    done = ledger()
    n = 0
    for e in sorted(json.loads(r.stdout or b"[]"), key=lambda e: e.get("ModTime", "")):
        name = e.get("Name", "")
        if not (name.startswith("cmd_") and name.endswith(".json")):
            continue
        res = {"ts": int(time.time()), "host": socket.gethostname()}
        try:
            m = json.loads(rc("cat", REMOTE + "IN/" + name).stdout)
            cid = str(m.get("id", ""))
            if not ID_RE.match(cid) or m.get("type") not in ("safe", "sh") or not isinstance(m.get("cmd"), str):
                raise ValueError("BAD_COMMAND")
            res.update(id=cid, type=m["type"])
            if cid in done:
                res.update(id=cid + "_dup%d" % time.time(), ok=False, rc=125, err="REPLAY_REJECTED")
            elif m.get("ts") and time.time() - float(m["ts"]) > MAXAGE:
                res.update(ok=False, rc=125, err="EXPIRED")
            else:
                t0 = time.time()
                code, out, err = run_cmd(m)
                res.update(ok=code == 0, rc=code, out=out[-MAXOUT:], err=err[-20000:], ms=int((time.time() - t0) * 1000))
            if cid not in done:
                with open(BASE / "ledger.jsonl", "a") as f:
                    f.write(json.dumps({"id": cid, "ts": res["ts"]}) + "\n")
            with open(BASE / "lessons.jsonl", "a") as f:
                f.write(json.dumps({"ts": res["ts"], "id": cid, "type": m["type"], "cmd": m["cmd"][:300],
                                    "rc": res.get("rc"), "head": (res.get("out") or res.get("err") or "")[:300]},
                                   ensure_ascii=False) + "\n")
        except Exception as ex:
            cid = re.sub(r"\W", "", name)[:40]
            res.update(id=cid, ok=False, rc=125, err="BAD_COMMAND_FILE:" + repr(ex)[:200])
        body = json.dumps(res, ensure_ascii=False).encode()
        for _try in range(4):
            if rc("rcat", REMOTE + "OUT/res_%s.json" % res["id"], inp=body).returncode == 0:
                break
            time.sleep(15 * (_try + 1))
        rc("moveto", REMOTE + "IN/" + name, REMOTE + "DONE/" + name)
        n += 1
    return n


GIT_INBOX = os.environ.get("NOXCH_GIT_INBOX", "")


def git_cycle():
    """Command source #2: public GitHub file (inbox.json = list of commands). Results still go to Drive OUT.
    Needed because the rclone token (drive.file scope) cannot see files created by other apps in Drive IN."""
    if not GIT_INBOX:
        return 0
    try:
        p = subprocess.run(["curl", "-fsS", "--max-time", "20", "%s?t=%d" % (GIT_INBOX, time.time())],
                           capture_output=True, timeout=30)
        if p.returncode:
            print("git inbox fetch failed:", p.stderr.decode()[-150:], file=sys.stderr)
            return 0
        items = json.loads(p.stdout or b"[]")
    except Exception as ex:
        print("git inbox error:", repr(ex)[:150], file=sys.stderr)
        return 0
    if not isinstance(items, list):
        return 0
    done, n = ledger(), 0
    for m in items[:20]:
        if not isinstance(m, dict):
            continue
        cid = re.sub(r"[^A-Za-z0-9_-]", "", str(m.get("id", "")))[:40]
        if not cid or cid in done:
            continue
        res = {"ts": int(time.time()), "host": socket.gethostname(), "id": cid, "type": m.get("type"), "src": "git"}
        try:
            if str(m.get("id")) != cid or m.get("type") not in ("safe", "sh") or not isinstance(m.get("cmd"), str):
                raise ValueError("BAD_COMMAND")
            if m.get("ts") and time.time() - float(m["ts"]) > MAXAGE:
                res.update(ok=False, rc=125, err="EXPIRED")
            else:
                t0 = time.time()
                code, out, err = run_cmd(m)
                res.update(ok=code == 0, rc=code, out=out[-MAXOUT:], err=err[-20000:], ms=int((time.time() - t0) * 1000))
        except Exception as ex:
            res.update(ok=False, rc=125, err="BAD_COMMAND:" + repr(ex)[:200])
        with open(BASE / "ledger.jsonl", "a") as f:
            f.write(json.dumps({"id": cid, "ts": res["ts"]}) + "\n")
        with open(BASE / "lessons.jsonl", "a") as f:
            f.write(json.dumps({"ts": res["ts"], "id": cid, "type": res.get("type"), "cmd": str(m.get("cmd"))[:300],
                                "rc": res.get("rc"), "head": (res.get("out") or res.get("err") or "")[:300]},
                               ensure_ascii=False) + "\n")
        body = json.dumps(res, ensure_ascii=False).encode()
        for _try in range(4):
            if rc("rcat", REMOTE + "OUT/res_%s.json" % cid, inp=body).returncode == 0:
                break
            time.sleep(15 * (_try + 1))
        n += 1
    return n


def cycle():
    n = drive_cycle()
    if not any(os.path.lexists(p) for p in STOPS):
        n += git_cycle()
    return n


def status():
    hb = BASE / "hb.json"
    print(hb.read_text() if hb.exists() else "no heartbeat yet")
    les = BASE / "lessons.jsonl"
    if les.exists():
        print("--- last lessons")
        print("\n".join(les.read_text().splitlines()[-8:]))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "run"
    if mode == "status":
        status()
    elif mode == "once":
        print("processed:", cycle())
    else:
        while True:
            try:
                cycle()
            except Exception as ex:
                print("cycle error:", repr(ex), file=sys.stderr)
            time.sleep(min(300, POLL * (2 ** min(_fails[0], 4))) if _fails[0] else POLL)
