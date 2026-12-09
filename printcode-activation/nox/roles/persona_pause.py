"""CAN-BLK-046 PERSONAS_PAUSE: ACL паузы персон P01–P05 без остановки ядра. Готовность: TL2.

Пауза применима ТОЛЬКО к персонам P01..P05; ядро (роли ACT-*/ROLE-*, safety, loop) поставить на паузу этим механизмом нельзя (Hold).
Ставить паузу может actor из ACL (по умолчанию owner). Состояние: state/personas_paused.json (атомарно). Пауза персоны не трогает STOP/мандат.
"""
from __future__ import annotations
import re
from ..common import Hold, state_dir, read_json, atomic_write_json
from ..safety import journal

_P = re.compile(r"P0[1-5]\Z")

def _f(): return state_dir() / "personas_paused.json"

def paused() -> list:
    return sorted(read_json(_f(), default=[]) or [])

def is_paused(persona: str) -> bool:
    return persona in paused()

def pause(persona: str, actor: str, acl=("owner",), on: bool = True) -> list:
    if not _P.fullmatch(persona): raise Hold("PAUSE_ONLY_P01_P05:" + persona)
    if actor not in acl: raise Hold("PAUSE_ACL_DENIED:" + actor)
    cur = set(paused()); (cur.add if on else cur.discard)(persona)
    atomic_write_json(_f(), sorted(cur)); journal.append("PERSONA_PAUSE", actor, persona, on=on)
    return sorted(cur)
