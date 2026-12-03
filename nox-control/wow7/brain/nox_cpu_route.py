"""Offline CPU helpers for the NOX chat cascade. The model directory is operator-owned."""
import hashlib
import io
import os
import re
import shutil
import stat
import subprocess
import tempfile
import threading
from contextlib import ExitStack, contextmanager
from functools import lru_cache
from pathlib import Path

LANG_SHA = "b0354d8ec507c4ae59dad0502e372b68de628501e0887861b6215a4e3791248a"
OCR_SHA = {"rus": "e16e5e036cce1d9ec2b00063cf8b54472625b9e14d893a169e2b0dedeb4df225",
           "spa": "6f2e04d02774a18f01bed44b1111f2cd7f3ba7ac9dc4373cd3f898a40ea6b464"}
CODE_HEAD = re.compile(r"^\s*(?:```|def\s+\w+\(|class\s+\w+[:(]|function\s+\w+\(|(?:import|from|const|let|SELECT)\s)", re.I)
CAPACITY = threading.BoundedSemaphore(1)
MODEL_LOCK = threading.Lock()
MAX_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 6_000_000


def _bank():
    configured = os.environ.get("NOX_CPU_MODEL_DIR")
    if not configured:
        raise FileNotFoundError("NOX_CPU_MODEL_DIR")
    return Path(configured).resolve(strict=True)


@lru_cache(maxsize=8)
def _verify(path, expected, identity):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError("model_digest_mismatch")
    return path


def _checked(path, expected):
    info = path.stat()
    return _verify(path, expected, (info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns))


def _ram_mode():
    return os.getenv("NOX_CPU_STORAGE_MODE", "").lower() == "ram"


def _cpu_root(project_root):
    root = project_root or os.getenv("NOX_TASK_ROOT")
    if not root:
        raise RuntimeError("cpu_project_unconfigured")
    return Path(root).resolve(strict=True)


@lru_cache(maxsize=1)
def _detector(path, identity):
    # An untrusted manifest or an adjacent bytecode cache may not select the code we execute.
    source = path.read_bytes()
    if hashlib.sha256(source).hexdigest() != LANG_SHA:
        raise ValueError("model_digest_mismatch")
    namespace = {"__name__": "_nox_cpu_langid", "__file__": str(path)}
    exec(compile(source, str(path), "exec", dont_inherit=True), namespace)
    return namespace["LanguageIdentifier"].from_modelstring(namespace["model"], norm_probs=False)


def _identity(path):
    info = path.stat()
    return info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns


@lru_cache(maxsize=1)
def _ram_detector(root, manifest, manifest_identity, bank):
    from nox_storage import use_in_ram
    with use_in_ram(root, "langid97", ram_root=bank, manifest_path=manifest,
                    expected_sha256=LANG_SHA, timeout=5) as model:
        return _detector(model, _identity(model))


def _language_detector(project_root):
    with MODEL_LOCK:
        if _ram_mode():
            root = _cpu_root(project_root)
            manifest = Path(os.getenv("NOX_STORAGE_MANIFEST") or root / "config/nox_storage_manifest.json")
            return _ram_detector(root, manifest, _identity(manifest), os.getenv("NOX_RAM_BANK"))
        path = _bank() / "langid97" / "langid.py"
        return _detector(path, _identity(path))


def classify_input(user_text, project_root=None):
    """Hint for RU/ES/EN routing. Failure leaves the ordinary cascade available."""
    text = user_text[:3072] if isinstance(user_text, str) else ""
    if sum(c.isalpha() for c in text) < 12 or len(text.split()) < 3 or CODE_HEAD.match(text):
        return {"route": "und", "reason": "insufficient_natural_language"}
    try:
        detector = _language_detector(project_root)
        detected, _ = detector.classify(text)
        if detected not in {"ru", "es", "en"} and len(text.split()) < 12 and re.search("[А-Яа-яЁё]", text):
            return {"route": "und", "detected": detected, "reason": "short_cyrillic_ambiguous"}
        return {"route": detected if detected in {"ru", "es", "en"} else "other",
                "detected": detected, "reason": "pretrained_language_identification"}
    except (OSError, ValueError, ImportError, RuntimeError):
        return {"route": "und", "reason": "model_unavailable"}


