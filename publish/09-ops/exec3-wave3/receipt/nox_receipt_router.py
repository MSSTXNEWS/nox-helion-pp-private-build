#!/usr/bin/env python3
"""NOX receipt router: parallel allowlisted status delivery, never remote execution."""
import argparse
import base64
import concurrent.futures
import fcntl
import hmac
import http.server
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = Path("/workspace/nox")
HOME = ROOT / "state" / "dot_receipts"
NAME = "nox_dot_receipts"
METHODS = ("local", "loopback", "https", "webdav", "github", "gitlab",
           "drive", "s3", "sftp", "scp")
TAG = re.compile(r"slot\d{1,3}\.txt\Z")
STAMP = rb"[0-9]{4}-[0-9]{2}-[0-9]{2}"
CLOCK = rb"[0-9]{2}:[0-9]{2}:[0-9]{2}"
HEAD = re.compile(rb"^# (slot[0-9]{1,3})[.]cmd +(" + STAMP + rb" " + CLOCK
                  + rb") +rc=(-?[0-9]{1,3}|TIMEOUT|ERR) [^\r\n]*\r?\n"
                  + rb"# nox-receipt-time (" + STAMP + rb"T" + CLOCK + rb"Z)\r?\n")
SSH = re.compile(r"[a-zA-Z0-9_.-]+(?:@[a-zA-Z0-9][a-zA-Z0-9_.-]*)?\Z")
PATH = re.compile(r"/[a-zA-Z0-9_./-]{1,180}\Z")
REPO = re.compile(r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+){1,5}\Z")
ENV = re.compile(r"[A-Z][A-Z0-9_]{2,63}\Z")
LIMIT = 16_384

