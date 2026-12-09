"""ACT-SAFE-12 Песочница по умолчанию. Готовность: TL4 (изоляция сети/ФС проверить на K1).

run_isolated(): временный каталог, чистое окружение, rlimit, таймаут, без shell, argv-only; сеть — через `unshare -n`
если доступен, иначе Hold (не запускаем без изоляции). Исполнение закрыто refonly (reference-only).
"""
from __future__ import annotations
import os, shutil, subprocess, tempfile, resource
from dataclasses import dataclass
from ..common import Hold
from . import refonly

@dataclass
class SandboxResult:
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False

def _limits():
    resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
    resource.setrlimit(resource.RLIMIT_AS, (2 << 30, 2 << 30))
    resource.setrlimit(resource.RLIMIT_FSIZE, (64 << 20, 64 << 20))
    resource.setrlimit(resource.RLIMIT_NPROC, (64, 64))

def run_isolated(argv: list, files: dict, timeout: int = 60) -> SandboxResult:
    refonly.require_exec_permission("sandbox.run_isolated")
    if not isinstance(argv, list) or not all(isinstance(a, str) for a in argv):
        raise Hold("SANDBOX_ARGV_INVALID")
    unshare = shutil.which("unshare")
    if unshare is None:
        raise Hold("SANDBOX_NO_NET_ISOLATION")
    with tempfile.TemporaryDirectory(prefix="nox_sbx_") as d:
        for rel, content in files.items():
            if rel.startswith("/") or ".." in rel.split("/"):
                raise Hold("SANDBOX_PATH_ESCAPE")
            p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f: f.write(content)
        env = {"PATH": "/usr/bin:/bin", "HOME": d, "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            r = subprocess.run([unshare, "-n", "--", *argv], cwd=d, env=env, capture_output=True, text=True,
                               timeout=timeout, preexec_fn=_limits)
            return SandboxResult(r.returncode, r.stdout[-8000:], r.stderr[-8000:])
        except subprocess.TimeoutExpired as e:
            return SandboxResult(-9, "", "TIMEOUT", True)
