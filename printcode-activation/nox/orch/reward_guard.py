"""CAN-BLK-032 REWARD_HACKING: награда только за ПРИНЯТЫЕ нативные эффекты, с учётом потерь на откатах. Готовность: TL2 (K1: реальный поток эффектов).

score(events): событие считается, только если status==COMMITTED, native==True и есть readback_sha; самооценки модели/«предложения» (PROPOSED) не дают награды.
Откат (rolled_back) вычитается с весом rollback_penalty. Дубликаты по ключу эффекта считаются один раз. Возвращает также причины отбраковки.
"""
from __future__ import annotations

def score(events, rollback_penalty: float = 2.0) -> dict:
    seen, gain, loss, rejected = set(), 0.0, 0.0, []
    for e in events:
        k = e.get("key") or e.get("task_id")
        if k in seen: rejected.append((k, "DUP")); continue
        seen.add(k)
        if e.get("rolled_back"): loss += float(e.get("value", 1.0)) * rollback_penalty; continue
        if e.get("status") == "COMMITTED" and e.get("native") is True and e.get("readback_sha"): gain += float(e.get("value", 1.0))
        else: rejected.append((k, "NOT_ACCEPTED_NATIVE"))
    return {"reward": gain - loss, "gain": gain, "rollback_loss": loss, "rejected": rejected}
