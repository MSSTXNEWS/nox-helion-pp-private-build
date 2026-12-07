#!/usr/bin/env python3
"""NOX PC backup receiver v13.8 (Windows compatible).

Run on OWNER'S PC, listening on 127.0.0.1 only. K1 must connect through
OWNER-APPROVED SSH reverse tunnel. Requires private bearer token, shared
only via PC environment and private K1 state (never Git, logs or Notion).
Stores EXACTLY ONE encrypted current.age backup, replaces only after local
SHA-256 verification, atomic rename, fsync, then independent GET hash readback.
No model weights or other paths, no directory browsing or remote shell.
"""
from __future__ import annotations

import hashlib
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import hmac
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit,parse_qs

SCHEMA="nox.pc-backup-receiver.v13.8"
NAME="current.age"
ROOT=Path(os.environ.get("NOX_PC_BACKUP_DIR",str(Path(__file__).resolve().parent.parent/"BACKUPS"))).resolve()
MAX_BYTES=int(os.environ.get("NOX_PC_BACKUP_MAX_GIB","6"))*1024**3
TOKEN=os.environ.get("NOX_PC_BACKUP_TOKEN","")
PORT=int(os.environ.get("NOX_PC_BACKUP_PORT","8765"))
class Server(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def send(self,status,data):
        body=json.dumps(data,ensure_ascii=False,sort_keys=True).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.end_headers();self.wfile.write(body)
    def authorized(self):
        token=self.headers.get("X-NOX-Backup-Token","")
        return bool(TOKEN) and hmac.compare_digest(token,TOKEN)
    def do_GET(self):
        if not self.authorized():
            return self.send(403,{"status":"UNAUTHORIZED"})
        path=urlsplit(self.path)
        if path.path=="/health":
            return self.send(200,{"schema":SCHEMA,"status":"OWNER_PC_BACKUP_RECEIVER_READY",
                                  "protocol":138,"scope":"ENCRYPTED_CURRENT_ONLY"})
        if path.path=="/backups/"+NAME and "sha256" in parse_qs(path.query):
            dest=ROOT/NAME
            if not dest.is_file() or dest.is_symlink():return self.send(404,{"status":"NOT_FOUND"})
            h=hashlib.sha256();size=0
            with dest.open("rb") as f:
                for block in iter(lambda:f.read(4<<20),b""):
                    size+=len(block);h.update(block)
            return self.send(200,{"schema":SCHEMA,"name":NAME,
                                  "sha256":h.hexdigest(),"bytes":size})
        return self.send(404,{"status":"NO_SUCH_API"})
    def do_PUT(self):
        if not self.authorized():
            return self.send(403,{"status":"UNAUTHORIZED"})
        if urlsplit(self.path).path!="/backups/"+NAME or self.headers.get("X-NOX-Replace")!="current-v138":
            return self.send(404,{"status":"PATH_OR_POLICY_HOLD"})
        expected=self.headers.get("X-NOX-SHA256","")
        if not re.fullmatch("[a-f0-9]{64}",expected):
            return self.send(400,{"status":"HOLD_MISSING_SHA"})
        raw=self.headers.get("Content-Length","")
        if not raw.isdigit() or not 1<=int(raw)<=MAX_BYTES:
            return self.send(413,{"status":"HOLD_BACKUP_SIZE"})
        if ROOT.is_symlink() or not ROOT.is_dir():
            return self.send(503,{"status":"HOLD_BACKUP_DIRECTORY"})
        dest=ROOT/NAME
        if dest.is_symlink():
            return self.send(409,{"status":"HOLD_DEST_SYMLINK"})
        fd,tmp=tempfile.mkstemp(prefix=".nox-pc-backup-",dir=str(ROOT))
        remaining=int(raw);h=hashlib.sha256()
        try:
            with os.fdopen(fd,"wb") as file:
                while remaining:
                    data=self.rfile.read(min(4<<20,remaining))
                    if not data:
                        return self.send(400,{"status":"HOLD_SHORT_UPLOAD"})
                    remaining-=len(data);file.write(data);h.update(data)
                file.flush();os.fsync(file.fileno())
            if h.hexdigest()!=expected:
                return self.send(422,{"status":"HOLD_SHA_MISMATCH"})
            os.chmod(tmp,0o600)
            os.replace(tmp,dest)
            # Byte content is independently re-hashed during K1's subsequent GET.
            return self.send(201,{"schema":SCHEMA,"status":"PC_COMMITTED_SHA_VERIFICATION_REQUIRED",
                                  "sha256":expected,"bytes":int(raw)})
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
def main():
    if len(TOKEN)<32:
        raise SystemExit("HOLD_PC_BACKUP_TOKEN_NOT_CONFIGURED")
    if ROOT.is_symlink():raise SystemExit("HOLD_BACKUP_ROOT_SYMLINK")
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    ThreadingHTTPServer(("127.0.0.1",PORT),Server).serve_forever()
if __name__=="__main__":main()
