"""CAN-LOOP-002 Step0: НЕИЗМЕНЯЕМЫЙ пакет исполнения задачи. Готовность: TL2 (K1: сверка с живым TaskPacket).

seal(task_id, revision, card) -> пакет {task_id, revision, need, criterion, target_path, sha}: sha = SHA256 канонического JSON полей; после seal
пакет не меняется (frozen dataclass-подобный dict в tuple). verify(packet) пересчитывает sha: любая правка потребности/критерия/цели = Hold STEP0_MUTATED.
Роли получают только sealed-пакет; результат привязан к sha (evidence), поэтому «подмена задачи по ходу» видна.
"""
from __future__ import annotations
import json
from ..common import Hold, sha256_text

FIELDS = ("task_id", "revision", "need", "criterion", "target_path")

def seal(task_id: str, revision: str, card: dict) -> dict:
    body = {"task_id": task_id, "revision": revision, "need": str(card.get("spec") or card.get("need") or ""),
            "criterion": json.dumps(card.get("acceptance", card.get("criterion", "")), ensure_ascii=False, sort_keys=True), "target_path": str(card.get("target_path", ""))}
    return {**body, "sha": sha256_text(json.dumps(body, sort_keys=True, ensure_ascii=False))}

def verify(packet: dict) -> dict:
    body = {k: packet.get(k) for k in FIELDS}
    if sha256_text(json.dumps(body, sort_keys=True, ensure_ascii=False)) != packet.get("sha"): raise Hold("STEP0_MUTATED")
    return packet
