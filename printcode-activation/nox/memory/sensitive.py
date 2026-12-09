"""Охрана чувствительных данных в памяти (решение владельца): медицинские данные и иммиграционный статус НЕ пишутся в LONG/WORKING/TASK (S03).
Детерминированные маркеры (рус/англ); срабатывание -> Hold("SENSITIVE_NOT_PERSISTED:<класс>") без записи. Документы владельца читаются из внедрённых источников
на момент запроса и в память не копируются (только метаданные/sha). CTRL (служебные записи провенанса — маркеры/sha, не текст) не проверяется."""
from __future__ import annotations
import re

_PAT = {
    "medical": re.compile(r"диагноз|анализ[ыа]? крови|рецепт на|выписк[аи] из (?:больниц|клиник)|истори[яи] болезни|заболевани|лечени[ея]|мкб-?\s?10|\bdiagnos[ie]s\b|\bprescription\b|medical record|lab result|patient\b", re.I),
    "immigration": re.compile(r"иммиграционн\w+ статус|вид на жительство|\bВНЖ\b|убежищ|депортаци|гражданств\w+ (?:заявлен|прошени)|\basylum\b|visa status|immigration status|residence permit|green card|work permit|\bdeportation\b", re.I),
}


def scan(text: str) -> list:
    return [k for k, p in _PAT.items() if p.search(text or "")]


def assert_not_sensitive(text: str, where: str = "memory") -> None:
    from ..common import Hold
    hit = scan(text)
    if hit: raise Hold(f"SENSITIVE_NOT_PERSISTED:{hit[0]}:{where}")
