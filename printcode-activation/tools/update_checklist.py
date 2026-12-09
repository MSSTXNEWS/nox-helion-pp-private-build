"""Печатает/пишет docs/UPDATE_PROCEDURE.md из nox.orch.update_procedure.checklist() (единый источник правды). Только чтение/запись документа."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nox.orch import update_procedure as U

def render() -> str:
    L = ["# Процедура обновления NOX (STOP -> удаление старого -> загрузка нового -> полный запуск)", "", "Источник: nox/orch/update_procedure.py (checklist). reference-only: исполнение на K1 — владелец.", "",
         "| ID | Фаза | Что | Предохранитель | Свидетельство |", "|---|---|---|---|---|"]
    L += [f"| {s['id']} | {s['phase']} | {s['what']} | {s['guard']} | {s['evidence']} |" for s in U.checklist()]
    L += ["", "## Действия ВЛАДЕЛЬЦА (код их не делает и не может)"] + [f"- {g}" for g in U.OWNER_GATES]
    L += ["", "## Порядок запуска (канон)", "body -> brain -> cascade -> web -> bridge (+ taskadmin, workers); откат уже поднятых при сбое слоя (обратный порядок).",
          "", "## Чего код НЕ делает", "- не удаляет без проверенного источника (repo+SHA40+открытая лицензия), не трогает HOT/WARM/pinned-советников/PROTECTED_NO_PURGE/единственные копии/архив кода;",
          "- не снимает STOP, не запускает автономный цикл, не поднимает ступень выше STEP_CAP владельца."]
    return "\n".join(L) + "\n"

if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "docs" / "UPDATE_PROCEDURE.md"; out.write_text(render(), encoding="utf-8"); print("written", out)