def utc(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def encode(data):
    return (json.dumps(data, ensure_ascii=True, separators=(",", ":"), allow_nan=False) + "\n").encode()

def bounded_regular(path, cap):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        meta = os.fstat(f.fileno())
        if not stat.S_ISREG(meta.st_mode):
            raise ValueError("not a regular file")
        return f.read(cap), meta

def snapshot(root, now=None):
    now = time.time() if now is None else now
    entries = []
    for p in (root / "control_reports").glob("slot*.txt"):
        if not TAG.fullmatch(p.name):
            continue
        try:
            raw, _ = bounded_regular(p, 256)
            m = HEAD.match(raw)
            if not m or m[1].decode() + ".txt" != p.name:
                continue
            # The file can be copied or touched later; only the poller\'s UTC
            # completion marker attests when this receipt was produced.
            if m[2] != m[4][:-1].replace(b"T", b" "):
                continue
            stamp = datetime.strptime(m[4].decode(), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
            if 0 <= stamp <= now:
                entries.append((stamp, p.stem, m[3].decode()))
        except (OSError, ValueError):
            continue
    try:
        _, st = bounded_regular(root / "state" / "poller.hb", 32)
        age = int(now - st.st_mtime) if 0 <= st.st_mtime <= now else None
    except (OSError, ValueError):
        age = None
    return {"schema": "nox.receipt-router.v1", "as_of": utc(now),
            "poller_age_s": age, "slots": [
                {"id": sid, "at": utc(stamp), "result": int(rc) if rc.lstrip("-").isdigit() else rc}
                for stamp, sid, rc in sorted(entries, reverse=True)[:12]
            ]}

def atomic(path, body):
    fd, temp = tempfile.mkstemp(prefix=".nox-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as w:
            w.write(body); w.flush(); os.fsync(w.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def private_config(home):
    p = home / "config.json"
    try:
        raw, st = bounded_regular(p, LIMIT + 1)
    except FileNotFoundError:
        return {}
    if st.st_uid != os.geteuid() or st.st_mode & 0o077 or len(raw) > LIMIT:
        raise ValueError("config must be owned by service user with mode 0600")
    cfg = json.loads(raw)
    if not isinstance(cfg, dict) or set(cfg) - (set(METHODS) - {"local"}):
        raise ValueError("unknown configuration key")
    if any(not isinstance(item, dict) for item in cfg.values()):
        raise ValueError("invalid transport config")
    return cfg

def secret(c):
    name = c.get("token_env")
    if not isinstance(name, str) or not ENV.fullmatch(name):
        raise ValueError("invalid token name")
    token = os.environ.get(name, "")
    if not (24 <= len(token) <= 1024 and all(33 <= ord(t) < 127 for t in token)):
        raise ValueError("missing or invalid token")
    return token

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

OPENER = urllib.request.build_opener(NoRedirect(), urllib.request.ProxyHandler({}))

def https_call(method, url, token, body=None, raw=False, gitlab=False):
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https" or not u.hostname or u.username or u.password or u.fragment:
        raise ValueError("only explicit HTTPS destinations without URL credentials")
    headers = {"Accept":"application/json","Content-Type":"application/json",
               "User-Agent":"NOX-Receipt-Router/1"}
    headers["PRIVATE-TOKEN" if gitlab else "Authorization"] = token if gitlab else "Bearer " + token
    req = urllib.request.Request(url, method=method, headers=headers,
                                 data=body if raw or body is None else encode(body))
    try:
        with OPENER.open(req, timeout=4) as r:
            return r.status, r.read(LIMIT+1) if method == "GET" else b""
    except urllib.error.HTTPError as e:
        return e.code, b""

def json_http(result):
    code, raw = result
    if code != 200 or len(raw)>LIMIT:
        raise ValueError("no readable metadata")
    return json.loads(raw)

def provider(kind,c,body):
    repo=c["repo"]
    branch=c.get("branch","receipts")
    if (not REPO.fullmatch(repo) or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,48}",branch)
        or any(p in (".","..") for p in repo.split("/"))):
        raise ValueError("invalid repository")
    token=secret(c)
    ref=urllib.parse.quote(branch,safe="")
    if kind=="github":
        if repo.count("/")!=1:
            raise ValueError("invalid GitHub repo")
        api="https://api.github.com/repos/"+repo
        metadata=json_http(https_call("GET",api,token))
        if metadata.get("private") is not True:
            raise ValueError("repository not private")
        u=api+"/contents/latest.json"
        status,old=https_call("GET",u+"?ref="+ref,token)
        data={"message":"Update NOX receipt","branch":branch,"content":base64.b64encode(body).decode()}
        if status==200: data["sha"]=json_http((status,old))["sha"]
        elif status!=404: raise ValueError("unavailable target")
        return https_call("PUT",u,token,data)[0] in (200,201)
    project=urllib.parse.quote(repo,safe="")
    api="https://gitlab.com/api/v4/projects/"+project
    metadata=json_http(https_call("GET",api,token,gitlab=True))
    if metadata.get("visibility")!="private":
        raise ValueError("repository not private")
    u=api+"/repository/files/latest.json"
    status,_=https_call("GET",u+"?ref="+ref,token,gitlab=True)
    if status not in (200,404): raise ValueError("unavailable target")
    data={"branch":branch,"commit_message":"Update NOX receipt","content":body.decode()}
    return https_call("PUT" if status==200 else "POST",u,token,data,gitlab=True)[0] in (200,201)

def cmd(args,data=None):
    exe=shutil.which(args[0])
    if not exe: raise ValueError("missing transport dependency")
    return subprocess.run([exe,*args[1:]],input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                          timeout=7,check=False)

def delivery(kind,c,body,latest):
    try:
        if kind in ("https","webdav"):
            url=c["url"]
            # Destination must be explicitly configured by owner; never follow redirects.
            return "OK" if 200<=https_call("POST" if kind=="https" else "PUT",url,secret(c),body,raw=True)[0]<300 else "HOLD"
        if kind in ("github","gitlab"):
            return "OK" if provider(kind,c,body) else "HOLD"
        if kind=="drive":
            remote,folder=c["remote"],c["folder"]
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,30}",remote) or not re.fullmatch(r"[A-Za-z0-9 _-]{8,80}",folder):
                return "HOLD"
            target=remote+":"+folder+"/NOX_ROUTER_LATEST.json"
            if cmd(["rclone","lsf","--dirs-only",remote+":","--include","/"+folder+"/"]).stdout.splitlines()!=[(folder+"/").encode()]:
                return "HOLD"
            return "OK" if cmd(["rclone","rcat",target],body).returncode==0 else "HOLD"
        if kind=="s3":
            bucket,key=c["bucket"],c["key"]
            if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]",bucket) or not re.fullmatch(r"[A-Za-z0-9_./-]{1,130}",key) or ".." in key.split("/"):
                return "HOLD"
            check=cmd(["aws","s3api","get-public-access-block","--bucket",bucket,"--output","json"])
            if check.returncode: return "HOLD"
            b=json.loads(check.stdout)["PublicAccessBlockConfiguration"]
            if any(b.get(k) is not True for k in ("BlockPublicAcls","IgnorePublicAcls","BlockPublicPolicy","RestrictPublicBuckets")):
                return "HOLD"
            return "OK" if cmd(["aws","s3api","put-object","--bucket",bucket,"--key",key,"--body",str(latest)]).returncode==0 else "HOLD"
        if kind in ("sftp","scp"):
            host,remote=c["host"],c["path"]
            if not SSH.fullmatch(host) or host.startswith("-") or not PATH.fullmatch(remote) or ".." in remote.split("/"):
                return "HOLD"
            opts=["-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=4","-o","ForwardAgent=no"]
            if kind=="sftp":
                if not PATH.fullmatch(str(latest)): return "HOLD"
                call=cmd(["sftp","-b","-",*opts,host],f"put {latest} {remote}\n".encode())
            else:
                call=cmd(["scp",*opts,str(latest),host+":"+remote])
            return "OK" if call.returncode==0 else "HOLD"
        return "HOLD"
    except (KeyError,AttributeError,TypeError,ValueError,OSError,subprocess.SubprocessError):
        return "HOLD"

def loopback_server(c, latest):
    token=secret(c)
    port=c.get("port",18941)
    if type(port) is not int or not 1024<=port<=65535:
        raise ValueError("invalid local port")
    class Handler(http.server.BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(4)
            super().setup()
        def log_message(self,*_): pass
        def do_GET(self):
            fields=self.headers.get_all("Authorization",[])
            ok=len(fields)==1 and len(fields[0])<1040 and hmac.compare_digest(fields[0].encode(),("Bearer "+token).encode())
            if not ok or self.path!="/latest.json":
                return self.send_error(404)
            try:
                raw,_=bounded_regular(latest,LIMIT)
            except OSError:
                return self.send_error(503)
            self.send_response(200)
            self.send_header("Content-Type","application/json")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(raw)))
            self.end_headers(); self.wfile.write(raw)
    srv=http.server.HTTPServer(("127.0.0.1",port),Handler)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    return srv

