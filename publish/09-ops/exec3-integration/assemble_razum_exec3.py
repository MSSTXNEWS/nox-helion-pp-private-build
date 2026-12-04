"""Assemble a NOX Exec 3 candidate and smoke its actual combined handler. No live process."""
import argparse
import ast
import hashlib
from http.server import BaseHTTPRequestHandler
from email.message import Message
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import time
from types import SimpleNamespace
from urllib.parse import urlparse

def run(root):
    rel=Path("deploy/razum/razum_service.py")
    work=root/"candidate"
    src=work/rel
    src.parent.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(root/"baseline"/"razum_service.py",src)
    back=root/"publish/01-backend/backend-exec3"
    life=root/"publish/03-memory/life-exec3"
    for folder,names in ((back,("nox_owner_guard.py","nox_world_board.py")),
                         (life,("life_http.py","life_runtime.py"))):
        for name in names:
            shutil.copyfile(folder/name,src.parent/name)
    for patch in (back/"razum_service.rebased.patch",life/"razum_life_adapter.patch"):
        for chk in (("--check",),()):
            subprocess.run(["git","apply",*chk,str(patch)],cwd=work,check=True)
    raw=src.read_text(encoding="utf-8")
    tree=ast.parse(raw, filename=str(src))
    compile(tree,str(src),"exec")
    sys.path.insert(0,str(src.parent))
    from nox_owner_guard import OwnerGuard, required_scope
    from nox_world_board import WorldBoard, Conflict
    from life_runtime import Life
    state=work/"fixture-state"; state.mkdir()
    with sqlite3.connect(state/"life_runtime.sqlite3") as db:
        Life(db,"fixture-owner")
    readtoken="r"*36
    write_token="w"*36
    d=lambda t: hashlib.sha256(t.encode()).hexdigest()
    guard=OwnerGuard([{"sha256":d(readtoken),"principal":"r","scope":"read"},
                      {"sha256":d(write_token),"principal":"w","scope":"write"}])
    scope=dict(BaseHTTPRequestHandler=BaseHTTPRequestHandler,os=os,time=time,sqlite3=sqlite3,json=json,
               urlparse=urlparse,C=SimpleNamespace(STATE=str(state)),_OWNER_GUARD=guard,required_scope=required_scope,
               WorldBoard=WorldBoard,Conflict=Conflict)
    node=next(h for h in tree.body if isinstance(h,ast.ClassDef) and h.name=="H")
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(src),"exec"),scope)
    class Request(scope["H"]):
        def __init__(self,path,key=None,ip="127.0.0.1",method="GET",body=None):
            self.path,self.command,self.client_address=path,method,(ip,0)
            self.headers=Message()
            self.headers["Content-Length"]=str(len(json.dumps(body).encode()))
            if key: self.headers["Authorization"]="Bearer "+key
            self.payload,self.reply,self.data=body,None,b""
            self.wfile=SimpleNamespace(write=self._append)
        def _j(self,body,code=200): self.reply=(code,body)
        def _body(self): return self.payload
        def _append(self,s): self.data+=s
        def send_response(self,status): self.code=status
        def send_header(self,k,v): pass
        def end_headers(self): pass
        def handle(self):
            getattr(self,"do_"+self.command)()
            return self.reply if self.reply is not None else (self.code,json.loads(self.data))
    os.environ["NOX_LIFE_STATUS_ROUTE"]="0"
    os.environ["NOX_LIFE_STATUS_TOKEN"]=readtoken
    os.environ["NOX_WORLD_BOARD_DB"]=str(state/"board.sqlite3")
    p="/v7/self/life"
    b="/v7/state/world_board"
    assert Request("/health").handle()[0]==200
    assert Request(p,readtoken).handle()[0]==404
    os.environ["NOX_LIFE_STATUS_ROUTE"]="1"
    assert Request(p).handle()[0]==401
    assert Request(p,readtoken,ip="192.0.2.1").handle()[0]==404
    status, projection=Request(p,readtoken).handle()
    assert status==200 and projection["status"]=="off" and "agent_id" not in projection
    assert Request(b,readtoken).handle()[0]==200
    assert Request(b,readtoken,method="POST").handle()[0]==403
    assert Request(b,write_token,method="POST",body={"revision":0,"items":[{"id":"fixture"}]}).handle()[0]==200
    shutil.rmtree(state)
    print("VERIFY combined_razum_handlers PASS checks=8 live_activation=false")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",type=Path)
    run(p.parse_args().stage.resolve())
