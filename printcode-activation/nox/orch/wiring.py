"""ПРОВОДКА (boot.main -> реальные зависимости): конфиг владельца -> реестр моделей, бэкенд, метрики K1, сервисы, слот-воркеры, консилиум.
Готовность: TL2 в клоне (фейковый бэкенд); на K1 нужны нативные доказательства (см. docs/HOLD.md, NOX_LAUNCH_PROCEDURE.md).

Конфиг: state/nox_config.json (пишет ВЛАДЕЛЕЦ, секретов нет: только пути/имена/URL; шаблон — config/nox_config.example.json).
Незаполненные поля "<<OWNER:...>>" = Hold CONFIG_PLACEHOLDER (честный TODO, никаких догадок). Любой побочный эффект закрыт refonly.
Этот модуль ничего не запускает при импорте.
"""
from __future__ import annotations
import json, re, subprocess, threading, time
from dataclasses import replace
from pathlib import Path
from typing import Callable, Optional
from ..common import Hold, state_dir, read_json, now
from ..models.absorb import ModelPort, ModelSpec, Registry
from ..models.backend_http import HttpBackend
from ..safety import net_allow, refonly
from ..roles import Services
from . import cascade, resource_gate
from .loop import NoxLoop, owner_step_cap
from .pool_loop import PoolLoop
from .taskadmin import TaskAdmin
from .vibecode import sandbox_tester
from ..passport import queue as pqueue

CONFIG_NAME = "nox_config.json"
_SVC = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}\Z")
LAYERS = cascade.ORDER                      # body -> brain -> cascade -> web -> bridge


def _walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            if not str(k).startswith("_"): yield from _walk(v, f"{path}.{k}")      # ключи "_comment" не проверяем
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from _walk(v, f"{path}[{i}]")
    else:
        yield path, o


def load_config(path: Optional[Path] = None, allow_placeholders: bool = False) -> dict:
    p = Path(path) if path else state_dir() / CONFIG_NAME
    cfg = read_json(p, default=None)
    if not isinstance(cfg, dict):
        raise Hold("CONFIG_MISSING_OR_INVALID:" + str(p))
    if not allow_placeholders:
        bad = [k for k, v in _walk(cfg) if isinstance(v, str) and "<<" in v]
        if bad:
            raise Hold("CONFIG_PLACEHOLDER:" + ",".join(bad[:8]))
    be = cfg.get("backend") or {}
    if not be.get("base_url") or not isinstance(be.get("model_map"), dict):
        raise Hold("CONFIG_BACKEND_INCOMPLETE")
    if not allow_placeholders:
        net_allow.check_url(be["base_url"])
    for name, lay in (cfg.get("layers") or {}).items():
        if name not in LAYERS:
            raise Hold("CONFIG_LAYER_UNKNOWN:" + name)
        for s in lay.get("services", []):
            if not allow_placeholders and not _SVC.fullmatch(s):
                raise Hold("CONFIG_SERVICE_NAME_INVALID:" + s)
        if lay.get("services") and not lay.get("health"):
            raise Hold("CONFIG_LAYER_HEALTH_MISSING:" + name)      # «поднято» = health слоя; без него критерия нет
        if lay.get("health") and not allow_placeholders:
            net_allow.check_url(lay["health"], local_only=True)
    return cfg


def build_registry(cfg: dict) -> Registry:
    reg = Registry()
    for m in cfg.get("models", []):
        reg.add(ModelSpec(m["name"], m.get("repo", ""), m.get("revision", ""), m.get("license", "unknown"),
                          float(m.get("vram_gb", 0)), m.get("tier", "COLD"), tuple(m.get("role_tags", ())), 0.0, m.get("local_dir", "")))
    return reg


CORE_MODELS = ("builder-a", "builder-b", "builder-c", "builder-d", "builder-e", "forge", "verifier", "reflector")

