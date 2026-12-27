#!/usr/bin/env python3
"""nox_code: bus service for vibe coding. EVENT code.task {task, file} -> aider on the local model
in a fresh empty directory; returns the file. No shell commands, no git, clean environment."""
import os, re, sys, glob, time, subprocess
sys.path.insert(0, "/workspace/nox/accel")
from nox_codec import bus, codec
NAME = "nox_code"; SRC = "service:" + NAME
ROOT = "/workspace/nox/coder"; WORK = ROOT + "/work"
API = "http://127.0.0.1:8190/v1"

def aider_bin():
    for p in glob.glob(ROOT + "/**/bin/aider", recursive=True):
        if os.access(p, os.X_OK):
            return p
    raise RuntimeError("aider not found")

def run(task, fname, model):
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,60}", fname):
        raise ValueError("bad file name")
    d = os.path.join(WORK, str(time.time_ns()))
    os.makedirs(d, mode=0o700)
    env = {"PATH": "/usr/bin:/bin", "HOME": d, "OPENAI_API_BASE": API, "OPENAI_API_KEY": "local"}
    cmd = [aider_bin(), "--model", "openai/" + model, "--no-git", "--yes-always", "--no-suggest-shell-commands",
           "--no-check-update", "--analytics-disable", "--no-show-model-warnings", "--no-detect-urls",
           "--no-stream", "--no-pretty", "--edit-format", "whole", "--message", task, fname]
    p = subprocess.run(cmd, cwd=d, env=env, capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
    out = os.path.join(d, fname)
    code = open(out, encoding="utf-8", errors="replace").read()[:60000] if os.path.isfile(out) else ""
    return {"ok": bool(code.strip()), "rc": p.returncode, "dir": d, "code": code,
            "log": "" if code.strip() else (p.stdout + p.stderr)[-600:]}

def handle(rec):
    b = rec.get("body") or {}; d = b.get("data") or {}
    r = run(str(d.get("task", ""))[:8000], str(d.get("file", "main.py")), str(d.get("model", "S0")))
    return codec.make("EVENT", {"name": "code.result", "data": r}, src=SRC)

if __name__ == "__main__":
    if sys.argv[1:2] == ["ask"]:
        rec = codec.make("EVENT", {"name": "code.task", "data": {"task": sys.argv[3], "file": sys.argv[2], "model": "S0"}}, src="owner:cli")
        r = bus.call(NAME, rec, timeout=620)["body"]
        d = r.get("data", r)
        print(d.get("code") or d)
    else:
        bus.serve(NAME, handle)
