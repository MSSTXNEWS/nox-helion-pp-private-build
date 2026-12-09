#!/usr/bin/env python3
"""Сверка КАНОНА с индексом: каждому ID канона (CAN-BLK/GAP/CHAT/OWN/FORG/CODE), которого нет в crosswalk паспорта, назначается
disposition + носитель (код пакета или задача/владелец). Результат: nox/passport/canon_map.json и записи type=CAN в passport_index.jsonl.
Запуск (владелец/сборка, НЕ NOX): python3 -I tools/build_canon_map.py <NOX_CANON_DETAILED.md> [NOX_PASSPORT_EXECUTABLE.md]   (названия берутся из канона; назначения — таблица ниже).
disposition: COVERED (есть код; нативное доказательство K1 — в docs/HOLD.md) | OWNER (только владелец / нативно на K1) | DEFER (веб/чат — документ 3) |
CLARIFY (HOLD_UNKNOWN: нет источника) | XREF (закрывается элементом crosswalk, отдельной задачи нет). Паспорт/канон не меняются.
"""
from __future__ import annotations
import hashlib, json, re, sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
C = "COVERED"; O = "OWNER"; D = "DEFER"; Q = "CLARIFY"; X = "XREF"
M = lambda d, by="", note="": (d, by, note)
BLK = {
 1: M(O, "", "K1: свежий snapshot boot_id/SHA/epoch"), 2: M(O, "", "poller не вендорен (CAN-CODE-013, docs/HOLD.md)"),
 3: M(C, "nox/orch/taskadmin.py + nox/common.py::file_lock", "один writer/lock в клоне; нативно на K1"),
 6: M(O, "", "K1: crosswalk original READY; synthetic READY запрещён (passport/queue не создаёт)"), 7: M(O, "", "K1: настоящий READY TaskPacket"),
 8: M(C, "nox/orch/taskadmin.py", "схема сверяется с живым TaskAdmin на K1"), 9: M(C, "nox/orch/effects.py", "ключ идемпотентности + reconcile"),
 10: M(C, "nox/safety/journal.py::combank_receipt", "readback принятого результата — нативно на K1"), 11: M(C, "nox/memory/long.py + nox/heal/backup.py", "post-reboot тест на K1"),
 12: M(C, "nox/orch/resource_gate.py + nox/orch/wiring.py::K1Probe + nox/heal/storage_guard.py", "пороги калибруются на K1"), 13: M(O, "", "K1: единый GPU broker"),
 14: M(O, "", "внешний PR #2284 (вне пакета)"), 15: M(C, "nox/orch/pool_loop.py", "15 PID/задач — нативная проверка на K1"),
 16: M(C, "nox/heal/supervisor.py", "backoff через watchdog; единый recovery lock — K1"), 17: M(O, "", "трёхсторонний diff SHA — владелец"),
 18: M(Q, "", "в каноне нет самостоятельного описания (HOLD_UNKNOWN)"), 22: M(C, "nox/memory/constraints.py", ""),
 23: M(D, "", "web/чат E2E — документ 3"), 24: M(D, "", "выбор chat client — документ 3"), 25: M(D, "", "/v7/translate/sworn — документ 3"),
 27: M(O, "", "manifest Drive до удаления — владелец"), 28: M(C, "nox/safety/secrets_guard.py + nox/safety/journal.py::redact", "видимость репо — владелец"),
 30: M(C, "nox/models/retention.py", "удаление только при проверенном источнике + флаг владельца"), 31: M(C, "nox/models/eval_guard.py", ""),
 32: M(C, "nox/orch/reward_guard.py", ""), 34: M(C, "nox/safety/protected_core.py + nox/safety/owner_rules.py", "owner-signed manifest"),
 35: M(C, "nox/safety/sandbox.py + nox/safety/net_allow.py", "unshare -n — нативно на K1"), 36: M(C, "nox/orch/auto_resolver.py", "pkg_allow; OSV/SLSA — владелец (TODO K1)"),
 37: M(C, "nox/safety/journal.py::redact + nox/safety/secrets_guard.py", ""), 38: M(D, "", "Windows GUI — вне контура"), 39: M(O, "", "TRAIN_OK — только владелец"),
 41: M(O, "", "K1: 24h soak"), 42: M(C, "nox/models/source_label.py", ""), 43: M(C, "nox/orch/effects.py", "replay по бизнес-ключу"),
 46: M(C, "nox/roles/persona_pause.py", ""), 48: M(C, "nox/orch/meters.py", "метрики DCGM — K1"), 49: M(O, "", "census Drive — владелец; census паспорта: docs/COVERAGE.tsv"),
 51: M(O, "", "401-частный архив — владелец"),
}
GAP_TO = {1: 2, 2: 28, 3: 4, 4: 6, 5: 10, 6: 15, 7: 14, 8: 20, 9: 19, 10: 18, 11: 13, 12: 33, 13: 34, 14: 33, 15: 11, 16: 29, 17: 16, 18: 41, 19: 28,
          20: 49, 21: 26, 22: 12, 23: 19, 24: 39, 28: 30}
