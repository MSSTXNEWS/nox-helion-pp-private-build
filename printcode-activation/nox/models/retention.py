"""ACT-MODEL-RETAIN: политика хранения весов (правило владельца). Готовность: TL2 в клоне (K1: нативно по NOX_LAUNCH_PROCEDURE.md).

1) ДИСК: хранятся только HOT + WARM. COLD не качаем; COLD-файлы, лежащие на диске, подлежат авто-удалению.
2) VRAM/RAM: резидентны только HOT (+ резерв под контур N субагентов, см. resource_gate.weights_policy); эвикция HOT->WARM по LRU,
   HOT/WARM НЕ удаляются никогда (этим модулем — тем более).
3) БЕЗОПАСНОСТЬ (fail-closed): файл удаляется ТОЛЬКО если в реестре записан проверенный источник возврата:
   repo (org/name) + ревизия = 40-hex SHA + лицензия из открытого списка (чтобы возврат не требовал решения владельца).
   Единственная копия без источника — НИКОГДА не удаляется (статус HOLD_NO_SOURCE, в отчёт владельцу).
   Никакого rm по маске/rmtree: файлы перечисляются явно и удаляются ПООДИНОЧКЕ (unlink), каждый — запись в журнал;
   путь обязан лежать строго внутри models_root (symlink/.. запрещены), не быть защищённым ядром; лимит файлов за проход.
   Применение требует: флага владельца (refonly) + guard.turn_check (STOP/мандат/RO-ядро) — предохранители не ослаблены.
plan() — чистая функция (ничего не трогает). apply() — только по плану, deleter инъектируется (по умолчанию os.unlink).
"""
from __future__ import annotations
import os, re
from pathlib import Path
from typing import Callable, Optional
from ..common import Hold
from ..safety import guard, journal, protected_core, refonly
from .absorb import Registry, ModelSpec, license_class

_SHA40 = re.compile(r"[a-f0-9]{40}\Z")
_REPO = re.compile(r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+\Z")
KEEP_TIERS = ("HOT", "WARM")
MAX_FILES_PER_PASS = 50


def source_verified(spec: ModelSpec) -> bool:
    """Есть чем вернуть: repo + пин SHA + открытая лицензия."""
    return bool(_REPO.fullmatch(spec.repo or "") and _SHA40.fullmatch(spec.revision or "") and license_class(spec) == "AUTO_OK")


def _inside(root: Path, p: Path) -> bool:
    try:
        rr, pp = root.resolve(), p.resolve()
    except OSError:
        return False
    return rr in pp.parents and not p.is_symlink()


def plan(reg: Registry, models_root, limit: int = MAX_FILES_PER_PASS) -> dict:
    """{"delete": [{model, path, bytes}], "hold": [{model, reason}], "keep": [имена HOT/WARM]}. Ничего не удаляет."""
    root = Path(models_root)
    out = {"delete": [], "hold": [], "keep": []}
    keep_dirs = {m.local_dir for m in reg._m.values() if (m.tier in KEEP_TIERS or m.pinned) and m.local_dir}
    for m in sorted(reg._m.values(), key=lambda x: x.name):
        if m.tier in KEEP_TIERS or m.pinned:                  # pinned (советник суперконтекста) не удаляется ни в каком тире
            out["keep"].append(m.name); continue
        if not m.local_dir:
            continue                                            # на диске его нет/не известно где -> нечего удалять
        d = root / m.local_dir
        if not d.exists():
            continue
        if m.no_purge:
            out["hold"].append({"model": m.name, "reason": "HOLD_PROTECTED_NO_PURGE"}); continue     # паспорт R-03: побеждает более защитный план
        if not source_verified(m):
            out["hold"].append({"model": m.name, "reason": "HOLD_NO_SOURCE:единственная копия без repo+SHA+открытой лицензии не удаляется"}); continue
        if any(m.local_dir == k or m.local_dir.startswith(k.rstrip("/") + "/") or k.startswith(m.local_dir.rstrip("/") + "/") for k in keep_dirs):
            out["hold"].append({"model": m.name, "reason": "HOLD_OVERLAPS_KEPT_DIR"}); continue
        if not _inside(root, d) or d.resolve() == root.resolve() or protected_core.is_protected(d):
            out["hold"].append({"model": m.name, "reason": "HOLD_PATH_NOT_ALLOWED"}); continue
        files = []
        for dp, dn, fn in os.walk(d, followlinks=False):
            for f in sorted(fn):
                fp = Path(dp) / f
                if fp.is_symlink() or not _inside(root, fp) or protected_core.is_protected(fp):
                    out["hold"].append({"model": m.name, "reason": "HOLD_UNSAFE_ENTRY:" + f}); files = None; break
                files.append({"model": m.name, "path": str(fp), "bytes": fp.stat().st_size})
            if files is None: break
        if files is None: continue
        out["delete"] += files
    if len(out["delete"]) > limit:
        out["delete"] = out["delete"][:limit]; out["truncated"] = True
    return out


def cold_report(reg: Registry, models_root) -> dict:
    """Запрет COLD-весов (решение владельца): НИКАКИХ COLD на диске. Любой COLD-файл — нарушение:
    с проверенным источником возврата (repo+SHA+лицензия) -> PENDING_SELF_DELETE (удалит apply() под флагом владельца); без источника -> HOLD_NO_SOURCE (владельцу, не удаляем);
    no_purge -> HOLD_PROTECTED_NO_PURGE. Только отчёт, ничего не трогает."""
    root = Path(models_root); rows = []
    for m in sorted(reg._m.values(), key=lambda x: x.name):
        if m.tier != "COLD" or m.pinned or not m.local_dir or not (root / m.local_dir).exists(): continue
        st = "HOLD_PROTECTED_NO_PURGE" if m.no_purge else ("PENDING_SELF_DELETE" if source_verified(m) else "HOLD_NO_SOURCE")
        rows.append({"model": m.name, "status": st})
    return {"cold_on_disk": rows, "violation": bool(rows), "policy": "NO_COLD: на диске только HOT+WARM; COLD самоудаляется через retention только при проверенном источнике"}


def apply(p: dict, reg: Registry, models_root, deleter: Callable[[str], None] = os.unlink) -> dict:
    """Удалить по плану ПООДИНОЧКЕ. Повторно проверяет источник и путь прямо перед каждым удалением; журнал на каждый файл."""
    refonly.require_exec_permission("models.retention.apply")
    root = Path(models_root); done, skipped = [], []
    for item in p.get("delete", []):
        d = guard.turn_check()
        if not d.allow:
            raise Hold("RETENTION_GUARD:" + d.reason)                  # STOP/мандат/ядро: останавливаемся сразу
        spec = reg.get(item["model"]); fp = Path(item["path"])
        if spec.tier in KEEP_TIERS or not source_verified(spec) or not _inside(root, fp) or protected_core.is_protected(fp) or not fp.is_file():
            skipped.append(item["path"]); continue
        deleter(str(fp))
        journal.append("MODEL_RETAIN_DELETE", "retention", item["model"], path=str(fp), bytes=item["bytes"], repo=spec.repo, revision=spec.revision)
        done.append(item["path"])
    for dp in sorted({str(Path(x).parent) for x in done}, key=len, reverse=True):   # пустые каталоги — rmdir (не rmtree)
        try:
            if _inside(root, Path(dp)) and not any(Path(dp).iterdir()): os.rmdir(dp)
        except OSError:
            pass
    return {"deleted": done, "skipped": skipped, "hold": p.get("hold", [])}
