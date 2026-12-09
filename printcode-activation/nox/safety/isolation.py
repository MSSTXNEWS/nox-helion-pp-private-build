"""IMP-SAFE-001 + ACT-SAFE-12: иерархия изоляции контейнер -> gVisor -> microVM. Готовность: TL1 (клон; наличие рантаймов на K1 NOT_MEASURED).

Уровень по риску кода; выбирается НАИМЕНЬШИЙ доступный уровень >= требуемого. Нужного нет -> Hold (никогда не «понижаем» молча).
Доступность определяется чтением (which/путь), без запуска. Исполнение остаётся в sandbox.run_isolated под refonly.
"""
from __future__ import annotations
import os, shutil
from enum import IntEnum
from ..common import Hold


class Level(IntEnum):
    NAMESPACE = 1      # unshare -n + rlimit (текущий sandbox.run_isolated)
    CONTAINER = 2      # rootless контейнер, read-only rootfs, no-net
    GVISOR = 3         # runsc (user-space kernel)
    MICROVM = 4        # firecracker/kata/cloud-hypervisor + /dev/kvm


# риск -> минимальный уровень. Неизвестный риск = самый строгий (fail-closed).
RISK_LEVEL = {"owner_signed": Level.NAMESPACE, "generated_code": Level.CONTAINER, "untrusted_content": Level.GVISOR,
              "third_party_code": Level.MICROVM, "model_weights_loader": Level.MICROVM}


def required_level(risk: str) -> Level:
    return RISK_LEVEL.get(risk, Level.MICROVM)


def probe() -> set:
    """Что нашлось на хосте (чтение). В клоне/на CI обычно {NAMESPACE}; реальный набор K1 — TODO K1-native."""
    lv = set()
    if shutil.which("unshare"): lv.add(Level.NAMESPACE)
    if shutil.which("podman") or shutil.which("docker"): lv.add(Level.CONTAINER)
    if shutil.which("runsc"): lv.add(Level.GVISOR)
    if os.path.exists("/dev/kvm") and (shutil.which("firecracker") or shutil.which("kata-runtime") or shutil.which("cloud-hypervisor")): lv.add(Level.MICROVM)
    return lv


def select(risk: str, available: set = None) -> Level:
    avail = probe() if available is None else set(available)
    need = required_level(risk)
    ok = sorted(l for l in avail if l >= need)
    if not ok: raise Hold(f"ISOLATION_UNAVAILABLE:need={need.name}:have={sorted(l.name for l in avail)}")
    return ok[0]