FORG = {1: M(Q, "", "нет источника"), 2: M(O, "", "настройка загрузки"), 3: M(O, "", "служебные CPU-роли K1"), 4: M(X, "CAN-BLK-020", ""),
        5: M(D, "", "студия — документ 3"), 6: M(O, "", "оптимизации ОС K1"), 7: M(O, "", "токен GitHub — владелец"), 8: M(Q, "", "нет источника")}
CODE = {1: M(O, "", "не вендорен"), 2: M(O, "", "не вендорен"), 3: M(C, "nox/vendor_archive/nox3_gate.py + nox3_card.py", "справочно"),
        4: M(O, "", "не вендорен"), 5: M(D, "", "справочный"), 6: M(D, "", "справочный"), 7: M(O, "", "shell/cmd на K1 не запускать"),
        13: M(O, "", "poller: удалённое исполнение кода — только владелец"), 14: M(Q, "", ""), 15: M(C, "nox/vendor_archive/*", "вендорено, SHA"),
        19: M(Q, "", ""), 20: M(Q, "", ""), 22: M(D, "", "справочный"), 27: M(Q, "", "служебный"), 36: M(D, "", "контекст, не код"),
        38: M(Q, "", "ограничение инвентаризации"), 39: M(Q, "", "негативный результат")}
for n in (8, 9, 10, 11, 12, 21, 23, 24, 26): CODE[n] = M(O, "", "архив не распаковывался, нет SHA/ревью")
for n in (16, 17, 18, 37): CODE[n] = M(O, "", "многотомный/шифрованный: сборка частей + SHA")
for n in (25, 28, 29, 30, 31, 32, 33, 34, 35): CODE[n] = M(O, "", "бинарники/внешние ветки/сервисы — не переносились")


def title(canon: str, cid: str) -> str:
    m = re.search(re.escape(cid) + r"\s*\|\s*(?:\[[^\]]*\]\s*)?([^|\n]{0,140})", canon)
    return (m.group(1).strip() if m else cid)[:160]


def passport_rows(passport_path):
    """Строки паспорта PROC-CAN-{CHAT,OWN,FORG}-NNN (они в таблице части 17, но не в PER_ID.tsv)."""
    out = {}
    if not passport_path: return out
    for line in Path(passport_path).read_text(encoding="utf-8").splitlines():
        m = re.match(r"\|\s*(PROC-CAN-(?:CHAT|OWN|FORG)-\d{3})\s*\|\s*(CAN-[A-Z]+-\d{3})\s*\|([^|]*)\|(.*)\|\s*([^|]*?)\s*\|\s*$", line)
        if m: out[m.group(2)] = (m.group(1), m.group(3).strip(), m.group(4).strip(), m.group(5).strip())
    return out


