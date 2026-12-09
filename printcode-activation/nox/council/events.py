"""AG-UI события (CAN-LAYER-019): RUN_STARTED, TEXT_MESSAGE_*, TOOL_CALL_*, STATE_SNAPSHOT/DELTA, RUN_FINISHED/ERROR + SSE-формат.
Готовность: TL2 (контрактный тест схемы — tests/test_council.py; нативная проверка с UI на K1 — TODO)."""
from __future__ import annotations
import json, time, uuid

TYPES = ("RUN_STARTED", "TEXT_MESSAGE_START", "TEXT_MESSAGE_CONTENT", "TEXT_MESSAGE_END", "TOOL_CALL_START", "TOOL_CALL_ARGS",
         "TOOL_CALL_END", "STATE_SNAPSHOT", "STATE_DELTA", "RUN_FINISHED", "RUN_ERROR", "INTERRUPT")

def ev(type_: str, **fields) -> dict:
    if type_ not in TYPES: raise ValueError("BAD_EVENT_TYPE")
    return {"type": type_, "timestamp": int(time.time() * 1000), **fields}

def run_id() -> str:
    return uuid.uuid4().hex

def sse(event: dict) -> bytes:
    """Одно SSE-сообщение. data — одна строка JSON (без переводов строк внутри)."""
    return f"event: {event['type']}\ndata: {json.dumps(event, ensure_ascii=False, separators=(',', ':'))}\n\n".encode("utf-8")
