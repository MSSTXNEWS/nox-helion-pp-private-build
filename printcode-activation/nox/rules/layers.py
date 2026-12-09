"""K-09 CAN-LAYER / K-11 CAN-ROLE / K-13 CAN-LINK: слои, роли G0..G4 и связи слоёв как КОНТРАКТЫ с проверкой. Готовность: TL1 (клон).

Слой = {host, управление, ресурсы, носитель(и) в пакете, измеряется ли на K1}. validate_layers() проверяет, что носитель существует в пакете,
а то, что измеряется только на железе, честно помечено NOT_MEASURED (не выдаётся за PASS). Связи (Link) до K1 возвращают NOT_MEASURED.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent.parent

LAYERS = {   # id -> (название, носитель в пакете или "" если нет, host, control, resource)
 "MECH-CAN-LAYER-001": ("Хост/источник K1 snapshot", "nox/orch/wiring.py", "K1", "owner", "probe"),
 "MECH-CAN-LAYER-002": ("Управление: OwnerPort/TaskAdmin/poller", "nox/orch/taskadmin.py", "K1", "owner+taskadmin", "queue"),
 "MECH-CAN-LAYER-003": ("Ресурсы: GPU broker/cgroup/PSI", "nox/orch/resource_gate.py", "K1", "resource_gate", "gpu/psi"),
 "MECH-CAN-LAYER-005": ("SuperCode: Code64/ABI/typed IR", "", "K1", "native", "none"),
 "MECH-CAN-LAYER-006": ("Исполнители AUTO-01..15 + монитор", "nox/orch/pool_loop.py", "K1", "pool", "cpu/gpu"),
 "MECH-CAN-LAYER-007": ("Консилиум: профили FAST..MAX", "nox/council/council.py", "K1", "cascade", "models"),
 "MECH-CAN-LAYER-008": ("Самоосознание: self-state/Timeline", "nox/orch/meta.py", "K1", "meta", "cpu"),
 "MECH-CAN-LAYER-009": ("Наблюдение/рефлексия C05", "nox/orch/meta.py", "K1", "meta", "cpu"),
 "MECH-CAN-LAYER-010": ("Самописание C08", "nox/orch/loop.py", "K1", "loop", "cpu"),
 "MECH-CAN-LAYER-012": ("Приёмка: COMBANK/S03 replay/soak", "nox/safety/journal.py", "K1", "owner", "disk"),
 "MECH-CAN-LAYER-013": ("Веб/чат/голос/мультимодальность", "", "web", "doc3", "none"),
 "MECH-CAN-LAYER-015": ("Пространства жизни/внутреннего", "nox/roles/persona_pause.py", "K1", "persona_pause", "none"),
 "MECH-CAN-LAYER-016": ("Студии/продукты (Release 2 / FUTURE)", "", "future", "owner", "none"),
 "MECH-CAN-LAYER-017": ("Когнитивные слои COG-01..12", "", "future", "meta", "none"),
 "MECH-CAN-LAYER-020": ("Чаты и варианты чата", "nox/council/server.py", "K1", "chat_slot", "1 slot"),
}

def validate_layers() -> dict:
    """{id: state}: BUILT_CLONE (носитель есть, K1 NOT_MEASURED) | NO_CARRIER (контракт есть, кода нет — задача очереди) | BROKEN (носитель назван, файла нет)."""
    out = {}
    for lid, (name, carrier, host, ctl, res) in LAYERS.items():
        if not carrier: out[lid] = "NO_CARRIER"
        elif not (PKG / carrier).exists(): out[lid] = "BROKEN"
        else: out[lid] = "BUILT_CLONE"
    return out

ROLES = {   # K-11: роли и права. can_restart/can_write — минимальные; G0 только наблюдают (RULE-013)
 "G0": {"name": "Независимые наблюдатели A/B/C", "can_restart": False, "can_write_state": False, "can_integrate": False},
 "G1": {"name": "Poller + каналы + queue-watch", "can_restart": False, "can_write_state": True, "can_integrate": False},
 "G2": {"name": "Metacognition + self-governance C05", "can_restart": False, "can_write_state": True, "can_integrate": False},
 "G3": {"name": "GPU owner, dispatch, selfwork", "can_restart": True, "can_write_state": True, "can_integrate": False},
 "G4": {"name": "Coder + независимый judge/cascade", "can_restart": False, "can_write_state": True, "can_integrate": False},
 "OWNER": {"name": "Владелец (человек)", "can_restart": True, "can_write_state": True, "can_integrate": True},
 "GENESIS_LAB": {"name": "Genesis Lab (SymPy/Lean/SciPy), research-only", "can_restart": False, "can_write_state": False, "can_integrate": False},
}

def role_allows(role: str, action: str) -> bool:
    r = ROLES.get(role)
    if r is None: return False                       # неизвестная роль = нет прав
    return bool(r.get({"restart": "can_restart", "write_state": "can_write_state", "integrate": "can_integrate"}.get(action, ""), False))

def validate_roles() -> list:
    """RULE-013: G0 не рестартует; интеграция — только владелец. Возвращает нарушения реестра."""
    bad = []
    if ROLES["G0"]["can_restart"]: bad.append("G0_CAN_RESTART")
    bad += [f"NON_OWNER_INTEGRATES:{k}" for k, v in ROLES.items() if v["can_integrate"] and k != "OWNER"]
    return bad

LINKS = {   # K-13: связи слоёв; измеряются живьём после K1
 "PROC-CAN-LINK-01": ("Восприятие C04 -> приём задачи", "nox/orch/step0.py"), "PROC-CAN-LINK-02": ("Приём -> Step0 -> OwnerPort/очередь", "nox/orch/step0.py"),
 "PROC-CAN-LINK-06": ("COMBANK -> S03 -> Genesis Ledger", "nox/safety/journal.py"), "PROC-CAN-LINK-07": ("S03 (3 представления) -> recall -> каскад", "nox/memory/hybrid.py"),
 "PROC-CAN-LINK-09": ("Наблюдатели G0/C05 -> предложения -> C08 -> цикл", "nox/orch/meta.py"), "PROC-CAN-LINK-10": ("Персона/аффект <-> S03 (ACL) <-> чат", "nox/roles/persona_pause.py"),
 "PROC-CAN-LINK-11": ("Тиры моделей <-> каскад <-> дистилляция", "nox/models/tier_policy.py"), "PROC-CAN-LINK-12": ("Чат-шлюз <-> STOP epoch <-> Owner", "nox/orch/durable.py"),
 "PROC-CAN-LINK-14": ("Оценщик лестницы читает все квитанции", "nox/safety/trust_ladder.py"),
}

@dataclass
class Link:
    id: str; name: str; carrier: str
    def measure(self) -> dict:
        ok = (PKG / self.carrier).exists()
        return {"id": self.id, "carrier_present": ok, "live": "NOT_MEASURED", "note": "живая проверка связи — после K1 (HOLD_NATIVE_EVIDENCE)"}

def all_links() -> list:
    return [Link(i, n, c) for i, (n, c) in LINKS.items()]

def logical_roles_check(recs: dict) -> list:
    """CAN-ROLE-020/023: 30 логических ролей = ROLE-001..030 в паспорте, каждая с носителем; свёртка ROL-001..059 -> 30 не теряет ни одной."""
    bad = []
    for i in range(1, 31):
        r = recs.get(f"ROLE-{i:03d}")
        if r is None: bad.append(f"ROLE_MISSING:{i:03d}")
        elif r["disposition"] != "COVERED" or not r.get("implemented_by"): bad.append(f"ROLE_NO_CARRIER:{i:03d}")
    return bad