def _read_image(root, relative):
    # Only a file name inside the host-selected image inbox is accepted.
    parts = Path(relative).parts
    if parts[:2] == ("inputs", "images"):
        parts = parts[2:]
    if (len(parts) != 1 or parts[0] in ("", ".", "..") or not parts[0].lower().endswith(".png")
            or "\x00" in parts[0] or "/" in parts[0] or "\\" in parts[0]):
        raise ValueError("image_name_invalid")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    directory = os.open(root, flags)
    try:
        for segment in ("inputs", "images"):
            child = os.open(segment, flags, dir_fd=directory)
            os.close(directory)
            directory = child
        descriptor = os.open(parts[0], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(descriptor, "rb") as source:
            info = os.fstat(source.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
                raise ValueError("image_size_or_type_invalid")
            blob = source.read(MAX_BYTES + 1)
    finally:
        os.close(directory)
    if len(blob) > MAX_BYTES or blob[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("image_format_invalid")
    return blob


@contextmanager
def _ocr_bank(project_root):
    with ExitStack() as leases:
        try:
            if _ram_mode():
                from nox_storage import use_in_ram
                root = _cpu_root(project_root)
                models = {}
                for lang, sha in OCR_SHA.items():
                    model = leases.enter_context(use_in_ram(root, "ocr-" + lang, expected_sha256=sha, timeout=8))
                    models[lang] = _checked(model, sha)
                # Tesseract requires named language files. The per-invocation view and its
                # verified targets live in the same private tmpfs and span the whole subprocess.
                folder = Path(leases.enter_context(tempfile.TemporaryDirectory(
                    prefix="nox-tess-", dir=models["rus"].parent)))
                for lang, model in models.items():
                    (folder / (lang + ".traineddata")).symlink_to(model)
            else:
                folder = _bank() / "tessdata"
                for lang, sha in OCR_SHA.items():
                    _checked(folder / (lang + ".traineddata"), sha)
        except (ImportError, OSError, ValueError, RuntimeError) as exc:
            raise RuntimeError("ocr_models_unavailable") from exc
        yield folder


def read_project_image(project_root, relative_path):
    """Read-only OCR. The caller authenticates the owner before invoking this route."""
    from PIL import Image
    if not CAPACITY.acquire(blocking=False):
        raise RuntimeError("ocr_busy")
    try:
        blob = _read_image(project_root, relative_path)
        with Image.open(io.BytesIO(blob), formats=["PNG"]) as img:
            if img.width * img.height > MAX_PIXELS:
                raise ValueError("image_dimensions_exceed_limit")
            # Re-encode pixels to keep ancillary metadata out of the OCR process.
            clean = io.BytesIO()
            img.convert("L").save(clean, format="PNG")
        env = dict(os.environ, OMP_THREAD_LIMIT="1")
        with _ocr_bank(project_root) as folder:
            result = subprocess.run(["tesseract", "stdin", "stdout", "--tessdata-dir", str(folder),
                                     "-l", "rus+spa", "--psm", "6"], input=clean.getvalue(),
                                    capture_output=True, timeout=12, check=True, env=env)
        text = result.stdout.decode("utf-8").strip()
        return {"text": text, "status": "read" if text else "empty", "device": "cpu",
                "engine": "tesseract", "sha256": hashlib.sha256(blob).hexdigest()}
    finally:
        CAPACITY.release()


def organism_status(project_root, heads):
    """A point-in-time local observation. No external probes, changes, or inferred health."""
    disk = shutil.disk_usage(project_root)
    memory = {}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            key, value = line.split(":", 1)
            if key in ("MemTotal", "MemAvailable"):
                memory[key] = int(value.split()[0]) * 1024
    except (OSError, ValueError):
        pass
    try:
        load1 = os.getloadavg()[0]
    except (OSError, AttributeError):
        load1 = None
    return {"scope": "current_host", "disk_free_bytes": disk.free, "disk_total_bytes": disk.total,
            "memory_bytes": memory, "load_1m": load1, "heads": heads,
            "gpu_telemetry": "unmeasured"}


def _ram_available():
    available = []
    try:
        data = Path("/proc/meminfo").read_text().splitlines()
        line = next(item for item in data if item.startswith("MemAvailable:"))
        available.append(int(line.split()[1]) * 1024)
    except (OSError, ValueError, StopIteration):
        pass
    # In cgroup v2 a container can run short of memory before the host does.
    try:
        limit = Path("/sys/fs/cgroup/memory.max").read_text().strip()
        used = int(Path("/sys/fs/cgroup/memory.current").read_text())
        if limit != "max":
            available.append(max(0, int(limit) - used))
    except (OSError, ValueError):
        pass
    return min(available) if available else None


def admit_cascade(project_root, requested_mode):
    """Choose the existing fast branch under measured pressure. Never allocate or unload a model."""
    mode = requested_mode if requested_mode in ("fast", "deep", "max", "auto") else "auto"
    result = {"mode": mode, "requested_mode": mode, "reason": "within_budget"}
    if not project_root:
        return dict(result, reason="unconfigured")
    try:
        ram_floor = int(os.getenv("NOX_BRAIN_RAM_FLOOR_BYTES", str(2 * 1024**3)))
        disk_floor = int(os.getenv("NOX_BRAIN_DISK_FLOOR_BYTES", "0"))
        if min(ram_floor, disk_floor) < 0:
            raise ValueError
    except ValueError:
        return dict(result, reason="invalid_threshold")
    available = _ram_available()
    try:
        free_disk = shutil.disk_usage(project_root).free
    except OSError:
        free_disk = None
    result.update(ram_available_bytes=available, ram_floor_bytes=ram_floor,
                  disk_free_bytes=free_disk, disk_floor_bytes=disk_floor)
    if available is not None and available < ram_floor:
        return dict(result, mode="fast", reason="ram_below_floor")
    if free_disk is not None and free_disk < disk_floor:
        return dict(result, mode="fast", reason="disk_below_floor")
    if available is None or (disk_floor and free_disk is None):
        return dict(result, reason="measurement_unavailable")
    return result