def required_model_names(core_only: bool = False) -> list:
    """Логические имена моделей. core_only=True — минимум для контура самодописания и консилиума (обязателен к старту);
    иначе + модели остальных ролей паспорта (ROLE-0NN: chat-warm, data, docs, ... — нужны только когда эти роли запускают)."""
    from ..roles.base import REGISTRY
    from ..council.advisors import DEFAULT_ADVISORS, JUDGE
    core = set(CORE_MODELS) | {a.model for a in DEFAULT_ADVISORS} | {JUDGE.model}
    if core_only:
        return sorted(core)
    return sorted(core | {c.spec.model for c in REGISTRY.values() if c.spec.model != "none"})


INDEPENDENT_PAIRS = (("forge", "verifier"), ("builder-b", "verifier"), ("builder-a", "verifier"), ("forge", "builder-b"), ("builder-a", "builder-b"),
                     ("builder-c", "verifier"), ("builder-d", "verifier"), ("builder-e", "verifier"),
                     ("builder-c", "builder-b"), ("builder-d", "builder-b"), ("builder-e", "builder-b"),
                     ("r1", "r2"), ("r1", "critic"), ("r2", "critic"), ("r4", "critic"))       # CONS-02 консилиума: советники и критик — разные серверные модели

def independence_gaps(cfg: dict) -> list:
    """Автор != проверяющий должно держаться и на уровне СЕРВЕРНЫХ моделей (иначе «разные роли» — один и тот же ответ)."""
    mm = cfg["backend"]["model_map"]
    return [f"{a}~{b}" for a, b in INDEPENDENT_PAIRS if mm.get(a) and mm.get(a) == mm.get(b)]


class ContextGuardBackend:
    """CAN-BLK-045: окно контекста из models[].context_tokens; вход + резерв выхода не помещается -> Hold CONTEXT_OVERFLOW (без молчаливого усечения).
    Окно не задано в конфиге -> пропускаем как есть (иначе остановили бы все модели); readiness сообщает об отсутствии окон."""
    def __init__(self, inner, windows: dict, out_reserve: int):
        self.inner, self.windows, self.out_reserve = inner, windows, out_reserve
    def generate(self, model, prompt, **kw):
        w = self.windows.get(model)
        if w:
            from . import context_budget
            context_budget.check_prompt(prompt, w, int(kw.get("max_tokens") or self.out_reserve))
        return self.inner.generate(model, prompt, **kw)


def build_port(cfg: dict, backend=None, charge_tokens: bool = True) -> ModelPort:
    be = cfg["backend"]
    backend = backend or HttpBackend(be["base_url"], be["model_map"], timeout=float(be.get("timeout_s", 300)),
                                     max_tokens=int(be.get("max_tokens", 4096)), api_key_file=be.get("api_key_file"))
    windows = {m["name"]: int(m["context_tokens"]) for m in cfg.get("models", []) if m.get("context_tokens")}
    if windows:
        backend = ContextGuardBackend(backend, windows, int(be.get("max_tokens", 4096)))
    return ModelPort(build_registry(cfg), backend, charge_tokens=charge_tokens)


# ---- метрики K1 (чтение; nvidia-smi — только под флагом владельца) ----
def chat_busy(cfg: dict) -> bool:
    """Чат занят, если сервис чата недавно «пульсировал» (mtime файла state/<chat_busy_file>). Нет файла = свободен."""
    f = state_dir() / cfg.get("chat_busy_file", "chat_busy")
    try:
        return now() - f.stat().st_mtime < float(cfg.get("chat_busy_ttl", 30))
    except OSError:
        return False


