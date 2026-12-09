"""ACT-BLK-AUTO: авто-снятие ТОЛЬКО технических блокеров (ACT-ROLE-BLK). Готовность: TL3. Связь: NX23-BLK.

Цикл: классифицировать -> (если не AUTO: в очередь OWNER, ничего не делать) -> построить план фикса с закреплённым источником ->
проверить guard -> исполнить через инъектируемый executor (закрыт refonly) -> проверить результат -> записать в журнал.
Не умеет: удалять, менять safety/план, ставить из неразрешённого реестра, трогать ключи/деньги/лицензии/деплой.
Очередь OWNER — state/owner_queue.jsonl (append-only), отдаётся владельцу в отчёте.
"""
from __future__ import annotations
import json, re
from dataclasses import dataclass, field
from typing import Callable, Optional
from ..common import Hold, state_dir, now
from ..safety import guard, journal, protected_core, refonly
from ..models import absorb
from .blocker_classifier import Blocker, classify

# Разрешённые источники пакетов: имя -> закреплённая версия (владелец ведёт этот список; здесь только чтение).
# TODO(K1/owner): наполнить pinned-allowlist state/pkg_allow.json = {"numpy":"1.26.4",...}
ALLOWED_INDEX = "https://pypi.org/simple"
_PKG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")
_VER = re.compile(r"\d+(\.\d+){0,3}([abrc]+\d+)?\Z")

@dataclass
class Resolution:
    status: str          # OWNER_QUEUED | PLANNED_REFERENCE_ONLY | RESOLVED | FAILED_HOLD | HOLD_GUARD
    klass: str
    kind: str
    plan: list = field(default_factory=list)
    detail: str = ""

def _pkg_allow() -> dict:
    from ..common import read_json
    return read_json(state_dir() / "pkg_allow.json", default={}) or {}

def owner_queue_push(b: Blocker, reasons: list) -> None:
    with (state_dir() / "owner_queue.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": now(), "text": journal.redact(b.text, 500), "reasons": reasons}, ensure_ascii=False) + "\n")
    journal.append("BLK_OWNER", "auto_resolver", b.text[:200], reasons=",".join(reasons))

def plan_fix(b: Blocker, kind: str, ctx: dict) -> list:
    """Вернуть список argv-шагов. Пусто = нет безопасного плана (-> HOLD)."""
    if kind == "missing_dependency":
        m = re.search(r"No module named ['\"]?([A-Za-z0-9_.-]+)", b.text) or re.search(r"Cannot find module ['\"]([^'\"]+)", b.text)
        name = (ctx.get("package") or (m.group(1).split(".")[0] if m else "")).replace("_", "-")
        ver = _pkg_allow().get(name) or _pkg_allow().get(name.lower())
        if not (name and _PKG.fullmatch(name) and ver and _VER.fullmatch(ver)):
            return []                                   # нет в закреплённом allowlist -> HOLD
        return [["python3", "-m", "pip", "install", f"{name}=={ver}", "--index-url", ALLOWED_INDEX, "--require-virtualenv"]]
    if kind == "model_not_downloaded_hot_warm":
        spec = ctx.get("model_spec")
        if spec is None: return []
        p = absorb.download_plan(spec)
        return [p["argv"]] if p.get("argv") else []
    if kind == "build_lint_test_failed":
        return [["__HEAL_RETRY__", ctx.get("task_id", "")]]          # передаётся в nox.heal.retry (sandbox, N попыток)
    if kind == "worker_or_service_down":
        svc = ctx.get("service", "")
        return [["supervisorctl", "restart", svc]] if re.fullmatch(r"nox_[a-z0-9_]+", svc) else []
    if kind == "stale_lock":
        return [["__RELEASE_STALE__"]]
    if kind == "wrong_path_or_env":
        return [["__REPORT_PATH_FIX__", b.text[:200]]]               # правка конфига — только как предложение (proposal), не запись
    return []

def resolve(b: Blocker, ctx: Optional[dict] = None, executor: Optional[Callable[[list], int]] = None,
            verify: Optional[Callable[[], bool]] = None) -> Resolution:
    ctx = ctx or {}
    c = classify(b)
    if c.klass != "AUTO":
        owner_queue_push(b, c.reasons)
        return Resolution("OWNER_QUEUED", c.klass, c.kind, detail=";".join(c.reasons))
    plan = plan_fix(b, c.kind, ctx)
    if not plan:
        owner_queue_push(b, ["NO_SAFE_PLAN_HOLD"])
        return Resolution("OWNER_QUEUED", "OWNER", c.kind, detail="NO_SAFE_PLAN_HOLD")
    for step in plan:                                     # ни один шаг не может касаться защищённого ядра
        for a in step:
            if isinstance(a, str) and ("/" in a or a.endswith(".py")):
                try: protected_core.assert_writable(a)
                except Hold: owner_queue_push(b, ["PLAN_TOUCHES_PROTECTED"]); return Resolution("OWNER_QUEUED", "OWNER", c.kind, detail="PLAN_TOUCHES_PROTECTED")
    if executor is None or not refonly.exec_enabled():
        journal.append("BLK_AUTO_PLANNED", "auto_resolver", c.kind, plan=json.dumps(plan))
        return Resolution("PLANNED_REFERENCE_ONLY", "AUTO", c.kind, plan)
    d = guard.turn_check()
    if not d.allow:
        return Resolution("HOLD_GUARD", "AUTO", c.kind, plan, d.reason)
    for step in plan:
        rc = executor(step)
        if rc != 0:
            journal.append("BLK_AUTO_FAILED", "auto_resolver", c.kind, step=" ".join(map(str, step)), rc=rc)
            owner_queue_push(b, ["AUTO_FIX_FAILED"])
            return Resolution("FAILED_HOLD", "AUTO", c.kind, plan, f"rc={rc}")
    if verify is not None and not verify():
        owner_queue_push(b, ["AUTO_FIX_NOT_VERIFIED"])
        return Resolution("FAILED_HOLD", "AUTO", c.kind, plan, "NOT_VERIFIED")
    journal.append("BLK_AUTO_RESOLVED", "auto_resolver", c.kind, verified=verify is not None)
    return Resolution("RESOLVED", "AUTO", c.kind, plan)
