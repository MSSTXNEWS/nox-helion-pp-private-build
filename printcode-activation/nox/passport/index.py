"""Индекс паспорта (passport_index.jsonl): ID -> {потребность, критерий готовности, target_path, disposition, ...}. Готовность: TL2.

Файл индекса строится tools/build_passport_index.py из NOX_PASSPORT_PER_ID.tsv; здесь — загрузка с проверкой SHA256
(passport_index.sha256) и выдача карточек для самодописания. Паспорт/канон не меняются; индекс для NOX только читается
(путь внутри nox/passport/ — vibecode/loop писать в него не могут: target_path каждой карточки лежит вне этого каталога).
disposition: BUILD | COVERED | OWNER | DEFER | CLARIFY | MODEL | PROTECTED | XREF (закрывается элементом crosswalk) (см. tools/build_passport_index.py).
"""
from __future__ import annotations
import hashlib, json
from pathlib import Path
from typing import Optional
from ..common import Hold
from ..safety import secrets_guard

DIR = Path(__file__).resolve().parent
INDEX = DIR / "passport_index.jsonl"
SHA = DIR / "passport_index.sha256"
_CACHE: dict = {}
MAX_SPEC = 1800


def load(path: Optional[Path] = None, verify: bool = True) -> dict:
    p = Path(path) if path else INDEX
    key = (str(p), verify)
    if key in _CACHE:
        return _CACHE[key]
    raw = p.read_bytes()
    if verify:
        sp = p.with_name("passport_index.sha256")
        try:
            want = sp.read_text().split()[0]
        except (OSError, IndexError):
            raise Hold("PASSPORT_INDEX_SHA_MISSING")
        if hashlib.sha256(raw).hexdigest() != want:
            raise Hold("PASSPORT_INDEX_SHA_MISMATCH")
    recs = {}
    for line in raw.decode("utf-8").splitlines():
        r = json.loads(line)
        if r["id"] in recs:
            raise Hold("PASSPORT_INDEX_DUP:" + r["id"])
        recs[r["id"]] = r
    _CACHE[key] = recs
    return recs


def get(task_id: str, path: Optional[Path] = None) -> dict:
    r = load(path).get(task_id)
    if r is None:
        raise Hold("PASSPORT_ID_UNKNOWN:" + task_id)
    return r


def summary(path: Optional[Path] = None) -> dict:
    out: dict = {}
    for r in load(path).values():
        d = out.setdefault(r["disposition"], {})
        d[r["type"]] = d.get(r["type"], 0) + 1
    return out


DECISIONS = "owner_decisions.json"


def decisions() -> dict:
    """Решения ВЛАДЕЛЬЦА по группам CLARIFY: {space: "BUILD"|"CLOSE"|"KEEP"}. Подписано как мандат; неподписанное/битое = {} (всё остаётся CLARIFY)."""
    from ..common import state_dir, read_json
    from ..safety import mandate
    d = read_json(state_dir() / DECISIONS, default=None)
    if not isinstance(d, dict) or not mandate.verify_mac(d):
        return {}
    return {k: v for k, v in (d.get("decisions") or {}).items() if v in ("BUILD", "CLOSE", "KEEP")}


def effective(r: dict, dec: Optional[dict] = None) -> dict:
    """Запись с учётом решения владельца. CLARIFY в группе с решением BUILD становится BUILD с производной целью nox/spec/<space>/<id>.py
    (value 0.5; критерий по умолчанию); CLOSE = закрыто владельцем (ARCHIVED, в очередь не идёт). Всё остальное — без изменений."""
    dec = decisions() if dec is None else dec
    if (r.get("orig_disposition") == "CLARIFY" and r.get("owner_signed") is False and r["disposition"] in ("BUILD", "ARCHIVED", "KEEP", "DEFER")
            and dec.get(r["space"])):
        r = {**r, "disposition": "CLARIFY"}          # подписанное решение владельца важнее решения архитектора (NOX_DECISIONS): откат к CLARIFY и применение решения владельца
    if r["disposition"] != "CLARIFY" or r["type"] == "CAN":
        return r
    a = dec.get(r["space"])
    if a == "BUILD":
        slug = lambda x: "".join(c if c.isalnum() else "_" for c in x.lower())
        return {**r, "disposition": "BUILD", "value": 0.5, "target_path": f"nox/spec/{slug(r['space'])}/{slug(r['id'])}.py"}
    if a == "CLOSE":
        return {**r, "disposition": "ARCHIVED"}
    return r


def _routing():
    from ..orch import routing
    return routing


def card_for(task_id: str, path: Optional[Path] = None) -> dict:
    """Карточка для vibecode/loop: {task_id, spec, acceptance, target_path, ...}. Только disposition=BUILD."""
    r = effective(get(task_id, path))
    if r["disposition"] != "BUILD" or not r["target_path"]:
        raise Hold(f"PASSPORT_NOT_BUILDABLE:{task_id}:{r['disposition']}")
    spec = (f"{r['id']} ({r['type']}): {r['name']}. Потребность: {r['need']}. "
            + (f"Точка входа: {r['entry']}. " if r["entry"] else "")
            + f"Критерий готовности: {r['criterion']}. Связь: {r['link']}")[:MAX_SPEC]
    secrets_guard.assert_clean(spec, "passport.card")
    return {"task_id": r["id"], "spec": spec, "target_path": r["target_path"],
            "acceptance": [r["criterion"], "позитивный тест", "негативный тест: нет данных -> UNKNOWN, не выдумка"],
            "target_tl": r["target_tl"], "row_sha": r["row_sha"],
            "direction": _routing().direction_of(r)}