def run(root,home):
    fd=os.open(home/"router.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"w") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        cfg=private_config(home)
        latest=home/"latest.json"
        listener=None
        if "loopback" in cfg:
            try: listener=loopback_server(cfg["loopback"],latest)
            except (OSError,ValueError): pass
        last_repo = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            while True:
                begin=time.monotonic()
                receipt=snapshot(root)
                data=encode(receipt)
                atomic(latest,data)
                statuses={m:"NOT_CONFIGURED" for m in METHODS}
                statuses["local"]="OK"
                if "loopback" in cfg: statuses["loopback"]="BOUND" if listener else "HOLD"
                signature=encode(receipt["slots"])
                work={}
                for m,c in cfg.items():
                    if m=="loopback": continue
                    prev=last_repo.get(m)
                    if m in ("github","gitlab") and prev and prev[0]==signature and begin-prev[1]<300:
                        statuses[m]="UNCHANGED"
                        continue
                    work[pool.submit(delivery,m,c,data,latest)]=m
                for result in concurrent.futures.as_completed(work):
                    m=work[result]
                    try: statuses[m]=result.result()
                    except Exception: statuses[m]="HOLD"
                    if statuses[m]=="OK" and m in ("github","gitlab"):
                        last_repo[m]=signature,begin
                atomic(home/"routes.json",encode({"checked_at":utc(time.time()),"routes":statuses}))
                time.sleep(max(0,30-(time.monotonic()-begin)))

def require_supervisor(args):
    tool=shutil.which("supervisorctl")
    if not tool:
        raise RuntimeError("HOLD: supervisorctl unavailable")
    return subprocess.run([tool,*args],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                          timeout=15,check=False)

def install():
    if os.geteuid()!=0 or not (ROOT/"control_reports").is_dir():
        raise ValueError("install only on the NOX server as owner")
    conf=Path("/etc/supervisor/conf.d")/(NAME+".conf")
    if not conf.parent.is_dir():
        raise ValueError("HOLD: supervisor config folder unavailable")
    alive=require_supervisor(["pid"])
    if alive.returncode or not alive.stdout.strip().isdigit():
        raise ValueError("HOLD: supervisor not reachable")
    if (ROOT/"state").is_symlink(): raise ValueError("state must not be a symlink")
    HOME.mkdir(mode=0o700,parents=False,exist_ok=True)
    st=HOME.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid!=0 or st.st_mode&0o077:
        raise ValueError("existing report directory must be root-only")
    script=HOME/"router.py"
    source=Path(__file__).read_bytes()
    # Do not silently replace somebody else's service or version.
    content=(f"[program:{NAME}]\ncommand={sys.executable} -I {script} --run\n"
             f"directory={ROOT}\nautostart=true\nautorestart=true\nstartsecs=1\n"
             "umask=077\nredirect_stderr=true\nstdout_logfile_maxbytes=1MB\n"
             f"stdout_logfile={HOME}/router.log\n").encode()
    for path,body in ((script,source),(conf,content)):
        if path.is_symlink(): raise ValueError("refusing symlink target")
        if path.exists() and path.read_bytes()!=body: raise ValueError("existing installation differs; not replaced")
    if not script.exists(): atomic(script,source)
    if not conf.exists(): atomic(conf,content)
    for args in (["reread"],["update",NAME]):
        if require_supervisor(args).returncode:
            raise ValueError("HOLD: supervisor rejected dedicated service")
    status=require_supervisor(["status",NAME])
    if "RUNNING" not in status.stdout:
        time.sleep(2); status=require_supervisor(["status",NAME])
    latest=HOME/"latest.json"
    if status.returncode or not re.search(r"^"+NAME+r"\s+RUNNING\b",status.stdout) or not latest.is_file():
        raise ValueError("HOLD: no fresh service proof")
    seen=json.loads(bounded_regular(latest,LIMIT)[0])
    age=time.time()-latest.stat().st_mtime
    if seen.get("schema")!="nox.receipt-router.v1" or not 0<=age<35:
        raise ValueError("HOLD: status snapshot is stale")
    print("NOX_ROUTER_RUNNING; route status:",HOME/"routes.json")

def selftest():
    from unittest.mock import patch
    with tempfile.TemporaryDirectory() as d:
        r=Path(d); (r/"control_reports").mkdir(); (r/"state").mkdir()
        (r/"state/poller.hb").write_text("1")
        stamp=utc(time.time()-1)
        legacy=stamp[:-1].replace("T", " ")
        (r/"control_reports/slot396.txt").write_text(
            f"# slot396.cmd  {legacy}  rc=0 (0s)\n# nox-receipt-time {stamp}\nSECRET-RAW\n")
        (r/"control_reports/slot397.txt").symlink_to(r/"control_reports/slot396.txt")
        (r/"control_reports/slot398.txt").write_text("verify PASS\n")
        got=snapshot(r)
        assert [x["id"] for x in got["slots"]]==["slot396"] and b"SECRET-RAW" not in encode(got)
        latest=r/"latest.json"
        atomic(latest,encode(got)); assert json.loads(latest.read_bytes())==got
        p=r/"config.json";p.write_text('{"https":{}}');p.chmod(0o644)
        try: private_config(r)
        except ValueError: pass
        else: raise AssertionError("world-readable config accepted")
        p.chmod(0o600); assert private_config(r)=={"https":{}}
        for m in METHODS[2:]: assert delivery(m,{},b"{}",latest)=="HOLD"
        with patch.dict(os.environ,{"NOX_TEST_TOKEN":"a"*32}):
            with patch(__name__+".https_call",return_value=(200,b'{"private":false}')) as h:
                assert delivery("github",{"repo":"owner/name","token_env":"NOX_TEST_TOKEN"},b"{}",latest)=="HOLD"
                assert h.call_count==1 and h.call_args.args[0]=="GET"
            with patch(__name__+".https_call",return_value=(200,b'{"visibility":"public"}')) as h:
                assert delivery("gitlab",{"repo":"group/name","token_env":"NOX_TEST_TOKEN"},b"{}",latest)=="HOLD"
                assert h.call_count==1 and h.call_args.args[0]=="GET"
    print("PASS: schema, allowlist, no raw output, symlink rejection, atomic write, private config, unconfigured routes, public repository denial")

if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser()
    x=cli.add_mutually_exclusive_group(required=True)
    for flag in ("self-test","install","run"): x.add_argument("--"+flag,action="store_true")
    args=cli.parse_args()
    if args.self_test: selftest()
    elif args.install: install()
    else: run(ROOT,HOME)
