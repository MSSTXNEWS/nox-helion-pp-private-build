"""ACT-HEAL-05 детект деградации памяти/VRAM -> эвикция HOT->WARM, без удаления весов. Готовность: TL2 (K1: реальные метрики)."""
from __future__ import annotations
from ..orch.resource_gate import Metrics, STEP_REQ
from ..models.absorb import Registry, evict_plan

def degraded(m: Metrics, floor_vram_gb: float = 2.0, floor_ram_gb: float = 4.0) -> bool:
    gib = 2 ** 30
    return m.vram_free < floor_vram_gb * gib or m.ram_free < floor_ram_gb * gib

def plan(m: Metrics, reg: Registry, target_free_vram_gb: float = 4.0) -> list:
    if not degraded(m): return []
    need = max(0.0, target_free_vram_gb - m.vram_free / 2 ** 30)
    return evict_plan(reg, need)
