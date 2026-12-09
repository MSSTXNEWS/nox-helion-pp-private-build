"""IMP-OBS-001/002/003: OpenTelemetry-совместимые трассы; ID паспорта = атрибут трассы. Готовность: TL1 (клон).

Один trace на задачу: trace_id = sha256(passport_id|run_id)[:32] (детерминирован -> все оборота одной задачи в одной трассе).
Атрибуты: nox.passport.id, gen_ai.operation.name / gen_ai.agent.name / gen_ai.request.model / gen_ai.usage.* (GenAI semantic conventions).
Без сети и без SDK: JSONL-регистратор state/traces.jsonl в OTLP-подобной форме (экспорт OTLP/Langfuse — после K1/владелец, TODO). Если установлен
opentelemetry-api, можно зеркалить (use_otel=True); по умолчанию выключено. Значения атрибутов редактируются (журнал.redact + secrets_guard) — CAN-RULE-021/022.
"""
from __future__ import annotations
import contextlib, json, os, re, time, threading
from ..common import state_dir, sha256_text
from ..safety import journal, secrets_guard

ATTR_PASSPORT = "nox.passport.id"
GENAI = ("gen_ai.operation.name", "gen_ai.agent.name", "gen_ai.agent.id", "gen_ai.request.model", "gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens")


def trace_id(passport_id: str, run_id: str = "") -> str:
    return sha256_text(f"{passport_id}|{run_id}")[:32]


_BEARER = re.compile(r"(?i)\b(bearer|basic)\s+\S+")

def _clean(v):
    if isinstance(v, str):
        if secrets_guard.scan(v): return "[REDACTED_SECRET]"
        return journal.redact(_BEARER.sub(r"\1 [REDACTED]", v[:500]), 500)
    return v if isinstance(v, (int, float, bool)) or v is None else journal.redact(v, 200)


class Tracer:
    def __init__(self, path=None):
        self.path = path or (state_dir() / "traces.jsonl"); self._lk = threading.Lock(); self._local = threading.local()

    @contextlib.contextmanager
    def span(self, name: str, passport_id: str, run_id: str = "", **attrs):
        if not passport_id: raise ValueError("passport_id required")        # трасса без ID паспорта бесполезна для самодописания
        stack = getattr(self._local, "stack", None)
        if stack is None: stack = self._local.stack = []
        parent = stack[-1] if stack else None
        sid = sha256_text(f"{name}|{time.monotonic_ns()}|{os.getpid()}")[:16]
        stack.append(sid); t0 = time.time(); status = "OK"
        try: yield sid
        except BaseException: status = "ERROR"; raise
        finally:
            stack.pop()
            rec = {"trace_id": trace_id(passport_id, run_id), "span_id": sid, "parent_span_id": parent, "name": name, "start": t0, "end": time.time(), "status": status,
                   "attributes": {ATTR_PASSPORT: passport_id, **{k: _clean(v) for k, v in attrs.items()}}}
            with self._lk, open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def read_traces(path=None) -> list:
    p = path or (state_dir() / "traces.jsonl")
    try: return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    except OSError: return []