class K1Probe:
    """Метрики для resource_gate: RAM (/proc/meminfo), диск, VRAM+температура (nvidia-smi, argv без shell), простой GPU."""
    def __init__(self, cfg: dict, runner: Callable = subprocess.run, meminfo: str = "/proc/meminfo", disk_path: str = "."):
        self.cfg, self.run, self.meminfo, self.disk_path = cfg, runner, meminfo, disk_path
        self._idle_since: Optional[float] = None
        self._lock = threading.Lock()

    def _smi(self) -> Optional[tuple]:
        refonly.require_exec_permission("probe.nvidia_smi")
        try:
            r = self.run(["nvidia-smi", "--query-gpu=memory.free,temperature.gpu,utilization.gpu", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            return None
        if r.returncode != 0:
            return None
        free = temp = util = 0.0
        try:
            for line in r.stdout.strip().splitlines():
                f, t, u = [float(x) for x in line.split(",")]
                free += f; temp = max(temp, t); util = max(util, u)
        except ValueError:
            return None
        return free * 2 ** 20, temp, util

    def __call__(self) -> "resource_gate.Metrics":
        import shutil
        with open(self.meminfo) as f:
            mi = {l.split(":")[0]: int(l.split()[1]) * 1024 for l in f}
        smi = self._smi()
        busy = chat_busy(self.cfg)
        if smi is None:                                   # VRAM неизвестна -> observed=False -> ступень 0 (никаких догадок)
            return resource_gate.Metrics(mi.get("MemAvailable", 0), 0, shutil.disk_usage(self.disk_path).free, 0.0, 0, busy, observed=False)
        vram, temp, util = smi
        with self._lock:
            t = time.time()
            if util >= float(self.cfg.get("gpu_busy_util_pct", 15)) or busy: self._idle_since = None
            elif self._idle_since is None: self._idle_since = t
            idle = int(t - self._idle_since) if self._idle_since else 0
        return resource_gate.Metrics(mi.get("MemAvailable", 0), int(vram), shutil.disk_usage(self.disk_path).free, temp, idle, busy, True)


# ---- supervisor ----
class Supervisorctl:
    """supervisorctl start/stop/status ТОЛЬКО для имён из конфига (allowlist), argv без shell, таймаут. start/stop закрыты refonly."""
    def __init__(self, allow, binary: str = "supervisorctl", runner: Callable = subprocess.run, extra: Optional[list] = None):
        self.allow, self.bin, self.run, self.extra = set(allow), binary, runner, list(extra or [])
    def _do(self, verb: str, name: str) -> int:
        if name not in self.allow or not _SVC.fullmatch(name):
            raise Hold("SUPERVISOR_NAME_NOT_ALLOWED:" + name)
        r = self.run([self.bin, *self.extra, verb, name], capture_output=True, text=True, timeout=120)
        return r.returncode
    def start(self, name: str) -> int:
        refonly.require_exec_permission("supervisor.start"); return self._do("start", name)
    def stop(self, name: str) -> int:
        refonly.require_exec_permission("supervisor.stop"); return self._do("stop", name)
    def status(self, name: str) -> str:
        r = self.run([self.bin, *self.extra, "status", name], capture_output=True, text=True, timeout=30)
        return (r.stdout or "").strip()[:200]


def http_ok(url: str, timeout: float = 3.0, opener=None) -> bool:
    """GET локального health (только 127.0.0.1/localhost; read-only, без флага владельца — нужен readiness до разрешения)."""
    net_allow.check_url(url, local_only=True)
    import urllib.request
    try:
        with (opener or urllib.request.urlopen)(url, timeout=timeout) as r:
            return 200 <= r.status < 300
    except Exception:
        return False


def layers(cfg: dict, health: Callable[[str], bool] = http_ok) -> list:
    out = []
    for name in LAYERS:
        lay = (cfg.get("layers") or {}).get(name)
        if not lay: continue
        url = lay.get("health")
        out.append(cascade.Layer(name, tuple(lay.get("services", [])), (lambda u=url: bool(u) and health(u))))
    return out


def all_service_names(cfg: dict) -> list:
    s = []
    for lay in (cfg.get("layers") or {}).values(): s += lay.get("services", [])
    return s


# ---- сборка исполнительных объектов ----
def build_services(cfg: dict, admin, backend=None) -> Services:
    port = build_port(cfg, backend)
    return Services(admin=admin, model=port, registry=port.reg, metrics=None)


def build_slot_factory(cfg: dict, backend=None, tester: Optional[Callable] = None, probe: Optional[Callable] = None,
                       admin_path: Optional[str] = None) -> Callable[[int], NoxLoop]:
    port = build_port(cfg, backend)                       # общий порт (потокобезопасен: HTTP + учёт в мандате под file_lock)
    probe = probe or K1Probe(cfg)
    card_fn = pqueue.make_card_fn()
    root = Path(cfg.get("repo_root", "."))
    from .opguards import OpGuards
    def factory(i: int) -> NoxLoop:
        admin = TaskAdmin(admin_path)                      # своё sqlite-соединение в потоке воркера
        svc = Services(admin=admin, model=port, registry=port.reg)
        return NoxLoop(svc, admin, probe, tester=(tester or sandbox_tester), card_fn=card_fn, repo_root=root, name=f"w{i+1:02d}", opguards=OpGuards())
    return factory


def build_pool(cfg: dict, backend=None, tester=None, probe=None, **kw) -> PoolLoop:
    probe = probe or K1Probe(cfg)
    from .hub import Hub
    kw.setdefault("hub", Hub())                          # общая шина роя AUTO (команда w01..w15 + порождаемые субагенты)
    return PoolLoop(build_slot_factory(cfg, backend, tester, probe), probe, interval=float(cfg.get("pool_interval_s", 5)), **kw)


def build_council(cfg: dict, backend=None):
    from ..council.council import Council
    return Council(build_port(cfg, backend))


def build_live_chat(cfg: dict, backend=None) -> dict:
    """ЖИВОЙ слой веба на порту совета: OwnerPort (/live*, /owner/*) всегда; DraftService+TurnService (/api/draft, /api/turn) ТОЛЬКО если владелец назначил
    cfg["consilium"] = {advisors:[2..4], critic, assembler, fast} (имена моделей — HOLD владельца). Нет назначения -> chat=None (честный HOLD, 503), live работает без residency.
    Подъём весов не делается: executor не передаётся (promote/demote — только внешний runner под EXEC_ENABLED_BY_OWNER)."""
    from . import liveness, chatapi, answer_cascade as AC
    from .step0cascade import Sources
    from ..models import residency as RS
    cs = cfg.get("consilium") or {}
    if not (isinstance(cs.get("advisors"), list) and 2 <= len(cs["advisors"]) <= 4 and cs.get("critic") and cs.get("assembler")):
        return {"live": liveness.OwnerPort(), "chat": None, "why": "HOLD_CONSILIUM_NOT_DESIGNATED"}
    reg = build_registry(cfg); root = Path(cfg.get("models_root") or ".")
    on_disk = lambda n: bool(reg.get(n).local_dir) and (root / reg.get(n).local_dir).exists()
    d = cfg.get("defaults") or {}
    try:
        res = RS.Residency(reg, tuple(cs["advisors"]), on_disk, idle_s=float(d.get("idle_timeout_s", RS.IDLE_ENTER_SWARM)), dwell_s=float(d.get("hysteresis_s", RS.MIN_DWELL_S)), wave_roles_warm=bool(cs.get("wave_roles_warm", False)))
        res.designate_roles(cs["critic"], cs["assembler"])
        if cs.get("resident"): res.designate_resident(*cs["resident"])
        if cs.get("fast"): res.designate_fast(cs["fast"])
    except Hold as h:                                                    # PIN_ON_DEPLOY / не назначено / неизвестная модель -> честный HOLD, без падения совета
        return {"live": liveness.OwnerPort(), "chat": None, "why": "HOLD_CONSILIUM:" + str(h)[:160]}
    port = liveness.OwnerPort(residency=res); mp = build_port(cfg, backend); call = lambda m, p: mp.call(m, p)
    from ..memory.s03 import S03
    src = Sources(); roles = AC.Roles(cs["critic"], cs["assembler"])
    chat = {"draft": chatapi.DraftService(res, call, cs.get("fast"), src, port=port), "turn": chatapi.TurnService(res, call, src, roles, port=port, s03=S03.open(), best_of_default=d.get("best_of"))}
    return {"live": port, "chat": chat, "residency": res, "why": None}
