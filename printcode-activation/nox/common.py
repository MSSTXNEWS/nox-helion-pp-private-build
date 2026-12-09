"""Общие примитивы NOX (ACT-*). Критерий готовности: TL1 (py_compile + unit в клоне); TL2 после SHA-манифеста.

STATE_DIR на K1 задаётся env NOX_STATE_DIR (юниты supervisor); путь подтверждает readiness (boot.py readiness).
"""
from __future__ import annotations
import fcntl, hashlib, json, os, tempfile, threading, time
from contextlib import contextmanager
from enum import IntEnum
from pathlib import Path


class TL(IntEnum):
    """Лестница доверия TL0..TL8 (ACT-SAFE-04)."""
    TL0 = 0  # заявлено / источник не проверен
    TL1 = 1  # py_compile + unit-тест в клоне (не нативно)
    TL2 = 2  # SHA зафиксирован в манифесте, воспроизводимо
    TL3 = 3  # независимая проверка (автор != проверяющий), статический разбор
    TL4 = 4  # нативное доказательство на K1 (квитанция владельца/PREFLIGHT)
    TL5 = 5  # канарейка под владельцем пройдена
    TL6 = 6  # prod, ограниченный мандатом
    TL7 = 7  # устойчивость по наблюдению во времени
    TL8 = 8  # принято владельцем окончательно

MAX_AUTONOMOUS_TL = TL.TL3   # выше без нативного доказательства/владельца система сама не поднимает


class Hold(RuntimeError):
    """Результат не закоммичен; безопасное состояние (fail-closed). Аналог Hold из nox3_*."""


class HoldUnknown(Hold):
    """HOLD_UNKNOWN: нет нативного доказательства -> не PASS (ACT-SAFE-03)."""


def state_dir() -> Path:
    p = Path(os.environ.get("NOX_STATE_DIR", "state")).resolve()
    p.mkdir(parents=True, exist_ok=True)
    return p


def now() -> float:
    return time.time()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_text(s: str) -> str:
    return sha256_bytes(s.encode("utf-8"))


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def atomic_write_json(path, data) -> None:
    """Атомарная замена файла (tmp + fsync + replace)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
            f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try: os.unlink(tmp)
        except OSError: pass
        raise


_TLOCKS: dict = {}
_TLOCKS_GUARD = threading.Lock()


@contextmanager
def file_lock(name: str):
    """Межпоточный + межпроцессный эксклюзивный лок (flock на state/<name>.lock). Нужен при N параллельных воркерах:
    журнал (хеш-цепь) и учёт расхода мандата читаются-меняются-пишутся атомарно."""
    with _TLOCKS_GUARD:
        tl = _TLOCKS.setdefault(name, threading.RLock())
    with tl:
        fd = os.open(str(state_dir() / f"{name}.lock"), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            try: fcntl.flock(fd, fcntl.LOCK_UN)
            finally: os.close(fd)
