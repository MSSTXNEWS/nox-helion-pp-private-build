"""CAN-BLK-042 RESEARCH_AUTH: у любого источника — версия/дата/лицензия/SHA и метка наблюдения. Готовность: TL2.

label(src): OBSERVED (прочитано этим прогоном, есть sha) | CLAIMED (заявлено документом, не проверено) | UNVERIFIED (нет полей). Нет версии/даты/лицензии/SHA -> UNVERIFIED,
использовать как факт нельзя (HOLD_UNKNOWN). require_verified() бросает HoldUnknown.
"""
from __future__ import annotations
import re
from ..common import HoldUnknown

REQUIRED = ("version", "date", "license", "sha256")

def label(src: dict) -> str:
    missing = [k for k in REQUIRED if not src.get(k)]
    if missing or not re.fullmatch(r"[0-9a-f]{64}", str(src.get("sha256", ""))): return "UNVERIFIED"
    return "OBSERVED" if src.get("observed_by_this_run") else "CLAIMED"

def require_verified(src: dict) -> str:
    l = label(src)
    if l == "UNVERIFIED": raise HoldUnknown("SOURCE_UNVERIFIED:" + str(src.get("name", "?")))
    return l
