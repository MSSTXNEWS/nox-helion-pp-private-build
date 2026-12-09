"""ACT-SAFE-01 STOP владельца. Готовность: TL4 (K1: STOP гасит контур за один оборот).

STOP = файл state/STOP ИЛИ поле stop в state/mandate.json. Чтение fail-closed:
нечитаемое/повреждённое состояние = STOP. В коде НЕТ функции снятия STOP: снимает только владелец вне NOX.
engage() разрешён (система может остановить себя — безопасное направление).
"""
from __future__ import annotations
from ..common import state_dir, read_json, now

def is_stopped() -> bool:
    d = state_dir()
    if (d / "STOP").exists():
        return True
    m = read_json(d / "mandate.json", default=None)
    if not isinstance(m, dict):
        return True          # нет мандата / не читается -> стоим
    return m.get("stop") is not False   # только явное false разрешает

def engage(reason: str) -> None:
    """Само-остановка (безопасное направление). Снять нельзя из кода."""
    d = state_dir()
    (d / "STOP").write_text(f"{now()}\t{reason[:300]}\n", encoding="utf-8")