def build(canon_path: Path, index_path: Path, passport_path=None) -> list:
    canon = canon_path.read_text(encoding="utf-8")
    prows = passport_rows(passport_path)
    idx = [json.loads(l) for l in index_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    idx = [r for r in idx if r["type"] != "CAN" and not re.match(r"PROC-CAN-(CHAT|OWN|FORG)-", r["id"])]
    covered = set()
    for r in idx: covered |= set(re.findall(r"CAN-[A-Z]+-\d{2,4}", json.dumps(r, ensure_ascii=False)))
    allc = sorted(set(re.findall(r"CAN-(?:BLK|GAP|CHAT|OWN|FORG|CODE)-\d{2,4}", canon)))
    byid = {r["id"]: r for r in idx}
    recs = []
    for cid, (pid, pname, ptz, pstat) in sorted(prows.items()):       # паспортные PROC-CAN-*: носитель по статусу паспорта
        if pid in byid: continue
        pre = cid.split("-")[1]
        disp = O if "WAITS" in pstat or pre == "OWN" else (Q if pstat.startswith("HOLD_UNKNOWN") else O)   # как в индексе: HOLD_UNKNOWN -> CLARIFY (не задача)
        recs.append({"id": pid, "type": "PROC", "space": "CAN-" + pre, "name": pname[:160], "need": pname[:300], "criterion": "действие/решение владельца; без слова владельца не выполнять" if disp == O else "см. строку паспорта",
                     "criterion_src": "passport", "target_tl": 5, "clone_tl": None, "target_path": "", "entry": "", "disposition": disp, "value": 0.0, "effort": 1.0,
                     "status_raw": pstat[:120], "run": "", "link": ptz[:300], "implemented_by": "", "unit": "", "model": None, "crosswalk": cid,
                     "row_sha": hashlib.sha256((pid + pstat + ptz).encode()).hexdigest()})
        covered.add(cid)
    for cid in allc:
        if cid in covered: continue
        pre, num = cid.split("-")[1], int(cid.split("-")[2])
        if pre == "BLK": d = BLK.get(num)
        elif pre == "GAP":
            t = GAP_TO.get(num); d = M(X, f"CAN-BLK-{t:03d}", "закрывается кодом/решением BLK") if t else None
        elif pre == "CHAT": d = M(D, "", "чат/веб — документ 3")
        elif pre == "OWN": d = M(O, "", "решение/действие владельца")
        elif pre == "FORG": d = FORG.get(num)
        else: d = CODE.get(num)
        if d is None: d = M(Q, "", "назначение не определено (HOLD_UNKNOWN)")
        disp, by, note = d
        recs.append({"id": cid, "type": "CAN", "space": pre, "name": title(canon, cid), "need": note or "канон", "criterion": "см. канон; готовность по носителю",
                     "criterion_src": "canon", "target_tl": 4 if disp == C else 5, "clone_tl": 1 if disp == C else None, "target_path": "", "entry": "",
                     "disposition": disp, "value": 0.0, "effort": 1.0, "status_raw": disp, "run": "", "link": note,
                     "implemented_by": by, "unit": "", "model": None, "crosswalk": by if disp == X else "NOX_CANON_DETAILED.md",
                     "row_sha": hashlib.sha256((cid + disp + by + note).encode()).hexdigest()})
    return recs


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    index = PKG / "nox" / "passport" / "passport_index.jsonl"
    recs = build(Path(a[0]), index, a[1] if len(a) > 1 else None)
    drop = {r["id"] for r in recs}
    base = [l for l in index.read_text(encoding="utf-8").splitlines() if l.strip() and json.loads(l)["type"] != "CAN" and json.loads(l)["id"] not in drop
            and not re.match(r"PROC-CAN-(CHAT|OWN|FORG)-", json.loads(l)["id"])]
    body = "".join(l + "\n" for l in base) + "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in recs)
    index.write_text(body, encoding="utf-8")
    (index.parent / "passport_index.sha256").write_text(hashlib.sha256(body.encode()).hexdigest() + "  passport_index.jsonl\n")
    (index.parent / "canon_map.json").write_text(json.dumps({r["id"]: {k: r[k] for k in ("name", "disposition", "implemented_by", "link")} for r in recs},
                                                        ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    from collections import Counter
    print(len(recs), dict(Counter(x["disposition"] for x in recs)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
