# -*- coding: utf-8 -*-
"""Сбор трасс и проверка допуска обучения. Ночной исполнитель заблокирован."""
import hashlib
import json
from pathlib import Path
import shutil
import stat
import sys
import time

from common import STATE

SRC = [STATE + "/razum_traces", STATE + "/studii_traces"]
DST = STATE + "/train_corpus"


def collect():
    day = time.strftime("%F")
    out = Path(DST) / day
    out.mkdir(parents=True, exist_ok=True)
    index = []
    examples = 0
    for directory in map(Path, SRC):
        for source in directory.glob("*.jsonl"):
            target = out / f"{directory.name}__{source.name}"
            shutil.copyfile(source, target)
            digest = hashlib.sha256()
            with target.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            with target.open(encoding="utf-8") as stream:
                lines = sum(1 for _ in stream)
            examples += lines
            index.append(dict(file=str(target), sha=digest.hexdigest()[:16], lines=lines))
    with (out / "MANIFEST.json").open("w", encoding="utf-8") as stream:
        json.dump(index, stream, ensure_ascii=False, indent=1)
    return dict(day=day, files=len(index), examples=examples)


def _marker_mode(path):
    try:
        return path.lstat().st_mode
    except FileNotFoundError:
        return None


def _stop_reason():
    state = Path(STATE)
    try:
        if _marker_mode(state / "NO_TRAIN") is not None:
            return "NO_TRAIN"
        pause = state / "train_paused.json"
        mode = _marker_mode(pause)
        if mode is not None:
            if not stat.S_ISREG(mode):
                return "INVALID_PAUSE_STATE"
            with pause.open(encoding="utf-8") as stream:
                record = json.load(stream)
            if not isinstance(record, dict) or type(record.get("paused")) is not bool:
                return "INVALID_PAUSE_STATE"
            if record["paused"]:
                return "TRAIN_PAUSED"
        if not stat.S_ISREG(_marker_mode(state / "TRAIN_OK") or 0):
            return "TRAIN_OK_REQUIRED"
    except (OSError, ValueError, RecursionError):
        return "UNREADABLE_GATE_STATE"
    return None


def _trace_counts():
    counts = {}
    for directory in map(Path, SRC):
        try:
            paths = list(directory.iterdir())
        except FileNotFoundError:
            continue
        count = 0
        for path in paths:
            if path.suffix == ".jsonl":
                with path.open(encoding="utf-8") as stream:
                    count += sum(1 for _ in stream)
        counts[directory.name] = count
    return counts


def _decision(min_examples=500, include_counts=False):
    reason = _stop_reason()
    counts = {}
    if reason is None or include_counts:
        try:
            counts = _trace_counts()
        except (OSError, UnicodeError):
            if reason is None:
                reason = "UNREADABLE_TRACES"
    if reason is None:
        reason = _stop_reason()  # разрешение могло быть отозвано за время чтения
    if reason is not None:
        status, code = "GATED", 77
    elif sum(counts.values()) < min_examples:
        status, reason, code = "HOLD", "INSUFFICIENT_EXAMPLES", 75
    else:
        # Прямой вызов deploy/night_absorb.py может удалить учителя без приёмки.
        # Новому исполнителю нужны проверка результата, откат и повторный допуск.
        status, reason, code = "HOLD", "TRANSACTIONAL_EXECUTOR_REQUIRED", 75
    return dict(status=status, reason=reason, exit_code=code,
                ready=False, train_gate="CLOSED", traces=counts)


def report():
    return _decision(include_counts=True)


def ready(min_examples=500):
    return _decision(min_examples)["ready"]


def run_night():
    return _decision()


def main(argv):
    command = argv[0] if argv else "report"
    result = collect() if command == "collect" else run_night() if command == "night" else report()
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return result["exit_code"] if command == "night" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
