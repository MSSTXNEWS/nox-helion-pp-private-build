"""Validates holder receipts and completed tool requests; never executes a request."""
from dataclasses import dataclass
import hashlib
import json
import re

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
MAX_ARGS = 16_384

def ident(s):
    return isinstance(s,str) and ID.fullmatch(s) is not None

@dataclass(frozen=True)
class HolderReceipt:
    trace_id: str
    holder: str
    persona_revision: str
    decision_revision: str

def holder_ready(receipt, expected):
    """Callers must supply a receipt from the trusted holder adapter, not model text."""
    return isinstance(receipt,HolderReceipt) and isinstance(expected,HolderReceipt) and receipt == expected and all(
        ident(getattr(receipt,k)) for k in ("trace_id","holder","persona_revision","decision_revision"))

@dataclass(frozen=True)
class ToolIntent:
    tool: str
    operation_key: str
    arguments_sha256: str
    arguments_json: str

def _pairs(items):
    result={}
    for k,v in items:
        if k in result:
            raise ValueError("duplicate key")
        result[k]=v
    return result

def _bad_constant(value):
    raise ValueError("nonfinite JSON value")

def prepare_intent(*, receipt, expected, state, call_id, tool, json_arguments, validators):
    """Accept an adapter-completed call with a per-tool validation function; never dispatch."""
    if state!="complete" or not holder_ready(receipt,expected) or not ident(call_id) or not ident(tool):
        return None
    validator=validators.get(tool)
    if not callable(validator) or not isinstance(json_arguments,str) or len(json_arguments)>MAX_ARGS:
        return None
    try:
        if len(json_arguments.encode("utf-8"))>MAX_ARGS:
            return None
        arguments=json.loads(json_arguments,object_pairs_hook=_pairs,parse_constant=_bad_constant)
        if not isinstance(arguments,dict) or validator(arguments) is not True:
            return None
        canonical=json.dumps(arguments,sort_keys=True,allow_nan=False,separators=(",",":"),ensure_ascii=True)
    except (ValueError,TypeError,RecursionError):
        return None
    if len(canonical)>MAX_ARGS:
        return None
    key=hashlib.sha256(json.dumps([receipt.trace_id,receipt.decision_revision,call_id],separators=(",",":")).encode()).hexdigest()
    digest=hashlib.sha256(json.dumps([tool,canonical],separators=(",",":")).encode()).hexdigest()
    return ToolIntent(tool,key,digest,canonical)
