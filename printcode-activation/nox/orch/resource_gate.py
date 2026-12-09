"""ACT-RUN-02 Ресурсный гейт: допуск ступени 1->3->6->10->15 и эвикция HOT->WARM. Связь: CAN-LAYER-023, LOOP-005.

Готовность: TL2. TODO(K1-native): пороги STEP_REQ откалибровать по реальному железу K1 (PREFLIGHT владельца);
сейчас — консервативные значения-кандидаты. Базовый предикат — архивный nox3_gate.gate (RAM>=10GiB, VRAM>=3GiB, idle>=60s,
STOP=False, observed=True, точный набор полей) применяется для ступени 1 и как нижний пол для всех.
Чат владельца в приоритете: chat_busy -> ступень не выше 1 и воркеры уступают (ACT-RUN-04).
"""
from __future__ import annotations
from dataclasses import dataclass
from ..common import Hold
from ..safety import stop

GIB = 2 ** 30
LADDER = (1, 3, 6, 10, 15)

# ступень -> минимум свободных ресурсов (кандидаты; калибровать на K1)
STEP_REQ = {
    1:  dict(ram=10 * GIB, vram=3 * GIB,  disk=20 * GIB,  idle=60),
    3:  dict(ram=16 * GIB, vram=6 * GIB,  disk=40 * GIB,  idle=120),
    6:  dict(ram=24 * GIB, vram=10 * GIB, disk=60 * GIB,  idle=180),
    10: dict(ram=32 * GIB, vram=16 * GIB, disk=80 * GIB,  idle=300),
    15: dict(ram=48 * GIB, vram=24 * GIB, disk=120 * GIB, idle=600),
}
MAX_TEMP_C = 83

@dataclass
class Metrics:
    ram_free: int; vram_free: int; disk_free: int; temp_c: float
    idle_seconds: int; chat_busy: bool; observed: bool = True

def _base_gate(m: Metrics) -> bool:
    from ..vendor_archive import load
    return load("nox3_gate").gate(dict(ram_free_bytes=int(m.ram_free), vram_free_bytes=int(m.vram_free),
                                      idle_seconds=int(m.idle_seconds), stop=bool(stop.is_stopped()),
                                      resources_observed=bool(m.observed)))

def max_admissible_step(m: Metrics) -> int:
    """Наибольшая ступень, на которую хватает ресурсов. 0 = воркеры не допускаются."""
    if not m.observed or stop.is_stopped() or m.temp_c > MAX_TEMP_C:
        return 0
    if not _base_gate(m):
        return 0
    if m.chat_busy:
        return 1                      # чат первым: минимум воркеров
    best = 0
    for s in LADDER:
        r = STEP_REQ[s]
        if m.ram_free >= r["ram"] and m.vram_free >= r["vram"] and m.disk_free >= r["disk"] and m.idle_seconds >= r["idle"]:
            best = s
        else:
            break
    return best

class Ladder:
    """Конечный автомат ступеней. Вверх — по одной ступени за оборот и только при гейте; вниз — сразу."""
    def __init__(self, start: int = 1):
        self.step = start
    def update(self, m: Metrics) -> int:
        cap = max_admissible_step(m)
        if cap < self.step:
            self.step = cap                         # деградация немедленно
        elif cap > self.step:
            nxt = next((s for s in LADDER if s > self.step), self.step)
            self.step = min(nxt, cap)               # рост по одной ступени
        return self.step

def evict_hot_to_warm(models_registry, need_vram_gb: float) -> list:
    """ACT-HEAL-05: план эвикции HOT->WARM по LRU (веса не удаляются)."""
    from ..models.absorb import evict_plan
    return evict_plan(models_registry, need_vram_gb)

def probe_linux() -> Metrics:
    """Чтение метрик без GPU (read-only, observed=False). Рабочий зонд K1 с nvidia-smi — nox.orch.wiring.K1Probe."""
    import os, shutil
    with open("/proc/meminfo") as f:
        mi = {l.split(":")[0]: int(l.split()[1]) * 1024 for l in f}
    du = shutil.disk_usage(".")
    load1 = os.getloadavg()[0]
    return Metrics(ram_free=mi.get("MemAvailable", 0), vram_free=0, disk_free=du.free, temp_c=0.0,
                   idle_seconds=int(max(0, 600 - load1 * 100)), chat_busy=False, observed=False)  # observed=False: без nvidia-smi VRAM неизвестен


def circuit_reserve_gb(step: int, gb_per_slot: float = 0.0) -> float:
    """Резерв VRAM под контур субагентов (ступень x на воркер). gb_per_slot задаёт владелец в конфиге (калибровка на K1); 0 = не резервируем."""
    return max(0.0, float(gb_per_slot)) * max(0, step)

def weights_policy(models_registry, m: Metrics, step: int, gb_per_slot: float = 0.0, floor_free_gb: float = 4.0) -> dict:
    """ACT-MODEL-RETAIN п.2: в VRAM/RAM резидентны только HOT (+ резерв контура). Нужен свободный объём -> эвикция HOT->WARM по LRU
    (веса НЕ удаляются). Диск: см. nox.models.retention (удаление только COLD с проверенным источником)."""
    from ..models.absorb import evict_plan
    need = max(0.0, floor_free_gb + circuit_reserve_gb(step, gb_per_slot) - m.vram_free / GIB)
    return {"resident": sorted(x.name for x in models_registry.by_tier("HOT")), "need_free_gb": need,
            "evict": evict_plan(models_registry, need) if need > 0 else []}
