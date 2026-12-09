#!/usr/bin/env python3
"""Сводка ВОПРОСОВ ВЛАДЕЛЬЦУ (read-only по индексу): группы CLARIFY (HOLD_UNKNOWN) и OWNER -> docs/OWNER_QUESTIONS.md.
Запуск: python3 -I tools/owner_questions.py [--out docs/OWNER_QUESTIONS.md]. Ответ владельца одной командой на группу:
  owner_tool decide <SPACE> {BUILD|CLOSE|KEEP}   (BUILD: задачи строителям с производной целью nox/spec/...; CLOSE: закрыто как устаревшее; KEEP: оставить вопросом)
Остальное (OWNER) — действия/решения только владельца (ключи, лицензии, сервер, подписи, TRAIN_OK).
"""
from __future__ import annotations
import json, sys
from collections import defaultdict
from pathlib import Path
PKG = Path(__file__).resolve().parent.parent
Q = {  # space -> (вопрос, что даст ответ)
 "CAN-RULE": ("Эти 'правила' канона без источника исполнения: считать ли их требованиями к коду (BUILD) или справочными (CLOSE)?", "BUILD: строители пишут проверки/модули под каждое правило; CLOSE: убираются из вопросов"),
 "CAN-FGT": ("Ускорения обучения (fused CE, склейка примеров и т.п.): это работа обучения на K1 — разрешить как BUILD (код в песочнице, без запуска обучения) или отложить до TRAIN_OK (KEEP)?", "обучение сам запускает только владелец (TRAIN_OK)"),
 "CAN-TASK": ("Задачи ночных/процессных циклов с отметками T0: актуальны ли? (BUILD = в очередь, CLOSE = устарели)", "освобождает очередь от заведомо старых пунктов"),
 "CAN-MECH": ("Механики 'как кнопки' без носителя: строить как модули (BUILD) или оставить как описание (KEEP)?", "BUILD даёт модули под каждый пункт"),
 "CAN-REQ": ("Требования по ускорению ядер/обучения (Unsloth, fla и т.п.): подключать только после замера прироста на K1 — оставить KEEP или BUILD под флагом?", "решение по зависимостям — только владелец"),
 "CAN-PROM": ("Обещания с датами 11.11 и ранее: закрыть как устаревшие (CLOSE) или возобновить (BUILD)?", "почти наверняка CLOSE"),
 "CAN-GAP": ("Пробелы реестра (GAP-25/26/27...): GAP-25/26 закрыты приборами meters.py; остальные — K1/владелец. CLOSE для закрытых?", "уменьшает список"),
 "CAN-CHAT": ("Требования чата (веб/UI — документ 3): оставить в документе 3 (KEEP) или принять в контур (BUILD)?", "чат на 1 слоте вместо 6 меняется только по слову владельца"),
 "CAN-PRIN": ("Принципы канона без исполнительного носителя: достаточно ли их как правил (CLOSE) или нужны проверки (BUILD)?", ""),
 "CAN-LOOP": ("Шаги цикла без носителя (014 ночной цикл/утренний отчёт, 002 Step0): строить (BUILD)?", "остальные шаги цикла уже COVERED"),
 "CAN-LINK": ("Связи слоёв, не покрытые кодом (восприятие, S03<->Ledger и т.д.): строить (BUILD) или после K1 (KEEP)?", ""),
 "CAN-ROLE": ("Роли G0..G5, Genesis Lab и др. без носителя: строить (BUILD) или KEEP до K1?", ""),
 "CAN-NIGHT": ("Ночные проверки (консилиум, illustrate, кэш, стриминг): строить (BUILD)?", ""),
 "CAN-LAYER": ("Слои канона без носителя: строить как спецификации (BUILD) или KEEP?", ""),
 "CAN-BLK": ("Блокеры K1 без кода (AUTH_BUS, REBOOT_PERSIST, ToolEffect и др.): нативно на K1 — KEEP?", ""),
 "CAN-FORG": ("Забытые пункты из удаляемых документов: нужны ли (BUILD) или CLOSE?", ""),
}
def main() -> int:
    a = sys.argv[1:]; out = Path(a[a.index("--out") + 1]) if "--out" in a else PKG / "docs/OWNER_QUESTIONS.md"
    rows = [json.loads(l) for l in (PKG / "nox/passport/passport_index.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    cl, ow = defaultdict(list), defaultdict(list)
    for r in rows:
        if r["disposition"] == "CLARIFY": cl[r["space"]].append(r)
        elif r["disposition"] == "OWNER": ow[(r["type"], r["space"])].append(r)
    L = ["# Вопросы владельцу (генерируется tools/owner_questions.py; не править руками)", "",
         f"CLARIFY: {sum(map(len, cl.values()))} в {len(cl)} группах · OWNER: {sum(map(len, ow.values()))}. Ответ на группу CLARIFY: `owner_tool decide <SPACE> BUILD|CLOSE|KEEP` (подписывается ключом владельца).", "", "## A. Решения по группам CLARIFY (HOLD_UNKNOWN: нет источника исполнения)"]
    for sp, rs in sorted(cl.items(), key=lambda kv: -len(kv[1])):
        q, eff = Q.get(sp, ("Принять группу в работу (BUILD), закрыть (CLOSE) или оставить (KEEP)?", ""))
        L += ["", f"### {sp} — {len(rs)} шт.", f"Вопрос: {q}" + (f" Эффект: {eff}." if eff else ""), "Примеры: " + "; ".join(f"{r['id']} {r['name'][:50]}" for r in rs[:3])]
    rat = defaultdict(lambda: defaultdict(int))
    for r in rows:
        if r.get("decision_src") and r.get("owner_signed") is False: rat[(r["space"], r["decision"], r["decision_src"].split()[-1])][r["disposition"]] += 1
    L += ["", "## A2. Решения архитектора (NOX_DECISIONS), ждут ратификации владельца", "Применены к индексу как НЕ подписанные владельцем; `owner_tool decide <SPACE> BUILD|CLOSE|KEEP` перекрывает любое из них (index.effective)."]
    for (sp, act, k), d in sorted(rat.items()):
        L += [f"- {sp} [{k}] решение {act}: " + ", ".join(f"{n} {st}" for st, n in sorted(d.items()))]
    L += ["", "## B. Только владелец (OWNER)"]
    for (t, sp), rs in sorted(ow.items()):
        L += [f"- {t}/{sp} ({len(rs)}): " + "; ".join(f"{r['id']} — {r['name'][:70]}" for r in rs[:60])]
    out.write_text("\n".join(L) + "\n", encoding="utf-8"); print("written", out, "groups", len(cl)); return 0
if __name__ == "__main__":
    raise SystemExit(main())
