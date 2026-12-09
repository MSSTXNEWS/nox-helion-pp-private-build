"""CAN-BLK-044 STORAGE_INODES: резерв диска/inode и ограниченная уборка. Готовность: TL2 (K1: реальные тома SSD/tmpfs/overlay).

check(paths) читает statvfs (байты и inode) по каждому пути, сравнивает с резервом (по умолчанию 5 ГиБ и 5% inode) и возвращает OK/LOW/CRITICAL.
CRITICAL -> воркеры не стартуют новые задачи (ok_to_write()==False), владельцу — отчёт. Уборка bounded_cleanup() удаляет ТОЛЬКО
свои временные файлы (префиксы nox_t_/nox_restore_/.tmp_ старше TTL) внутри перечисленных корней, не больше max_files за вызов,
никогда не трогает state/journal/proposals/модели. Удаление весов — только models/retention (с проверками).
"""
from __future__ import annotations
import os, time
from pathlib import Path

GIB = 1 << 30
SAFE_PREFIX = ("nox_t_", "nox_restore_", ".tmp_")

def check(paths, min_free_bytes: int = 5 * GIB, min_free_inode_frac: float = 0.05, statvfs=os.statvfs) -> dict:
    rep = {}; worst = "OK"
    for p in paths:
        try: v = statvfs(str(p))
        except OSError as e:
            rep[str(p)] = {"status": "UNKNOWN", "error": type(e).__name__}; worst = "UNKNOWN" if worst == "OK" else worst; continue
        free = v.f_bavail * v.f_frsize
        inode_frac = (v.f_favail / v.f_files) if v.f_files else 1.0     # f_files=0 (tmpfs/btrfs без inode-лимита) -> без ограничения
        st = "OK"
        if free < min_free_bytes or inode_frac < min_free_inode_frac: st = "LOW"
        if free < min_free_bytes // 4 or inode_frac < min_free_inode_frac / 4: st = "CRITICAL"
        rep[str(p)] = {"status": st, "free_gib": round(free / GIB, 2), "inode_free_frac": round(inode_frac, 4)}
        worst = max(worst, st, key=("OK", "UNKNOWN", "LOW", "CRITICAL").index)
    return {"worst": worst, "paths": rep}

def ok_to_write(paths, **kw) -> bool:
    return check(paths, **kw)["worst"] in ("OK", "LOW")             # UNKNOWN/CRITICAL -> не пишем (fail-closed)

def bounded_cleanup(roots, ttl_s: float = 3600, max_files: int = 200, apply: bool = False, now=time.time) -> dict:
    cands = []
    for r in roots:
        r = Path(r)
        if not r.is_dir(): continue
        for p in r.iterdir():
            if p.name.startswith(SAFE_PREFIX) and not p.is_symlink() and now() - p.stat().st_mtime > ttl_s:
                cands.append(p)
    cands = sorted(cands)[:max_files]; removed = 0
    if apply:
        import shutil
        from ..safety import refonly
        refonly.require_exec_permission("storage.cleanup")
        for p in cands:
            try:
                shutil.rmtree(p) if p.is_dir() else p.unlink(); removed += 1
            except OSError: pass
    return {"candidates": [str(p) for p in cands], "removed": removed, "applied": apply}
