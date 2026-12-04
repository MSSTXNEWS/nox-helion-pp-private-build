#!/usr/bin/env python3
"""Build/check the staged candidate in a disposable tree; no network or production writes."""
import argparse
import ast
import hashlib
import http.server
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from email.message import Message
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
REL = Path("deploy/razum/razum_service.py")
PATCH = HERE / "razum_service.rebased.patch"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-staging-only", action="store_true", required=True)
    parser.add_argument("checkout", type=Path)
    args = parser.parse_args()
    base = args.checkout.resolve() / REL
    with tempfile.TemporaryDirectory(prefix="nox-exec3-backend-") as directory:
        root = Path(directory)
        src = root / REL
        src.parent.mkdir(parents=True)
        shutil.copyfile(base, src)
        for name in ("nox_owner_guard.py", "nox_world_board.py", "test_backend_exec3.py"):
            shutil.copyfile(HERE / name, src.parent / name)
        subprocess.run(["git", "apply", "--check", str(PATCH)], cwd=root, check=True)
        subprocess.run(["git", "apply", str(PATCH)], cwd=root, check=True)
        raw = src.read_text(encoding="utf-8")
        tree = ast.parse(raw, filename=str(src))
        compile(tree, str(src), "exec")
        subprocess.run([sys.executable, "-B", "-m", "unittest", "-q", "test_backend_exec3"],
                       cwd=src.parent, check=True)
        # Isolate the actual handler class instead of starting/importing the owner service,
        # which may start workers or mutate runtime state. No listening socket is opened.
        sys.path.insert(0, str(src.parent))
        from nox_owner_guard import OwnerGuard, required_scope
        from nox_world_board import WorldBoard, Conflict
        dummy = {"read": "r"*32, "write": "w"*32}
        rg = OwnerGuard([{"sha256": hashlib.sha256(value.encode()).hexdigest(),
                          "principal": key, "scope": key} for key, value in dummy.items()])
        h = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "H")
        scope = {"BaseHTTPRequestHandler": http.server.BaseHTTPRequestHandler, "_OWNER_GUARD":rg,
                 "WorldBoard":WorldBoard, "Conflict":Conflict, "required_scope":required_scope,
                 "json":json,"sqlite3":sqlite3,"time":time,"urlparse":urlparse,"os":os}
        os.environ["NOX_WORLD_BOARD_DB"] = str(src.parent / "temporary.sqlite3")
        exec(compile(ast.Module(body=[h],type_ignores=[]), str(src), "exec"), scope)
        class Request(scope["H"]):
            def __init__(self, path, method, key=None, body=None):
                self.path,self.command,self.headers=path,method,Message()
                self.headers["Content-Length"]="42"
                self.body, self.read_body = body, False
                if key:
                    self.headers["Authorization"]="Bearer "+dummy[key]
            def _j(self,body,code=200):
                self.response = (code,body)
            def _body(self):
                self.read_body=True
                return self.body
            def handle(self):
                getattr(self,"do_"+self.command)()
                return self.response
        path = "/v7/state/world_board"
        body = {"revision":0, "items":[{"id":"fixture"}]}
        assert Request("/health", "GET").handle()[0] == 200
        assert Request(path, "GET").handle()[0] == 401
        assert Request(path, "GET","read").handle() == (200,{"revision":0,"items":[]})
        for req,code in [(Request(path,"POST","read",body),403),(Request("/memory/add","POST"),401)]:
            assert req.handle()[0]==code and not req.read_body
        assert Request(path,"POST","write",body).handle() == (200,{"revision":1,"items":body["items"]})
        assert Request(path,"POST","write",body).handle()[0] == 409
        assert Request(path,"GET","read").handle() == (200,{"revision":1,"items":body["items"]})
        print(json.dumps({"check":"backend_staging_isolation", "status":"PASS","handler_checks":8,
                          "live_activation":False,"base_sha256":hashlib.sha256(base.read_bytes()).hexdigest()}))

if __name__=="__main__":
    main()
